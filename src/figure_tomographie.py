"""Dessine la tomographie : trois coupes d'une pièce, la place des pores et l'épaisseur des bavures.

Usage : python src/figure_tomographie.py   (après src/preparer_tomographie.py)
"""
import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import ndimage

from figure_donnees import FIGURES
from lpbf_monitoring.geometry import CENTRE_MM, LARGEUR_MM, LONGUEUR_MM, RAYON_MM
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import BLEU, ENCRE, GRILLE, GRIS, METAL, ORANGE, sobre
from preparer_tomographie import situer
from tomographie import HAUTEUR_MM, distance_a_la_surface
from verifier_commandes import RESULTATS

COTES = np.array([LONGUEUR_MM, LARGEUR_MM, HAUTEUR_MM])
SURFACES = {"temoin_45": "Paroi témoin", "surplomb_45": "Surplomb à 45°", "plafond_cylindre": "Plafond du cylindre"}


def titre(ax, texte: str) -> None:
    ax.set_title(texte, loc="left", fontsize=12, fontweight="bold", color=ENCRE)


def coupe(ax, volume, r, gris: tuple[float, float], axe: int, valeur: float, pas_mm: float = 0.012, autour=None) -> None:
    """Coupe de la pièce, redressée, avec la forme prévue en orange. autour : centre d'une vue agrandie de 1 mm."""
    a, b = [i for i in range(3) if i != axe]
    if autour is None:
        u, v = np.arange(-0.2, COTES[a] + 0.2, pas_mm), np.arange(-0.2, COTES[b] + 0.2, pas_mm)
    else:
        u, v = (np.arange(autour[i] - 0.5, autour[i] + 0.5, pas_mm / 2) for i in (a, b))
    p = np.zeros((len(u) * len(v), 3))
    p[:, axe], p[:, a], p[:, b] = valeur, np.tile(u, len(v)), np.repeat(v, len(u))
    q = r.vers_voxels(p)
    bas, haut = np.maximum(np.floor(q.min(0)).astype(int) - 1, 0), np.ceil(q.max(0)).astype(int) + 2
    bloc = np.asarray(volume[bas[2]:haut[2], bas[1]:haut[1], bas[0]:haut[0]], dtype=np.float32)
    image = ndimage.map_coordinates(bloc, (q - bas)[:, ::-1].T, order=1, cval=0).reshape(len(v), len(u))
    ax.imshow(image, origin="lower", extent=(u[0], u[-1], v[0], v[-1]), cmap="gray", vmin=gris[0], vmax=gris[1])
    ax.contour(u, v, distance_a_la_surface(p).reshape(image.shape), [0], colors=ORANGE, linewidths=1.2)
    ax.set_xlabel(f"{'xyz'[a]} (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel(f"{'xyz'[b]} (mm)", fontsize=10, color=GRIS)
    sobre(ax)


def preparer(piece: int) -> tuple:
    volume, r, ligne = situer(piece, charger()["tomographie"]["voxel_um"] / 1000)
    ecart = ligne["gris_metal"] - ligne["gris_air"]
    return volume, r, (ligne["gris_air"] - 0.4 * ecart, ligne["gris_metal"] + 0.4 * ecart)


def vrai_ou_faux(pores: pd.DataFrame) -> plt.Figure:
    """À gauche, le plus gros candidat au cœur du métal. À droite, le plus gros vide dans l'affaissement du plafond."""
    coeur = pores[pores["sous_la_forme_um"] >= 500]
    plafond = pores[(pores["zone_plafond"] == "plafond_cylindre") & (pores["sous_la_forme_um"] < -100)]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.65), layout="constrained")
    for ax, groupe, nom in zip(axes, (coeur, plafond), ("Au cœur : défaut du scanner", "Sous le plafond : vrai vide")):
        p = groupe.loc[groupe["voxels"].idxmax()]
        centre = p[["x_mm", "y_mm", "z_mm"]].to_numpy(dtype=float)
        coupe(ax, *preparer(int(p["piece"])), 0, centre[0], autour=centre)
        titre(ax, f"{nom} (pièce {int(p['piece'])})")
    return fig


