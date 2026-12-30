"""Dessine les résultats de la partie B : contrôles, distance au bord, cartes par couche, cartes de contrôle.

Usage : python src/figure_partie_b.py   (après src/analyser_partie_b.py et src/expliquer_partie_b.py)
"""
import json

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from figure_donnees import BLEU, ENCRE, FIGURES, GRILLE, GRIS, ORANGE, sobre
from pieces import CENTRE_MM, DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM, LARGEUR_MM, LONGUEUR_MM, bord_45, demi_ouverture
from preparer_partie_b import SORTIE
from verifier_commandes import RESULTATS

NOMS = {"surplomb_45": "Surplomb à 45°", "cylindre": "Haut du cylindre"}
CONTROLES = {"tests": "Test prévu", "sans_4_premieres_images": "Sans les 4 premières images", "couches_paires": "Couches paires",
             "seuil_gris_60": "Seuil de gris 60", "seuil_gris_100": "Seuil de gris 100", "zone_5_couches": "Zone de 5 couches",
             "zone_10_couches": "Zone de 10 couches"}
CARTE_BLEUE = LinearSegmentedColormap.from_list("bleu", ["#eaf3fd", "#84b9f3", "#338ced", "#1b64be", "#0a2a57"])  # clair = petit
CASE_MM = 0.1


def titre(ax, texte: str) -> None:
    ax.set_title(texte, loc="left", fontsize=12, fontweight="bold", color=ENCRE)


