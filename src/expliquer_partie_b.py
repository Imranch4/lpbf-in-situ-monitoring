"""Partie B : pourquoi le résultat change-t-il d'un contrôle à l'autre ?

Ces calculs ont été ajoutés APRÈS avoir vu les tests. Ils servent à comprendre, pas à prouver :
aucun ne donne de verdict, et aucun ne remplace les tests prévus (src/analyser_partie_b.py).

1. Début et fin de ligne sont séparés.
2. L'écart entre les deux bords est mesuré selon la distance au bord. On le compare au même écart au milieu
   de la pièce (x de 3 à 6 mm), où les deux bords sont des parois verticales : là, il n'y a pas de surplomb.

Usage : python src/expliquer_partie_b.py   (après src/preparer_partie_b.py)
Écrit docs/resultats/08_debut_et_fin.csv et 08_distance_au_bord.csv.
"""
import numpy as np
import pandas as pd

from analyser_partie_b import lire
from lpbf_monitoring.features import mettre_en_zones, par_piece
from lpbf_monitoring.geometry import DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM, LARGEUR_MM, bord_45
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import INDICATEURS, SURPLOMBS, comparer, intervalle, tirer
from verifier_commandes import RESULTATS
from zones import couches_gardees

COLONNES = ["couche", "ligne", "piece", "type", "rang", "x_mm", "y_mm", "couches_dessous", "surface_px", "intensite"]
BANDES_MM = [0, 0.08, 0.24, 0.48, 0.72, 0.96, 1.44, 1.92]
MARGE_MM = 1e-4


def au_debut(table: pd.DataFrame) -> np.ndarray:
    """Vrai si l'image est plus près du début de sa ligne que de sa fin (couches impaires)."""
    g = table.groupby(["couche", "ligne"])["y_mm"]
    return ((table["y_mm"] - g.transform("first")).abs() < (table["y_mm"] - g.transform("last")).abs()).to_numpy()


def distances(table: pd.DataFrame) -> pd.DataFrame:
    """Pour x > 3 mm : partie de la pièce, bord le plus proche et distance à ce bord."""
    t = table[table["x_mm"] > FIN_CYLINDRE_MM + MARGE_MM].copy()
    a_droite = t["x_mm"] > DEBUT_SURPLOMB_MM + MARGE_MM
    vers_le_haut = np.where(a_droite, bord_45(t["couche"].to_numpy()), LARGEUR_MM) - t["y_mm"]
    t["partie"] = np.where(a_droite, "avec_surplomb", "sans_surplomb")
    t["bord"] = np.where(vers_le_haut < t["y_mm"], "haut", "bas")
    t["distance_mm"] = np.minimum(vers_le_haut, t["y_mm"])
    t["bande"] = pd.cut(t["distance_mm"], [-1, *(b + MARGE_MM for b in BANDES_MM[1:])], labels=False)
    return t.dropna(subset="bande").astype({"bande": int})


def ecarts_par_piece(t: pd.DataFrame, indicateur: str, par: list[str]) -> pd.DataFrame:
    """Écart (%) du bord haut par rapport au bord bas, avec et sans surplomb, puis la différence des deux (net, en points)."""
    moyennes = t.groupby([*par, "piece", "partie", "bord"])[indicateur].mean().unstack()
    ecarts = (100 * (moyennes["haut"] - moyennes["bas"]) / moyennes["bas"]).unstack()
    ecarts["net"] = ecarts["avec_surplomb"] - ecarts["sans_surplomb"]
    return ecarts


def ecart_entre_bords(t: pd.DataFrame, indicateur: str, regles: dict) -> pd.DataFrame:
    """Médiane des 16 pièces et son intervalle, à chaque distance du bord."""
    ecarts = ecarts_par_piece(t, indicateur, ["moment", "bande"])
    lignes = []
    for (moment, bande), e in ecarts.groupby(level=[0, 1]):
        tirage = tirer(len(e), regles["tirages_bootstrap"], np.random.default_rng(regles["graine"]))
        ligne = {"indicateur": indicateur, "moment": moment, "de_mm": BANDES_MM[bande], "a_mm": BANDES_MM[bande + 1]}
        for nom in ("avec_surplomb", "sans_surplomb", "net"):
            v = e[nom].to_numpy()
            bas, haut = intervalle(np.median(v[tirage], axis=1), regles["confiance"])
            ligne |= {f"{nom}_pct": np.median(v), f"{nom}_bas": bas, f"{nom}_haut": haut, f"{nom}_en_hausse": int((v > 0).sum())}
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def debut_et_fin(table: pd.DataFrame, regles: dict) -> pd.DataFrame:
    """Les comparaisons prévues, refaites séparément au début et à la fin des lignes."""
    zone = mettre_en_zones(table, regles["partie_b"]["couches_metal_max_surplomb"], regles["partie_b"]["couches_metal_min_temoin"])
    lignes = []
    for moment in ("début", "fin"):
        ici = (table["moment"] == moment).to_numpy()
        valeurs = par_piece(table[ici], zone[ici])
        for surplomb in SURPLOMBS:
            for i in INDICATEURS:
                r = comparer(valeurs, surplomb, i, regles)
                lignes.append({"zone": surplomb, "moment": moment, "indicateur": i, "surplomb": r["surplomb"], "temoin": r["temoin"],
                               "ecart_pct": r["ecart_pct"], "bas": r["intervalle"][0], "haut": r["intervalle"][1],
                               "pieces_en_hausse": r["pieces_en_hausse"]})
    return pd.DataFrame(lignes)


def main() -> None:
    regles = charger()
    t = lire([c for c in couches_gardees() if c % 2 == 1], COLONNES)
    t["moment"] = np.where(au_debut(t), "début", "fin")
    moments = debut_et_fin(t, regles)
    d = distances(t)
    bords = pd.concat([ecart_entre_bords(d, i, regles) for i in ("surface_px", "intensite")])
    for nom, table in (("08_debut_et_fin", moments), ("08_distance_au_bord", bords)):
        table.round(2).to_csv(RESULTATS / f"{nom}.csv", index=False, lineterminator="\n")
        print(nom + "\n" + table.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
