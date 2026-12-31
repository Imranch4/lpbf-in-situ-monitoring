"""Version 2 : l'effet du surplomb à chaque distance du bord, sur les premières couches et sur les nouvelles.

Usage : python src/figure_version_2.py   (après src/confirmer_surplomb.py confirmation)
"""
import matplotlib.pyplot as plt
import pandas as pd

from figure_donnees import FIGURES
from lpbf_monitoring import report
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import BLEU, ENCRE, GRILLE, GRIS, ORANGE, sobre, titre
from verifier_commandes import RESULTATS

LOTS = (("08_distance_au_bord", BLEU, "couches 201 à 225 (effet trouvé)"),
        ("12_distance_confirmation", ORANGE, "couches 76 à 100 (effet testé)"))


def effet_selon_la_distance() -> plt.Figure:
    de, a = charger()["version_2"]["distance_mm"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.9), sharey=True, layout="constrained")
    for ax, moment, nom in zip(axes, ("début", "fin"), ("La ligne commence au bord", "La ligne finit au bord")):
        ax.axvspan(de, a, color=GRILLE, alpha=0.5, lw=0)
        ax.text((de + a) / 2, 28.5, "distance testée", ha="center", va="top", fontsize=9, color=GRIS)
        ax.axhline(0, color=GRIS, lw=1)
        for fichier, couleur, texte in LOTS:
            t = pd.read_csv(RESULTATS / f"{fichier}.csv")
            g = t[(t["indicateur"] == "surface_px") & (t["moment"] == moment) & (t["a_mm"] <= 0.96)]
            milieu = (g["de_mm"] + g["a_mm"]) / 2
            ax.fill_between(milieu, g["net_bas"], g["net_haut"], color=couleur, alpha=0.18, lw=0)
            ax.plot(milieu, g["net_pct"], color=couleur, lw=2, marker="o", ms=7, mec="white", label=texte)
        ax.set(xlim=(0, 0.9), ylim=(-14, 30))
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8], ["0", "0,2", "0,4", "0,6", "0,8"])
        ax.set_yticks([-10, 0, 10, 20], ["−10", "0", "+10", "+20"])
        ax.set_xlabel("distance au bord (mm)", fontsize=10, color=GRIS)
        ax.grid(axis="y", color=GRILLE, lw=0.8)
        ax.set_axisbelow(True)
        titre(ax, nom)
        sobre(ax)
    axes[0].set_ylabel("effet du surplomb (points)", fontsize=10, color=GRIS)
    axes[1].legend(loc="lower right", fontsize=9, frameon=False, labelcolor=ENCRE)
    return fig


def main() -> None:
    report.enregistrer(effet_selon_la_distance(), FIGURES / "12_confirmation.png")
    print("Figure enregistrée : 12_confirmation.png")


if __name__ == "__main__":
    main()
