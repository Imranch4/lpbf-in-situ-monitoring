"""Dessine les zones comparées en partie B : surplombs et parois témoins.

Schéma d'après la géométrie de src/pieces.py, sans aucune mesure du bain.

Usage : python src/figure_zones.py
"""
import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

from figure_donnees import FIGURES
from lpbf_monitoring.geometry import (CENTRE_MM, EPAISSEUR_MM, bord_45, demi_ouverture, hauteur, largeur_zone_45,
                                      largeur_zone_cylindre)
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import BLEU, ENCRE, GRIS, METAL, ORANGE, sobre

def vue_de_dessus(ax, couche: int):
    encoche, trou = float(bord_45(couche)), float(demi_ouverture(couche))
    bas, haut = CENTRE_MM - trou, CENTRE_MM + trou
    ax.add_patch(Polygon([(0, 0), (9, 0), (9, encoche), (6, encoche), (6, 5), (0, 5), (0, haut), (3, haut),
                          (3, bas), (0, bas)], closed=True, facecolor=METAL, edgecolor="none"))
    for x, y in (((0, 3), bas), ((0, 3), haut), ((6, 9), encoche)):
        ax.plot(x, (y, y), color=ORANGE, lw=5, solid_capstyle="butt")
    for x, y in (((0, 3), 0), ((0, 3), 5), ((6, 9), 0)):
        ax.plot(x, (y, y), color=BLEU, lw=5, solid_capstyle="butt")
    ax.text(1.5, CENTRE_MM, "vide\n(cylindre)", ha="center", va="center", fontsize=9, color=GRIS)
    ax.text(4.5, CENTRE_MM, "zone\nmassive", ha="center", va="center", fontsize=9, color=ENCRE)
    ax.text(7.5, encoche + 0.15, "surplomb à 45°", ha="center", va="bottom", fontsize=9, color=ENCRE)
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
    bas = float(hauteur(couche))  # à 45°, le bord est à la même distance que la hauteur
    gauche = bas - 0.2
    for k in range(couche - 7, couche + 1):
        marche = float(bord_45(k))
        ax.add_patch(Rectangle((gauche, float(hauteur(k))), marche - gauche, EPAISSEUR_MM,
                               facecolor=METAL, edgecolor="white", lw=1.5))
    bord, largeur, haut = bas, largeur_zone_45(couches_metal_max), bas + EPAISSEUR_MM
    ax.add_patch(Rectangle((bord - largeur, bas), largeur, EPAISSEUR_MM,
                           facecolor=ORANGE, edgecolor="white", lw=1.5))
    for i in range(couches_metal_max + 1):
        ax.text(bord - (i + 0.5) * EPAISSEUR_MM, haut + 0.003, str(i), ha="center", va="bottom", fontsize=9, color=ENCRE)
    ax.text(bord - largeur - 0.004, haut + 0.003, "couches de métal dessous :", ha="right", va="bottom",
            fontsize=9, color=ENCRE)
    ax.text(bord - 0.004, haut - 0.105, "poudre", ha="center", fontsize=9, color=GRIS)
    ax.set(xlim=(gauche, bord + 0.02), ylim=(haut - 0.16, haut + 0.025), aspect="equal")
    ax.set_xticks([4.0, 4.1, 4.2], ["4,0", "4,1", "4,2"])
    ax.set_yticks([4.1, 4.2], ["4,1", "4,2"])
    ax.set_xlabel("y (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel("hauteur (mm)", fontsize=10, color=GRIS)
    ax.set_title("Le bord à 45° vu de côté, très agrandi", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    sobre(ax)


def main() -> None:
    couches_metal_max = charger()["partie_b"]["couches_metal_max_surplomb"]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.9), width_ratios=[1.35, 1], layout="constrained")
    fig.get_layout_engine().set(w_pad=0.12, h_pad=0.12)
    vue_de_dessus(axes[0], 210)
    coupe_du_bord(axes[1], 210, couches_metal_max)
    fig.savefig(FIGURES / "04_zones.png", dpi=165, facecolor="white")
    print("à 45° :", round(largeur_zone_45(couches_metal_max) * 1000), "µm")
    for couche in (201, 210, 220, 225):
        print(f"cylindre, couche {couche} : {largeur_zone_cylindre(couche, couches_metal_max) * 1000:.0f} µm")


if __name__ == "__main__":
    main()
