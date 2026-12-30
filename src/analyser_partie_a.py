"""Partie A : la puissance adaptée rend-elle le bain plus régulier ? (tests A1, A2 et prédiction A3)

Usage : python src/analyser_partie_a.py   (après src/mesurer_bain.py)
Écrit docs/resultats/06_partie_a.json et docs/resultats/06_correlations_par_plot.csv.
"""
import json

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.model_selection import GroupKFold
from statsmodels.stats.multitest import multipletests

from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import baisse_pct, compter, delta_cliff, intervalle, juger, p_bootstrap, pente_meme_endroit, tirer
from mesurer_bain import IMAGES, a_garder
from verifier_commandes import RESULTATS, reglages

REFERENCES = [1, 12, 23, 34, 45]
VOISINS = [p + 1 for p in REFERENCES]  # colonne R = 0,09 mm, juste à côté des références


def tableau(images: pd.DataFrame, colonne: str) -> pd.DataFrame:
    """Une ligne par plot, une colonne par endroit du trajet."""
    return images.pivot(index="plot", columns="image", values=colonne).astype(float)


def dispersion(surface: pd.DataFrame) -> pd.Series:
    """Écart type divisé par la moyenne, en %, pour chaque plot."""
    return 100 * surface.std(axis=1) / surface.mean(axis=1)


def regularite(surface: pd.DataFrame, regles: dict) -> dict:
    """A1 : dispersion des 5 références contre celle des 50 plots adaptés."""
    d = dispersion(surface)
    ref, adapte = d.loc[REFERENCES].to_numpy(), d.drop(REFERENCES).to_numpy()
    hasard = np.random.default_rng(regles["graine"])
    n = regles["tirages_bootstrap"]
    tirages = baisse_pct(ref[tirer(len(ref), n, hasard)], adapte[tirer(len(adapte), n, hasard)], axis=1)
    bas, haut = intervalle(tirages, regles["confiance"])
    ecart_type = surface.std(axis=1)
    return {
        "dispersion_mediane_references_pct": float(np.median(ref)), "dispersion_mediane_adaptes_pct": float(np.median(adapte)),
        "references_pct": ref.tolist(), "adaptes_min_max_pct": [float(adapte.min()), float(adapte.max())],
        "baisse_pct": float(baisse_pct(ref, adapte)), "intervalle": [bas, haut],
        "delta_cliff": delta_cliff(ref, adapte),
        "p": float(stats.mannwhitneyu(ref, adapte, alternative="two-sided").pvalue),
        "ecart_type_median_px": [float(ecart_type.loc[REFERENCES].median()), float(ecart_type.drop(REFERENCES).median())],
        "surface_moyenne_px": [float(surface.loc[REFERENCES].mean(axis=1).median()),
                               float(surface.drop(REFERENCES).mean(axis=1).median())]}


def effet_puissance(surface: pd.DataFrame, puissance: pd.DataFrame, regles: dict) -> dict:
    """A2 : surface gagnée pour 10 W de plus, au même endroit du trajet."""
    y, x = surface.to_numpy(), puissance.to_numpy()
    pente = float(pente_meme_endroit(y, x)[0])
    hasard = np.random.default_rng(regles["graine"])
    poids = compter(tirer(len(y), regles["tirages_bootstrap"], hasard), len(y))
    moyennes = poids @ y.mean(1) / poids.sum(1)
    tirages = 1000 * pente_meme_endroit(y, x, poids) / moyennes
    bas, haut = intervalle(tirages, regles["confiance"])
    reste = x - x.mean(1, keepdims=True)
    reste = reste - reste.mean(0)
    return {"plots": len(y), "pente_px_par_w": pente, "effet_10w_pct": 1000 * pente / float(y.mean()),
            "intervalle": [bas, haut], "p": p_bootstrap(tirages),
            "variation_puissance_utilisee_w": float(reste.std())}


def correlations(surface: pd.DataFrame, puissance: pd.DataFrame) -> pd.DataFrame:
    """Corrélations simples à l'intérieur de chaque plot adapté, sans tenir compte de l'endroit."""
    lignes = []
    for plot in surface.index.difference(REFERENCES):
        s, p = surface.loc[plot], puissance.loc[plot]
        lignes.append({"plot": plot, "r_mm": reglages(plot)[0], "t_ms_annonce": reglages(plot)[1],
                       "pearson": stats.pearsonr(p, s).statistic, "spearman": stats.spearmanr(p, s).statistic})
    return pd.DataFrame(lignes)


def prediction(surface: pd.DataFrame, puissance: pd.DataFrame, regles: dict) -> dict:
    """A3 : erreur moyenne sur des plots jamais vus, sans puis avec la puissance."""
    y, x = surface.to_numpy(), puissance.to_numpy()
    parties = GroupKFold(n_splits=regles["partie_a"]["parties_validation"], shuffle=True, random_state=regles["graine"])
    sans, avec = np.zeros(len(y)), np.zeros(len(y))
    for appris, cache in parties.split(y, groups=surface.index):
        endroit_y, endroit_x = y[appris].mean(0), x[appris].mean(0)
        ex, ey = x[appris] - endroit_x, y[appris] - endroit_y
        pente = (ex * ey).sum() / (ex**2).sum()
        sans[cache] = np.abs(y[cache] - endroit_y).mean(1)
        avec[cache] = np.abs(y[cache] - endroit_y - pente * (x[cache] - endroit_x)).mean(1)
    return {"plots": len(y), "erreur_sans_puissance_px": float(sans.mean()), "erreur_avec_puissance_px": float(avec.mean()),
            "gain_pct": float(100 * (1 - avec.mean() / sans.mean())), "plots_mieux_predits": int((avec < sans).sum())}


