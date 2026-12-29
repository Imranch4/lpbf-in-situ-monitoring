"""Dessine ce qui varie dans les données : plan des 55 plots et forme de la pièce X16.

Usage : python src/figure_donnees.py
"""
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Polygon, Rectangle

from verifier_commandes import ARCHIVE, DUREES_MS, RAYONS_MM, RESULTATS, lire_commande

FIGURES = Path(__file__).resolve().parent.parent / "figures"
ENCRE, GRIS, GRILLE, BLEU, ORANGE, METAL = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230", "#c9d1da"
RAMPE = LinearSegmentedColormap.from_list("bleu", ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])  # clair = faible


def sobre(ax):
    for bord in ("top", "right"):
        ax.spines[bord].set_visible(False)
    for bord in ("left", "bottom"):
        ax.spines[bord].set_color("#c2c2c2")
    ax.tick_params(colors=GRIS, length=0, labelsize=9)


def plan(ax, table):
    """La plaque vue de dessus, chaque point du trajet coloré par sa puissance."""
    with zipfile.ZipFile(ARCHIVE) as archive:
        for plot in table["plot"]:
            c = lire_commande(archive, plot)
            c = c[c["puissance"] > 0].iloc[::8]
            points = ax.scatter(c["x"], c["y"], c=c["puissance"], cmap=RAMPE, vmin=146.25, vmax=195, s=0.9, lw=0)
    for ligne in table.itertuples():
        ax.text(ligne.x_centre_mm, ligne.y_centre_mm - 1.22, ligne.plot, ha="center", va="top", fontsize=8, color=GRIS)
    ax.add_patch(Rectangle((-27, -10.1), 4, 19.6, fill=False, edgecolor=ORANGE, lw=1.8))
    ax.text(-25, 9.9, "références\n195 W constants", ha="center", va="bottom", fontsize=9, color=ENCRE)
    ax.set(xlim=(-28, 28), ylim=(-10.6, 13), aspect="equal", xticks=sorted(table["x_centre_mm"].unique()),
           yticks=sorted(table["y_centre_mm"].unique()))
    ax.set_xticklabels([f"{r:g}".replace(".", ",") for r in RAYONS_MM])
    ax.set_yticklabels([f"{t}" + (" ?" if t == 1 else "") for t in reversed(DUREES_MS)])
    ax.set_xlabel("R (mm) : change avec la colonne, donc avec la position sur la plaque", fontsize=10, color=GRIS)
    ax.set_ylabel("T annoncé (ms)", fontsize=10, color=GRIS)
    ax.set_title("Les 55 plots vus de dessus : la puissance change à l'intérieur de chaque plot",
                 loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    sobre(ax)
    barre = ax.figure.colorbar(points, ax=ax, shrink=0.75, pad=0.01, ticks=[146.25, 160, 175, 195])
    barre.ax.set_yticklabels(["146", "160", "175", "195"], fontsize=9, color=GRIS)
    barre.set_label("puissance commandée (W)", fontsize=9, color=GRIS)
    barre.outline.set_visible(False)


def moyennes(ax, table):
    # Petit décalage horizontal selon T, pour que les 5 plots d'une colonne ne se cachent pas.
    decalage = table["t_ms_annonce"].map({t: (i - 2) * 0.011 for i, t in enumerate(DUREES_MS)})
    ax.scatter(table["r_mm"] + decalage, table["puissance_moyenne_w"], s=42, color=BLEU, edgecolor="white", lw=1, zorder=3)
    ax.annotate("5 références", (0, 195), (0.04, 195), va="center", fontsize=9, color=ENCRE)
    adaptes = table[table["r_mm"] > 0]["puissance_moyenne_w"]
    ax.annotate(f"50 plots adaptés : {adaptes.min():.1f} à {adaptes.max():.1f} W".replace(".", ","),
                (0.5, 172.6), ha="center", fontsize=9, color=ENCRE)
    ax.set(ylim=(160, 200), xlim=(-0.04, 1.04), xticks=RAYONS_MM)
    ax.set_xticklabels([f"{r:g}".replace(".", ",") for r in RAYONS_MM])
    ax.set_xlabel("R (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel("puissance moyenne (W)", fontsize=10, color=GRIS)
    ax.grid(axis="y", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("La puissance moyenne ne sépare que deux groupes (un point = un plot)", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    sobre(ax)


def piece(axes):
    """Trois coupes de la pièce X16, lues sur les figures des notices."""
    titres = ["Côté cylindre", "Milieu : zone massive", "Côté surplomb à 45°"]
    for i, (ax, titre) in enumerate(zip(axes, titres)):
        if i == 2:
            ax.add_patch(Polygon([(0, 0), (5, 0), (5, 1), (1, 1), (5, 5), (0, 5)], color=METAL, lw=0))
            ax.plot([1, 5], [1, 5], color=ORANGE, lw=2.5, zorder=4)
        else:
            ax.add_patch(Rectangle((0, 0), 5, 5, color=METAL, lw=0))
        if i == 0:
            ax.add_patch(Circle((2.5, 2.5), 2, color="white", lw=0))
            ax.add_patch(matplotlib.patches.Arc((2.5, 2.5), 4, 4, theta1=0, theta2=180, color=ORANGE, lw=2.5, zorder=4))
        ax.add_patch(Rectangle((0, 4), 5, 0.5, facecolor=BLEU, alpha=0.28, lw=0))
        ax.set(xlim=(-0.2, 5.2), ylim=(0, 5.15), aspect="equal", xticks=[0, 5], yticks=[0, 1, 2, 3, 4, 5])
        ax.set_xlabel("largeur (mm)", fontsize=10, color=GRIS)
        ax.set_title(titre, loc="left", fontsize=11, fontweight="bold", color=ENCRE)
        sobre(ax)
    axes[0].set_ylabel("hauteur (mm)", fontsize=10, color=GRIS)


def main() -> None:
    table = pd.read_csv(RESULTATS / "02_plots.csv")
    fig, axes = plt.subplots(2, 1, figsize=(12, 9), layout="constrained", height_ratios=[1.7, 1])
    plan(axes[0], table)
    moyennes(axes[1], table)
    fig.savefig(FIGURES / "02_plots.png", dpi=130)

    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6), layout="constrained")
    piece(axes)
    legende = [plt.Line2D([], [], color=ORANGE, lw=2.5, label="surface au-dessus de la poudre"),
               Rectangle((0, 0), 1, 1, facecolor=METAL, label="métal"),
               Rectangle((0, 0), 1, 1, facecolor=BLEU, alpha=0.28, label="couches 201 à 225")]
    fig.legend(handles=legende, loc="outside lower center", ncols=3, frameon=False, fontsize=10, labelcolor=ENCRE)
    fig.suptitle("Une pièce X16, coupée à trois endroits (dessin d'après les notices)", fontsize=12, color=ENCRE)
    fig.savefig(FIGURES / "02_piece_x16.png", dpi=120)
    print("Figures enregistrées : 02_plots.png et 02_piece_x16.png")


if __name__ == "__main__":
    main()
