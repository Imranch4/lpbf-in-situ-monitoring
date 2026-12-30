"""Tomographie, vérifiée sur une pièce inventée dont on connaît la position et les pores."""
import json

import numpy as np
import pandas as pd
import pytest
from scipy import ndimage
from scipy.spatial.transform import Rotation

from analyser_tomographie import assez_de_pores, compter, mesurer_c1, mesurer_c2
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import juger
from preparer_tomographie import ZONES_3D, etudier, fichier_de
from tomographie import (CENTRE_PIECE, PROFONDEUR_MAX, allongement, bavures, chercher_pores, distance_a_la_surface, niveaux,
                         profondeur_sous_la_surface, rayons, recaler, repetes, zones_3d, zones_du_plafond)
from verifier_commandes import RESULTATS

VOXEL_MM = 0.05  # quatre fois plus gros que les vrais voxels, pour aller vite
AIR, METAL = 10_000, 40_000
PORES = {"surplomb": (7.5, 2.75, 3.0), "temoin": (7.5, 0.25, 3.0), "massif": (4.5, 2.5, 3.0)}  # centres, en mm


@pytest.fixture(scope="module")
def scan():
    """Pièce penchée de 1°, agrandie de 1 %, retournée selon y, posée dans une image plus grande, avec du bruit."""
    dimensions = np.array([200, 116, 112])  # x, y, z
    rotation = Rotation.from_euler("xyz", [1.0, -0.6, 0.8], degrees=True)
    k, j, i = np.indices(dimensions[::-1])
    voxels = np.c_[i.ravel(), j.ravel(), k.ravel()].astype(float)
    p = voxels * VOXEL_MM - np.array([0.5, 0.4, 0.35])
    p[:, 1] = 5 - p[:, 1]
    p = rotation.apply((p - CENTRE_PIECE) / 1.01) + CENTRE_PIECE
    dehors = distance_a_la_surface(p)
    dehors = np.maximum(dehors, 0.25 - p[:, 2])  # bas découpé
    plein = np.clip(0.5 - dehors / VOXEL_MM, 0, 1)
    for centre in PORES.values():
        plein[np.linalg.norm(p - np.array(centre), axis=1) < 0.12] = 0
    gris = AIR + (METAL - AIR) * plein + np.random.default_rng(1).normal(0, 1500, len(p))
    return gris.reshape(dimensions[::-1]).clip(0, 65535).astype(np.uint16), voxels, p


@pytest.fixture(scope="module")
def recalage(scan):
    return recaler(scan[0], (AIR + METAL) / 2, VOXEL_MM, bloc=1)


def test_seuil_entre_les_deux_pics(scan):
    n = niveaux(np.bincount(scan[0].ravel(), minlength=65536))
    assert n.air == pytest.approx(AIR, rel=0.03) and n.metal == pytest.approx(METAL, rel=0.03)
    assert n.seuil == pytest.approx(25_000, rel=0.03)


def test_forme_theorique():
    points = np.array([[4.5, 2.5, 2.5], [1.0, 2.5, 2.5], [7.5, 4.0, 3.0], [7.5, 2.0, 3.0], [4.5, 2.5, 5.1], [7.5, 4.9, 0.5]])
    assert (distance_a_la_surface(points) < 0).tolist() == [True, False, False, True, False, True]
    assert distance_a_la_surface(np.array([[7.5, 2.9, 3.0]]))[0] == pytest.approx(-0.1 / np.sqrt(2))


def test_position_retrouvee(scan, recalage):
    """La position calculée est la vraie, à moins d'un demi-voxel, malgré l'angle, l'échelle et le retournement."""
    _, voxels, vraie = scan
    choix = np.random.default_rng(2).integers(0, len(voxels), 2000)
    choix = choix[distance_a_la_surface(vraie[choix]) < 0]
    assert np.abs(recalage.vers_piece(voxels[choix]) - vraie[choix]).max() < VOXEL_MM / 2
    assert recalage.echelle == pytest.approx(1 / 1.01, abs=0.002)
    assert recalage.retourne == (False, True, False)
    assert recalage.vers_voxels(recalage.vers_piece(voxels[:5])) == pytest.approx(voxels[:5])


