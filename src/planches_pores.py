"""Tomographie : agrandit chaque candidat, un par un, pour séparer à l'œil les vrais pores des défauts du scanner.

Usage : python src/planches_pores.py   (après src/preparer_tomographie.py ; environ 3 minutes)
Écrit figures/09_planche_coeur.png, 09_planche_surplomb.png et 09_planche_plafond.png.
"""
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import ndimage

from figure_donnees import FIGURES
from lpbf_monitoring.io import charger
from lpbf_monitoring.report import ENCRE
from preparer_tomographie import PIECES, situer
from verifier_commandes import RESULTATS

DEMI_VUE_MM = 0.45
PAR_LIGNE = 14


def groupes(pores: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {"coeur": pores[pores["sous_la_forme_um"] >= 500],
            "surplomb": pores[pores["zone_hauteur"] == "surplomb_45"].sort_values("z_mm"),
            "plafond": pores[pores["zone_plafond"] == "plafond_cylindre"]}


def vues(piece: int) -> dict[int, np.ndarray]:
    """Coupe verticale (y, z) de 0,9 mm de côté autour de chaque candidat. 0 : gris de l'air, 1 : gris du métal."""
    pores = pd.read_csv(RESULTATS / "09_pores.csv", keep_default_na=False)
    choisis = pd.concat(groupes(pores[pores["piece"] == piece]).values())
    volume, r, ligne = situer(piece, charger()["tomographie"]["voxel_um"] / 1000)
    pas = np.arange(-DEMI_VUE_MM, DEMI_VUE_MM, 0.01)
    decalages = np.c_[np.zeros(len(pas) ** 2), np.tile(pas, len(pas)), np.repeat(pas, len(pas))]
    resultat = {}
    for numero, centre in zip(choisis.index, choisis[["x_mm", "y_mm", "z_mm"]].to_numpy()):
        q = r.vers_voxels(centre + decalages)
        bas, haut = np.maximum(np.floor(q.min(0)).astype(int) - 1, 0), np.ceil(q.max(0)).astype(int) + 2
        bloc = np.asarray(volume[bas[2]:haut[2], bas[1]:haut[1], bas[0]:haut[0]], dtype=np.float32)
        image = ndimage.map_coordinates(bloc, (q - bas)[:, ::-1].T, order=1, cval=0).reshape(len(pas), len(pas))
        resultat[numero] = (image - ligne["gris_air"]) / (ligne["gris_metal"] - ligne["gris_air"])
    return resultat


def main() -> None:
    images = {}
    with ProcessPoolExecutor(max_workers=2) as equipe:
        for v in equipe.map(vues, PIECES):
            images |= v
    for nom, g in groupes(pd.read_csv(RESULTATS / "09_pores.csv", keep_default_na=False)).items():
        lignes = int(np.ceil(len(g) / PAR_LIGNE))
        fig, axes = plt.subplots(lignes, PAR_LIGNE, figsize=(PAR_LIGNE * 1.1, lignes * 1.25))
        for ax in axes.flat:
            ax.axis("off")
        for ax, p in zip(axes.flat, g.itertuples()):
            ax.imshow(images[p.Index], origin="lower", cmap="gray", vmin=0.1, vmax=1.35)
            ax.set_title(f"n° {p.piece}, z = {p.z_mm:.1f}".replace(".", ","), fontsize=7, color=ENCRE, pad=2)
        fig.subplots_adjust(0.005, 0.005, 0.995, 1 - 0.16 / (lignes * 1.25), 0.03, 0.16)
        fig.savefig(FIGURES / f"09_planche_{nom}.png", dpi=110, facecolor="white")
        plt.close(fig)
        print("Planche enregistrée :", nom, len(g), "candidats")


if __name__ == "__main__":
    main()
