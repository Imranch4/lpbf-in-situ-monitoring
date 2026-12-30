"""Fabrique un petit dossier de fabrication, avec les mêmes fichiers que le NIST et un effet connu.

Images de 20 pixels de côté au lieu de 120, 8 pièces, peu de lignes : le test complet reste court.
"""
import struct
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
from pyarrow import csv

from lpbf_monitoring.geometry import CENTRE_MM, LARGEUR_MM, LONGUEUR_MM, bord_45, demi_ouverture

COTE = 20                     # pixels
VITESSE_MM_PAR_POINT = 0.008  # 800 mm/s
ARRET = 100                  # points entre deux lignes, laser éteint
RETARD_LASER, RETARD_MIROIRS = 131, 128


def segments(couche: int, avec_surplomb: bool) -> list[tuple[float, float, float, float]]:
    """Lignes de remplissage d'une pièce : x de départ, y de départ, x d'arrivée, y d'arrivée."""
    trou = float(demi_ouverture(couche))
    haut = float(bord_45(couche)) if avec_surplomb else LARGEUR_MM
    lignes = []
    if couche % 2:  # lignes selon y
        for x in np.arange(0.1, 3, 0.2):
            lignes += [(x, 0, x, CENTRE_MM - trou), (x, CENTRE_MM + trou, x, LARGEUR_MM)]
        lignes += [(x, 0, x, LARGEUR_MM) for x in (3.5, 4.5, 5.5)]
        lignes += [(x, 0, x, haut) for x in np.arange(6.05, 9, 0.1)]
    else:           # lignes selon x
        for y in np.arange(0.05, LARGEUR_MM, 0.1):
            debut = 3 if abs(y - CENTRE_MM) < trou else 0
            lignes.append((debut, y, 6 if y > haut else LONGUEUR_MM, y))
    # Aller-retour : une ligne sur deux est parcourue dans l'autre sens.
    return [(c, d, a, b) if n % 2 else (a, b, c, d) for n, (a, b, c, d) in enumerate(lignes)]


def commande(couche: int, pieces: int, avec_surplomb: bool) -> pd.DataFrame:
    morceaux = []
    for piece in range(pieces):
        x0, y0 = 20.0 * piece, 3.0
        a, b = LONGUEUR_MM, LARGEUR_MM
        contour = [(0, 0, a, 0), (a, 0, a, b), (a, b, 0, b), (0, b, 0, 0)]
        for puissance, lignes in ((100, contour), (195, segments(couche, avec_surplomb))):
            for xa, ya, xb, yb in lignes:
                n = round(np.hypot(xb - xa, yb - ya) / VITESSE_MM_PAR_POINT) + 1
                bloc = np.zeros((n + ARRET, 4))
                bloc[:n, 0], bloc[:n, 1] = np.linspace(xa, xb, n), np.linspace(ya, yb, n)
                bloc[n:, :2] = xb, yb
                bloc[:, :2] += x0, y0
                bloc[:n, 2] = puissance
                bloc[:n:10, 3] = 1  # une image toutes les 100 µs
                morceaux.append(bloc)
    fin = np.tile([*morceaux[-1][-1, :2], 0, 0], (500, 1))
    return pd.DataFrame(np.vstack([*morceaux, fin]), columns=["x", "y", "puissance", "declenchement"])


def images_du_bain(c: pd.DataFrame, couche: int, effet_45: float, hasard: np.random.Generator) -> np.ndarray:
    """Bain de 100 à 130 pixels selon la pièce, multiplié par effet_45 à moins de 0,3 mm du surplomb à 45°."""
    instants = np.flatnonzero(c["declenchement"].to_numpy() > 0)
    x, y = c["x"].to_numpy()[instants], c["y"].to_numpy()[instants] - 3.0
    piece = np.floor((x + 1) / 20)
    x = x - 20 * piece
    surface = (100 + 30 * piece / 7) * (1 + 0.05 * hasard.normal(size=len(x)))
    surface = surface * np.where((x > 6) & (y > float(bord_45(couche)) - 0.3), effet_45, 1)
    premiere = (instants == 0) | (c["puissance"].to_numpy()[instants - 1] == 0)
    surface[premiere] = 0  # le laser vient de s'allumer
    return np.where(np.arange(COTE**2) < surface[:, None], 200, 0).astype(np.uint8).reshape(-1, COTE, COTE)


def pile_tiff(images: np.ndarray) -> bytes:
    description = f"ImageJ=1.52p\nimages={len(images)}\n\0".encode()
    champs = [(256, 4, 1, COTE), (257, 4, 1, COTE), (258, 3, 1, 8 << 16), (270, 2, len(description), 200), (273, 4, 1, 300)]
    entete = b"MM\x00\x2a" + struct.pack(">IH", 8, len(champs)) + b"".join(struct.pack(">HHII", *x) for x in champs)
    return entete.ljust(200, b"\0") + description.ljust(100, b"\0") + images.tobytes()


def en_texte(table: pd.DataFrame, separateur: str = ",") -> bytes:
    """Tableau en texte, sans noms de colonnes. pyarrow écrit bien plus vite que pandas."""
    sortie = pa.BufferOutputStream()
    csv.write_csv(pa.Table.from_pandas(table.round(4), preserve_index=False), sortie, csv.WriteOptions(include_header=False, delimiter=separateur))
    return sortie.getvalue().to_pybytes()


def mesures(c: pd.DataFrame) -> bytes:
    """Fichier DAQ : 29 lignes d'en-tête, puis les positions et la puissance, en retard sur la commande."""
    m = pd.DataFrame({"x": c["x"].shift(RETARD_MIROIRS).bfill(), "y": c["y"].shift(RETARD_MIROIRS).bfill(), "lentille": 0.0,
                      "puissance": 0.95 * c["puissance"].shift(RETARD_LASER).fillna(0)})
    return b"entete\n" * 29 + en_texte(m, "\t")


def fabriquer(dossier: Path, effet_45: float) -> Path:
    """Quatre bonnes couches, une qui a perdu 25 images (204) et une d'une autre forme (207)."""
    hasard = np.random.default_rng(1)
    archives = {n: zipfile.ZipFile(dossier / f"{n}_L201-207.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=1) for n in ("XYPT", "DAQ", "MPMcameraTIF")}
    for couche, pieces, avec_surplomb, perdues in ((201, 8, True, 0), (202, 8, True, 0), (203, 8, True, 3), (204, 1, True, 25),
                                                   (205, 8, True, 0), (207, 1, False, 0)):
        c = commande(couche, pieces, avec_surplomb)
        images = images_du_bain(c, couche, effet_45, hasard)
        archives["XYPT"].writestr(f"XYPT_L{couche:04d}.csv", en_texte(c))
        archives["DAQ"].writestr(f"DAQ_{couche:04d}.txt", mesures(c))
        archives["MPMcameraTIF"].writestr(f"MPMcamera_L{couche:04d}.tif", pile_tiff(images[:len(images) - perdues]))
    archives["DAQ"].writestr("DAQ_0208.txt", "couche sans images")
    for a in archives.values():
        a.close()
    return dossier
