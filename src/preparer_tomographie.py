"""Tomographie : cherche les pores et mesure les bavures près des surplombs, dans les 16 pièces.

Usage : python src/preparer_tomographie.py             (après src/telecharger.py tomographie --oui)
        python src/preparer_tomographie.py --recalage  (contrôle la position des pièces, sans chercher de pores)
Écrit docs/resultats/09_recalage.csv et 09_pores.csv.

Un volume occupe environ 300 Mo. Deux pièces au plus sont traitées à la fois, pour ménager la mémoire.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from lpbf_monitoring.geometry import DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM
from lpbf_monitoring.io import charger, ouvrir_pile
from telecharger import DONNEES
from tomographie import (bavures, chercher_pores, distance_a_la_surface, niveaux, rayons, Recalage, recaler, zones_3d,
                         zones_du_plafond)
from verifier_commandes import RESULTATS

DOSSIER = DONNEES / "tomographie"
PIECES = range(1, 17)
# La pièce est étudiée en trois blocs, selon x. Ils se chevauchent, pour ne couper aucune zone.
BLOCS_MM = {"cylindre": (-1, FIN_CYLINDRE_MM + 0.6), "milieu": (FIN_CYLINDRE_MM + 0.4, DEBUT_SURPLOMB_MM - 0.4), "surplomb_45": (DEBUT_SURPLOMB_MM - 0.6, 10)}
LIMITES_MM = [-1, FIN_CYLINDRE_MM + 0.5, DEBUT_SURPLOMB_MM - 0.5, 10]  # chaque pore n'appartient qu'à un bloc
ZONES_3D = {1: "surplomb_45", 2: "temoin_45"}
ZONES_PLAFOND = {1: "plafond_cylindre", 2: "paroi_cylindre"}


def fichier_de(piece: int) -> Path:
    """Pièce 1 = « Part 1-1 », pièce 2 = « Part 1-2 »… : l'ordre de fabrication descend chaque colonne de la plaque."""
    return DOSSIER / f"OverhangX16_Part{(piece - 1) // 4 + 1}_{(piece - 1) % 4 + 1}_Cropped.tif"


def histogramme(volume: np.ndarray) -> np.ndarray:
    return sum(np.bincount(tranche.ravel(), minlength=65536) for tranche in volume)


def situer(piece: int, voxel_mm: float) -> tuple[np.ndarray, Recalage, dict]:
    volume = ouvrir_pile(fichier_de(piece))
    n = niveaux(histogramme(volume))
    r = recaler(volume, n.seuil, voxel_mm)
    # Bruit : variation du gris dans un cube de 40 voxels, au milieu du métal massif puis dans le trou du cylindre.
    bruits = []
    for centre in ((4.5, 2.5, 3.0), (1.5, 2.5, 2.5)):
        x, y, z = r.vers_voxels(np.array(centre)).round().astype(int)
        bruits.append(float(np.std(volume[z - 20:z + 20, y - 20:y + 20, x - 20:x + 20].astype(float))))
    angles = np.degrees(np.arcsin(np.abs(r.matrice / (r.echelle * voxel_mm)).clip(0, 1)[[1, 2, 2], [0, 0, 1]]))
    return volume, r, {"piece": piece, "fichier": fichier_de(piece).name, "tranches": len(volume), "gris_air": n.air, "gris_metal": n.metal,
                       "seuil": n.seuil, "bruit_metal": bruits[0], "bruit_air": bruits[1], "echelle": r.echelle, "ecart_surface_um": r.ecart_um,
                       "angle_max_deg": float(angles.max()), "retourne_xyz": "".join("oui " if a else "non " for a in r.retourne).strip()}


def decouper(volume: np.ndarray, r: Recalage, x_min: float, x_max: float) -> tuple[np.ndarray, int]:
    """Partie du volume entre deux valeurs de x (en mm), et numéro de sa première colonne."""
    bouts = [r.vers_voxels(np.array([[x, y, z] for y in (0, 5) for z in (0, 5)]))[:, 0] for x in (x_min, x_max)]
    x0, x1 = max(int(np.min(bouts)), 0), min(int(np.max(bouts)) + 1, volume.shape[2])
    return np.ascontiguousarray(volume[:, :, x0:x1]).astype(np.uint16), x0


