"""Version 2 : le programme du test est vérifié sur des couches inventées, avant de voir les vraies."""
import json
from functools import lru_cache

import numpy as np
import pandas as pd
import pytest

from confirmer_surplomb import QUESTIONS, etudier, fragile, verdict
from lpbf_monitoring.geometry import bord_45
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import FAIBLE, INCONNU, NEGLIGEABLE, NET, juger
from telecharger import JEUX
from verifier_commandes import RESULTATS
from verifier_partie_b import archive_des_commandes

REGLES = charger() | {"tirages_bootstrap": 500}
V2 = REGLES["version_2"]


@lru_cache
def positions_inventees(couches: tuple[int, ...]) -> pd.DataFrame:
    """16 pièces parcourues en aller-retour, une image tous les 0,08 mm."""
    blocs = []
    for couche in couches:
        for ligne, x in enumerate(np.arange(3.05, 9, 0.093)):
            haut = float(bord_45(couche)) if x > 6 else 5.0
            y = np.arange(0.04, haut, 0.08)
            y = y[::-1] if ligne % 2 else y
            blocs.append(np.column_stack([np.full(len(y), couche), np.full(len(y), ligne), np.arange(len(y)) + 1, np.full(len(y), x), y, np.full(len(y), haut)]))
    une_piece = pd.DataFrame(np.vstack(blocs), columns=["couche", "ligne", "rang", "x_mm", "y_mm", "haut"]).astype({"couche": int, "ligne": int, "rang": int})
    return pd.concat([une_piece.assign(piece=p, ligne=100 * p + une_piece["ligne"]) for p in range(1, 17)], ignore_index=True)


def lot_invente(debut: float, fin: float, couches=range(77, 101, 2), bruit: float = 0.05) -> pd.DataFrame:
    """Bord haut 5 % plus grand partout, plus l'effet du surplomb en début ou en fin de ligne."""
    t = positions_inventees(tuple(couches))
    surface = (250 + 5 * t["piece"]) * np.where(t["y_mm"] > t["haut"] / 2, 1.05, 1.0) * (1 + bruit * np.random.default_rng(7).normal(size=len(t)))
    commence_en_haut = t["ligne"] % 100 % 2 == 1
    pres_du_surplomb = (t["x_mm"] > 6) & (t["haut"] - t["y_mm"] < 0.5)
    surface = surface * np.where(pres_du_surplomb, 1 + np.where(commence_en_haut, debut, fin), 1.0)
    return t.assign(surface_px=surface, intensite=surface / 50, surface_px_60=1.2 * surface, surface_px_100=0.8 * surface)


def test_effet_connu_retrouve():
    r = etudier(lot_invente(debut=0.15, fin=0.0), REGLES)
    assert r["verdict"] == "confirmé" and not r["fragile"]
    assert r["tests"]["debut"]["points"] == pytest.approx(105 * 0.15, abs=1)
    assert r["tests"]["debut_moins_fin"]["points"] == pytest.approx(105 * 0.15, abs=1)
    assert r["tests"]["fin"]["conclusion"] == NEGLIGEABLE


def test_sans_surplomb_rien_n_est_confirme():
    r = etudier(lot_invente(debut=0.0, fin=0.0), REGLES)
    assert r["verdict"] == "non retrouvé" and r["fragile"]


def test_meme_effet_aux_deux_bouts():
    r = etudier(lot_invente(debut=0.15, fin=0.15), REGLES)
    assert r["verdict"] == "confirmé en partie"
    assert r["tests"]["fin"]["conclusion"] == NET


def test_trop_peu_de_couches():
    r = etudier(lot_invente(debut=0.15, fin=0.0, couches=range(77, 77 + 2 * (V2["couches_min"] - 1), 2)), REGLES)
    assert r["verdict"] == "pas de conclusion" and "tests" not in r


@pytest.mark.parametrize("debut, points, difference, attendu", [
    (NET, 12, NET, "confirmé"),
    (NET, 12, FAIBLE, "confirmé en partie"),
    (NET, 12, INCONNU, "confirmé en partie"),
    (NET, -12, NET, "non retrouvé"),       # un effet net, mais dans l'autre sens
    (FAIBLE, 3, NET, "non retrouvé"),
    (NEGLIGEABLE, 1, INCONNU, "non retrouvé"),
    (INCONNU, 6, NET, "pas de conclusion"),
])
def test_verdict(debut, points, difference, attendu):
    tests = {q: {"conclusion": NEGLIGEABLE, "points": 1} for q in QUESTIONS}
    tests |= {"debut": {"conclusion": debut, "points": points}, "debut_moins_fin": {"conclusion": difference, "points": 8}}
    assert verdict(tests) == attendu


def test_un_seul_controle_suffit_pour_dire_fragile():
    assert fragile({"a": {"debut": {"points": 12}}, "b": {"debut": {"points": 4.9}}}, 5)
    assert not fragile({"a": {"debut": {"points": 12}}, "b": {"debut": {"points": 5}}}, 5)


def test_regles_de_la_version_2():
    debut, fin = V2["couches"]
    assert set(range(debut, fin + 1)).isdisjoint(range(REGLES["partie_b"]["couches"][0], REGLES["partie_b"]["couches"][1] + 1))
    # Les deux bords ne doivent pas se mélanger, même sur la ligne la plus courte.
    assert V2["distance_mm"][1] < float(bord_45(debut)) / 2
    assert V2["couches_min"] <= sum(c % 2 for c in range(debut, fin + 1)) == 12
    assert all(f"{debut:03d}-" in nom and f"{fin}.zip" in nom for nom in JEUX["confirmation"][1])


def test_les_premieres_couches_ne_donnent_pas_de_verdict():
    r = json.loads((RESULTATS / "12_decouverte.json").read_text(encoding="utf-8"))
    assert "verdict" not in r and r["images_min"] >= V2["images_min"]
    for tests in (r["tests"], r["intensite"], *r["controles"].values()):
        for x in tests.values():
            assert x["conclusion"] == juger(x["points"], *x["intervalle"], x["p_holm"], V2["seuil_points"], REGLES["alpha"])


def test_resultat_publie():
    """Le verdict publié est bien celui des règles, sur les couches prévues et pour les 16 pièces."""
    r = json.loads((RESULTATS / "12_confirmation.json").read_text(encoding="utf-8"))
    assert set(r["couches"]) <= set(range(77, 100, 2)) and len(r["couches"]) >= V2["couches_min"]
    assert r["images_min"] >= V2["images_min"]
    assert r["verdict"] == verdict(r["tests"]) == "confirmé"
    assert r["fragile"] == fragile(r["controles"], V2["seuil_points"])
    for tests in (r["tests"], r["intensite"], *r["controles"].values()):
        for x in tests.values():
            assert x["pieces"] == 16
            assert x["conclusion"] == juger(x["points"], *x["intervalle"], x["p_holm"], V2["seuil_points"], REGLES["alpha"])


def test_archive_des_commandes(tmp_path):
    for lot, nom in (("partie_b", "XYPT_L201-225.zip"), ("confirmation", "XYPT_L076-100.zip")):
        (tmp_path / lot).mkdir()
        (tmp_path / lot / nom).touch()
    assert [archive_des_commandes(c, tmp_path).stem for c in (76, 100, 201)] == ["XYPT_L076-100", "XYPT_L076-100", "XYPT_L201-225"]
    with pytest.raises(FileNotFoundError):
        archive_des_commandes(150, tmp_path)
