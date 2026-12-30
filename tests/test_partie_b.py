"""Géométrie des pièces, alignement des images et filtrage, vérifiés sur des cas dont on connaît la réponse."""
import struct
import zipfile

import numpy as np
import pandas as pd
import pytest

from lpbf_monitoring.features import ranger
from lpbf_monitoring.geometry import bord_45, couches_dessous, demi_ouverture, metal
from lpbf_monitoring.io import charger, extraire, ouvrir_pile
from lpbf_monitoring.signal import aligner_images, filtrer, lignes_et_pieces
from telecharger import JEUX, a_prendre
from zones import couches_gardees

FILTRE = charger()["partie_b"]["filtre"]


# --- Géométrie ---

def test_forme_de_la_piece():
    assert bord_45(50) == 5 and bord_45(51) == pytest.approx(1.0) and bord_45(201) == pytest.approx(4.0)
    assert demi_ouverture(126) == pytest.approx(2.0)  # mi-hauteur : trou le plus large
    assert demi_ouverture(26) == pytest.approx(0) and demi_ouverture(226) == pytest.approx(0)
    assert not metal(1.0, 2.5, 126) and metal(1.0, 0.2, 126)
    assert not metal(7.0, 4.5, 201) and metal(7.0, 3.9, 201) and metal(4.5, 4.9, 201)


def test_couches_sous_le_surplomb_a_45():
    # Chaque couche dépasse la précédente de 20 µm : à 10 µm du bord il n'y a rien dessous, à 30 µm une couche...
    y = 4.0 - np.array([0.010, 0.030, 0.050, 0.070, 0.090])
    assert couches_dessous(np.full(5, 7.5), y, 201).tolist() == [0, 1, 2, 3, 4]
    assert couches_dessous(7.5, 4.02, 201) == 0          # léger débordement du laser
    assert couches_dessous(7.5, 0.03, 201) == 50          # paroi témoin : du métal partout dessous
    assert couches_dessous(4.5, 4.98, 201) == 50          # zone massive


def test_couches_sous_le_cylindre():
    bord = 2.5 - demi_ouverture(201)
    assert couches_dessous(1.0, bord - 0.001, 201) == 0
    assert couches_dessous(1.0, 0.05, 201) == 50
    assert couches_dessous(1.0, 5 - (bord - 0.001), 201) == 0  # symétrique


def test_zones_de_meme_largeur():
    """Une ligne de points serrés : le surplomb et son témoin couvrent la même largeur."""
    y = np.arange(0, 4.0, 0.005) + 0.0025
    t = pd.DataFrame({"x_mm": 7.5, "y_mm": y, "couches_dessous": couches_dessous(np.full(len(y), 7.5), y, 201)})
    zone = ranger(t, 201, 3, 50)
    assert (zone == "surplomb_45").sum() == (zone == "temoin_45").sum() == 16  # 80 µm
    assert y[zone == "surplomb_45"].min() > 3.9 and y[zone == "temoin_45"].max() < 0.1
    t = pd.DataFrame({"x_mm": [1.0, 1.0, 4.5, 4.5], "y_mm": [2.5 - demi_ouverture(201) - 0.01, 0.01, 2.5, 0.01], "couches_dessous": [0, 50, 50, 50]})
    assert ranger(t, 201, 3, 50).tolist() == ["cylindre", "temoin_cylindre", "massif", ""]


def test_couche_223_ecartee():
    """Elle a perdu 22 images, la limite est de 20."""
    gardees = couches_gardees()
    assert 223 not in gardees and len(gardees) == 24


# --- Alignement des images ---

def video(lignes, perdues=()):
    """Lignes de longueurs données, première image noire ; on retire les images perdues."""
    noires = np.concatenate([np.r_[True, np.zeros(n - 1, bool)] for n in lignes])
    premieres = np.r_[0, np.cumsum(lignes)[:-1]]
    return np.delete(noires, list(perdues)), premieres, len(noires)


def test_aucune_image_perdue():
    assert aligner_images(*video([10, 8, 12]), 20).tolist() == list(range(30))


def test_images_perdues_a_la_fin():
    numero = aligner_images(*video([10, 8, 12], perdues=[28, 29]), 20)
    assert numero.tolist() == [*range(28), -1, -1]


def test_images_perdues_au_milieu():
    """Deux images perdues dans la 2e ligne : on écarte cette ligne, et la 3e reste bien placée."""
    numero = aligner_images(*video([10, 8, 12], perdues=[13, 14]), 20)
    assert numero[:10].tolist() == list(range(10))
    assert (numero[10:18] == -1).all()
    assert numero[18:].tolist() == list(range(16, 28))


def test_derniere_image_vide_ecartee():
    noires, premieres, total = video([10, 8, 12], perdues=[29])
    noires[-1] = True
    assert aligner_images(noires, premieres, total, 20).tolist() == [*range(28), -1, -1]


