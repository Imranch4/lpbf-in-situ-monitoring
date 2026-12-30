"""Les calculs de la partie A, vérifiés sur des plots inventés dont on connaît la réponse."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analyser_partie_a import REFERENCES, VOISINS, dispersion, prediction, regularite
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import baisse_pct, compter, delta_cliff, intervalle, juger, p_bootstrap, pente_meme_endroit, tirer

RESULTAT = Path(__file__).resolve().parent.parent / "docs" / "resultats" / "06_partie_a.json"


def plots_inventes(nombre=30, endroits=80, pente=3.0, bruit=1.0, graine=0):
    """Surface = endroit + plot + pente × puissance. La machine baisse la puissance là où l'endroit est chaud."""
    h = np.random.default_rng(graine)
    chaleur = h.uniform(0, 100, endroits)
    puissance = 190 - 0.3 * chaleur * h.uniform(0.2, 1.8, (nombre, 1)) + h.normal(0, 1, (nombre, endroits))
    surface = 100 + chaleur + h.normal(0, 10, (nombre, 1)) + pente * (puissance - 170) + h.normal(0, bruit, (nombre, endroits))
    return surface, puissance


def test_pente_retrouvee_malgre_la_chaleur():
    surface, puissance = plots_inventes()
    assert pente_meme_endroit(surface, puissance)[0] == pytest.approx(3.0, abs=0.05)
    # Une comparaison naïve entre endroits se trompe : la chaleur cache une partie de l'effet.
    naive = np.polyfit(puissance[0], surface[0], 1)[0]
    assert abs(naive - 3.0) > 0.5


def test_poids_egaux_a_des_plots_recopies():
    """Tirer un plot deux fois donne la même pente que le recopier dans le tableau."""
    surface, puissance = plots_inventes(nombre=6)
    tirages = np.array([[0, 0, 1, 3, 5, 5], [2, 2, 2, 4, 1, 0]])
    attendu = [pente_meme_endroit(surface[t], puissance[t])[0] for t in tirages]
    assert pente_meme_endroit(surface, puissance, compter(tirages, 6)) == pytest.approx(attendu)


def test_tirages_et_comptes():
    tirages = tirer(5, 200, np.random.default_rng(0))
    comptes = compter(tirages, 5)
    assert (comptes.sum(1) == 5).all()
    assert comptes[7].tolist() == [int((tirages[7] == i).sum()) for i in range(5)]


def test_petites_fonctions():
    assert delta_cliff(np.array([3, 4]), np.array([1, 2])) == 1
    assert delta_cliff(np.array([1, 2]), np.array([1, 2])) == 0
    assert baisse_pct(np.array([20.0]), np.array([15.0])) == 25
    assert p_bootstrap(np.ones(999)) == pytest.approx(0.002)
    assert p_bootstrap(np.array([-1.0, 1.0] * 50)) == 1
    assert intervalle(np.arange(101.0), 0.95) == pytest.approx((2.5, 97.5))


def surface_inventee(dispersion_adaptes):
    """55 plots : bain plus petit chez les adaptés, dispersion choisie."""
    h = np.random.default_rng(1)
    lignes = {p: (330 + 330 * 0.17 * h.normal(size=400)) if p in REFERENCES
              else (270 + 270 * dispersion_adaptes * h.normal(size=400)) for p in range(1, 56)}
    return pd.DataFrame(lignes).T


def test_un_bain_plus_petit_n_est_pas_plus_regulier():
    regles = charger() | {"tirages_bootstrap": 500}
    egal = regularite(surface_inventee(0.17), regles)
    assert abs(egal["baisse_pct"]) < 5
    assert egal["ecart_type_median_px"][1] < egal["ecart_type_median_px"][0]  # l'écart type seul tromperait
    meilleur = regularite(surface_inventee(0.10), regles)
    assert meilleur["baisse_pct"] == pytest.approx(41, abs=5) and meilleur["delta_cliff"] == 1


def test_prediction_gagne_seulement_si_la_puissance_compte():
    regles = charger()
    for pente, utile in ((3.0, True), (0.0, False)):
        surface, puissance = plots_inventes(pente=pente, bruit=5)
        gain = prediction(pd.DataFrame(surface), pd.DataFrame(puissance), regles)["gain_pct"]
        assert (gain > 5) == utile


def test_plots_compares():
    assert not set(REFERENCES) & set(VOISINS)
    assert dispersion(pd.DataFrame([[90.0, 110.0]])).iloc[0] == pytest.approx(14.14, abs=0.01)


def test_conclusions_enregistrees():
    """Les conclusions publiées sont bien celles des règles."""
    r, regles = json.loads(RESULTAT.read_text(encoding="utf-8")), charger()
    a1, a2 = r["A1_regularite"], r["A2_effet_puissance"]
    assert a1["conclusion"] == juger(a1["baisse_pct"], *a1["intervalle"], a1["p_holm"], regles["partie_a"]["seuil_regularite_pct"])
    assert a2["conclusion"] == juger(a2["effet_10w_pct"], *a2["intervalle"], a2["p_holm"], regles["partie_a"]["seuil_effet_10w_pct"])
