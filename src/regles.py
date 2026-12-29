"""Lit les règles fixées à l'avance et traduit un résultat en conclusion."""
from pathlib import Path

import yaml

FICHIER = Path(__file__).resolve().parent.parent / "config" / "regles.yaml"

NET = "effet net"
FAIBLE = "effet réel mais faible"
NEGLIGEABLE = "pas d'effet important"
INCONNU = "pas de conclusion"


def charger(fichier: Path = FICHIER) -> dict:
    return yaml.safe_load(fichier.read_text(encoding="utf-8"))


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
