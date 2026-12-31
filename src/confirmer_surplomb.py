"""Version 2 : le bain grossit-il aussi au début des lignes, au bord du surplomb à 45°, sur d'autres couches ?

Les règles sont dans docs/12_regles_de_la_version_2.md. Ce programme a été écrit avant de télécharger les couches 76 à 100.

Usage : python src/confirmer_surplomb.py decouverte     (couches 201 à 225, où l'effet a été trouvé : pas une preuve)
        python src/confirmer_surplomb.py confirmation   (couches 76 à 100)
Il faut d'abord préparer les couches : python -m lpbf_monitoring analyse --build data/raw/partie_b (ou data/raw/confirmation)
Écrit docs/resultats/12_decouverte.json ou 12_confirmation.json, et 12_distance_confirmation.csv (description, sans verdict).
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from analyser_partie_a import arrondir
from expliquer_partie_b import COLONNES, MARGE_MM, au_debut, distances, ecart_entre_bords, ecarts_par_piece
from lpbf_monitoring import pipeline
from lpbf_monitoring.io import charger
from lpbf_monitoring.signal import lignes_et_pieces
from lpbf_monitoring.stats import INCONNU, NET, correlation_de_rang, intervalle, juger, tirer
from retour_du_laser import temps_de_retour
from verifier_commandes import RACINE, RESULTATS
from verifier_partie_b import lire_xypt
from zones import positions

LOTS = {"decouverte": "partie_b", "confirmation": "confirmation"}  # dossier de chaque lot dans sorties/
QUESTIONS = ["debut", "debut_moins_fin", "fin"]


def pres_du_bord(table: pd.DataFrame, regles: dict) -> pd.DataFrame:
    """Images à la bonne distance d'un des deux bords, avec leur moment : début ou fin de ligne."""
    de, a = regles["version_2"]["distance_mm"]
    t = distances(table.assign(moment=np.where(au_debut(table), "debut", "fin")))
    return t[(t["distance_mm"] > de + MARGE_MM) & (t["distance_mm"] <= a + MARGE_MM)]


def tester(t: pd.DataFrame, regles: dict, indicateur: str = "surface_px") -> dict:
    """Les trois questions : une valeur par pièce, Wilcoxon, correction de Holm, puis la conclusion des règles."""
    net = ecarts_par_piece(t, indicateur, ["moment"])["net"].unstack("moment")
    net["debut_moins_fin"] = net["debut"] - net["fin"]
    tirage = tirer(len(net), regles["tirages_bootstrap"], np.random.default_rng(regles["graine"]))
    corrigees = multipletests([stats.wilcoxon(net[q]).pvalue for q in QUESTIONS], method="holm")[1]
    r = {}
    for q, p in zip(QUESTIONS, corrigees):
        v = net[q].to_numpy()
        bornes = intervalle(np.median(v[tirage], axis=1), regles["confiance"])
        effet = float(np.median(v))
        r[q] = {"points": effet, "intervalle": list(bornes), "ecart_type_entre_pieces": float(v.std(ddof=1)),
                "pieces_en_hausse": int((v > 0).sum()), "pieces": len(v), "correlation_de_rang": correlation_de_rang(v),
                "p_holm": float(p), "conclusion": juger(effet, *bornes, p, regles["version_2"]["seuil_points"], regles["alpha"])}
    return r


def verdict(tests: dict) -> str:
    """Réponse à la question principale, selon le tableau des règles."""
    en_hausse = {q: tests[q]["conclusion"] == NET and tests[q]["points"] > 0 for q in QUESTIONS}
    if en_hausse["debut"]:
        return "confirmé" if en_hausse["debut_moins_fin"] else "confirmé en partie"
    if tests["debut"]["conclusion"] == INCONNU:
        return "pas de conclusion"
    return "non retrouvé"


def fragile(controles: dict, seuil: float) -> bool:
    """Vrai si un contrôle fait passer l'effet du début de ligne sous l'écart utile."""
    return any(c["debut"]["points"] < seuil for c in controles.values())


def trajet(couche: int) -> pd.DataFrame:
    """Temps écoulé depuis le passage de la ligne voisine, au bord du surplomb. Aucune image du bain n'est utilisée."""
    lignes, coins = lignes_et_pieces(lire_xypt(couche))
    lignes = lignes[lignes["type"] == "remplissage"].copy()
    for colonne in ("x0", "x1", "y0", "y1"):
        lignes[colonne] -= coins[f"{colonne[0]}_mm"].reindex(lignes["piece"]).to_numpy()
    t = pres_du_bord(positions(couche), charger())
    t = t[(t["partie"] == "avec_surplomb") & (t["bord"] == "haut")]
    return temps_de_retour(t, lignes, "y")[["couche", "piece", "moment", "retour_ms"]]


def resumer_trajet(couches: list[int]) -> dict:
    with ProcessPoolExecutor(max_workers=4) as equipe:
        t = pd.concat(equipe.map(trajet, couches))
    return {m: {"retour_median_ms": float(g["retour_ms"].median()), "images_par_piece_min": int(g.groupby("piece").size().min())}
            for m, g in t.groupby("moment")}


