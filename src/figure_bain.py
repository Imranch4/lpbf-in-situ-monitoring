"""Dessine le bain mesuré sur quelques images, puis l'accord avec le NIST.

Usage : python src/figure_bain.py   (après src/mesurer_bain.py et src/comparer_nist.py)
"""
import zipfile

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from comparer_nist import MESURES_NIST, lire_nist
from figure_donnees import FIGURES
from lpbf_monitoring.io import charger, lire_video
from lpbf_monitoring.report import BLEU, ENCRE, GRILLE, GRIS, ORANGE, sobre
from mesurer_bain import IMAGES, VIDEOS, a_garder

SOURCE = "Images : NIST, jeu 10.18434/mds2-2507. Contour et mesures : ce projet."
DUREE_IMAGE_MS = 0.05  # 20 000 images par seconde


def lignes_longues(images: pd.DataFrame, longueur: int) -> pd.DataFrame:
    """Lignes de remplissage qui ont au moins ce nombre d'images."""
    r = images[images["type"] == "remplissage"]
    return r[r.groupby(["plot", "ligne"])["rang"].transform("max") >= longueur - 1]


def images_du_bain(images: pd.DataFrame, regles: dict) -> None:
    """Quatre instants d'une même ligne du plot 1, à puissance constante."""
    ligne = lignes_longues(images[images["plot"] == 1], 50)
    ligne = ligne[ligne["ligne"] == ligne["ligne"].iloc[0]].set_index("rang")
    film = lire_video(VIDEOS / "RHF_MPM_P01.avi")
    fig, axes = plt.subplots(1, 4, figsize=(9.5, 3.4), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.08, h_pad=0.08)
    for ax, (rang, texte) in zip(axes, [(0, "ignorée"), (1, ""), (9, ""), (40, "")]):
        mesure = ligne.loc[rang]
        image = film[int(mesure["image"])]
        ax.imshow(image, cmap="gray", vmin=0, vmax=255)
        if mesure["surface_px"]:
            ax.contour(image, levels=[regles["seuil_gris"]], colors=ORANGE, linewidths=1.6)
        ax.set_title(f"{rang * DUREE_IMAGE_MS:.2f} ms".replace(".", ",") + (f" ({texte})" if texte else ""),
                     loc="left", fontsize=11, fontweight="bold", color=ENCRE)
        ax.set_xlabel(f"surface : {int(mesure['surface_px'])} pixels", fontsize=10, color=ENCRE)
        ax.set(xticks=[], yticks=[], xlim=(39.5, 119.5), ylim=(109.5, 29.5))  # l'image entière fait 120 × 120
    barre = 200 / regles["pixel_um"]
    axes[0].plot([45, 45 + barre], [104, 104], color="white", lw=2.5)
    axes[0].text(45 + barre / 2, 102, "200 µm", color="white", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Le bain de fusion au début d'une ligne (plot 1, 195 W constants). En orange : le seuil de 80",
                 fontsize=12, color=ENCRE, x=0.01, ha="left")
    fig.supxlabel(SOURCE, fontsize=8.5, color=GRIS, x=0.01, ha="left")
    fig.savefig(FIGURES / "05_images_bain.png", dpi=165, facecolor="white")


def accord(ax, images: pd.DataFrame, regles: dict) -> None:
    """Un point par plot : surface moyenne du NIST en abscisse, la nôtre en ordonnée."""
    garde = a_garder(images, regles["images_ignorees_au_debut"])
    points = []
    with zipfile.ZipFile(MESURES_NIST) as archive:
        for plot, bain in images.groupby("plot"):
            k = garde.loc[bain.index].to_numpy()
            points.append((lire_nist(archive, plot, regles["pixel_um"])["surface_px"].to_numpy()[k].mean(),
                           bain["surface_px"].to_numpy()[k].mean()))
    eux, nous = np.array(points).T
    bornes = [min(eux.min(), nous.min()) - 5, max(eux.max(), nous.max()) + 5]
    ax.plot(bornes, bornes, color="#8f8f8f", lw=1)
    ax.scatter(eux, nous, s=42, color=BLEU, edgecolor="white", lw=1, zorder=3)
    ax.set(xlim=bornes, ylim=bornes, aspect="equal")
    ax.set_xlabel("surface moyenne selon le NIST (pixels)", fontsize=10, color=GRIS)
    ax.set_ylabel("surface moyenne, notre calcul (pixels)", fontsize=10, color=GRIS)
    ax.set_title("Nos surfaces et celles du NIST\n(un point = un plot)", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    ax.text(313, 308, "ligne d'égalité", fontsize=9, color=GRIS)
    ax.grid(color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    sobre(ax)


def debut_de_ligne(ax, images: pd.DataFrame) -> None:
    """Surface selon le temps écoulé depuis l'allumage, pour les 5 références."""
    r = lignes_longues(images[images["plot"].isin([1, 12, 23, 34, 45])], 50)
    r = r[r["rang"] < 50]
    par_plot = r.groupby(["rang", "plot"])["surface_px"].median().unstack()
    temps = par_plot.index * DUREE_IMAGE_MS
    ax.plot(temps, par_plot, color=BLEU, lw=1.2, alpha=0.35)
    mediane = par_plot.median(axis=1)
    ax.plot(temps, mediane, color=BLEU, lw=2.5)
    haut = mediane.idxmax()
    ax.annotate(f"maximum à {haut * DUREE_IMAGE_MS:.2f} ms".replace(".", ","), (haut * DUREE_IMAGE_MS, mediane[haut]),
                (haut * DUREE_IMAGE_MS + 0.12, mediane[haut] + 18), fontsize=9, color=ENCRE,
                arrowprops={"arrowstyle": "-", "color": GRIS, "lw": 0.8})
    ax.set(ylim=(0, par_plot.max().max() * 1.12), xlim=(0, temps.max()))
    ax.set_xticks([0, 0.5, 1, 1.5, 2], ["0", "0,5", "1", "1,5", "2"])
    ax.set_xlabel("temps depuis l'allumage du laser (ms)", fontsize=10, color=GRIS)
    ax.set_ylabel("surface du bain (pixels)", fontsize=10, color=GRIS)
    ax.set_title("À puissance commandée constante, le bain gonfle puis se calme\n(trait épais : médiane des 5 références)",
                 loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    ax.grid(axis="y", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    sobre(ax)


def main() -> None:
    regles = charger()["bain"]
    images = pd.read_parquet(IMAGES)
    images_du_bain(images, regles)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), width_ratios=[1, 1.35], layout="constrained")
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
    accord(axes[0], images, regles)
    debut_de_ligne(axes[1], images)
    fig.savefig(FIGURES / "05_mesures.png", dpi=130, facecolor="white")
    print("Figures enregistrées : 05_images_bain.png et 05_mesures.png")


if __name__ == "__main__":
    main()
