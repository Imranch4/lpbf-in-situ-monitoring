"""Comparaison entre surplomb et paroi témoin, vérifiée sur des pièces inventées dont on connaît la réponse."""
import json

import numpy as np
import pandas as pd
import pytest

from expliquer_partie_b import BANDES_MM, au_debut, distances, ecart_entre_bords
from lpbf_monitoring.features import par_piece
from lpbf_monitoring.geometry import bord_45
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import INDICATEURS, SURPLOMBS, carte_de_controle, comparer_tout, correlation_de_rang, juger
from retour_du_laser import temps_de_retour
from verifier_commandes import RESULTATS

REGLES = charger() | {"tirages_bootstrap": 500}
RESULTAT = RESULTATS / "08_partie_b.json"


def pieces_inventees(effet: dict[str, float], bruit: float = 0.1, images: int = 200) -> tuple[pd.DataFrame, np.ndarray]:
    """16 pièces de taille de bain différente. effet : multiplicateur de la surface pour chaque zone."""
    h = np.random.default_rng(3)
    morceaux = []
    for piece in range(1, 17):
        base = h.uniform(250, 400)
        for zone, m in ({"temoin_45": 1.0, "temoin_cylindre": 1.0} | effet).items():
            surface = base * m * (1 + bruit * h.normal(size=images))
            morceaux.append(pd.DataFrame({"piece": piece, "zone": zone, "surface_px": surface, "intensite": surface / 50}))
    t = pd.concat(morceaux, ignore_index=True)
    return t, t["zone"].to_numpy(dtype=object)


# --- Tests prévus ---

def test_effet_connu_retrouve():
    r = comparer_tout(par_piece(*pieces_inventees({"surplomb_45": 1.10, "cylindre": 1.0})), REGLES)
    surface = r["surplomb_45"]["surface"]
    assert surface["ecart_pct"] == pytest.approx(10, abs=1)
    assert surface["pieces_en_hausse"] == 16 and surface["correlation_de_rang"] == 1
    assert surface["conclusion"] == "effet net"
    assert r["cylindre"]["surface"]["conclusion"] == "pas d'effet important"


def test_correlation_de_rang():
    assert correlation_de_rang(np.array([1.0, 2.0, 5.0])) == 1
    assert correlation_de_rang(np.array([-1.0, -2.0, 0.0])) == -1
    assert correlation_de_rang(np.array([3.0, -1.0, -2.0])) == 0  # rangs 3 contre 1 + 2


def test_images_hors_zone_ignorees():
    table, zone = pieces_inventees({"surplomb_45": 1.1, "cylindre": 1.0})
    zone[::2] = ""
    assert par_piece(table, zone)["images"].unique().tolist() == [100]


def test_conclusions_enregistrees():
    """Les conclusions publiées sont bien celles des règles, contrôles compris."""
    r, b = json.loads(RESULTAT.read_text(encoding="utf-8")), REGLES["partie_b"]
    for tests in (r["tests"], *r["controles"].values()):
        for surplomb in SURPLOMBS:
            for i in INDICATEURS:
                x = tests[surplomb][i]
                assert x["conclusion"] == juger(x["ecart_pct"], *x["intervalle"], x["p_holm"], b[f"seuil_{i}_pct"], REGLES["alpha"])
    assert min(r["images_par_piece"].values()) >= b["images_min_par_zone"]


# --- Carte de contrôle ---

def test_carte_de_controle_trouve_la_couche_anormale():
    h, morceaux = np.random.default_rng(5), []
    for couche in range(201, 226):
        for zone, centre in (("temoin_45", 300), ("temoin_cylindre", 300), ("cylindre", 300), ("surplomb_45", 400 if couche == 211 else 300)):
            morceaux.append(pd.DataFrame({"piece": 1, "couche": couche, "zone": zone, "surface_px": centre + h.normal(0, 5, 30)}))
    t = pd.concat(morceaux, ignore_index=True)
    c = carte_de_controle(t, t["zone"].to_numpy(dtype=object), 3).set_index(["zone", "couche"])
    assert c.loc[("surplomb_45", 211), "hors_limites"]
    assert c["hors_limites"].sum() <= 3 and len(c) == 50


# --- Retour du laser ---

