"""Lit les vidéos du bain de fusion et mesure le bain sur chaque image."""
import struct
from pathlib import Path

import numpy as np
from scipy import ndimage

VOISINS = np.zeros((3, 3, 3), dtype=int)
VOISINS[1] = 1  # deux pixels se touchent (coins compris) seulement s'ils sont dans la même image


def lire_video(fichier: Path) -> np.ndarray:
    """Renvoie toutes les images d'un AVI non compressé : tableau (images, lignes, colonnes), 0 à 255.

    Un AVI est une suite de blocs : 4 lettres (le type), la taille, puis le contenu.
    """
    octets = np.fromfile(fichier, dtype=np.uint8)
    brut = octets.tobytes()[:200_000]  # les en-têtes sont au début
    format_image = brut.index(b"strf") + 8
    _, largeur, hauteur, _, bits, compression = struct.unpack("<IiiHHI", brut[format_image:format_image + 20])
    if bits != 24 or compression != 0:
        raise ValueError(f"{fichier.name} : format inattendu ({bits} bits, compression {compression})")
    nombre = struct.unpack("<I", brut[brut.index(b"avih") + 24:brut.index(b"avih") + 28])[0]
    debut = brut.index(b"movi") + 4
    ligne = (largeur * 3 + 3) // 4 * 4  # chaque ligne est complétée à un multiple de 4 octets
    bloc = 8 + ligne * hauteur
    if octets.size < debut + nombre * bloc:
        raise ValueError(f"{fichier.name} : fichier incomplet")
    blocs = octets[debut:debut + nombre * bloc].reshape(nombre, bloc)
    if not (blocs[:, :4] == np.frombuffer(b"00db", dtype=np.uint8)).all():
        raise ValueError(f"{fichier.name} : les images ne se suivent pas")
    couleurs = blocs[:, 8:].reshape(nombre, hauteur, ligne)[:, :, :largeur * 3].reshape(nombre, hauteur, largeur, 3)
    if not ((couleurs[..., 0] == couleurs[..., 1]).all() and (couleurs[..., 0] == couleurs[..., 2]).all()):
        raise ValueError(f"{fichier.name} : les images ne sont pas en niveaux de gris")
    return couleurs[:, ::-1, :, 0].copy()  # dans un AVI, la première ligne enregistrée est celle du bas


def axes_ellipse(masques: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Grand et petit axes (pixels) de l'ellipse qui a la même répartition de pixels que chaque masque.

    Même formule que regionprops dans Matlab, utilisé par le NIST.
    """
    n, hauteur, largeur = masques.shape
    surface = masques.sum((1, 2)).astype(float)
    par_colonne, par_ligne = masques.sum(1).astype(float), masques.sum(2).astype(float)
    x, y = np.arange(largeur), np.arange(hauteur)
    with np.errstate(invalid="ignore", divide="ignore"):  # image vide : résultat « manquant »
        mx, my = par_colonne @ x / surface, par_ligne @ y / surface
        # 1/12 : un pixel est un petit carré, pas un point. scikit-image ne l'ajoute pas.
        uxx = par_colonne @ x**2 / surface - mx**2 + 1 / 12
        uyy = par_ligne @ y**2 / surface - my**2 + 1 / 12
        uxy = (masques.astype(np.float32) @ x.astype(np.float32)).astype(float) @ y / surface - mx * my
        ecart = np.sqrt((uxx - uyy) ** 2 + 4 * uxy**2)
        return 2 * np.sqrt(2 * (uxx + uyy + ecart)), 2 * np.sqrt(2 * np.maximum(uxx + uyy - ecart, 0))


def plus_grande_tache(masques: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Garde la plus grande tache de chaque image, et compte les taches.

    Les autres taches sont des gouttes éjectées ou des reflets, pas le bain.
    """
    etiquettes, total = ndimage.label(masques, structure=VOISINS)
    nombre = np.zeros(len(masques), dtype=int)
    if total == 0:
        return np.zeros_like(masques), nombre
    tailles = np.bincount(etiquettes.ravel())[1:]
    image = np.array([zone[0].start for zone in ndimage.find_objects(etiquettes)])
    nombre = np.bincount(image, minlength=len(masques))
    choisie = np.full(len(masques), -1)  # -1 : aucune tache dans l'image
    ordre = np.argsort(tailles, kind="stable")
    choisie[image[ordre]] = ordre + 1  # la plus grande est écrite en dernier
    return etiquettes == choisie[:, None, None], nombre


def mesurer(images: np.ndarray, seuil: int) -> dict[str, np.ndarray]:
    """Surface, longueur et largeur du bain en pixels, intensité en niveaux de gris."""
    masques = images > seuil
    bain, taches = plus_grande_tache(masques)
    longueur, largeur = axes_ellipse(bain)
    return {"surface_px": masques.sum((1, 2)), "longueur_px": longueur, "largeur_px": largeur,
            "intensite": images.mean((1, 2)), "taches": taches, "pixels_satures": (images == 255).sum((1, 2))}
