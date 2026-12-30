"""Calculs statistiques et conclusions : l'observation est toujours un plot ou une pièce, jamais une image."""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

SURPLOMBS = {"surplomb_45": "temoin_45", "cylindre": "temoin_cylindre"}  # chaque surplomb et sa paroi témoin
INDICATEURS = ["surface", "intensite", "dispersion"]
COUCHES_MIN_CARTE = 5  # en dessous, un écart type ne veut presque rien dire : pas de limites

# Les quatre conclusions possibles, avec les mots du cahier des charges.
NET = "effet net"
FAIBLE = "effet réel mais faible"
NEGLIGEABLE = "pas d'effet important"
INCONNU = "pas de conclusion"


def intervalle(tirages: np.ndarray, confiance: float) -> tuple[float, float]:
    """Bornes qui contiennent la part voulue des tirages bootstrap."""
    marge = 100 * (1 - confiance) / 2
    bas, haut = np.percentile(tirages, [marge, 100 - marge])
    return float(bas), float(haut)


def p_bootstrap(tirages: np.ndarray) -> float:
    """Double de la part des tirages où l'effet change de signe. Jamais zéro : on compte un tirage de plus."""
    rares = min((tirages <= 0).sum(), (tirages >= 0).sum())
    return min(1.0, 2 * (float(rares) + 1) / (len(tirages) + 1))


def delta_cliff(a: np.ndarray, b: np.ndarray) -> float:
    """Part des paires où a > b, moins la part où a < b. Vaut 1 si tout a dépasse tout b, 0 si mélangés."""
    return float(np.sign(np.subtract.outer(a, b)).mean())


def tirer(nombre: int, tirages: int, hasard: np.random.Generator) -> np.ndarray:
    """Numéros des observations tirées au sort avec remise : une ligne par tirage."""
    return hasard.integers(0, nombre, (tirages, nombre))


def baisse_pct(reference: np.ndarray, autre: np.ndarray, axis=None) -> np.ndarray:
    """Baisse de la médiane, en % de la médiane de référence. Positif = plus petit que la référence."""
    return 100 * (1 - np.median(autre, axis=axis) / np.median(reference, axis=axis))


def pente_meme_endroit(y: np.ndarray, x: np.ndarray, poids: np.ndarray | None = None) -> np.ndarray:
    """Pente de y selon x, en comparant les plots au même endroit du trajet.

    y et x : une ligne par plot, une colonne par endroit. On retire la moyenne de chaque plot,
    puis celle de chaque endroit. poids : nombre de fois où chaque plot est tiré, une ligne par tirage.
    """
    y = y - y.mean(1, keepdims=True)
    x = x - x.mean(1, keepdims=True)
    if poids is None:
        poids = np.ones((1, len(y)))
    n = poids.sum(1)
    xy, xx = x @ y.T, x @ x.T
    # Retirer la moyenne pondérée de chaque endroit revient à cette soustraction, sans refaire les tableaux.
    haut = poids @ np.diag(xy) - np.einsum("bi,ij,bj->b", poids, xy, poids, optimize=True) / n
    bas = poids @ np.diag(xx) - np.einsum("bi,ij,bj->b", poids, xx, poids, optimize=True) / n
    return haut / bas


def compter(tirages: np.ndarray, nombre: int) -> np.ndarray:
    """Transforme des numéros tirés en nombre de fois où chaque observation sort."""
    decalage = np.arange(len(tirages))[:, None] * nombre
    return np.bincount((tirages + decalage).ravel(), minlength=len(tirages) * nombre).reshape(len(tirages), nombre).astype(float)


def juger(effet: float, bas: float, haut: float, p_corrigee: float, seuil: float, alpha: float = 0.05) -> str:
    """Conclusion d'un test, avec les mots du cahier des charges.

    effet, bas, haut : effet mesuré et bornes de son intervalle, dans la même unité que le seuil.
    p_corrigee : p-value après correction de Holm.
    """
    if not bas <= effet <= haut:
        raise ValueError("l'effet doit être dans son intervalle")
    if p_corrigee < alpha and (bas > 0 or haut < 0):
        return NET if abs(effet) >= seuil else FAIBLE
    # Pas d'effet prouvé : l'intervalle permet-il au moins d'exclure un effet important ?
    return NEGLIGEABLE if -seuil < bas and haut < seuil else INCONNU


