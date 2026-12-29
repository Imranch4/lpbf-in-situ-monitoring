"""Dessine le schéma des notions de base du projet.

Ce sont des dessins explicatifs, pas des images réelles, et les tailles ne
sont pas à l'échelle.
Usage : python src/schema_procede.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, Wedge

SORTIE = Path(__file__).resolve().parent.parent / "figures" / "01_schema_procede.png"
POUDRE, METAL, BAIN, LASER, VIDE, ENCRE = "#d9d4c7", "#8d99a8", "#f2a541", "#d1495b", "#1f2933", "#2f3e52"
SOL, SURFACE = 5.0, 6.5  # bas et haut de la couche de poudre en cours


def cadre(ax, titre, sous_titre):
    ax.set(xlim=(0, 10), ylim=(0, 10), xticks=[], yticks=[], aspect="equal")
    ax.set_title(titre, fontsize=12, fontweight="bold", color=ENCRE, pad=6)
    ax.set_xlabel(sous_titre, fontsize=10, color=ENCRE)
    for bord in ax.spines.values():
        bord.set_color("#b5b5b5")


def poudre(ax, x0, x1, y0, y1):
    """Zone de poudre : fond clair et grains ronds."""
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=POUDRE, lw=0))
    r = 0.22
    for j, y in enumerate(np.arange(y0 + r, y1 - r + 0.01, 2 * r)):
        for x in np.arange(x0 + r + (j % 2) * r, x1 - r + 0.01, 2 * r):
            ax.add_patch(Circle((x, y), r * 0.82, color="#b9b19d", lw=0))


def faisceau(ax, x, y, haut=9.7):
    ax.plot([x, x], [y, haut], color=LASER, lw=4, solid_capstyle="butt")


def coupe(ax, cas):
    """Coupe du bain : à gauche déjà fondu, à droite encore de la poudre."""
    ax.add_patch(Rectangle((0, 0), 10, SOL, color=METAL, lw=0))
    poudre(ax, 5, 10, SOL, SURFACE)
    ax.add_patch(Rectangle((0, SOL), 5, SURFACE - SOL, color=METAL, lw=0))
    for y in (SOL - 1.5, SOL - 3, SOL):  # limites des couches
        ax.plot([0, 10], [y, y], color="white", lw=1, ls=":")
    largeur, profondeur = {"correct": (4.4, 2.9), "manque": (3.6, 0.85), "keyhole": (3.2, 5.2)}[cas]
    if cas == "manque":
        poudre(ax, 3.2, 5, SOL, SURFACE)  # poudre restée sous le bain
        for x in (1.1, 2.3):  # vides laissés sous les passages précédents
            ax.add_patch(Ellipse((x, SOL + 0.3), 0.9, 0.42, color=VIDE, lw=0))
    ax.add_patch(Wedge((0, 0), 1, 180, 360, color=BAIN, lw=0,
                       transform=plt.matplotlib.transforms.Affine2D().scale(largeur / 2, profondeur).translate(5, SURFACE)
                       + ax.transData))
    if cas == "keyhole":
        ax.add_patch(Polygon([(4.5, SURFACE), (5.5, SURFACE), (5.12, 2.5), (4.88, 2.5)], color="white", lw=0))
        ax.add_patch(Circle((5, 1.85), 0.3, color=VIDE))
        ax.add_patch(Circle((2.3, 1.85), 0.3, color=VIDE))
    faisceau(ax, 5, 3.4 if cas == "keyhole" else SURFACE)


def camera(ax):
    """Laser et caméra partagent le même axe grâce à un miroir."""
    ax.add_patch(Rectangle((0, 0), 10, 1.8, color=METAL, lw=0))
    ax.add_patch(Ellipse((3.5, 1.8), 1.8, 0.9, color=BAIN, lw=0))
    ax.plot([3.5, 3.5], [2, 9], color=LASER, lw=4, solid_capstyle="butt")
    ax.plot([2.6, 4.4], [5, 6.8], color=ENCRE, lw=4)
    fleche = dict(arrowstyle="-|>", lw=2.2, color="#c77700")
    ax.annotate("", (3.95, 5.9), (3.95, 2.2), arrowprops=fleche)
    ax.annotate("", (7.1, 6.1), (4.0, 6.1), arrowprops=fleche)
    ax.add_patch(Rectangle((7.2, 5.3), 1.9, 1.6, color=ENCRE))
    ax.text(3.5, 9.4, "laser", ha="center", va="center", fontsize=10, color=LASER)
    ax.text(8.15, 4.7, "caméra", ha="center", va="center", fontsize=10, color=ENCRE)
    ax.text(2.3, 6.4, "miroir", ha="right", va="center", fontsize=10, color=ENCRE)
    ax.text(4.4, 3.7, "lumière du bain", va="center", fontsize=10, color="#9a5c00")


def surplomb(ax):
    """La chaleur part bien dans le métal, mal dans la poudre."""
    poudre(ax, 5, 10, 0, SOL)
    ax.add_patch(Rectangle((0, 0), 5, SOL, color=METAL, lw=0))
    ax.add_patch(Rectangle((0, SOL), 10, SURFACE - SOL, color=METAL, lw=0))
    for x, largeur, hauteur, trait in ((2.4, 1.9, 1.7, 5), (7.5, 2.9, 2.5, 1.2)):
        ax.add_patch(Ellipse((x, SURFACE), largeur, hauteur, color=BAIN, lw=0))
        ax.add_patch(Rectangle((x - 2, SURFACE), 4, 1.5, color="white", lw=0))
        faisceau(ax, x, SURFACE)
        for dx in (-1, 0, 1):
            ax.annotate("", (x + 1.3 * dx, 2.4), (x + 0.5 * dx, SOL - 0.1),
                        arrowprops=dict(arrowstyle="-|>", lw=trait, color=ENCRE, mutation_scale=10 + 2 * trait))
    ax.text(2.4, 1.2, "zone massive", ha="center", fontsize=10, color="white", fontweight="bold")
    ax.text(7.5, 1.2, "surplomb", ha="center", fontsize=10, color=ENCRE, fontweight="bold",
            bbox=dict(facecolor=POUDRE, edgecolor="none", pad=2))


def tomographie(ax):
    """Un pore plus petit qu'un voxel se perd dans la moyenne du voxel."""
    ax.add_patch(Rectangle((0, 0), 10, 10, color=METAL, lw=0))
    ax.add_patch(Circle((3.4, 6), 2.1, color=VIDE))
    ax.add_patch(Circle((7.75, 3.25), 0.3, color=VIDE))
    for v in np.arange(0, 10.1, 1.25):
        ax.plot([v, v], [0, 10], color="white", lw=0.8)
        ax.plot([0, 10], [v, v], color="white", lw=0.8)
    boite = dict(facecolor="white", edgecolor="none", pad=2.5)
    ax.text(3.4, 3.1, "visible", ha="center", va="center", fontsize=10, color=ENCRE, bbox=boite)
    ax.text(7.75, 2.0, "invisible", ha="center", va="center", fontsize=10, color=ENCRE, bbox=boite)


