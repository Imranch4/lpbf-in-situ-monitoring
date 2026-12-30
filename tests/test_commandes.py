"""Vérifie la lecture des fichiers de commande, sur un petit exemple inventé."""
import json

import numpy as np
import pandas as pd
import pytest

from lpbf_monitoring.signal import passages
from verifier_commandes import RESULTATS, ecart_entre_lignes, reglages


def commande(puissances_diagonales):
    """Un bord droit à 800 mm/s, puis des lignes diagonales à 1000 mm/s, séparées par des arrêts."""
    morceaux = [np.c_[np.arange(101) * 0.008, np.zeros(101), np.full(101, 195.0)]]
    for p in puissances_diagonales:
        morceaux += [np.zeros((400, 3)), np.c_[np.arange(101) * 0.01 / np.sqrt(2), np.arange(101) * 0.01 / np.sqrt(2), np.full(101, p)]]
    c = pd.DataFrame(np.vstack(morceaux), columns=["x", "y", "puissance"])
    return c.assign(declenchement=0)


def test_passages_types_et_vitesses():
    p = passages(commande([195, 195]))
    assert p["type"].tolist() == ["contour", "remplissage", "remplissage"]
    assert p["vitesse_mm_s"].to_numpy() == pytest.approx([800, 1000, 1000])


def test_ecart_entre_lignes():
    memes, differentes = commande([180, 180, 180]), commande([180, 150, 180])
    assert ecart_entre_lignes(memes, passages(memes)) == 0
    assert ecart_entre_lignes(differentes, passages(differentes)) == 30


@pytest.mark.parametrize("plot, attendu", [(1, (0, 1)), (11, (0.99, 1)), (12, (0, 2)), (37, (0.29, 6)), (55, (0.99, 8))])
def test_reglages_lus_sur_la_figure(plot, attendu):
    assert reglages(plot) == attendu


def test_resultats_coherents():
    table = pd.read_csv(RESULTATS / "02_plots.csv")
    resume = json.loads((RESULTATS / "02_commandes.json").read_text(encoding="utf-8"))
    assert len(table) == 55
    assert table.loc[table["r_mm"] == 0, "plot"].tolist() == resume["plots_reference"]
    assert table["images"].sum() == resume["images_total"]
