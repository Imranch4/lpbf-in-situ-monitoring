"""Partie B : le surplomb et sa paroi témoin sont-ils parcourus de la même façon ?

Pour chaque image, on calcule depuis combien de temps une ligne voisine est passée au même endroit.
Un retour rapide trouve un métal encore chaud, donc un bain plus grand, sans rapport avec le surplomb.

Usage : python src/retour_du_laser.py
Écrit docs/resultats/08_retour_du_laser.csv. Aucune mesure du bain n'est utilisée.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from lpbf_monitoring.features import ranger
from lpbf_monitoring.io import charger
from lpbf_monitoring.signal import PAS_S, lignes_et_pieces
from verifier_commandes import RESULTATS
from verifier_partie_b import lire_xypt
from zones import couches_gardees, positions

VITESSE_MM_S = 800
ECART_VOISINE_MM = 0.12  # l'écart normal entre deux lignes est de 0,093 mm


def temps_de_retour(images: pd.DataFrame, lignes: pd.DataFrame, le_long: str) -> pd.DataFrame:
    """Ajoute retour_ms (infini si aucune ligne voisine n'est déjà passée) et debut (vrai près du début de la ligne).

    images : ligne, piece, x_mm, y_mm. lignes : piece, debut (en points de 10 µs), x0, x1, y0, y1.
    le_long : axe suivi par les lignes, y dans les couches impaires et x dans les couches paires.
    """
    travers = "x" if le_long == "y" else "y"
    morceaux = []
    for piece, t in images.groupby("piece"):
        r = lignes[lignes["piece"] == piece]
        d0, d1, rangee = r[le_long + "0"].to_numpy(), r[le_long + "1"].to_numpy(), r[travers + "0"].to_numpy()
        ici, i = t[le_long + "_mm"].to_numpy(), r.index.get_indexer(t["ligne"])
        # heure de passage de chaque ligne de la pièce à la hauteur de chaque image
        passage = r["debut"].to_numpy() * PAS_S + np.abs(ici[:, None] - d0) / VITESSE_MM_S
        maintenant = passage[np.arange(len(t)), i][:, None]
        ecart = np.abs(rangee[i][:, None] - rangee)
        couvre = (ici[:, None] >= np.minimum(d0, d1) - 0.05) & (ici[:, None] <= np.maximum(d0, d1) + 0.05)
        voisine = (ecart > 0.01) & (ecart < ECART_VOISINE_MM) & couvre & (passage < maintenant)
        retour = np.where(voisine, maintenant - passage, np.inf).min(axis=1)
        morceaux.append(t.assign(retour_ms=1000 * retour, debut=np.abs(ici - d0[i]) < np.abs(ici - d1[i])))
    return pd.concat(morceaux)


def resumer(couche: int) -> pd.DataFrame:
    b = charger()["partie_b"]
    lignes, coins = lignes_et_pieces(lire_xypt(couche))
    lignes = lignes[lignes["type"] == "remplissage"].copy()
    for colonne in ("x0", "x1", "y0", "y1"):
        lignes[colonne] -= coins[f"{colonne[0]}_mm"].reindex(lignes["piece"]).to_numpy()
    images = positions(couche)
    images["zone"] = ranger(images, couche, b["couches_metal_max_surplomb"], b["couches_metal_min_temoin"])
    t = temps_de_retour(images[~images["zone"].isin(["", "massif"])], lignes, "y" if couche % 2 else "x")
    return t[["couche", "zone", "retour_ms", "debut"]]


def main() -> None:
    with ProcessPoolExecutor(max_workers=6) as equipe:
        t = pd.concat(equipe.map(resumer, couches_gardees()))
    t["sens"] = np.where(t["couche"] % 2 == 1, "impair", "pair")
    t["moment"] = np.where(t["debut"], "début", "fin")
    t["sans_voisine"] = np.isinf(t["retour_ms"])
    t["retour_ms"] = t["retour_ms"].replace(np.inf, np.nan)
    tout = t.assign(moment="tout")
    resume = pd.concat([tout, t[t["sens"] == "impair"]]).groupby(["sens", "zone", "moment"]).agg(
        couches=("couche", "nunique"), images=("couche", "size"), part_sans_voisine=("sans_voisine", "mean"),
        retour_median_ms=("retour_ms", "median"), retour_q10_ms=("retour_ms", lambda s: s.quantile(0.1)),
        retour_q90_ms=("retour_ms", lambda s: s.quantile(0.9)), part_debut_de_ligne=("debut", "mean")).round(3).reset_index()
    resume.to_csv(RESULTATS / "08_retour_du_laser.csv", index=False, lineterminator="\n")
    print(resume.to_string())


if __name__ == "__main__":
    main()