def coupes(piece: int) -> plt.Figure:
    volume, r, gris = preparer(piece)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.75), width_ratios=[1, 1, 1.75], layout="constrained")
    for ax, (axe, valeur, nom) in zip(axes, ((0, 7.5, "Surplomb à 45°"), (0, 1.5, "Trou du cylindre"), (1, CENTRE_MM, "Coupe en long"))):
        coupe(ax, volume, r, gris, axe, valeur)
        titre(ax, nom)
    return fig


def pores_et_bavures(choisis: pd.DataFrame, pieces: pd.DataFrame) -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), layout="constrained")
    contours = {
        "surplomb_45": ("Candidats, côté surplomb à 45°", [np.array([[0, 0], [0, 5], [5, 5], [1, 1], [5, 1], [5, 0], [0, 0]])]),
        "cylindre": ("Candidats, côté cylindre", [np.array([[0, 0], [0, 5], [5, 5], [5, 0], [0, 0]]),
                                                   CENTRE_MM + RAYON_MM * np.c_[np.cos(t := np.linspace(0, 2 * np.pi, 200)), np.sin(t)]])}
    for ax, (cote, (nom, lignes)) in zip(axes, contours.items()):
        ax.fill(*lignes[0].T, color=METAL, alpha=0.45, lw=0)
        for i, ligne in enumerate(lignes):
            if i:
                ax.fill(*ligne.T, color="white", lw=0)
            ax.plot(*ligne.T, color=GRIS, lw=1)
        p = choisis[choisis["bloc"] == cote]
        ax.scatter(p["y_mm"], p["z_mm"], s=np.clip(p["voxels"] ** (2 / 3) / 2, 3, 80), color=BLEU, alpha=0.6, lw=0)
        ax.set(xlim=(-0.3, 5.3), ylim=(-0.1, 5.3), aspect="equal")
        ax.set_xlabel("y (mm)", fontsize=10, color=GRIS)
        ax.set_ylabel("z, hauteur (mm)", fontsize=10, color=GRIS)
        titre(ax, nom)
        sobre(ax)
    ax = axes[2]
    for i, (cle, nom) in enumerate(SURFACES.items()):
        v = np.sort(pieces[f"bavure_{cle}_mediane_um"])
        ax.scatter(i + np.linspace(-0.2, 0.2, len(v)), v, s=42, color=ORANGE if cle != "temoin_45" else BLEU, edgecolor="white", lw=1, zorder=3)
        ax.text(i, v.max() + 25, f"{np.median(v):.0f} µm", ha="center", fontsize=10, color=ENCRE)
    ax.axhline(0, color=GRIS, lw=1)
    ax.set_xticks(range(3), [n.replace(" du ", "\ndu ").replace(" à ", "\nà ") for n in SURFACES.values()], fontsize=10, color=ENCRE)
    ax.set_ylabel("métal en trop (µm)", fontsize=10, color=GRIS)
    ax.set(ylim=(-15, 570))
    ax.grid(axis="y", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    titre(ax, "Épaisseur des bavures, 16 pièces")
    sobre(ax)
    return fig


def main() -> None:
    pieces, pores = pd.read_csv(RESULTATS / "09_recalage.csv"), pd.read_csv(RESULTATS / "09_pores.csv", keep_default_na=False)
    # Pièce montrée : celle dont le plafond est le plus proche de la médiane des 16.
    plafond = pieces["bavure_plafond_cylindre_mediane_um"]
    typique = int(pieces.loc[(plafond - plafond.median()).abs().idxmin(), "piece"])
    for nom, fig in (("09_coupes", coupes(typique)), ("09_vrai_ou_faux", vrai_ou_faux(pores)), ("09_pores_et_bavures", pores_et_bavures(pores, pieces))):
        fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
        fig.savefig(FIGURES / f"{nom}.png", dpi=165, facecolor="white")
        print("Figure enregistrée :", f"{nom}.png")
    print("pièce montrée :", typique)


if __name__ == "__main__":
    main()