def test_retour_du_laser():
    """Trois colonnes de 4 mm en aller-retour, soit 5 ms chacune, avec 1 ms entre deux colonnes."""
    lignes = pd.DataFrame({"piece": 1, "debut": [0, 600, 1200], "x0": [0, 0.093, 0.186], "x1": [0, 0.093, 0.186],
                           "y0": [0.0, 4.0, 0.0], "y1": [4.0, 0.0, 4.0]}, index=[7, 8, 9])
    images = pd.DataFrame({"piece": 1, "ligne": [7, 8, 8, 9], "x_mm": 0.0, "y_mm": [2.0, 4.0, 0.0, 1.0]})
    t = temps_de_retour(images, lignes, "y")
    # Demi-tour au bord : 1 ms. À l'autre bout : 1 ms + deux colonnes de 5 ms.
    assert t["retour_ms"].tolist() == pytest.approx([np.inf, 1.0, 11.0, 3.5])
    assert t["debut"].tolist()[1:] == [True, False, True]


def test_ligne_voisine_trop_courte():
    """Couche paire : au-dessus de l'encoche, la ligne d'avant s'arrête à x = 6 mm. À x = 8 mm, rien n'a chauffé."""
    lignes = pd.DataFrame({"piece": 1, "debut": [0, 1000], "x0": [0, 9.0], "x1": [6.0, 0], "y0": [4.07, 3.977], "y1": [4.07, 3.977]})
    images = pd.DataFrame({"piece": 1, "ligne": [1, 1], "x_mm": [8.0, 5.0], "y_mm": 3.977})
    assert np.isinf(temps_de_retour(images, lignes, "x")["retour_ms"]).tolist() == [True, False]


def test_meme_parcours_a_45():
    """Le surplomb à 45° et son témoin sont comparables : même temps de retour, même part de débuts de ligne."""
    t = pd.read_csv(RESULTATS / "08_retour_du_laser.csv").set_index(["sens", "zone", "moment"])
    colonnes = ["images", "retour_median_ms", "part_debut_de_ligne"]
    a, b = (t.loc[("impair", z, "tout"), colonnes].tolist() for z in ("surplomb_45", "temoin_45"))
    assert a == b


# --- Explication après coup ---

def couche_inventee(effet_surplomb: float) -> pd.DataFrame:
    """Aller-retour en colonnes sur 16 pièces : bord haut 5 % plus grand partout, plus un effet près du surplomb en début de ligne."""
    morceaux = []
    for piece in range(1, 17):
        for ligne, x in enumerate(np.arange(3.1, 9, 0.1)):
            haut = float(bord_45(201)) if x > 6 else 5.0
            y = np.arange(0.04, haut, 0.08)
            y = haut - y if ligne % 4 >= 2 else y  # sens inversé une paire de lignes sur deux
            pres_du_haut = y > haut / 2
            surface = 300 * np.where(pres_du_haut, 1.05, 1.0) * (1 + 0.01 * piece)
            surface = surface * np.where((x > 6) & (haut - y < 0.4) & (y[0] > y[-1]), effet_surplomb, 1.0)
            morceaux.append(pd.DataFrame({"couche": 201, "ligne": 100 * piece + ligne, "piece": piece, "x_mm": x, "y_mm": y, "surface_px": surface}))
    t = pd.concat(morceaux, ignore_index=True)
    t["moment"] = np.where(au_debut(t), "début", "fin")
    return distances(t)


def test_l_ecart_sans_surplomb_est_retire():
    e = ecart_entre_bords(couche_inventee(1.2), "surface_px", REGLES).set_index(["moment", "de_mm"])
    assert e["sans_surplomb_pct"].to_numpy() == pytest.approx(5)
    assert e.loc[("début", 0.08), "avec_surplomb_pct"] == pytest.approx(26)  # 1,05 x 1,20
    assert e.loc[("début", 0.08), "net_pct"] == pytest.approx(21)
    assert e.loc[("fin", 0.08), "net_pct"] == pytest.approx(0)
    assert e.loc[("début", 0.96), "net_pct"] == pytest.approx(0)


def test_distance_mesuree_depuis_le_bon_bord():
    t = distances(pd.DataFrame({"couche": 201, "x_mm": [7.0, 7.0, 4.5, 4.5, 1.0], "y_mm": [3.9, 0.1, 4.9, 2.5, 4.9]}))
    assert t["bord"].tolist() == ["haut", "bas", "haut"]  # le centre est trop loin des bords, et x = 1 mm est côté cylindre
    assert t["distance_mm"].tolist() == pytest.approx([0.1, 0.1, 0.1])
    assert t["partie"].tolist() == ["avec_surplomb", "avec_surplomb", "sans_surplomb"]
    assert t["bande"].max() < len(BANDES_MM) - 1
