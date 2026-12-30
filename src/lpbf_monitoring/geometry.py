"""Géométrie des 16 pièces X16 : où est le métal, et combien il y en a dessous.

Repère d'une pièce, en mm : x de 0 à 9, y de 0 à 5. Dimensions lues sur les notices,
puis contrôlées dans les fichiers de commande (`src/verifier_partie_b.py`).
"""
import numpy as np

EPAISSEUR_MM = 0.02
LONGUEUR_MM, LARGEUR_MM = 9.0, 5.0
FIN_CYLINDRE_MM, DEBUT_SURPLOMB_MM = 3.0, 6.0  # x < 3 : côté cylindre ; x > 6 : côté surplomb à 45°
RAYON_MM, CENTRE_MM = 2.0, 2.5                 # cylindre couché, à mi-hauteur et mi-largeur
DEBUT_45_MM = 1.0                              # hauteur où le surplomb à 45° commence


def hauteur(couche):
    """Hauteur du bas de la couche : c'est là que la machine coupe la forme de la pièce."""
    return (np.asarray(couche) - 1) * EPAISSEUR_MM


def demi_ouverture(couche):
    """Demi-largeur du trou du cylindre à cette couche."""
    return np.sqrt(np.maximum(RAYON_MM**2 - (hauteur(couche) - CENTRE_MM) ** 2, 0))


def bord_45(couche):
    """Position y du bord du surplomb à 45° (5 mm tant qu'il n'a pas commencé)."""
    z = hauteur(couche)
    return np.where(z < DEBUT_45_MM - 1e-9, LARGEUR_MM, np.minimum(z, LARGEUR_MM))


def metal(x, y, couche, marge: float = 1e-6):
    """Vrai là où la couche contient du métal."""
    dans_le_trou = (x < FIN_CYLINDRE_MM) & (np.abs(y - CENTRE_MM) < demi_ouverture(couche) - marge)
    dans_l_encoche = (x > DEBUT_SURPLOMB_MM) & (y > bord_45(couche) + marge)
    return ~dans_le_trou & ~dans_l_encoche


def ramener_au_metal(x, y, couche):
    """Déplace sur le bord un point tombé juste à côté : le laser déborde de quelques micromètres."""
    y = np.clip(y, 0, LARGEUR_MM)
    y = np.where(x > DEBUT_SURPLOMB_MM, np.minimum(y, bord_45(couche)), y)
    trou = demi_ouverture(couche)
    dans = (x < FIN_CYLINDRE_MM) & (np.abs(y - CENTRE_MM) < trou)
    return np.where(dans, np.where(y < CENTRE_MM, CENTRE_MM - trou, CENTRE_MM + trou), y)


def couches_dessous(x, y, couche: int, maximum: int = 50):
    """Nombre de couches de métal qui se suivent juste sous ce point, compté jusqu'au maximum."""
    x = np.asarray(x, dtype=float)
    y = ramener_au_metal(x, np.asarray(y, dtype=float), couche)
    nombre, continu = np.zeros(x.shape, dtype=int), np.ones(x.shape, dtype=bool)
    for n in range(1, maximum + 1):
        continu &= metal(x, y, couche - n)
        nombre += continu
    return nombre


def largeur_zone_45(couches_metal_max: int) -> float:
    """À 45°, chaque couche dépasse la précédente de sa propre épaisseur."""
    return (couches_metal_max + 1) * EPAISSEUR_MM


def largeur_zone_cylindre(couche: int, couches_metal_max: int) -> float:
    """Largeur du bord du cylindre qui a au plus ce nombre de couches de métal dessous."""
    return float(demi_ouverture(couche - couches_metal_max - 1) - demi_ouverture(couche))
