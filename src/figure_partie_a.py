"""Dessine les résultats de la partie A : régularité du bain et effet de la puissance.

Usage : python src/figure_partie_a.py   (après src/analyser_partie_a.py)
"""
import json

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from analyser_partie_a import REFERENCES, VOISINS, dispersion, tableau
from figure_donnees import FIGURES
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import BLEU, ENCRE, GRILLE, GRIS, ORANGE, sobre
from mesurer_bain import IMAGES, a_garder
from verifier_commandes import DUREES_MS, RAYONS_MM, RESULTATS

RAMPE = LinearSegmentedColormap.from_list("bleu", ["#e3effc", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])


def virgule(x: float, chiffres: int = 1) -> str:
    return f"{x:.{chiffres}f}".replace(".", ",")


def taille_et_ecart(ax, surface: pd.DataFrame) -> None:
    """Un point par plot. Sur la ligne grise, la dispersion est la même que celle des références."""
    moyenne, ecart = surface.mean(axis=1), surface.std(axis=1)
    pente = dispersion(surface).loc[REFERENCES].median() / 100
    x = np.array([245, 340])
    ax.plot(x, pente * x, color="#8f8f8f", lw=1)
    ax.text(341, pente * 341, f"{virgule(100 * pente)} %", fontsize=9, color=GRIS, va="center")
    autres = surface.index.difference(REFERENCES + VOISINS)
    for plots, couleur, forme, nom in ((autres, BLEU, "o", "45 autres plots adaptés"),
                                       (VOISINS, BLEU, "D", "5 plots R = 0,09 : puissance réduite, presque constante"),
                                       (REFERENCES, ORANGE, "o", "5 références : 195 W")):
        ax.scatter(moyenne.loc[plots], ecart.loc[plots], s=46, marker=forme, color=couleur if forme == "o" else "white",
                   edgecolor="white" if forme == "o" else couleur, lw=1 if forme == "o" else 1.8, zorder=3, label=nom)
    ax.legend(loc="lower left", fontsize=9, frameon=False, labelcolor=ENCRE, handletextpad=0.3)
    ax.set(xlim=(245, 352), ylim=(20, 74))
    ax.set_xlabel("surface moyenne du bain (pixels)", fontsize=10, color=GRIS)
    ax.set_ylabel("écart type de la surface (pixels)", fontsize=10, color=GRIS)
    ax.set_title("L'écart type baisse, mais le bain est aussi plus petit\n(sous la ligne grise : plus régulier que les références)",
                 loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    ax.grid(color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    sobre(ax)


def carte(ax, surface: pd.DataFrame) -> None:
    valeurs = dispersion(surface).to_numpy().reshape(len(DUREES_MS), len(RAYONS_MM))
    ax.imshow(valeurs, cmap=RAMPE, aspect="auto", vmin=valeurs.min(), vmax=valeurs.max())
    milieu = (valeurs.min() + valeurs.max()) / 2
    for (i, j), v in np.ndenumerate(valeurs):
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=10, color="white" if v > milieu else ENCRE)
    ax.add_patch(Rectangle((-0.48, -0.48), 0.96, len(DUREES_MS) - 0.04, fill=False, edgecolor=ORANGE, lw=2.5))
    ax.set_xticks(range(len(RAYONS_MM)), [virgule(r, 2) if r else "réf." for r in RAYONS_MM], fontsize=9)
    ax.set_yticks(range(len(DUREES_MS)), [f"{t}" + (" ?" if t == 1 else "") for t in DUREES_MS], fontsize=9)
    ax.set_xticks(np.arange(len(RAYONS_MM)) - 0.5, minor=True)
    ax.set_yticks(np.arange(len(DUREES_MS)) - 0.5, minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0, colors=GRIS)
    for bord in ax.spines.values():
        bord.set_visible(False)
    ax.set_xlabel("R (mm), qui change aussi avec la position sur la plaque", fontsize=10, color=GRIS)
    ax.set_ylabel("T annoncé (ms)", fontsize=10, color=GRIS)
    ax.set_title("Dispersion de la surface (%), plot par plot\n(clair : bain plus régulier)",
                 loc="left", fontsize=12, fontweight="bold", color=ENCRE)


def meme_endroit(ax, surface: pd.DataFrame, puissance: pd.DataFrame, pente: float) -> None:
    """Écarts à l'habitude du plot et de l'endroit, regroupés en 20 tranches de puissance."""
    def ecarts(t):
        t = t.sub(t.mean(axis=1), axis=0)
        return t.sub(t.mean(axis=0), axis=1).to_numpy().ravel()
    x, y = ecarts(puissance), ecarts(surface)
    tranche = pd.qcut(x, 20, labels=False)
    g = pd.DataFrame({"x": x, "y": y}).groupby(tranche).mean()
    bornes = np.array([g["x"].min() - 1, g["x"].max() + 1])
    ax.plot(bornes, pente * bornes, color="#8f8f8f", lw=1)
    ax.scatter(g["x"], g["y"], s=46, color=BLEU, edgecolor="white", lw=1, zorder=3)
    ax.set_xlabel("puissance en plus ou en moins, au même endroit (W)", fontsize=10, color=GRIS)
    ax.set_ylabel("surface en plus ou en moins (pixels)", fontsize=10, color=GRIS)
    ax.set_title("Plus de puissance, plus grand bain\n(un point = 5 % des images)", loc="left", fontsize=12,
                 fontweight="bold", color=ENCRE)
    ax.grid(color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    sobre(ax)


def controles(ax, resultat: dict, seuil: float) -> None:
    c = resultat["A2_controles"]
    lignes = [("Calcul principal", resultat["A2_effet_puissance"]), ("Avec les 5 références", c["avec_les_references"]),
              ("Puissance commandée", c["puissance_commandee"]), ("Sans les 4 premières images", c["sans_4_premieres_images"]),
              ("Seuil de gris 60", c["surface_px_60"]), ("Seuil de gris 100", c["surface_px_100"])]
    for i, (nom, v) in enumerate(lignes):
        couleur = BLEU if i == 0 else "#84b9f3"
        ax.plot(v["intervalle"], [i, i], color=couleur, lw=2.5, solid_capstyle="round")
        ax.scatter(v["effet_10w_pct"], i, s=60, color=couleur, edgecolor="white", lw=1, zorder=3)
        ax.text(v["intervalle"][1] + 0.25, i, virgule(v["effet_10w_pct"]) + " %", va="center", fontsize=9, color=ENCRE)
    ax.axvline(seuil, color=ORANGE, lw=1.5)
    ax.text(seuil + 0.15, -0.62, "seuil utile : 2 %", fontsize=9, color=ENCRE, va="center")
    ax.set_yticks(range(len(lignes)), [n for n, _ in lignes], fontsize=10)
    ax.set(xlim=(0, 12), ylim=(len(lignes) - 0.5, -0.95))
    ax.set_xlabel("surface gagnée pour 10 W de plus (%), avec intervalle à 95 %", fontsize=10, color=GRIS)
    ax.set_title("L'effet tient dans tous les contrôles\n", loc="left", fontsize=12, fontweight="bold", color=ENCRE)
    ax.grid(axis="x", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    sobre(ax)


def main() -> None:
    regles = charger()
    images = pd.read_parquet(IMAGES)
    garde = images[a_garder(images, regles["bain"]["images_ignorees_au_debut"])]
    surface, puissance = tableau(garde, "surface_px"), tableau(garde, "puissance_mesuree_w")
    resultat = json.loads((RESULTATS / "06_partie_a.json").read_text(encoding="utf-8"))
    adaptes = surface.index.difference(REFERENCES)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5), width_ratios=[1.1, 1], layout="constrained")
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
    taille_et_ecart(axes[0], surface)
    carte(axes[1], surface)
    fig.savefig(FIGURES / "06_regularite.png", dpi=130, facecolor="white")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
    meme_endroit(axes[0], surface.loc[adaptes], puissance.loc[adaptes], resultat["A2_effet_puissance"]["pente_px_par_w"])
    controles(axes[1], resultat, regles["partie_a"]["seuil_effet_10w_pct"])
    fig.savefig(FIGURES / "06_puissance.png", dpi=130, facecolor="white")
    print("Figures enregistrées : 06_regularite.png et 06_puissance.png")


if __name__ == "__main__":
    main()
