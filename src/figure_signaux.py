"""Dessine l'alignement des images sur le laser, puis l'effet du filtre.

Usage : python src/figure_signaux.py   (après src/preparer_partie_b.py)
"""
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figure_donnees import BLEU, ENCRE, FIGURES, GRILLE, GRIS, ORANGE, sobre
from preparer_partie_b import CADENCE_HZ, MESURES_ZIP, SORTIE, extraire, lire_mesures
from regles import charger
from verifier_partie_b import lignes_et_pieces, lire_xypt

COUCHE = 201
GRIS_CLAIR = "#8f8f8f"


def titre(ax, texte: str) -> None:
    ax.set_title(texte, loc="left", fontsize=12, fontweight="bold", color=ENCRE)


def alignement(axes, table: pd.DataFrame, regles: dict, mesures_zip: Path) -> None:
    """Début des longues lignes de remplissage : puissance en haut, bain vu par la caméra en bas."""
    commande = lire_xypt(COUCHE)
    lignes, _ = lignes_et_pieces(commande)
    longues = lignes[(lignes["type"] == "remplissage") & (lignes["longueur_mm"] > 3.9)]
    with tempfile.TemporaryDirectory() as dossier:
        puissance = lire_mesures(extraire(mesures_zip, f"DAQ_{COUCHE:04d}.txt", Path(dossier)))["puissance"].to_numpy()
    points = np.arange(-20, 260)
    commandee = np.median([commande["puissance"].to_numpy()[d + points] for d in longues["debut"]], axis=0)
    mesuree = np.median([puissance[d + points] for d in longues["debut"]], axis=0)
    haut, bas = axes
    haut.step(points / 100, commandee, where="post", color=GRIS_CLAIR, lw=1.8)
    haut.plot(points / 100, mesuree, color=BLEU, lw=2.2)
    haut.text(0.06, 203, "commandée", fontsize=9, color=ENCRE)
    haut.text(1.55, 170, "mesurée", fontsize=9, color=ENCRE)
    haut.annotate("", (1.33, 90), (0, 90), arrowprops={"arrowstyle": "<->", "color": ENCRE, "lw": 1})
    haut.text(0.665, 96, "1,33 ms", ha="center", fontsize=9, color=ENCRE)
    haut.set(ylim=(0, 225))
    haut.set_ylabel("puissance (W)", fontsize=10, color=GRIS)
    titre(haut, "Le laser s'allume 1,33 ms après la commande (couche 201)")

    t = table[table["ligne"].isin(longues.index) & (table["rang"] <= 13)]
    surface = t.groupby("rang")["surface_px"].median()
    instants = regles["retard_camera_points"] / 100 + np.r_[0, surface.index] * 1000 / CADENCE_HZ
    bas.plot(instants, np.r_[0, surface], color=BLEU, lw=1.2, marker="o", ms=7, mec="white")
    bas.annotate("première image : noire", (instants[0], 0), (0.12, 60), fontsize=9, color=ENCRE,
                 arrowprops={"arrowstyle": "-", "color": GRIS, "lw": 0.8})
    bas.set(ylim=(-15, 460), xlim=(-0.2, 2.55))
    bas.set_xticks([0, 0.5, 1, 1.5, 2, 2.5], ["0", "0,5", "1", "1,5", "2", "2,5"])
    bas.set_ylabel("surface du bain (pixels)", fontsize=10, color=GRIS)
    bas.set_xlabel("temps après la commande d'allumage (ms)", fontsize=10, color=GRIS)
    titre(bas, "La caméra est retardée elle aussi : sa première image est noire")


