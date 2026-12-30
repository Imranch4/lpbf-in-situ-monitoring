"""Partie B : range chaque image dans une zone (surplomb, paroi témoin, zone massive) d'après sa position.

Usage : python src/zones.py   (après src/preparer_partie_b.py)
Écrit docs/resultats/07_images_par_zone.csv. Aucune mesure du bain n'est utilisée.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from lpbf_monitoring.features import ZONES, ranger
from lpbf_monitoring.geometry import couches_dessous
from lpbf_monitoring.io import charger
from lpbf_monitoring.signal import lignes_et_pieces
from verifier_commandes import RESULTATS
from verifier_partie_b import lire_xypt


def positions(couche: int) -> pd.DataFrame:
    """Position de chaque image de remplissage, sans la première de chaque ligne, d'après la commande seule."""
    b = charger()["partie_b"]
    commande = lire_xypt(couche)
    lignes, coins = lignes_et_pieces(commande)
    instants = np.flatnonzero(commande["declenchement"].to_numpy() > 0)
    ligne = np.searchsorted(lignes["debut"].to_numpy(), instants, side="right") - 1
    t = pd.DataFrame({"couche": couche, "ligne": ligne, "piece": lignes["piece"].to_numpy()[ligne]})
    ici = instants - (b["retard_miroirs_points"] - b["retard_camera_points"])
    for axe in "xy":
        t[f"{axe}_mm"] = commande[axe].to_numpy()[ici] - coins[f"{axe}_mm"].reindex(t["piece"]).to_numpy()
    garde = (t.groupby("ligne").cumcount() > 0) & (lignes["type"].to_numpy()[ligne] == "remplissage")
    t = t[garde].reset_index(drop=True)
    t["couches_dessous"] = couches_dessous(t["x_mm"].to_numpy(), t["y_mm"].to_numpy(), couche, b["couches_metal_min_temoin"])
    return t


def couches_gardees() -> list[int]:
    """Couches du lot, sans celles qui ont perdu trop d'images."""
    controle = pd.read_csv(RESULTATS / "07_alignement.csv")
    return controle.loc[controle["images_perdues"] <= charger()["partie_b"]["images_perdues_max_par_couche"], "couche"].tolist()


def compter(couche: int) -> pd.DataFrame:
    b = charger()["partie_b"]
    t = positions(couche)
    morceaux = []
    for largeur in [b["couches_metal_max_surplomb"], *b["controles_couches_metal"]]:
        zone = ranger(t, couche, largeur, b["couches_metal_min_temoin"])
        n = t.groupby(["piece", zone]).size().unstack(fill_value=0).reindex(columns=ZONES, fill_value=0)
        morceaux.append(n.reset_index().assign(couche=couche, couches_metal_max=largeur))
    return pd.concat(morceaux)


def main() -> None:
    with ProcessPoolExecutor(max_workers=6) as equipe:
        n = pd.concat(equipe.map(compter, couches_gardees()))
    n["sens"] = np.where(n["couche"] % 2 == 1, "impair", "pair")
    par_piece = n.groupby(["couches_metal_max", "sens", "piece"])[ZONES].sum()
    resume = par_piece.groupby(level=[0, 1]).agg(["min", "max"])
    resume.columns = [f"{zone}_{borne}" for zone, borne in resume.columns]
    resume.reset_index().to_csv(RESULTATS / "07_images_par_zone.csv", index=False, lineterminator="\n")
    print(resume.T.to_string())


if __name__ == "__main__":
    main()