def etudier(table: pd.DataFrame, regles: dict) -> dict:
    """Tests et contrôles sur les couches impaires d'un lot."""
    v2, bain = regles["version_2"], regles["bain"]
    t = pres_du_bord(table, regles)
    images = t.groupby(["piece", "partie", "bord", "moment"]).size()
    couches = sorted(table["couche"].unique().tolist())
    if len(couches) < v2["couches_min"] or len(images) < 8 * t["piece"].nunique() or images.min() < v2["images_min"]:
        return {"couches": couches, "images_min": int(images.min()), "verdict": "pas de conclusion"}
    tard = t["rang"] >= bain["images_ignorees_controle"]
    controles = {**{f"seuil_gris_{s}": tester(t, regles, f"surface_px_{s}") for s in bain["seuils_de_controle"]},
                 f"sans_{bain['images_ignorees_controle']}_premieres_images": tester(t[tard], regles)}
    tests = tester(t, regles)
    return {"couches": couches, "images_min": int(images.min()), "verdict": verdict(tests),
            "fragile": fragile(controles, v2["seuil_points"]), "tests": tests, "controles": controles,
            "intensite": tester(t, regles, "intensite")}


def selon_la_distance(table: pd.DataFrame, regles: dict) -> pd.DataFrame:
    """Effet à chaque distance du bord. Les lignes courtes n'ont pas d'image loin des deux bords : ces distances sont enlevées."""
    t = distances(table.assign(moment=np.where(au_debut(table), "début", "fin")))
    presentes = t.groupby(["moment", "bande", "piece", "partie", "bord"]).size().unstack(["partie", "bord"], fill_value=0).min(axis=1)
    completes = (presentes >= regles["version_2"]["images_min"]).groupby(level=["moment", "bande"]).all().groupby(level="bande").all()
    return ecart_entre_bords(t[t["bande"].isin(completes.index[completes])], "surface_px", regles)


def couche_par_couche(t: pd.DataFrame) -> dict:
    """Effet médian des 16 pièces dans chaque couche. Ajouté après avoir vu le résultat : description seulement."""
    net = ecarts_par_piece(t, "surface_px", ["moment", "couche"])["net"].groupby(level=["moment", "couche"]).median()
    return {m: {str(c): float(v) for c, v in net[m].items()} for m in ("debut", "fin")}


def tests_de_la_version_1(lot: str) -> dict:
    """Surplomb à 45° contre paroi témoin, calculé par l'outil sur ce lot. Montré, mais sans effet sur le verdict."""
    t = pd.read_csv(RACINE / "sorties" / LOTS[lot] / "tests.csv")
    t = t[(t["analyse"] == "test_prevu") & (t["zone"] == "surplomb_45")].set_index("indicateur")
    return {i: {"ecart_pct": float(x["ecart_pct"]), "intervalle": [float(x["bas_pct"]), float(x["haut_pct"])],
                "pieces_en_hausse": int(x["pieces_en_hausse"]), "p_holm": float(x["p_holm"]), "conclusion": x["conclusion"]}
            for i, x in t.iterrows()}


def lire_lot(lot: str, regles: dict) -> pd.DataFrame:
    """Couches impaires du lot que l'outil n'a pas écartées."""
    dossier = RACINE / "sorties" / LOTS[lot]
    debut, fin = regles["partie_b" if lot == "decouverte" else "version_2"]["couches"]
    controle = pd.read_csv(dossier / "couches.csv")
    bonnes = controle.loc[controle["ecartee"].isna() & controle["couche"].between(debut, fin) & (controle["couche"] % 2 == 1), "couche"]
    colonnes = [*COLONNES, *(f"surface_px_{s}" for s in regles["bain"]["seuils_de_controle"])]
    return pipeline.lire(dossier / "couches", bonnes.tolist(), colonnes)


def main() -> None:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("lot", choices=LOTS)
    lot = analyseur.parse_args().lot
    regles = charger()
    table = lire_lot(lot, regles)
    r = etudier(table, regles)
    if lot == "decouverte":  # ces couches ont servi à trouver l'effet : elles ne peuvent pas le confirmer
        r.pop("verdict"), r.pop("fragile", None)
    controle = pd.read_csv(RACINE / "sorties" / LOTS[lot] / "couches.csv")
    r = {"lot": lot, "images_mesurees": int(controle["images"].sum()),
         "couches_ecartees": controle.loc[controle["ecartee"].notna(), "couche"].tolist(), "trajet": resumer_trajet(r["couches"]), **r,
         "couche_par_couche": couche_par_couche(pres_du_bord(table, regles)), "tests_de_la_version_1": tests_de_la_version_1(lot)}
    texte = json.dumps(arrondir(r), indent=2, ensure_ascii=False)
    (RESULTATS / f"12_{lot}.json").write_text(texte + "\n", encoding="utf-8")
    if lot == "confirmation":
        selon_la_distance(table, regles).round(2).to_csv(RESULTATS / "12_distance_confirmation.csv", index=False, lineterminator="\n")
    print(texte)


if __name__ == "__main__":
    main()
