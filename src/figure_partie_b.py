"""Dessine les résultats de la partie B : contrôles, distance au bord, cartes par couche, cartes de contrôle.

Usage : python src/figure_partie_b.py   (après src/analyser_partie_b.py et src/expliquer_partie_b.py)
"""
import json

import matplotlib.pyplot as plt
import pandas as pd

from analyser_partie_b import lire
from figure_donnees import FIGURES
from lpbf_monitoring import report
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import BLEU, ENCRE, GRILLE, GRIS, ORANGE, sobre, titre
from verifier_commandes import RESULTATS
from zones import couches_gardees


def distance_au_bord() -> plt.Figure:
    """Écart entre le bord haut et le bord bas de la pièce, selon la distance au bord."""
    t = pd.read_csv(RESULTATS / "08_distance_au_bord.csv")
    t = t[t["indicateur"] == "surface_px"].assign(milieu=lambda t: (t["de_mm"] + t["a_mm"]) / 2)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.9), sharey=True, layout="constrained")
    for ax, moment, nom in zip(axes, ("début", "fin"), ("La ligne commence au bord", "La ligne finit au bord")):
        g = t[t["moment"] == moment]
        ax.axhline(0, color=GRIS, lw=1)
        for partie, couleur, texte in (("sans_surplomb", BLEU, "sans surplomb (milieu de la pièce)"),
                                       ("avec_surplomb", ORANGE, "avec surplomb à 45°")):
            ax.fill_between(g["milieu"], g[f"{partie}_bas"], g[f"{partie}_haut"], color=couleur, alpha=0.18, lw=0)
            ax.plot(g["milieu"], g[f"{partie}_pct"], color=couleur, lw=2, marker="o", ms=7, mec="white", label=texte)
        ax.set(ylim=(-6, 30), xlim=(0, 1.75))
        ax.set_xticks([0, 0.5, 1, 1.5], ["0", "0,5", "1", "1,5"])
        ax.set_yticks([0, 10, 20, 30], ["0", "+10", "+20", "+30"])
        ax.set_xlabel("distance au bord (mm)", fontsize=10, color=GRIS)
        ax.grid(axis="y", color=GRILLE, lw=0.8)
        ax.set_axisbelow(True)
        titre(ax, nom)
        sobre(ax)
    axes[0].set_ylabel("surface : bord haut contre bord bas (%)", fontsize=10, color=GRIS)
    axes[0].legend(loc="upper right", fontsize=9, frameon=False, labelcolor=ENCRE)
    return fig


def main() -> None:
    b = charger()["partie_b"]
    r = json.loads((RESULTATS / "08_partie_b.json").read_text(encoding="utf-8"))
    carte = pd.read_csv(RESULTATS / "08_carte_de_controle.csv")
    images = lire(couches_gardees(), ["couche", "type", "x_mm", "y_mm", "surface_px_filtree"])
    figures = {"08_controles": report.ecarts(r["tests"], r["controles"], b["seuil_surface_pct"]),
               "08_distance_au_bord": distance_au_bord(),
               "08_cartes": report.cartes(images, echelle=(200, 500)),
               "08_cartes_de_controle": report.cartes_de_controle(carte, b["carte_de_controle_k"], bornes=(-18.5, 14))}
    for nom, fig in figures.items():
        report.enregistrer(fig, FIGURES / f"{nom}.png")
        print("Figure enregistrée :", f"{nom}.png")


if __name__ == "__main__":
    main()
