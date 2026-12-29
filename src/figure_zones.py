"""Dessine les zones comparées en partie B : surplombs et parois témoins.

Schéma d'après la géométrie des notices, sans aucune mesure.

Usage : python src/figure_zones.py
"""
from math import sqrt

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

from figure_donnees import BLEU, ENCRE, FIGURES, GRIS, METAL, ORANGE, sobre
from regles import charger

EPAISSEUR_MM = 0.02
RAYON_MM, CENTRE_MM = 2.0, 2.5  # cylindre couché, à mi-hauteur et mi-largeur de la pièce


def demi_ouverture(couche: int) -> float:
    """Demi-largeur du trou du cylindre à cette couche, en mm."""
    return sqrt(max(RAYON_MM**2 - (couche * EPAISSEUR_MM - CENTRE_MM) ** 2, 0))


def largeur_zone_cylindre(couche: int, couches_metal_max: int) -> float:
    """Largeur du bord qui a au plus ce nombre de couches de métal dessous, en mm."""
    return demi_ouverture(couche - couches_metal_max - 1) - demi_ouverture(couche)


def largeur_zone_45(couches_metal_max: int) -> float:
    """À 45°, chaque couche dépasse la précédente de sa propre épaisseur."""
    return (couches_metal_max + 1) * EPAISSEUR_MM


def vue_de_dessus(ax, couche: int):
    bord_45, trou = couche * EPAISSEUR_MM, demi_ouverture(couche)
    bas, haut = CENTRE_MM - trou, CENTRE_MM + trou
    ax.add_patch(Polygon([(0, 0), (9, 0), (9, bord_45), (6, bord_45), (6, 5), (0, 5), (0, haut), (3, haut),
                          (3, bas), (0, bas)], closed=True, facecolor=METAL, edgecolor="none"))
    for x, y in (((0, 3), bas), ((0, 3), haut), ((6, 9), bord_45)):
        ax.plot(x, (y, y), color=ORANGE, lw=5, solid_capstyle="butt")
    for x, y in (((0, 3), 0), ((0, 3), 5), ((6, 9), 0)):
        ax.plot(x, (y, y), color=BLEU, lw=5, solid_capstyle="butt")
    ax.text(1.5, CENTRE_MM, "vide\n(cylindre)", ha="center", va="center", fontsize=9, color=GRIS)
    ax.text(4.5, CENTRE_MM, "zone\nmassive", ha="center", va="center", fontsize=9, color=ENCRE)
    ax.text(7.5, bord_45 + 0.15, "surplomb à 45°", ha="center", va="bottom", fontsize=9, color=ENCRE)
    ax.text(1.5, haut + 0.15, "haut du cylindre", ha="center", va="bottom", fontsize=9, color=ENCRE)
    for x, y, cote in ((1.5, -0.15, "top"), (7.5, -0.15, "top"), (1.5, 5.12, "bottom")):
        ax.text(x, y, "paroi témoin", ha="center", va=cote, fontsize=9, color=ENCRE)
    ax.set(xlim=(-0.2, 9.2), ylim=(-0.7, 5.6), aspect="equal", xticks=range(0, 10, 3), yticks=range(0, 6))
    ax.set_xlabel("x (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel("y (mm)", fontsize=10, color=GRIS)
    ax.set_title(f"La couche {couche} vue de dessus", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    sobre(ax)


def coupe_du_bord(ax, couche: int, couches_metal_max: int):
    """Gros plan sur le bord à 45° : une marche par couche."""
    gauche = couche * EPAISSEUR_MM - 0.2
    for k in range(couche - 7, couche + 1):
        bord = k * EPAISSEUR_MM
        ax.add_patch(Rectangle((gauche, (k - 1) * EPAISSEUR_MM), bord - gauche, EPAISSEUR_MM,
                               facecolor=METAL, edgecolor="white", lw=1.5))
    bord, largeur = couche * EPAISSEUR_MM, largeur_zone_45(couches_metal_max)
    ax.add_patch(Rectangle((bord - largeur, bord - EPAISSEUR_MM), largeur, EPAISSEUR_MM,
                           facecolor=ORANGE, edgecolor="white", lw=1.5))
    for i in range(couches_metal_max + 1):
        ax.text(bord - (i + 0.5) * EPAISSEUR_MM, bord + 0.003, str(i), ha="center", va="bottom", fontsize=9, color=ENCRE)
    ax.text(bord - largeur - 0.004, bord + 0.003, "couches de métal dessous :", ha="right", va="bottom",
            fontsize=9, color=ENCRE)
    ax.text(bord - 0.004, bord - 0.105, "poudre", ha="center", fontsize=9, color=GRIS)
    ax.set(xlim=(gauche, bord + 0.02), ylim=(bord - 0.16, bord + 0.025), aspect="equal")
    ax.set_xticks([4.0, 4.1, 4.2], ["4,0", "4,1", "4,2"])
    ax.set_yticks([4.1, 4.2], ["4,1", "4,2"])
    ax.set_xlabel("y (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel("hauteur (mm)", fontsize=10, color=GRIS)
    ax.set_title("Le bord à 45° vu de côté, très agrandi", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    sobre(ax)


def main() -> None:
    couches_metal_max = charger()["partie_b"]["couches_metal_max_surplomb"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), width_ratios=[1.35, 1], layout="constrained")
    fig.get_layout_engine().set(w_pad=0.12, h_pad=0.12)
    vue_de_dessus(axes[0], 210)
    coupe_du_bord(axes[1], 210, couches_metal_max)
    fig.savefig(FIGURES / "04_zones.png", dpi=160, facecolor="white")
    print("à 45° :", round(largeur_zone_45(couches_metal_max) * 1000), "µm")
    for couche in (201, 210, 220, 225):
        print(f"cylindre, couche {couche} : {largeur_zone_cylindre(couche, couches_metal_max) * 1000:.0f} µm")


if __name__ == "__main__":
    main()