def main() -> None:
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 9.2), layout="constrained")
    fig.get_layout_engine().set(hspace=0.06, h_pad=0.08)
    coupes = [("correct", "Fusion correcte", "le bain rejoint la couche du dessous"),
              ("manque", "Manque de fusion", "bain trop peu profond : des vides restent"),
              ("keyhole", "Keyhole instable", "cavité de vapeur profonde : elle piège des pores")]
    for ax, (cas, titre, detail) in zip(axes[0], coupes):
        cadre(ax, titre, detail)
        coupe(ax, cas)
    for ax, dessin, titre, detail in (
        (axes[1, 0], camera, "Caméra coaxiale", "elle regarde par le même chemin que le laser"),
        (axes[1, 1], surplomb, "Surplomb", "la poudre évacue mal la chaleur (flèches fines)"),
        (axes[1, 2], tomographie, "Tomographie X", "un carré = un voxel, la plus petite case de l'image"),
    ):
        cadre(ax, titre, detail)
        dessin(ax)
    legende = [plt.matplotlib.patches.Patch(color=c, label=n) for c, n in
               ((POUDRE, "poudre"), (METAL, "métal solide"), (BAIN, "bain de fusion"), (LASER, "laser"), (VIDE, "pore (vide)"))]
    fig.legend(handles=legende, loc="outside lower center", ncols=5, frameon=False, fontsize=10)
    fig.suptitle("Les notions de base, vues en coupe : dessins explicatifs, pas à l'échelle", fontsize=12, color=ENCRE)
    fig.savefig(SORTIE, dpi=120)
    print(f"Schéma enregistré : {SORTIE.name}")


if __name__ == "__main__":
    main()
