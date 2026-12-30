"""Tomographie : lire un volume, le recaler sur la forme de la pièce, puis trouver les pores.

Un volume est une image en 3D. Son point s'appelle un voxel. Plus il est clair, plus il y a de métal.
Repère de la pièce, en mm : le même que dans pieces.py (x de 0 à 9, y de 0 à 5, z de 0 à 5).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import ndimage, optimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from skimage.filters import threshold_otsu
from skimage.measure import marching_cubes

from lpbf_monitoring.geometry import (CENTRE_MM, DEBUT_45_MM, DEBUT_SURPLOMB_MM, EPAISSEUR_MM, FIN_CYLINDRE_MM, LARGEUR_MM,
                                      LONGUEUR_MM, RAYON_MM)

HAUTEUR_MM = 5.0
CENTRE_PIECE = np.array([LONGUEUR_MM / 2, LARGEUR_MM / 2, HAUTEUR_MM / 2])
PROFONDEUR_MAX = 10  # en voxels ; la règle a seulement besoin de savoir si on est à plus de 5 voxels
BAS_IGNORE_MM = 0.6  # la découpe a enlevé le bas de la pièce, d'une hauteur inconnue


# --- Niveaux de gris ---

@dataclass
class Niveaux:
    air: float
    metal: float

    @property
    def seuil(self) -> float:
        """À mi-chemin entre l'air et le métal."""
        return (self.air + self.metal) / 2


def niveaux(comptes: np.ndarray) -> Niveaux:
    """Les deux pics de l'histogramme (nombre de voxels pour chaque niveau de gris, de 0 à 65535)."""
    comptes = comptes.astype(float).copy()
    comptes[0] = 0  # zéro : bord vide ajouté autour de l'image
    lisse = ndimage.gaussian_filter1d(comptes, 200)
    coupe = int(threshold_otsu(hist=(comptes, np.arange(len(comptes)))))
    return Niveaux(float(np.argmax(lisse[:coupe])), float(coupe + np.argmax(lisse[coupe:])))


# --- Recalage ---

def distance_a_la_surface(p: np.ndarray) -> np.ndarray:
    """Distance (mm) entre chaque point et la surface théorique : négative dans le métal, positive dehors.

    Le bas de la pièce est ignoré, car il a été découpé.
    """
    x, y, z = p.T
    boite = np.max([-x, x - LONGUEUR_MM, -y, y - LARGEUR_MM, z - HAUTEUR_MM], axis=0)
    trou = np.maximum(np.hypot(y - CENTRE_MM, z - CENTRE_MM) - RAYON_MM, x - FIN_CYLINDRE_MM)
    encoche = np.max([DEBUT_SURPLOMB_MM - x, DEBUT_45_MM - z, (z - y) / np.sqrt(2)], axis=0)
    return np.max([boite, -trou, -encoche], axis=0)


@dataclass
class Recalage:
    """Passe du numéro de voxel (x, y, z) à la position dans la pièce : position = matrice @ voxel + origine."""
    matrice: np.ndarray
    origine: np.ndarray
    echelle: float
    ecart_um: float          # écart médian entre la surface mesurée et la surface théorique
    retourne: tuple          # axes de l'image à retourner

    def vers_piece(self, voxels: np.ndarray) -> np.ndarray:
        return voxels @ self.matrice.T + self.origine

    def vers_voxels(self, positions: np.ndarray) -> np.ndarray:
        return (positions - self.origine) @ np.linalg.inv(self.matrice).T


