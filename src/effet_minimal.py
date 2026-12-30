"""Quel effet peut-on espérer voir avec 16 pièces, ou avec 5 plots contre 50 ?

On invente des milliers d'expériences avec un effet connu, et on compte combien
de fois le test le trouve. Aucune donnée réelle n'est utilisée.

Usage : python src/effet_minimal.py
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

from lpbf_monitoring.io import charger

SORTIE = Path(__file__).resolve().parent.parent / "docs" / "resultats" / "04_effet_minimal.json"
EXPERIENCES = 4000
CHANCE_VOULUE = 0.80
EFFETS = np.round(np.arange(0.4, 2.81, 0.1), 1)  # en écarts types


def chance_apparie(effet: float, alpha: float, hasard, n: int = 16) -> float:
    """Part des expériences où Wilcoxon apparié trouve l'effet, avec n pièces."""
    differences = hasard.normal(effet, 1, (EXPERIENCES, n))
    return float(np.mean(stats.wilcoxon(differences, axis=1, method="approx").pvalue < alpha))


def chance_groupes(effet: float, alpha: float, hasard, n1: int = 5, n2: int = 50) -> float:
    """Même chose pour Mann-Whitney, deux groupes de plots différents."""
    a, b = hasard.normal(effet, 1, (EXPERIENCES, n1)), hasard.normal(0, 1, (EXPERIENCES, n2))
    return float(np.mean(stats.mannwhitneyu(a, b, axis=1, method="asymptotic").pvalue < alpha))


def plus_petit_effet(chance, alpha: float, graine: int) -> float:
    hasard = np.random.default_rng(graine)
    return next(float(e) for e in EFFETS if chance(e, alpha, hasard) >= CHANCE_VOULUE)


def correlation_minimale(n: int, alpha: float) -> float:
    """Plus petite corrélation de Spearman significative avec n pièces (approximation de Student)."""
    t = stats.t.ppf(1 - alpha / 2, n - 2)
    return float(t / np.sqrt(t**2 + n - 2))


def main() -> None:
    regles = charger()
    alpha, graine = regles["alpha"], regles["graine"]
    resultat = {
        "chance_voulue": CHANCE_VOULUE,
        "experiences_par_effet": EXPERIENCES,
        # Holm compare la plus petite p-value à alpha / nombre de tests : le cas le plus sévère.
        "partie_a_5_contre_50_alpha_sur_2": plus_petit_effet(chance_groupes, alpha / 2, graine),
        "partie_b_16_pieces_alpha": plus_petit_effet(chance_apparie, alpha, graine),
        "partie_b_16_pieces_alpha_sur_6": plus_petit_effet(chance_apparie, alpha / 6, graine),
        "tomographie_correlation_16_pieces": round(correlation_minimale(16, alpha), 2),
    }
    SORTIE.write_text(json.dumps(resultat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resultat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
