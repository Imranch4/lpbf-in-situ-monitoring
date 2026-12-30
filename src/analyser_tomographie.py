"""Tomographie : y a-t-il plus de pores sous le surplomb à 45°, et sont-ils liés au bain ? (tests C1 et C2)

Usage : python src/analyser_tomographie.py   (après src/preparer_tomographie.py)
Écrit docs/resultats/09_tomographie.json et 09_pieces.csv.

La règle d'arrêt passe avant tout : s'il y a trop peu de pores, le test n'est pas calculé.
"""
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from skimage.filters import threshold_otsu
from statsmodels.stats.multitest import multipletests

from analyser_partie_a import arrondir
from analyser_partie_b import correlation_de_rang
from regles import charger, juger
from statistiques import intervalle, tirer
from telecharger import DONNEES
from tomographie import repetes
from verifier_commandes import RESULTATS

ECLAT_SUSPECT = 6  # le bruit seul dépasse rarement 4 à 5 fois son écart type
VOXEL_MM3 = (charger()["tomographie"]["voxel_um"] / 1000) ** 3
HISTOGRAMMES = DONNEES / "tomographie" / "OverhangX16_ImageHistograms.xlsx"
LOTS = {"hauteur": "C1", "couches_mesurees": "C2"}  # couches 51 à 250, puis 201 à 225


def pics_du_nist(fichier: Path = HISTOGRAMMES) -> pd.DataFrame:
    """Gris de l'air et du métal d'après le tableau du NIST, pour contrôler notre lecture des volumes.

    Un fichier Excel est une archive de fichiers XML : une feuille par pièce, colonne A le gris, colonne B le nombre de voxels.
    """
    lignes = []
    with zipfile.ZipFile(fichier) as z:
        adresses = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        for feuille in ET.fromstring(z.read("xl/workbook.xml")).findall(".//{*}sheet"):
            if not (nom := re.fullmatch(r"Part(\d)_(\d)", feuille.get("name"))):
                continue
            identifiant = next(v for k, v in feuille.attrib.items() if k.endswith("}id"))
            page = ET.fromstring(z.read("xl/" + adresses[identifiant]))
            h = np.array([[float(c.find("{*}v").text) for c in rang] for rang in page.findall(".//{*}row")])
            sombre = h[:, 0] <= threshold_otsu(hist=(h[:, 1], h[:, 0]))
            air, metal = (h[cote][np.argmax(h[cote, 1]), 0] for cote in (sombre, ~sombre))
            lignes.append({"piece": 4 * (int(nom[1]) - 1) + int(nom[2]), "air": air, "metal": metal, "largeur_case": float(np.diff(h[:2, 0])[0])})
    return pd.DataFrame(lignes).set_index("piece").sort_index()


def compter(pores: pd.DataFrame, pieces: pd.DataFrame, lot: str) -> pd.DataFrame:
    """Une ligne par pièce : nombre de pores et pores par mm³ dans chaque zone."""
    t = pd.DataFrame(index=pieces["piece"])
    for zone in ("surplomb_45", "temoin_45"):
        n = pores[pores[f"zone_{lot}"] == zone].groupby("piece").size()
        t[f"pores_{zone}"] = n.reindex(t.index, fill_value=0)
        t[f"densite_{zone}"] = t[f"pores_{zone}"] / pieces.set_index("piece")[f"volume_{zone}_{lot}_mm3"]
    return t


def assez_de_pores(t: pd.DataFrame, regles: dict) -> tuple[bool, int]:
    """Il faut au moins 12 pièces avec au moins 5 pores chacune, dans les deux zones réunies."""
    pieces = int((t["pores_surplomb_45"] + t["pores_temoin_45"] >= regles["pores_min_par_piece"]).sum())
    return pieces >= regles["pieces_min"], pieces


def mesurer_c1(t: pd.DataFrame, regles: dict) -> dict:
    """Test apparié : pores par mm³ sous le surplomb, contre la paroi témoin de la même pièce."""
    d = (t["densite_surplomb_45"] - t["densite_temoin_45"]).to_numpy()
    tirages = d[tirer(len(d), regles["tirages_bootstrap"], np.random.default_rng(regles["graine"]))]
    bornes = intervalle(np.array([correlation_de_rang(x) if x.any() else 0.0 for x in tirages]), regles["confiance"])
    return {"effet": correlation_de_rang(d), "intervalle": list(bornes), "p": float(stats.wilcoxon(d).pvalue), "pieces_en_hausse": int((d > 0).sum())}


def mesurer_c2(t: pd.DataFrame, ecart_bain: pd.Series, regles: dict) -> dict:
    """Corrélation de rang entre l'écart de surface du bain et les pores par mm³ du surplomb."""
    x, y = ecart_bain.reindex(t.index).to_numpy(), t["densite_surplomb_45"].to_numpy()
    r = stats.spearmanr(x, y)
    tirages = tirer(len(x), regles["tirages_bootstrap"], np.random.default_rng(regles["graine"]))
    valeurs = [stats.spearmanr(x[i], y[i]).statistic for i in tirages if len(set(y[i])) > 1 and len(set(x[i])) > 1]
    return {"effet": float(r.statistic), "intervalle": list(intervalle(np.array(valeurs), regles["confiance"])), "p": float(r.pvalue)}


def par_profondeur(pores: pd.DataFrame) -> dict:
    """Pores rangés selon leur profondeur sous la forme prévue, avec la part qui ressemble à un défaut du scanner.

    Un défaut du scanner a, juste à côté, un gris bien plus clair que le métal : à plus de ECLAT_SUSPECT fois le bruit.
    """
    tranches = pd.cut(pores["sous_la_forme_um"], [-np.inf, 0, 60, 500, np.inf], right=False,
                      labels=["dans_une_bavure", "0_a_60_um", "60_a_500_um", "plus_de_500_um"])
    return {nom: {"pores": len(g), "avec_un_eclat_suspect": int((g["eclat"] > ECLAT_SUSPECT).sum())}
            for nom, g in pores.groupby(tranches, observed=False)}


