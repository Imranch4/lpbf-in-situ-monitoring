"""Partie A : mesure le bain de fusion sur les 82 390 images et relie chaque image au laser.

Usage : python src/mesurer_bain.py
Écrit data/processed/partie_a_images.parquet : une ligne par image (non publié, on le recalcule).
"""
import io
import os
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from lpbf_monitoring.features import mesurer
from lpbf_monitoring.io import charger, lire_video
from lpbf_monitoring.signal import passages
from verifier_commandes import ARCHIVE, RACINE, lire_commande

VIDEOS = ARCHIVE.parent / "videos"
CODEURS = ARCHIVE.parent / "RHF_Encoder.zip"
IMAGES = RACINE / "data" / "processed" / "partie_a_images.parquet"


def lire_codeurs(archive: zipfile.ZipFile, plot: int) -> pd.DataFrame:
    """Position et puissance mesurées par la machine, au même pas de temps que la commande."""
    contenu = archive.read(f"RHF_Encoder/DAQ_RHF_P{plot:02d}_layer0001.csv")
    return pd.read_csv(io.BytesIO(contenu), header=None, usecols=range(4),
                       names=["x", "y", "puissance", "declenchement"])


def situer(commande: pd.DataFrame, codeurs: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque image : instant, position, puissance, numéro de ligne et rang dans la ligne."""
    instants = np.flatnonzero(commande["declenchement"].to_numpy() > 0)
    if not np.array_equal(instants, np.flatnonzero(codeurs["declenchement"].to_numpy() > 0)):
        raise ValueError("commande et mesures ne déclenchent pas la caméra aux mêmes instants")
    p = passages(commande)
    ligne = np.searchsorted(p["debut"].to_numpy(), instants, side="right") - 1
    if (ligne < 0).any() or (instants > p["fin"].to_numpy()[ligne]).any():
        raise ValueError("une image a été prise pendant un arrêt du laser")
    table = pd.DataFrame({
        "image": np.arange(len(instants)), "ligne": ligne, "type": p["type"].to_numpy()[ligne],
        "x_mm": codeurs["x"].to_numpy()[instants], "y_mm": codeurs["y"].to_numpy()[instants],
        "puissance_w": commande["puissance"].to_numpy()[instants],
        "puissance_mesuree_w": codeurs["puissance"].to_numpy()[instants]})
    table["rang"] = table.groupby("ligne").cumcount()
    return table


def mesurer_plot(plot: int) -> pd.DataFrame:
    regles = charger()["bain"]
    with zipfile.ZipFile(ARCHIVE) as commandes, zipfile.ZipFile(CODEURS) as codeurs:
        table = situer(lire_commande(commandes, plot), lire_codeurs(codeurs, plot))
    images = lire_video(VIDEOS / f"RHF_MPM_P{plot:02d}.avi")
    if len(images) != len(table):
        raise ValueError(f"plot {plot} : {len(images)} images pour {len(table)} déclenchements")
    for nom, valeurs in mesurer(images, regles["seuil_gris"]).items():
        table[nom] = valeurs
    for seuil in regles["seuils_de_controle"]:
        table[f"surface_px_{seuil}"] = (images > seuil).sum((1, 2))
    table.insert(0, "plot", plot)
    return table


def a_garder(images: pd.DataFrame, ignorees: int) -> pd.Series:
    """Remplissage seulement, sans les premières images de chaque ligne."""
    return (images["type"] == "remplissage") & (images["rang"] >= ignorees)


def main() -> None:
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as equipe:
        table = pd.concat(equipe.map(mesurer_plot, range(1, 56)), ignore_index=True)
    IMAGES.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(IMAGES, index=False)
    print(f"{len(table)} images mesurées sur {table['plot'].nunique()} plots")


if __name__ == "__main__":
    main()