def controles() -> plt.Figure:
    """Écart de surface entre surplomb et paroi témoin, pour le test prévu et chaque contrôle."""
    r = json.loads((RESULTATS / "08_partie_b.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True, sharex=True, layout="constrained")
    for ax, (zone, nom) in zip(axes, NOMS.items()):
        ax.axvspan(-5, 5, color="#f3f3f3", zorder=0)
        ax.axvline(0, color=GRIS, lw=1)
        for i, cle in enumerate(CONTROLES):
            x = (r["tests"] if cle == "tests" else r["controles"][cle])[zone]["surface"]
            couleur = ORANGE if cle == "tests" else BLEU
            ax.plot(x["intervalle"], [i, i], color=couleur, lw=2.5, solid_capstyle="round")
            ax.plot(x["ecart_pct"], i, "o", ms=9, color=couleur, mec="white", mew=1.2)
            ax.text(17, i, f"{x['ecart_pct']:+.1f} %".replace(".", ",").replace("-", "−"), va="center", fontsize=9, color=ENCRE)
        ax.set(xlim=(-23, 23), ylim=(len(CONTROLES) - 0.5, -0.5))
        ax.set_yticks(range(len(CONTROLES)), CONTROLES.values(), color=ENCRE)
        ax.set_xticks([-20, -10, 0, 10], ["−20", "−10", "0", "+10"])
        ax.set_xlabel("écart de surface, surplomb moins témoin (%)", fontsize=10, color=GRIS)
        titre(ax, nom)
        sobre(ax)
    axes[0].text(-4.7, 6.42, "± 5 %", fontsize=8, color=GRIS)
    return fig


def distance_au_bord() -> plt.Figure:
    """Écart entre le bord haut et le bord bas de la pièce, selon la distance au bord."""
    t = pd.read_csv(RESULTATS / "08_distance_au_bord.csv")
    t = t[t["indicateur"] == "surface_px"].assign(milieu=lambda t: (t["de_mm"] + t["a_mm"]) / 2)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True, layout="constrained")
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


def carte(couche: int) -> np.ndarray:
    """Surface filtrée moyenne par case de 0,1 mm, sur les 16 pièces."""
    t = pd.read_parquet(SORTIE / f"L{couche:04d}.parquet", columns=["type", "x_mm", "y_mm", "surface_px_filtree"])
    t = t[(t["type"] == "remplissage") & t["surface_px_filtree"].notna()]
    cases = [np.linspace(0, LARGEUR_MM, round(LARGEUR_MM / CASE_MM) + 1), np.linspace(0, LONGUEUR_MM, round(LONGUEUR_MM / CASE_MM) + 1)]
    somme = np.histogram2d(t["y_mm"], t["x_mm"], cases, weights=t["surface_px_filtree"])[0]
    nombre = np.histogram2d(t["y_mm"], t["x_mm"], cases)[0]
    return np.where(nombre >= 4, somme / np.maximum(nombre, 1), np.nan)


def cartes(couches=((201, 213, 225), (202, 214, 224))) -> plt.Figure:
    fig, axes = plt.subplots(2, 3, figsize=(13, 5.6), sharex=True, sharey=True, layout="constrained")
    for rangee, sens in zip(range(2), ("lignes verticales", "lignes horizontales")):
        for ax, couche in zip(axes[rangee], couches[rangee]):
            image = ax.imshow(carte(couche), origin="lower", extent=(0, LONGUEUR_MM, 0, LARGEUR_MM), cmap=CARTE_BLEUE, vmin=200, vmax=500)
            trou, bord = float(demi_ouverture(couche)), float(bord_45(couche))
            ax.plot([DEBUT_SURPLOMB_MM, LONGUEUR_MM], [bord, bord], color=ORANGE, lw=2)
            for y in (CENTRE_MM - trou, CENTRE_MM + trou):
                ax.plot([0, FIN_CYLINDRE_MM], [y, y], color=ORANGE, lw=2)
            ax.set_xticks([0, 3, 6, 9])
            ax.set_yticks([0, 2.5, 5], ["0", "2,5", "5"])
            titre(ax, f"Couche {couche}, {sens}")
            sobre(ax)
    for ax in axes[1]:
        ax.set_xlabel("x (mm)", fontsize=10, color=GRIS)
    for ax in axes[:, 0]:
        ax.set_ylabel("y (mm)", fontsize=10, color=GRIS)
    barre = fig.colorbar(image, ax=axes, shrink=0.8, pad=0.01, extend="both")
    barre.set_label("surface du bain (pixels)", fontsize=9, color=GRIS)
    barre.ax.tick_params(colors=GRIS, labelsize=9)
    barre.outline.set_visible(False)
    return fig


def cartes_de_controle(k: float = 3) -> plt.Figure:
    """Chaque point : la moyenne d'une couche d'une pièce, en écarts types de sa paroi témoin."""
    c = pd.read_csv(RESULTATS / "08_carte_de_controle.csv").dropna(subset=["surplomb_px", "bas"])
    c["ecart"] = k * (c["surplomb_px"] - (c["haut"] + c["bas"]) / 2) / ((c["haut"] - c["bas"]) / 2)
    fig, axes = plt.subplots(2, 2, figsize=(12, 6.4), sharex=True, sharey=True, layout="constrained")
    for rangee, (sens, lignes) in zip(axes, (("impair", "couches impaires"), ("pair", "couches paires"))):
        for ax, (zone, nom) in zip(rangee, NOMS.items()):
            g = c[(c["zone"] == zone) & (c["sens"] == sens)]
            ax.axhspan(-k, k, color="#f3f3f3", zorder=0)
            ax.axhline(0, color=GRIS, lw=1)
            for dehors, couleur in ((False, BLEU), (True, ORANGE)):
                p = g[g["hors_limites"] == dehors]
                ax.plot(p["couche"] + (p["piece"] - 8.5) * 0.06, p["ecart"], "o", ms=5, color=couleur, mec="white", mew=0.5)
            titre(ax, f"{nom}, {lignes}")
            ax.text(225.5, -16.5, f"{int(g['hors_limites'].sum())} points sur {len(g)} hors limites", ha="right", fontsize=10, color=ENCRE)
            ax.set(ylim=(-18.5, 14))
            ax.set_yticks([-15, -9, -3, 0, 3, 9], ["−15", "−9", "−3", "0", "+3", "+9"])
            sobre(ax)
    for ax in axes[:, 0]:
        ax.set_ylabel("écarts types du témoin", fontsize=10, color=GRIS)
    for ax in axes[1]:
        ax.set_xlabel("couche", fontsize=10, color=GRIS)
    return fig


def main() -> None:
    for nom, dessin in (("08_controles", controles), ("08_distance_au_bord", distance_au_bord), ("08_cartes", cartes),
                        ("08_cartes_de_controle", cartes_de_controle)):
        fig = dessin()
        fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
        fig.savefig(FIGURES / f"{nom}.png", dpi=130, facecolor="white")
        plt.close(fig)
        print("Figure enregistrée :", f"{nom}.png")


if __name__ == "__main__":
    main()
