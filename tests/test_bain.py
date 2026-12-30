"""La lecture des vidéos et la mesure du bain, vérifiées sur des images fabriquées."""
import struct

import numpy as np
import pandas as pd
import pytest
from skimage.measure import label, regionprops

from lpbf_monitoring.features import mesurer
from lpbf_monitoring.io import lire_video
from mesurer_bain import a_garder, situer
from telecharger import JEUX, a_prendre
from verifier_laser import montee, retard


def bloc(nom: bytes, contenu: bytes) -> bytes:
    return nom + struct.pack("<I", len(contenu)) + contenu


def ecrire_avi(fichier, images, bits=24):
    """Un AVI minimal, avec la même organisation que ceux du NIST."""
    n, hauteur, largeur = images.shape
    couleurs = np.repeat(images[:, ::-1, :, None], 3, axis=3)
    avih = bloc(b"avih", struct.pack("<14I", 0, 0, 0, 0, n, 0, 1, 0, largeur, hauteur, 0, 0, 0, 0))
    strf = bloc(b"strf", struct.pack("<IiiHHIIiiII", 40, largeur, hauteur, 1, bits, 0, 0, 0, 0, 0, 0))
    entete = bloc(b"LIST", b"hdrl" + avih + strf)
    film = bloc(b"LIST", b"movi" + b"".join(bloc(b"00db", i.tobytes()) for i in couleurs))
    fichier.write_bytes(bloc(b"RIFF", b"AVI " + entete + film))


def ellipse(cx, cy, a, b, angle, taille=120):
    y, x = np.mgrid[:taille, :taille]
    u = (x - cx) * np.cos(angle) + (y - cy) * np.sin(angle)
    v = -(x - cx) * np.sin(angle) + (y - cy) * np.cos(angle)
    return (u / a) ** 2 + (v / b) ** 2 <= 1


def test_video_relue_a_l_identique(tmp_path):
    images = np.random.default_rng(0).integers(0, 256, (5, 120, 120), dtype=np.uint8)
    ecrire_avi(tmp_path / "essai.avi", images)
    assert np.array_equal(lire_video(tmp_path / "essai.avi"), images)


def test_video_refusee_si_format_ou_taille_inattendus(tmp_path):
    images = np.zeros((3, 120, 120), dtype=np.uint8)
    ecrire_avi(tmp_path / "bits.avi", images, bits=8)
    with pytest.raises(ValueError, match="format inattendu"):
        lire_video(tmp_path / "bits.avi")
    ecrire_avi(tmp_path / "coupe.avi", images)
    (tmp_path / "coupe.avi").write_bytes((tmp_path / "coupe.avi").read_bytes()[:-1000])
    with pytest.raises(ValueError, match="incomplet"):
        lire_video(tmp_path / "coupe.avi")


def test_ellipse_connue():
    images = np.where(ellipse(60, 55, 20, 9, 0.6), 200, 10)[None].astype(np.uint8)
    m = mesurer(images, 80)
    assert m["longueur_px"][0] == pytest.approx(40, rel=0.02)
    assert m["largeur_px"][0] == pytest.approx(18, rel=0.02)
    assert m["surface_px"][0] == pytest.approx(np.pi * 20 * 9, rel=0.02)
    assert m["intensite"][0] == pytest.approx(images.mean())


def test_meme_resultat_que_scikit_image():
    hasard = np.random.default_rng(1)
    images = np.stack([np.where(ellipse(*hasard.uniform(45, 75, 2), *hasard.uniform(5, 25, 2), hasard.uniform(0, 3)), 150, 0)
                       for _ in range(20)]).astype(np.uint8)
    m = mesurer(images, 80)
    for i, image in enumerate(images):
        region = regionprops(label(image > 80))[0]
        # scikit-image traite un pixel comme un point : il manque 16/12 au carré de chaque axe.
        assert m["longueur_px"][i] ** 2 - 16 / 12 == pytest.approx(region.axis_major_length**2)
        assert m["largeur_px"][i] ** 2 - 16 / 12 == pytest.approx(region.axis_minor_length**2)


def test_goutte_ejectee_ignoree_dans_la_longueur():
    seul = ellipse(60, 60, 15, 8, 0)
    goutte = ellipse(105, 20, 3, 3, 0)
    m = mesurer(np.stack([seul, seul | goutte, goutte & False]).astype(np.uint8) * 200, 80)
    assert m["taches"].tolist() == [1, 2, 0]
    assert m["longueur_px"][1] == m["longueur_px"][0]
    assert m["surface_px"][1] == seul.sum() + goutte.sum()  # la surface compte tous les pixels, comme le NIST
    assert m["surface_px"][2] == 0 and np.isnan(m["longueur_px"][2])


def test_seuil_strict():
    images = np.array([79, 80, 81], dtype=np.uint8)[:, None, None] * np.ones((1, 10, 10), dtype=np.uint8)
    assert mesurer(images, 80)["surface_px"].tolist() == [0, 0, 100]


def commande_d_essai():
    """Deux lignes : une droite (contour) et une en diagonale (remplissage), une image tous les 5 points."""
    x = np.r_[np.zeros(5), np.arange(20), np.full(5, 19), 19 + np.arange(20), np.full(5, 38)] * 0.01
    y = np.r_[np.zeros(30), np.arange(20), np.full(5, 19)] * 0.01
    puissance = np.r_[np.zeros(5), np.full(20, 195), np.zeros(5), np.full(20, 150), np.zeros(5)]
    declenchement = np.zeros(55, dtype=int)
    declenchement[[5, 10, 15, 20, 30, 35, 40, 45]] = 2
    return pd.DataFrame({"x": x, "y": y, "puissance": puissance, "declenchement": declenchement})


def test_situer_les_images():
    c = commande_d_essai()
    t = situer(c, c)
    assert t["ligne"].tolist() == [0] * 4 + [1] * 4
    assert t["rang"].tolist() == [0, 1, 2, 3] * 2
    assert t["type"].tolist() == ["contour"] * 4 + ["remplissage"] * 4
    assert a_garder(t, 1).tolist() == [False] * 5 + [True] * 3


def test_situer_refuse_des_declenchements_differents():
    c = commande_d_essai()
    with pytest.raises(ValueError, match="mêmes instants"):
        situer(c, c.assign(declenchement=np.roll(c["declenchement"], 1)))


def test_fichiers_a_telecharger():
    """Seuls les fichiers acceptés sont pris."""
    noms = ["RHF_Command.zip", "RHF_MP_Area.zip", "MPM_AVIs/RHF_MPM_P01.avi", "RHF Microscopic Images.zip"]
    assert [c["filepath"] for c in a_prendre([{"filepath": n} for n in noms], JEUX["partie_a"][1])] == [noms[0], noms[2]]


def test_retard_et_montee_du_laser():
    commande = np.tile(195 - 20 * np.sin(np.arange(200) / 15), 3)
    lignes = np.array([[0, 199], [200, 399], [400, 599]])
    decale = np.r_[np.full(7, commande[0]), commande[:-7]]
    points, r, sans = retard(commande, decale, lignes)
    assert points == 7 and r == pytest.approx(1) and sans < 1
    assert retard(np.full(600, 195.0), decale, lignes) is None  # puissance constante : pas de décalage visible
    rampe = np.tile(np.minimum(np.arange(200) * 10.0, 195), 3)
    assert montee(np.full(600, 195.0), rampe, lignes) == [19, 19, 19]  # 190 W dépassent 95 % de 195 W