def test_pores_retrouves_dans_leur_zone(scan, recalage):
    volume, _, _ = scan
    pores, profondeur = chercher_pores(volume, 25_000, 8)
    positions = recalage.vers_piece(pores[["x", "y", "z"]].to_numpy())
    assert len(pores) == 3  # ni le trou du cylindre, ni l'encoche, ni l'air autour
    zone = zones_3d(positions, pores["profondeur"].to_numpy() * VOXEL_MM, 0.06, 0.5)
    trouve = {1: "surplomb", 2: "temoin", 0: "massif"}
    for z, position in zip(zone, positions):
        assert position == pytest.approx(PORES[trouve[int(z)]], abs=0.03)
    assert sorted(zone) == [0, 1, 2]
    attendu = 4 / 3 * np.pi * (0.12 / VOXEL_MM) ** 3 / 1.01**3
    assert pores["voxels"].to_numpy() == pytest.approx(attendu, rel=0.35)
    (i, j, k), loin = recalage.vers_voxels(np.array([[7.5, 0.3, 2.5], [7.5, 1.0, 2.5]])).round().astype(int)
    assert profondeur[k, j, i] * VOXEL_MM == pytest.approx(0.3, abs=0.06)  # à 0,3 mm de la paroi témoin
    assert profondeur[loin[2], loin[1], loin[0]] == PROFONDEUR_MAX


def test_etude_d_un_bloc(scan, recalage):
    """Le bloc de droite contient deux pores sur trois. Le volume des zones est celui de la géométrie."""
    zones = {"hauteur": (lambda p, d: zones_3d(p, d, 0.06, 0.5), ZONES_3D)}
    pores, mesures = etudier(scan[0], recalage, 25_000, VOXEL_MM, 8, (5.4, 10), zones)
    assert sorted(pores["zone_hauteur"]) == ["surplomb_45", "temoin_45"]
    assert pores.set_index("zone_hauteur")["x_mm"].to_numpy() == pytest.approx(7.5, abs=0.03)
    # Paroi témoin : de x = 6 à 9 mm, de z = 1,2 à 5 mm environ, sur 0,44 mm d'épaisseur.
    assert mesures["volume_temoin_45_hauteur_mm3"] == pytest.approx(3 * 3.75 * 0.44, rel=0.08)
    assert mesures["gris_temoin_45_hauteur"] == pytest.approx(METAL, rel=0.01)


def test_bavures_mesurees(scan, recalage):
    """Sur la pièce inventée, rien ne dépasse. Avec 0,3 mm de métal en trop au plafond du trou, on retrouve 0,3 mm."""
    volume, _, p = scan
    for depart, direction in rayons().values():
        assert np.median(bavures(volume, recalage, 25_000, depart, direction)) == pytest.approx(0, abs=0.02)
    rayon = np.hypot(p[:, 1] - 2.5, p[:, 2] - 2.5)
    en_trop = (p[:, 0] < 3) & (p[:, 0] > 0) & (rayon < 2) & (rayon > 1.7) & (p[:, 2] > 3.5)
    epais = np.where(en_trop.reshape(volume.shape), METAL, volume)
    assert np.median(bavures(epais, recalage, 25_000, *rayons()["plafond_cylindre"])) == pytest.approx(0.3, abs=0.04)


def test_zones_du_plafond():
    p = np.array([[1.5, 2.5, 4.2], [1.5, 0.2, 4.2], [1.5, 4.8, 4.2], [1.5, 2.5, 2.0], [4.5, 2.5, 4.2]])
    assert zones_du_plafond(p, np.full(5, 0.2), 0.06).tolist() == [1, 2, 2, 0, 0]


def test_ordre_des_pieces():
    assert [fichier_de(n).name[12:19] for n in (1, 2, 4, 5, 16)] == ["Part1_1", "Part1_2", "Part1_4", "Part2_1", "Part4_4"]


def test_petits_trous_ignores():
    bloc = np.full((30, 30, 30), 100)
    bloc[5, 5, 5:12] = 0            # 7 voxels : trop petit
    bloc[20:22, 20:22, 20:22] = 0   # 8 voxels : gardé
    bloc[0:15, 15, 15] = 0          # fissure ouverte sur l'extérieur : pas un pore fermé
    pores, _ = chercher_pores(bloc, 50, charger()["tomographie"]["voxels_min_pore"])
    assert pores["voxels"].tolist() == [8]
    assert pores[["x", "y", "z"]].iloc[0].tolist() == [20.5, 20.5, 20.5]
    bloc[20, 20, 24] = 180  # trait clair collé au vide : signe d'un défaut du scanner
    assert chercher_pores(bloc, 50, 8)[0]["gris_max_autour"].tolist() == [180]
    assert chercher_pores(np.full((9, 9, 9), 100), 50, 8)[0].empty