def article(images: pd.DataFrame) -> dict:
    """Écart type de la surface, références et plot 37 (réglage retenu par l'article), selon les images gardées."""
    choix = {"toutes_les_images": images, "bain_visible": images[images["surface_px"] > 0],
             "remplissage": images[images["type"] == "remplissage"], "remplissage_garde": images[a_garder(images, 1)]}
    resultat = {}
    for nom, table in choix.items():
        g = table.groupby("plot")["surface_px"]
        e, relatif = g.std(), 100 * g.std() / g.mean()
        resultat[nom] = {"references_px": e.loc[REFERENCES].round(1).tolist(),
                         "references_moyenne_px": round(float(e.loc[REFERENCES].mean()), 1),
                         "plot_37_px": round(float(e.loc[37]), 1), "rang_plot_37": int(e.rank().loc[37]),
                         "dispersion_references_pct": round(float(relatif.loc[REFERENCES].median()), 1),
                         "dispersion_plot_37_pct": round(float(relatif.loc[37]), 1),
                         "rang_dispersion_plot_37": int(relatif.rank().loc[37])}
    return resultat


def par_rayon(surface: pd.DataFrame, puissance_commandee: pd.DataFrame) -> list[dict]:
    """Description par colonne de la plaque (R) : médiane des 5 plots de chaque colonne."""
    table = pd.DataFrame({"r_mm": [reglages(p)[0] for p in surface.index], "dispersion_pct": dispersion(surface),
                          "ecart_type_px": surface.std(axis=1), "surface_px": surface.mean(axis=1),
                          "puissance_ecart_type_w": puissance_commandee.std(axis=1)})
    return table.groupby("r_mm").median().round(2).reset_index().to_dict("records")


def arrondir(objet, chiffres: int = 4):
    if isinstance(objet, dict):
        return {k: arrondir(v, chiffres) for k, v in objet.items()}
    if isinstance(objet, list):
        return [arrondir(v, chiffres) for v in objet]
    return round(objet, chiffres) if isinstance(objet, float) else objet


def main() -> None:
    regles = charger()
    images = pd.read_parquet(IMAGES)
    bain, a = regles["bain"], regles["partie_a"]
    garde = images[a_garder(images, bain["images_ignorees_au_debut"])]
    tard = images[a_garder(images, bain["images_ignorees_controle"])]
    s, p = tableau(garde, "surface_px"), tableau(garde, "puissance_mesuree_w")
    s4, p4 = tableau(tard, "surface_px"), tableau(tard, "puissance_mesuree_w")
    adaptes = s.index.difference(REFERENCES)

    a1, a2 = regularite(s, regles), effet_puissance(s.loc[adaptes], p.loc[adaptes], regles)
    # Holm : la plus petite p-value est multipliée par 2, l'autre par 1.
    corrigees = multipletests([a1["p"], a2["p"]], method="holm")[1]
    a1["p_holm"], a2["p_holm"] = float(corrigees[0]), float(corrigees[1])
    a1["conclusion"] = juger(a1["baisse_pct"], *a1["intervalle"], a1["p_holm"], a["seuil_regularite_pct"], regles["alpha"])
    a2["conclusion"] = juger(a2["effet_10w_pct"], *a2["intervalle"], a2["p_holm"], a["seuil_effet_10w_pct"], regles["alpha"])

    d = dispersion(s)
    par_plot = correlations(s, p)
    a3 = prediction(s.loc[adaptes], p.loc[adaptes], regles)
    a3["puissance_utile"] = a3["gain_pct"] >= a["seuil_gain_prediction_pct"]
    seuils = {f"surface_px_{x}": tableau(garde, f"surface_px_{x}") for x in bain["seuils_de_controle"]}
    resultat = {
        "A1_regularite": a1,
        "A1_controles": {
            "sans_4_premieres_images": regularite(s4, regles),
            **{nom: regularite(t, regles) for nom, t in seuils.items()},
            "colonne_voisine": {"references_pct": d.loc[REFERENCES].tolist(), "voisins_pct": d.loc[VOISINS].tolist(),
                                "paires_ou_le_voisin_est_plus_regulier": int((d.loc[VOISINS].to_numpy() < d.loc[REFERENCES].to_numpy()).sum())}},
        "A2_effet_puissance": a2,
        "A2_controles": {
            "avec_les_references": effet_puissance(s, p, regles),
            "puissance_commandee": effet_puissance(s.loc[adaptes], tableau(garde, "puissance_w").loc[adaptes], regles),
            "sans_4_premieres_images": effet_puissance(s4.loc[adaptes], p4.loc[adaptes], regles),
            **{nom: effet_puissance(t.loc[adaptes], p.loc[adaptes], regles) for nom, t in seuils.items()}},
        "correlations_simples": {
            nom: {m: {"mediane": float(c[m].median()), "min": float(c[m].min()), "max": float(c[m].max()),
                      "plots_negatifs": int((c[m] < 0).sum())} for m in ("pearson", "spearman")}
            for nom, c in (("toutes", par_plot), ("sans_4_premieres_images", correlations(s4, p4)))},
        "A3_prediction": a3,
        "A3_controles": {"avec_les_references": prediction(s, p, regles),
                         "sans_4_premieres_images": prediction(s4.loc[adaptes], p4.loc[adaptes], regles)},
        "par_rayon": par_rayon(s, tableau(garde, "puissance_w")),
        "comparaison_article": article(images)}
    par_plot.round(4).to_csv(RESULTATS / "06_correlations_par_plot.csv", index=False, lineterminator="\n")
    texte = json.dumps(arrondir(resultat), indent=2, ensure_ascii=False)
    (RESULTATS / "06_partie_a.json").write_text(texte + "\n", encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    main()