def decrire(pores: pd.DataFrame, pieces: pd.DataFrame) -> dict:
    """Où sont les pores, et combien de métal dépasse de la forme prévue. Aucune comparaison testée ici."""
    p = pieces.set_index("piece")
    d = {"bavures_mediane_um": {s: {"mediane": float(p[f"bavure_{s}_mediane_um"].median()), "min": float(p[f"bavure_{s}_mediane_um"].min()),
                                    "max": float(p[f"bavure_{s}_mediane_um"].max())} for s in ("temoin_45", "surplomb_45", "plafond_cylindre")},
         "candidats_par_profondeur": par_profondeur(pores)}
    dans = pores[pores["zone_hauteur"] == "surplomb_45"]
    d["pores_du_surplomb_45"] = {"pores": len(dans), "a_plus_de_60_um_sous_la_forme_prevue": int((dans["sous_la_forme_um"] >= 60).sum()),
                                 "voxels_max": int(dans["voxels"].max()), "voxels_median": float(dans["voxels"].median()),
                                 "hauteur_mm_q10_q90": np.percentile(dans["z_mm"], [10, 90]).tolist()}
    # Les candidats du surplomb reviennent à certaines hauteurs, dans beaucoup de pièces : exemple du plus gros paquet.
    paquet = pores[(pores["bloc"] == "surplomb_45") & pores["z_mm"].between(2.7, 2.8) & (pores["sous_la_forme_um"].abs() < 150)]
    d["paquet_entre_2_7_et_2_8_mm"] = {"candidats": len(paquet), "pieces": int(paquet["piece"].nunique())}
    d["seuil_en_ecarts_types_du_bruit_min"] = float(((p["gris_metal"] - p["seuil"]) / p["bruit_metal"]).min())
    for zone in ("plafond_cylindre", "paroi_cylindre"):
        dans = pores[pores["zone_plafond"] == zone]
        n = dans.groupby("piece").size().reindex(p.index, fill_value=0)
        vide = dans.groupby("piece")["voxels"].sum().reindex(p.index, fill_value=0) * VOXEL_MM3
        volume = p[f"volume_{zone}_plafond_mm3"]
        d[zone] = {"pores": int(n.sum()), "pores_par_piece_min_max": [int(n.min()), int(n.max())], "densite_mediane_mm3": float((n / volume).median()),
                   "part_de_vide_mediane_pct": float((100 * vide / volume).median())}
    return d


def main() -> None:
    regles = charger()
    t = regles["tomographie"]
    pieces, pores = pd.read_csv(RESULTATS / "09_recalage.csv"), pd.read_csv(RESULTATS / "09_pores.csv", keep_default_na=False)
    pores["pieces_au_meme_endroit"] = repetes(pores, t["artefact_distance_um"] / 1000)
    nist = pics_du_nist().join(pieces.set_index("piece")[["gris_air", "gris_metal"]])
    ecarts = pd.concat([(nist["gris_air"] - nist["air"]).abs(), (nist["gris_metal"] - nist["metal"]).abs()]) / pd.concat([nist["largeur_case"]] * 2)
    faux = pores["pieces_au_meme_endroit"] >= t["artefact_pieces_min"]
    gardes = pores[~faux]
    prevus = gardes[gardes["bloc"] == "surplomb_45"]
    resultat = {"ecart_max_aux_histogrammes_du_nist_en_cases": float(ecarts.max()), "pores_trouves": pores.groupby("bloc").size().to_dict(), "faux_pores_ecartes": int(faux.sum()), "tests": {}}
    par_piece, faits = [], {}
    for lot, nom in LOTS.items():
        c = compter(prevus, pieces, lot)
        assez, nombre = assez_de_pores(c, t)
        r = {"pieces_avec_assez_de_pores": nombre, "pieces_demandees": t["pieces_min"], "fait": assez,
             "pores_surplomb": int(c["pores_surplomb_45"].sum()), "pores_temoin": int(c["pores_temoin_45"].sum()),
             "densite_mediane_surplomb": float(c["densite_surplomb_45"].median()), "densite_mediane_temoin": float(c["densite_temoin_45"].median())}
        if assez:
            if nom == "C1":
                r |= mesurer_c1(c, regles)
            else:
                bain = pd.read_csv(RESULTATS / "08_pieces.csv").pivot(index="piece", columns="zone", values="surface")
                r |= mesurer_c2(c, bain["surplomb_45"] - bain["temoin_45"], regles)
            faits[nom] = r
        else:
            r["conclusion"] = "test non fait : trop peu de pores"
        resultat["tests"][nom] = r
        par_piece.append(c.add_suffix(f"_{lot}"))
    if faits:
        for r, p in zip(faits.values(), multipletests([x.pop("p") for x in faits.values()], method="holm")[1]):
            r["p_holm"] = float(p)
            r["conclusion"] = juger(r["effet"], *r["intervalle"], r["p_holm"], t["seuil_effet"], regles["alpha"])
    resultat["description"] = decrire(gardes, pieces)
    pd.concat(par_piece, axis=1).round(3).to_csv(RESULTATS / "09_pieces.csv", lineterminator="\n")
    texte = json.dumps(arrondir(resultat), indent=2, ensure_ascii=False)
    (RESULTATS / "09_tomographie.json").write_text(texte + "\n", encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    main()