def avant_apres(ax, table: pd.DataFrame) -> None:
    """Une ligne de 5 mm dans la zone massive de la pièce 1."""
    t = table[(table["piece"] == 1) & (table["type"] == "remplissage") & table["x_mm"].between(3.5, 5.5)]
    numero = t["ligne"].value_counts().sort_index().index[10]
    t = t[t["ligne"] == numero].sort_values("rang")
    distance = np.abs(t["y_mm"] - t["y_mm"].iloc[0]) + 0.08
    ax.plot(distance, t["surface_px"], color=GRIS_CLAIR, lw=1, marker="o", ms=4, mec="white", mew=0.5, label="avant : une image = un point")
    ax.plot(distance, t["surface_px_filtree"], color=BLEU, lw=2.5, label="après le filtre")
    ax.set(ylim=(0, t["surface_px"].max() * 1.15), xlim=(0, 5))
    ax.set_xlabel("distance parcourue sur la ligne (mm)", fontsize=10, color=GRIS)
    ax.set_ylabel("surface du bain (pixels)", fontsize=10, color=GRIS)
    ax.legend(loc="lower right", fontsize=9, frameon=False, labelcolor=ENCRE)
    titre(ax, "Une ligne de la zone massive, avant et après")


def frequences(ax, table: pd.DataFrame, coupure: float) -> None:
    """Part de la variation à chaque fréquence, moyenne sur les lignes de 5 mm."""
    t = table[(table["type"] == "remplissage")]
    t = t[t.groupby("ligne")["rang"].transform("max") >= 62]
    spectres = {}
    for nom in ("surface_px", "surface_px_filtree"):
        lignes = np.stack([g[nom].to_numpy()[2:62] for _, g in t.groupby("ligne")]).astype(float)
        lignes = (lignes - lignes.mean(1, keepdims=True)) * np.hanning(60)
        spectres[nom] = np.sqrt((np.abs(np.fft.rfft(lignes, axis=1)) ** 2).mean(0))
    f = np.fft.rfftfreq(60, 1 / CADENCE_HZ)[1:]
    reference = spectres["surface_px"][1:].max()
    ax.plot(f, 100 * spectres["surface_px"][1:] / reference, color=GRIS_CLAIR, lw=1.8)
    ax.plot(f, 100 * spectres["surface_px_filtree"][1:] / reference, color=BLEU, lw=2.5)
    ax.axvline(coupure, color=ORANGE, lw=1.5)
    ax.text(coupure + 60, 103, "coupure : 1000 Hz", fontsize=9, color=ENCRE)
    i = len(f) * 2 // 3
    ax.text(f[i], 100 * spectres["surface_px"][1:][i] / reference + 4, "avant", fontsize=9, color=ENCRE)
    ax.text(f[i], 100 * spectres["surface_px_filtree"][1:][i] / reference + 3, "après", fontsize=9, color=ENCRE)
    ax.set(ylim=(0, 110), xlim=(0, 5000))
    ax.set_xlabel("fréquence (Hz)", fontsize=10, color=GRIS)
    ax.set_ylabel("force de la variation (% du maximum)", fontsize=10, color=GRIS)
    titre(ax, "Le filtre garde les variations lentes")


def main(dossier: Path = SORTIE, mesures_zip: Path = MESURES_ZIP) -> None:
    regles = charger()["partie_b"]
    table = pd.read_parquet(dossier / f"L{COUCHE:04d}.parquet")
    for nom, colonnes in (("07_alignement", True), ("07_avant_apres", False)):
        if colonnes:
            fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout="constrained")
            alignement(axes, table, regles, mesures_zip)
        else:
            fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), width_ratios=[1.3, 1], layout="constrained")
            avant_apres(axes[0], table)
            frequences(axes[1], table, regles["filtre"]["butterworth_coupure_hz"])
        fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
        for ax in axes:
            ax.grid(axis="y", color=GRILLE, lw=0.8)
            ax.set_axisbelow(True)
            sobre(ax)
        fig.savefig(FIGURES / f"{nom}.png", dpi=130, facecolor="white")
    print("Figures enregistrées : 07_alignement.png et 07_avant_apres.png")


if __name__ == "__main__":
    main()
