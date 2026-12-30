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


def axes_ellipse(image: np.ndarray, x: np.ndarray, y: np.ndarray, nombre: int) -> tuple[np.ndarray, np.ndarray]:
    """Grand et petit axes (pixels) de l'ellipse qui a la même répartition de pixels que chaque bain.

    image, x, y : pour chaque pixel du bain, numéro de son image et position.
    Même formule que regionprops dans Matlab, utilisé par le NIST.
    """
    def moyenne(valeurs):
        return np.bincount(image, weights=valeurs, minlength=nombre) / surface

    surface = np.bincount(image, minlength=nombre)
    with np.errstate(invalid="ignore", divide="ignore"):  # image vide : résultat « manquant »
        mx, my = moyenne(x), moyenne(y)
        # 1/12 : un pixel est un petit carré, pas un point. scikit-image ne l'ajoute pas.
        uxx, uyy = moyenne(x * x) - mx**2 + 1 / 12, moyenne(y * y) - my**2 + 1 / 12
        uxy = moyenne(x * y) - mx * my
        ecart = np.sqrt((uxx - uyy) ** 2 + 4 * uxy**2)
        return 2 * np.sqrt(2 * (uxx + uyy + ecart)), 2 * np.sqrt(2 * np.maximum(uxx + uyy - ecart, 0))


def mesurer(images: np.ndarray, seuil: int) -> dict[str, np.ndarray]:
    """Surface, longueur et largeur du bain en pixels, intensité en niveaux de gris.

    La surface compte tous les pixels au-dessus du seuil. Longueur et largeur ne gardent que la plus
    grande tache : les autres sont des gouttes éjectées ou des reflets, pas le bain.
    """
    n, hauteur, largeur = images.shape
    masques = images > seuil
    # On ne travaille que sur les pixels allumés, environ 2 % du total : c'est bien plus rapide.
    allumes = np.flatnonzero(masques)
    image, reste = np.divmod(allumes, hauteur * largeur)
    y, x = np.divmod(reste, largeur)
    etiquettes, total = ndimage.label(masques, structure=VOISINS)
    tache = etiquettes.ravel()[allumes]
    tailles = np.bincount(tache, minlength=total + 1)[1:]
    image_de_la_tache = np.zeros(total + 1, dtype=int)
    image_de_la_tache[tache] = image
    image_de_la_tache = image_de_la_tache[1:]
    ordre = np.argsort(tailles, kind="stable")
    plus_grande = np.zeros(n, dtype=int)
    plus_grande[image_de_la_tache[ordre]] = ordre + 1  # la plus grande est écrite en dernier
    bain = tache == plus_grande[image]
    longueur, petite = axes_ellipse(image[bain], x[bain], y[bain], n)
    return {"surface_px": np.bincount(image, minlength=n), "longueur_px": longueur, "largeur_px": petite,
            "intensite": images.mean((1, 2)), "taches": np.bincount(image_de_la_tache, minlength=n),
            "pixels_satures": (images == 255).sum((1, 2))}
