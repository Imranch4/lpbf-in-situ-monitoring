"""Partie B : le bain est-il différent au-dessus des surplombs ? (tests B1 à B6)

Usage : python src/analyser_partie_b.py   (après src/preparer_partie_b.py)
Écrit docs/resultats/08_partie_b.json, 08_pieces.csv et 08_carte_de_controle.csv.
"""
import json

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from analyser_partie_a import arrondir
from preparer_partie_b import SORTIE
from regles import charger, juger
from statistiques import intervalle, tirer
from verifier_commandes import RESULTATS
from zones import couches_gardees, ranger

SURPLOMBS = {"surplomb_45": "temoin_45", "cylindre": "temoin_cylindre"}
INDICATEURS = ["surface", "intensite", "dispersion"]
COLONNES = ["couche", "ligne", "piece", "type", "rang", "x_mm", "y_mm", "couches_dessous", "surface_px", "intensite",
            "longueur_px", "largeur_px", "surface_px_60", "surface_px_100"]


def lire(couches: list[int], colonnes: list[str] = COLONNES) -> pd.DataFrame:
    """Images de remplissage des couches demandées."""
    morceaux = [pd.read_parquet(SORTIE / f"L{c:04d}.parquet", columns=colonnes) for c in couches]
    table = pd.concat(morceaux, ignore_index=True)
    return table[table["type"] == "remplissage"].reset_index(drop=True)


def mettre_en_zones(table: pd.DataFrame, largeur: int, temoin: int) -> np.ndarray:
    zone = np.empty(len(table), dtype=object)
    for couche, place in table.groupby("couche").indices.items():
        zone[place] = ranger(table.iloc[place], couche, largeur, temoin)
    return zone


def par_piece(table: pd.DataFrame, zone: np.ndarray, surface: str = "surface_px") -> pd.DataFrame:
    """Une valeur par pièce et par zone : surface moyenne, intensité moyenne, dispersion de la surface (%)."""
    g = table[zone != ""].groupby(["piece", zone[zone != ""]])
    return pd.DataFrame({"surface": g[surface].mean(), "intensite": g["intensite"].mean(),
                         "dispersion": 100 * g[surface].std() / g[surface].mean(), "images": g.size()})


def correlation_de_rang(differences: np.ndarray) -> float:
    """Taille d'effet du test de Wilcoxon apparié : 1 si toutes les pièces vont dans le même sens, 0 si c'est partagé."""
    d = differences[differences != 0]
    rangs = stats.rankdata(np.abs(d))
    return float((rangs[d > 0].sum() - rangs[d < 0].sum()) / rangs.sum())


def comparer(valeurs: pd.DataFrame, surplomb: str, indicateur: str, regles: dict) -> dict:
    """Surplomb contre paroi témoin de la même pièce, sur les 16 pièces."""
    v = valeurs[indicateur].unstack()
    s, t = v[surplomb].to_numpy(), v[SURPLOMBS[surplomb]].to_numpy()
    ecarts = 100 * (s - t) / t
    hasard = np.random.default_rng(regles["graine"])
    tirages = np.median(ecarts[tirer(len(ecarts), regles["tirages_bootstrap"], hasard)], axis=1)
    bas, haut = intervalle(tirages, regles["confiance"])
    return {"surplomb": float(np.median(s)), "temoin": float(np.median(t)), "ecart_pct": float(np.median(ecarts)),
            "intervalle": [bas, haut], "pieces_en_hausse": int((ecarts > 0).sum()), "pieces": len(ecarts),
            "correlation_de_rang": correlation_de_rang(s - t), "p": float(stats.wilcoxon(s, t).pvalue)}


def six_tests(valeurs: pd.DataFrame, regles: dict) -> dict:
    """Les 6 comparaisons prévues, corrigées ensemble avec Holm."""
    b = regles["partie_b"]
    r = {surplomb: {i: comparer(valeurs, surplomb, i, regles) for i in INDICATEURS} for surplomb in SURPLOMBS}
    tests = [r[s][i] for s in SURPLOMBS for i in INDICATEURS]
    corrigees = multipletests([x.pop("p") for x in tests], method="holm")[1]
    for x, p, i in zip(tests, corrigees, INDICATEURS * len(SURPLOMBS)):
        x["p_holm"] = float(p)
        x["conclusion"] = juger(x["ecart_pct"], *x["intervalle"], x["p_holm"], b[f"seuil_{i}_pct"], regles["alpha"])
    return r


