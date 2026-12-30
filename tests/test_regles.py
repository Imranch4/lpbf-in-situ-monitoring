"""Les règles sont cohérentes entre elles et la conclusion suit le tableau du cahier des charges."""
import json
from pathlib import Path

import pytest

from effet_minimal import correlation_minimale
from lpbf_monitoring.geometry import largeur_zone_45, largeur_zone_cylindre
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import FAIBLE, INCONNU, NEGLIGEABLE, NET, juger

RACINE = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("effet, bas, haut, p, attendu", [
    (12, 8, 16, 0.01, NET),
    (-12, -16, -8, 0.01, NET),            # un effet négatif compte autant
    (5, 5, 6, 0.01, NET),                 # exactement au seuil
    (2, 1, 3, 0.01, FAIBLE),
    (1, -2, 4, 0.30, NEGLIGEABLE),
    (4, -3, 11, 0.30, INCONNU),           # l'effet pourrait être important
    (12, 8, 16, 0.05, INCONNU),           # il faut p < 0,05, pas p = 0,05
    (12, -1, 16, 0.01, INCONNU),          # test et intervalle en désaccord
    (0, -5, 5, 0.90, INCONNU),            # l'intervalle touche le seuil
])
def test_juger(effet, bas, haut, p, attendu):
    assert juger(effet, bas, haut, p, seuil=5) == attendu


def test_juger_refuse_un_intervalle_impossible():
    with pytest.raises(ValueError):
        juger(20, 0, 10, 0.01, seuil=5)


def test_regles_coherentes():
    r = charger()
    b, t = r["partie_b"], r["tomographie"]
    assert min(r["bain"]["seuils_de_controle"]) < r["bain"]["seuil_gris"] < max(r["bain"]["seuils_de_controle"])
    assert b["couches_metal_max_surplomb"] < min(b["controles_couches_metal"])
    assert max(b["controles_couches_metal"]) < b["couches_metal_min_temoin"]
    assert t["pieces_min"] <= 16
    assert t["voxels_ignores_pres_surface"] * t["voxel_um"] < t["profondeur_zone_um"]


def test_largeur_des_zones():
    assert largeur_zone_45(3) == pytest.approx(0.08)
    # À la couche 201 le cylindre est presque à 45°, à la couche 225 il est presque refermé.
    assert largeur_zone_cylindre(201, 3) == pytest.approx(0.086, abs=0.001)
    assert largeur_zone_cylindre(225, 3) == pytest.approx(0.343, abs=0.001)


def test_effet_minimal_enregistre():
    resultat = json.loads((RACINE / "docs" / "resultats" / "04_effet_minimal.json").read_text(encoding="utf-8"))
    # Valeur des tables de Student à 14 degrés de liberté : 2,145.
    assert correlation_minimale(16, 0.05) == pytest.approx(2.145 / (2.145**2 + 14) ** 0.5, abs=0.001)
    assert resultat["tomographie_correlation_16_pieces"] == 0.5
    assert resultat["partie_b_16_pieces_alpha"] < resultat["partie_b_16_pieces_alpha_sur_6"]