def test_profondeur_par_paquets():
    """Couper le calcul en paquets ne change rien au résultat."""
    dehors = np.random.default_rng(4).random((60, 30, 30)) > 0.9995
    dehors[:, 0] = True
    entier = np.minimum(ndimage.distance_transform_edt(~dehors), PROFONDEUR_MAX)
    assert profondeur_sous_la_surface(dehors, epaisseur=7) == pytest.approx(entier)


def test_zones_de_la_meme_piece():
    p = np.array([[7.5, 2.8, 3.0], [7.5, 0.2, 3.0], [7.5, 1.5, 3.0], [4.0, 0.2, 3.0], [7.5, 0.4, 1.02], [7.5, 0.2, 0.8]])
    assert zones_3d(p, np.full(6, 0.2), 0.06, 0.5).tolist() == [1, 2, 0, 0, 0, 0]
    assert zones_3d(p, np.full(6, 0.03), 0.06, 0.5).tolist() == [0] * 6            # trop près de la surface
    assert zones_3d(p, np.full(6, 0.2), 0.06, 0.5, (201, 225)).tolist() == [0] * 6  # z = 3 mm : couche 151


def test_faux_pores_au_meme_endroit():
    memes = [(piece, 7.0 + 0.01 * piece, 2.0, 3.0) for piece in range(1, 5)]
    seuls = [(1, 8.0, 1.0, 2.0), (1, 8.01, 1.0, 2.0), (2, 8.0, 1.5, 2.0)]
    t = pd.DataFrame(memes + seuls, columns=["piece", "x_mm", "y_mm", "z_mm"])
    assert repetes(t, 0.06).tolist() == [4, 4, 4, 4, 1, 1, 1]
    assert len(repetes(t.iloc[:0], 0.06)) == 0


def test_allongement():
    boule = np.argwhere(np.linalg.norm(np.indices((15, 15, 15)).T - 7, axis=-1) <= 6)
    assert allongement(boule) == pytest.approx(1, abs=0.02)
    fissure = np.argwhere(np.ones((20, 20, 2)))
    assert allongement(fissure) == pytest.approx(10, rel=0.01)


# --- Règle d'arrêt et tests C1, C2 ---

def pieces_et_pores(surplomb: int, temoin: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """16 pièces avec un nombre de pores choisi, à une pièce près."""
    pieces = pd.DataFrame({"piece": range(1, 17), "volume_surplomb_45_hauteur_mm3": 8.0, "volume_temoin_45_hauteur_mm3": 4.0})
    lignes = [(p, zone) for p in range(1, 17) for zone, n in (("surplomb_45", surplomb + p % 2), ("temoin_45", temoin)) for _ in range(n)]
    return pieces, pd.DataFrame(lignes, columns=["piece", "zone_hauteur"])


def test_regle_d_arret():
    regles = charger()["tomographie"]
    pieces, pores = pieces_et_pores(3, 1)  # 4 ou 5 pores par pièce : seulement 8 pièces en ont assez
    assert assez_de_pores(compter(pores, pieces, "hauteur"), regles) == (False, 8)
    pieces, pores = pieces_et_pores(5, 1)
    assert assez_de_pores(compter(pores, pieces, "hauteur"), regles) == (True, 16)


def test_densite_et_non_nombre():
    """Autant de pores, mais deux fois plus de métal sous le surplomb : la densité y est plus faible."""
    pieces, pores = pieces_et_pores(8, 8)
    r = mesurer_c1(compter(pores, pieces, "hauteur"), charger() | {"tirages_bootstrap": 200})
    assert r["effet"] == -1 and r["intervalle"] == [-1, -1] and r["pieces_en_hausse"] == 0 and r["p"] < 0.001


def test_lien_avec_le_bain():
    pieces, pores = pieces_et_pores(5, 1)
    t = compter(pores, pieces, "hauteur")
    t["densite_surplomb_45"] = np.arange(16) ** 2
    r = mesurer_c2(t, pd.Series(np.arange(16.0), index=t.index), charger() | {"tirages_bootstrap": 200})
    assert r["effet"] == pytest.approx(1) and r["p"] < 0.001


def test_conclusions_enregistrees():
    r, t = json.loads((RESULTATS / "09_tomographie.json").read_text(encoding="utf-8")), charger()["tomographie"]
    assert r["ecart_max_aux_histogrammes_du_nist_en_cases"] < 2
    for x in r["tests"].values():
        assert x["fait"] == (x["pieces_avec_assez_de_pores"] >= t["pieces_min"])
        if x["fait"]:
            assert x["conclusion"] == juger(x["effet"], *x["intervalle"], x["p_holm"], t["seuil_effet"])
        else:
            assert x["conclusion"].startswith("test non fait")