def carte_de_controle(table: pd.DataFrame, zone: np.ndarray, k: float) -> pd.DataFrame:
    """Moyenne de chaque couche, comparée aux limites de la paroi témoin de la même pièce et du même sens de lignes."""
    moyennes = table[zone != ""].groupby(["piece", "couche", zone[zone != ""]])["surface_px"].mean().unstack()
    moyennes["sens"] = np.where(moyennes.index.get_level_values("couche") % 2 == 1, "impair", "pair")
    morceaux = []
    for surplomb, temoin in SURPLOMBS.items():
        g = moyennes.groupby(["piece", "sens"])[temoin]
        centre, ecart = g.transform("mean"), g.transform("std")
        morceaux.append(pd.DataFrame({"zone": surplomb, "sens": moyennes["sens"], "surplomb_px": moyennes[surplomb],
                                      "temoin_px": moyennes[temoin], "bas": centre - k * ecart, "haut": centre + k * ecart}))
    c = pd.concat(morceaux).reset_index()
    c["hors_limites"] = (c["surplomb_px"] > c["haut"]) | (c["surplomb_px"] < c["bas"])
    c["temoin_hors_limites"] = (c["temoin_px"] > c["haut"]) | (c["temoin_px"] < c["bas"])
    return c


def main() -> None:
    regles = charger()
    b, bain = regles["partie_b"], regles["bain"]
    gardees = couches_gardees()
    impaires, paires = [c for c in gardees if c % 2 == 1], [c for c in gardees if c % 2 == 0]
    t, pair = lire(impaires), lire(paires)
    large, temoin = b["couches_metal_max_surplomb"], b["couches_metal_min_temoin"]
    zone, zone_pair = mettre_en_zones(t, large, temoin), mettre_en_zones(pair, large, temoin)
    valeurs = par_piece(t, zone)
    tard = (t["rang"] >= bain["images_ignorees_controle"]).to_numpy()
    controles = {"couches_paires": par_piece(pair, zone_pair),
                 "sans_4_premieres_images": par_piece(t[tard], zone[tard]),
                 **{f"seuil_gris_{x}": par_piece(t, zone, f"surface_px_{x}") for x in bain["seuils_de_controle"]},
                 **{f"zone_{n}_couches": par_piece(t, mettre_en_zones(t, n, temoin)) for n in b["controles_couches_metal"]}}
    carte = carte_de_controle(pd.concat([t, pair], ignore_index=True), np.concatenate([zone, zone_pair]), b["carte_de_controle_k"])
    formes = t[zone != ""].groupby(["piece", zone[zone != ""]])[["longueur_px", "largeur_px"]].mean().groupby(level=1).median()
    resultat = {
        "couches": impaires, "images_par_piece": valeurs["images"].groupby(level=1).median().astype(int).to_dict(),
        "tests": six_tests(valeurs, regles),
        "controles": {nom: six_tests(v, regles) for nom, v in controles.items()},
        "massif": {i: float(valeurs[i].unstack()["massif"].median()) for i in INDICATEURS},
        "forme_mediane_px": formes.round(2).to_dict("index"),
        "carte_de_controle": {
            f"{z}_{s}": {"points": int(g["surplomb_px"].count()), "points_du_temoin": int(g["temoin_px"].count()),
                         "hors_limites": int(g["hors_limites"].sum()), "au_dessus": int((g["surplomb_px"] > g["haut"]).sum()),
                         "temoin_hors_limites": int(g["temoin_hors_limites"].sum())} for (z, s), g in carte.groupby(["zone", "sens"])}}
    valeurs.round(4).rename_axis(["piece", "zone"]).to_csv(RESULTATS / "08_pieces.csv", lineterminator="\n")
    carte.round(2).to_csv(RESULTATS / "08_carte_de_controle.csv", index=False, lineterminator="\n")
    texte = json.dumps(arrondir(resultat), indent=2, ensure_ascii=False)
    (RESULTATS / "08_partie_b.json").write_text(texte + "\n", encoding="utf-8")
    for nom, r in {"TESTS": resultat["tests"], **resultat["controles"]}.items():
        print(nom)
        for z in SURPLOMBS:
            for i in INDICATEURS:
                x = r[z][i]
                print(f"  {z:12s} {i:10s} {x['surplomb']:8.2f} {x['temoin']:8.2f}  {x['ecart_pct']:+6.1f} % [{x['intervalle'][0]:+.1f} ; {x['intervalle'][1]:+.1f}]"
                      f"  hausse {x['pieces_en_hausse']}/16  r={x['correlation_de_rang']:+.2f}  p={x['p_holm']:.5f}  {x['conclusion']}")
    print("massif", resultat["massif"], "\nforme", resultat["forme_mediane_px"], "\ncarte", resultat["carte_de_controle"])


if __name__ == "__main__":
    main()