def points_de_surface(volume: np.ndarray, seuil: float, bloc: int) -> np.ndarray:
    """Points (x, y, z, en voxels) où le gris passe par le seuil, sur un volume réduit par blocs."""
    nz, ny, nx = (n // bloc for n in volume.shape)
    petit = np.empty((nz, ny, nx), dtype=np.float32)
    for k in range(nz):  # une tranche à la fois, pour ménager la mémoire
        tranche = np.asarray(volume[k * bloc:(k + 1) * bloc, :ny * bloc, :nx * bloc], dtype=np.float32)
        petit[k] = tranche.reshape(bloc, ny, bloc, nx, bloc).mean((0, 2, 4))
    solide = ndimage.binary_fill_holes(petit > seuil)
    numero, _ = ndimage.label(solide)
    piece = numero == 1 + np.argmax(np.bincount(numero.ravel())[1:])
    petit[~ndimage.binary_dilation(piece, iterations=2)] = 0  # enlève les poussières autour de la pièce
    sommets = marching_cubes(np.pad(petit, 1), seuil)[0] - 1
    return sommets[:, ::-1] * bloc + (bloc - 1) / 2


def recaler(volume: np.ndarray, seuil: float, voxel_mm: float, bloc: int = 4, points_max: int = 20_000) -> Recalage:
    """Trouve la position, l'orientation et l'échelle qui posent la surface mesurée sur la forme théorique."""
    voxels = points_de_surface(volume, seuil, bloc)
    voxels = voxels[np.random.default_rng(0).permutation(len(voxels))[:points_max]]
    mm = voxels * voxel_mm
    bas, haut = np.percentile(mm, [0.5, 99.5], axis=0)

    def poser(signes, r, t, echelle):
        q = np.where(signes, haut - mm, mm - bas)  # la boîte de la pièce commence à zéro
        q[:, 2] += HAUTEUR_MM - (haut[2] - bas[2])  # le haut est à 5 mm ; le bas manque
        return Rotation.from_rotvec(r).apply(echelle * (q - CENTRE_PIECE)) + CENTRE_PIECE + t

    essais = [np.array(s) for s in np.ndindex(2, 2, 2)]
    couts = [np.minimum(np.abs(distance_a_la_surface(poser(s, np.zeros(3), 0, 1))), 0.3).mean() for s in essais]
    signes = essais[int(np.argmin(couts))]
    ecarts = lambda v: distance_a_la_surface(poser(signes, v[:3], v[3:6], v[6]))  # noqa: E731
    v = np.r_[np.zeros(6), 1.0]
    for tolerance in (0.5, 0.15):  # d'abord large, puis sans les bavures et les marques de découpe
        p = poser(signes, v[:3], v[3:6], v[6])
        garde = (p[:, 2] > BAS_IGNORE_MM) & (np.abs(distance_a_la_surface(p)) < tolerance)
        v = optimize.least_squares(lambda w: ecarts(w)[garde], v, loss="soft_l1", f_scale=0.03, x_scale=[0.01] * 3 + [0.05] * 3 + [0.01]).x
    # Écrit le même calcul sous la forme matrice @ voxel + origine.
    tourne = v[6] * Rotation.from_rotvec(v[:3]).as_matrix()
    sens = np.where(signes, -1.0, 1.0)
    depart = np.where(signes, haut, -bas) + np.array([0, 0, HAUTEUR_MM - (haut[2] - bas[2])])
    return Recalage(tourne * sens * voxel_mm, tourne @ (depart - CENTRE_PIECE) + CENTRE_PIECE + v[3:6], float(v[6]),
                    float(1000 * np.median(np.abs(ecarts(v)[garde]))), tuple(bool(s) for s in signes))


# --- Pores ---

def chercher_pores(bloc: np.ndarray, seuil: float, voxels_min: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Trous fermés d'au moins voxels_min voxels, et profondeur (en voxels) de chaque voxel sous la surface réelle.

    Un vide qui touche le bord du bloc est l'air autour de la pièce, pas un pore.
    La profondeur s'arrête à PROFONDEUR_MAX : au-delà, on sait seulement qu'on est loin de la surface.
    """
    numero, trouves = ndimage.label(bloc < seuil, structure=np.ones((3, 3, 3)))
    exterieur = np.zeros(trouves + 1, dtype=bool)
    for axe in range(3):
        for bout in (0, -1):
            exterieur[np.unique(np.take(numero, bout, axis=axe))] = True
    exterieur[0] = False  # 0 : le métal
    dehors = exterieur[numero]
    profondeur = profondeur_sous_la_surface(dehors)
    numero[dehors] = 0
    z, y, x = np.nonzero(numero)
    n = numero[z, y, x]
    taille = np.bincount(n)
    t = pd.DataFrame({"pore": n, "x": x, "y": y, "z": z})
    t = t[taille[n] >= voxels_min]
    g = t.groupby("pore")
    pores = g[["x", "y", "z"]].mean().assign(voxels=g.size())
    pores["profondeur"] = profondeur[tuple(pores[c].round().astype(int) for c in "zyx")] if len(pores) else 0.0
    pores["allongement"] = [allongement(p[["x", "y", "z"]].to_numpy()) for _, p in g] if len(pores) else 0.0
    # Un défaut du scanner est un trait sombre collé à un trait très clair : on garde le gris le plus clair autour.
    bas, haut = (g[["z", "y", "x"]].min() - 3).clip(lower=0), g[["z", "y", "x"]].max() + 4
    pores["gris_max_autour"] = [float(bloc[a[0]:b[0], a[1]:b[1], a[2]:b[2]].max()) for a, b in zip(bas.to_numpy(), haut.to_numpy())] if len(pores) else 0.0
    return pores.reset_index(drop=True), profondeur


def profondeur_sous_la_surface(dehors: np.ndarray, epaisseur: int = 40) -> np.ndarray:
    """Distance (en voxels) à l'air extérieur, calculée par paquets de tranches pour ménager la mémoire."""
    resultat = np.empty(dehors.shape, dtype=np.float32)
    marge = PROFONDEUR_MAX + 1
    for debut in range(0, len(dehors), epaisseur):
        a, b = max(debut - marge, 0), min(debut + epaisseur + marge, len(dehors))
        distance = ndimage.distance_transform_edt(~dehors[a:b]) if dehors[a:b].any() else np.full(dehors[a:b].shape, PROFONDEUR_MAX)
        resultat[debut:debut + epaisseur] = np.minimum(distance[debut - a:debut - a + epaisseur], PROFONDEUR_MAX)
    return resultat


def allongement(points: np.ndarray) -> float:
    """Grand axe divisé par le petit axe : 1 pour une boule, beaucoup plus pour une fissure ou un pore plat."""
    axes = np.linalg.eigvalsh(np.cov(points.T) + np.eye(3) / 12)  # 1/12 : un voxel a lui-même une largeur
    return float(np.sqrt(axes[-1] / axes[0]))


def zones_3d(p: np.ndarray, profondeur_mm: np.ndarray, peau_mm: float, epaisseur_mm: float,
             couches: tuple[int, int] = (51, 250)) -> np.ndarray:
    """1 : sous le surplomb à 45°. 2 : derrière la paroi témoin. 0 : ailleurs. Même côté de la pièce, mêmes couches."""
    x, y, z = p.T
    hauteur_ok = (z >= (couches[0] - 1) * EPAISSEUR_MM) & (z < couches[1] * EPAISSEUR_MM)
    ici = hauteur_ok & (x > DEBUT_SURPLOMB_MM) & (x < LONGUEUR_MM) & (profondeur_mm >= peau_mm)
    surplomb, temoin = (z - y) / np.sqrt(2) < epaisseur_mm, y < epaisseur_mm
    # Tout en bas du surplomb, les deux zones se touchent : cette partie n'est comptée nulle part.
    return np.where(ici & surplomb & ~temoin, 1, np.where(ici & temoin & ~surplomb, 2, 0)).astype(np.uint8)


def zones_du_plafond(p: np.ndarray, profondeur_mm: np.ndarray, peau_mm: float) -> np.ndarray:
    """1 : plafond du cylindre, bavures comprises. 2 : parois extérieures à la même hauteur. 0 : ailleurs."""
    x, y, z = p.T
    ici = (x > 0) & (x < FIN_CYLINDRE_MM) & (z > 3.5) & (z < HAUTEUR_MM) & (profondeur_mm >= peau_mm)
    return np.where(ici & (np.abs(y - CENTRE_MM) < 1), 1, np.where(ici & (np.minimum(y, LARGEUR_MM - y) < 0.5), 2, 0)).astype(np.uint8)


# --- Bavures : le métal qui dépasse de la forme prévue ---

def rayons() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Points de départ sur la surface théorique, et direction qui sort du métal, pour trois surfaces.

    À 45°, on commence à 1,9 mm de haut : plus bas, un rayon de 1,2 mm toucherait le socle de la pièce.
    """
    x, z = (a.ravel() for a in np.meshgrid(np.arange(6.3, 8.7, 0.05), np.arange(1.9, 4.6, 0.05)))
    x_trou, angle = (a.ravel() for a in np.meshgrid(np.arange(0.3, 2.7, 0.05), np.radians(np.arange(-30, 30.1, 1.5))))
    rien, un = np.zeros_like(x), np.ones_like(x)
    haut = np.c_[np.zeros_like(angle), np.sin(angle), np.cos(angle)]
    return {"surplomb_45": (np.c_[x, z, z], np.c_[rien, un, -un] / np.sqrt(2)),
            "temoin_45": (np.c_[x, rien, z], np.c_[rien, -un, rien]),
            "plafond_cylindre": (np.c_[x_trou, np.full_like(angle, CENTRE_MM), np.full_like(angle, CENTRE_MM)] + RAYON_MM * haut, -haut)}


def bavures(volume: np.ndarray, r: Recalage, seuil: float, depart: np.ndarray, direction: np.ndarray,
            avant_mm: float = 0.3, apres_mm: float = 1.2, pas_mm: float = 0.006) -> np.ndarray:
    """Épaisseur de métal en trop (mm) le long de chaque rayon : négative si le métal s'arrête avant la forme prévue."""
    distances = np.arange(-avant_mm, apres_mm, pas_mm)
    points = r.vers_voxels((depart[:, None] + distances[None, :, None] * direction[:, None]).reshape(-1, 3))
    bas = np.maximum(np.floor(points.min(0)).astype(int) - 1, 0)
    haut = np.ceil(points.max(0)).astype(int) + 2
    bloc = np.asarray(volume[bas[2]:haut[2], bas[1]:haut[1], bas[0]:haut[0]], dtype=np.float32)
    gris = ndimage.map_coordinates(bloc, (points - bas)[:, ::-1].T, order=1, cval=0).reshape(len(depart), -1)
    metal = gris > seuil
    dernier = metal.shape[1] - 1 - np.argmax(metal[:, ::-1], axis=1)  # dernier point de métal sur le rayon
    return np.where(metal.any(1), distances[dernier], -avant_mm)


def repetes(pores: pd.DataFrame, distance_mm: float) -> np.ndarray:
    """Pour chaque pore, nombre de pièces (la sienne comprise) qui ont un pore au même endroit."""
    if pores.empty:
        return np.zeros(0, dtype=int)
    positions, piece = pores[["x_mm", "y_mm", "z_mm"]].to_numpy(), pores["piece"].to_numpy()
    voisins = cKDTree(positions).query_ball_point(positions, distance_mm)
    return np.array([len(set(piece[v])) for v in voisins])