def correlation_de_rang(differences: np.ndarray) -> float:
    """Taille d'effet du test de Wilcoxon apparié : 1 si toutes les pièces vont dans le même sens, 0 si c'est partagé."""
    d = differences[differences != 0]
    rangs = stats.rankdata(np.abs(d))
    return float((rangs[d > 0].sum() - rangs[d < 0].sum()) / rangs.sum())


def comparer(valeurs: pd.DataFrame, surplomb: str, indicateur: str, regles: dict) -> dict:
    """Surplomb contre paroi témoin de la même pièce : une différence par pièce."""
    v = valeurs[indicateur].unstack()
    s, t = v[surplomb].to_numpy(), v[SURPLOMBS[surplomb]].to_numpy()
    ecarts = 100 * (s - t) / t
    hasard = np.random.default_rng(regles["graine"])
    tirages = np.median(ecarts[tirer(len(ecarts), regles["tirages_bootstrap"], hasard)], axis=1)
    bas, haut = intervalle(tirages, regles["confiance"])
    return {"surplomb": float(np.median(s)), "temoin": float(np.median(t)), "ecart_pct": float(np.median(ecarts)),
            "intervalle": [bas, haut], "pieces_en_hausse": int((ecarts > 0).sum()), "pieces": len(ecarts),
            "correlation_de_rang": correlation_de_rang(s - t), "p": float(stats.wilcoxon(s, t).pvalue)}


def assez_d_images(valeurs: pd.DataFrame, minimum: int) -> list[str]:
    """Surplombs qui ont assez d'images dans toutes les pièces, comme leur paroi témoin."""
    n = valeurs["images"].unstack(fill_value=0)
    return [s for s, t in SURPLOMBS.items() if {s, t} <= set(n.columns) and n[[s, t]].to_numpy().min() >= minimum]


def comparer_tout(valeurs: pd.DataFrame, regles: dict) -> dict:
    """Toutes les comparaisons possibles (6 si les deux surplombs sont là), corrigées ensemble avec Holm."""
    zones = set(valeurs.index.get_level_values(1))
    r = {s: {i: comparer(valeurs, s, i, regles) for i in INDICATEURS} for s, t in SURPLOMBS.items() if {s, t} <= zones}
    if not r:
        return {}
    tests = [(i, r[s][i]) for s in r for i in INDICATEURS]
    corrigees = multipletests([x.pop("p") for _, x in tests], method="holm")[1]
    for (i, x), p in zip(tests, corrigees):
        x["p_holm"] = float(p)
        x["conclusion"] = juger(x["ecart_pct"], *x["intervalle"], x["p_holm"], regles["partie_b"][f"seuil_{i}_pct"], regles["alpha"])
    return r


def carte_de_controle(table: pd.DataFrame, zone: np.ndarray, k: float) -> pd.DataFrame:
    """Moyenne de chaque couche, comparée aux limites de la paroi témoin de la même pièce et du même sens de lignes."""
    moyennes = table[zone != ""].groupby(["piece", "couche", zone[zone != ""]])["surface_px"].mean().unstack()
    moyennes["sens"] = np.where(moyennes.index.get_level_values("couche") % 2 == 1, "impair", "pair")
    morceaux = []
    for surplomb, temoin in SURPLOMBS.items():
        if not {surplomb, temoin} <= set(moyennes.columns):
            continue
        g = moyennes.groupby(["piece", "sens"])[temoin]
        centre, ecart = g.transform("mean"), g.transform("std").where(g.transform("count") >= COUCHES_MIN_CARTE)
        morceaux.append(pd.DataFrame({"zone": surplomb, "sens": moyennes["sens"], "surplomb_px": moyennes[surplomb],
                                      "temoin_px": moyennes[temoin], "bas": centre - k * ecart, "haut": centre + k * ecart}))
    if not morceaux:
        return pd.DataFrame()
    c = pd.concat(morceaux).reset_index()
    c["hors_limites"] = (c["surplomb_px"] > c["haut"]) | (c["surplomb_px"] < c["bas"])
    c["temoin_hors_limites"] = (c["temoin_px"] > c["haut"]) | (c["temoin_px"] < c["bas"])
    return c