def etudier(volume: np.ndarray, r: Recalage, seuil: float, voxel_mm: float, voxels_min: int, bloc_voulu: tuple[float, float],
            zones: dict) -> tuple[pd.DataFrame, dict]:
    """Pores d'un bloc, puis volume de métal et gris moyen de chaque zone.

    zones : pour chaque découpage, une fonction (positions, profondeur) qui rend un numéro, et le nom de chaque numéro.
    """
    bloc, x0 = decouper(volume, r, *bloc_voulu)
    pores, profondeur = chercher_pores(bloc, seuil, voxels_min)
    pores["x"] += x0
    comptes = {(nom, z): [0, 0.0] for nom, (_, noms) in zones.items() for z in noms}
    j, i = np.indices(bloc.shape[1:])
    plan = r.vers_piece(np.c_[i.ravel() + x0, j.ravel(), np.zeros(i.size)])
    for k in range(len(bloc) if zones else 0):  # une tranche à la fois
        p, d, gris = plan + k * r.matrice[:, 2], profondeur[k].ravel() * voxel_mm, bloc[k].ravel()
        for nom, (ranger, noms) in zones.items():
            zone = ranger(p, d)
            for z in noms:
                ici = zone == z
                comptes[nom, z][0] += int(ici.sum())
                comptes[nom, z][1] += float(gris[ici].sum(dtype=float))
    mesures = {}
    for (nom, z), (n, somme) in comptes.items():
        mesures[f"volume_{zones[nom][1][z]}_{nom}_mm3"] = n * (voxel_mm * r.echelle) ** 3
        mesures[f"gris_{zones[nom][1][z]}_{nom}"] = somme / max(n, 1)
    positions = r.vers_piece(pores[["x", "y", "z"]].to_numpy(dtype=float))
    for a, axe in enumerate("xyz"):
        pores[f"{axe}_mm"] = positions[:, a]
    pores["sous_la_forme_um"] = -1000 * distance_a_la_surface(positions)
    for nom, (ranger, noms) in zones.items():
        pores[f"zone_{nom}"] = pd.Series(ranger(positions, pores["profondeur"].to_numpy() * voxel_mm), dtype=int).map(noms).fillna("").to_numpy()
    return pores, mesures


def traiter(piece: int) -> tuple[pd.DataFrame, dict]:
    regles = charger()
    t, voxel_mm = regles["tomographie"], regles["tomographie"]["voxel_um"] / 1000
    volume, r, ligne = situer(piece, voxel_mm)
    peau, epaisseur = t["voxels_ignores_pres_surface"] * voxel_mm, t["profondeur_zone_um"] / 1000
    prevues = {nom: (lambda p, d, c=couches: zones_3d(p, d, peau, epaisseur, c), ZONES_3D)
               for nom, couches in {"hauteur": (51, 250), "couches_mesurees": tuple(regles["partie_b"]["couches"])}.items()}
    plafond = {"plafond": (lambda p, d: zones_du_plafond(p, d, peau), ZONES_PLAFOND)}
    pores = []
    for i, (nom, zones) in enumerate({"cylindre": plafond, "milieu": {}, "surplomb_45": prevues}.items()):
        trouves, mesures = etudier(volume, r, ligne["seuil"], voxel_mm, t["voxels_min_pore"], BLOCS_MM[nom], zones)
        trouves = trouves[(trouves["x_mm"] >= LIMITES_MM[i]) & (trouves["x_mm"] < LIMITES_MM[i + 1])]
        # Éclat : gris le plus clair autour du pore, en écarts types du bruit au-dessus du métal.
        eclat = (trouves["gris_max_autour"] - ligne["gris_metal"]) / ligne["bruit_metal"]
        pores.append(trouves.assign(piece=piece, bloc=nom, eclat=eclat))
        ligne |= mesures
    for nom, (depart, direction) in rayons().items():
        e = 1000 * bavures(volume, r, ligne["seuil"], depart, direction)
        ligne |= {f"bavure_{nom}_mediane_um": float(np.median(e)), f"bavure_{nom}_q90_um": float(np.percentile(e, 90))}
    return pd.concat(pores), ligne


def main() -> None:
    voxel_mm = charger()["tomographie"]["voxel_um"] / 1000
    presentes = [p for p in PIECES if fichier_de(p).exists()]
    if "--recalage" in sys.argv:
        for piece in presentes:
            print({c: round(v, 3) if isinstance(v, float) else v for c, v in situer(piece, voxel_mm)[2].items()}, flush=True)
        return
    if len(presentes) < len(PIECES):
        raise SystemExit(f"Il manque des volumes : seulement {len(presentes)} sur {len(PIECES)}")
    tous, lignes = [], []
    with ProcessPoolExecutor(max_workers=2) as equipe:
        for pores, ligne in equipe.map(traiter, presentes):
            tous.append(pores)
            lignes.append(ligne)
            print("pièce", ligne["piece"], "finie,", len(pores), "pores", flush=True)
    pd.DataFrame(lignes).round(4).to_csv(RESULTATS / "09_recalage.csv", index=False, lineterminator="\n")
    colonnes = ["piece", "bloc", "x_mm", "y_mm", "z_mm", "voxels", "profondeur", "sous_la_forme_um", "allongement", "eclat",
                "zone_hauteur", "zone_couches_mesurees", "zone_plafond"]
    pores = pd.concat(tous)[colonnes].round(3)
    zones = [c for c in colonnes if c.startswith("zone_")]
    pores.fillna(dict.fromkeys(zones, "")).to_csv(RESULTATS / "09_pores.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