def test_trop_d_images_perdues():
    noires, premieres, total = video([30, 30, 30], perdues=range(5, 28))
    with pytest.raises(ValueError, match="introuvable"):
        aligner_images(noires, premieres, total, 20)


# --- Filtrage ---

def test_filtre_sans_decalage_et_sans_bruit_rapide():
    t = np.arange(400) / 10_000
    lent, rapide = np.sin(2 * np.pi * 100 * t), 0.5 * np.sin(2 * np.pi * 4000 * t)
    propre = filtrer(300 + 50 * lent + 50 * rapide, np.zeros(400), 10_000, FILTRE)
    milieu = slice(20, -20)
    assert np.abs(propre[milieu] - (300 + 50 * lent)[milieu]).max() < 5
    decalages = [np.corrcoef(propre[20:-20], np.roll(lent, s)[20:-20])[0, 1] for s in range(-5, 6)]
    assert int(np.argmax(decalages)) - 5 == 0


def test_filtre_enleve_un_pic_isole():
    valeurs = np.full(60, 300.0)
    valeurs[30] = 900
    assert filtrer(valeurs, np.zeros(60), 10_000, FILTRE) == pytest.approx(np.full(60, 300.0))


def test_filtre_ne_melange_pas_deux_lignes():
    valeurs = np.r_[np.full(40, 200.0), np.full(40, 400.0), np.full(6, 100.0)]
    assert filtrer(valeurs, np.repeat([4, 5, 6], [40, 40, 6]), 10_000, FILTRE) == pytest.approx(valeurs)


# --- Lecture des fichiers ---

@pytest.mark.parametrize("bits", [8, 16])
def test_pile_tiff_relue(tmp_path, bits):
    images = np.random.default_rng(0).integers(0, 2**bits, (7, 12, 10)).astype(f">u{bits // 8}")
    description = b"ImageJ=1.52p\nimages=7\nslices=7\n\x00"
    champs = [(256, 4, 1, 10), (257, 4, 1, 12), (258, 3, 1, bits << 16), (270, 2, len(description), 200),
              (273, 4, 1, 300), (277, 3, 1, 1 << 16)]
    entete = b"MM\x00\x2a" + struct.pack(">IH", 8, len(champs)) + b"".join(struct.pack(">HHII", *c) for c in champs)
    fichier = tmp_path / "pile.tif"
    fichier.write_bytes(entete.ljust(200, b"\0") + description.ljust(100, b"\0") + images.tobytes())
    pile = ouvrir_pile(fichier)
    assert np.array_equal(pile, images)
    del pile
    fichier.write_bytes(fichier.read_bytes()[:-1])
    with pytest.raises(ValueError, match="incomplet"):
        ouvrir_pile(fichier)


def test_extraire_un_fichier_d_une_archive(tmp_path):
    contenus = {f"couche_{i}.txt": bytes(np.random.default_rng(i).integers(0, 9, 5000, dtype=np.uint8)) for i in range(3)}
    archive = tmp_path / "grande.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, contenu in contenus.items():
            z.writestr(nom, contenu)
    assert extraire(archive, "couche_1.txt", tmp_path).read_bytes() == contenus["couche_1.txt"]
    assert not (tmp_path / "un_seul.zip").exists()


def test_fichier_abime_dans_une_archive(tmp_path):
    """Un seul octet faux au milieu des données : la somme de contrôle le voit."""
    archive = tmp_path / "abimee.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as z:
        z.writestr("couche.txt", b"0" * 5000)
    octets = bytearray(archive.read_bytes())
    octets[2500] ^= 1
    archive.write_bytes(octets)
    with pytest.raises(ValueError, match="abîmé"):
        extraire(archive, "couche.txt", tmp_path)


def test_lignes_attribuees_a_la_bonne_piece():
    """Deux pièces : chacune commence par son contour (100 W), puis son remplissage (195 W)."""
    morceaux = []
    for x0 in (0.0, 20.0):
        for puissance, y in ((100, 0.0), (100, 1.0), (195, 0.2), (195, 0.4)):
            x = x0 + np.linspace(0, 1, 50)
            morceaux += [pd.DataFrame({"x": x, "y": y, "puissance": puissance}), pd.DataFrame({"x": [x0], "y": [y], "puissance": [0]})]
    commande = pd.concat(morceaux, ignore_index=True)
    lignes, coins = lignes_et_pieces(commande)
    assert lignes["piece"].tolist() == [1] * 4 + [2] * 4
    assert lignes["type"].tolist() == ["contour", "contour", "remplissage", "remplissage"] * 2
    assert coins.to_numpy().tolist() == [[0, 0], [20, 0]]


def test_fichiers_partie_b():
    noms = ["XYPT_L201-225.zip", "XYPT_L001-025.zip", "MPMcameraAVI_L201-225.zip"]
    assert [c["filepath"] for c in a_prendre([{"filepath": n} for n in noms], JEUX["partie_b"][1])] == noms[:1]
