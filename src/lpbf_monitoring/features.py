"""Mesure le bain sur chaque image, place l'image dans sa pièce, puis résume chaque zone par pièce."""
import numpy as np
import pandas as pd
from scipy import ndimage

from .geometry import (CENTRE_MM, DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM, LARGEUR_MM, couches_dessous, largeur_zone_45,
                       largeur_zone_cylindre)

LOT = 1000        # images lues à la fois : 14 Mo
MARGE_MM = 1e-5   # évite qu'un arrondi fasse changer de zone un point posé sur la limite
ZONES = ["surplomb_45", "temoin_45", "cylindre", "temoin_cylindre", "massif"]
VOISINS = np.zeros((3, 3, 3), dtype=int)
VOISINS[1] = 1  # deux pixels se touchent (coins compris) seulement s'ils sont dans la même image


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


def mesurer_pile(pile: np.ndarray, regles: dict) -> pd.DataFrame:
    """Mesure toutes les images d'une couche, par lots, pour ne jamais tout charger en mémoire."""
    morceaux = []
    for debut in range(0, len(pile), LOT):
        images = np.asarray(pile[debut:debut + LOT])
        mesures = mesurer(images, regles["seuil_gris"])
        for seuil in regles["seuils_de_controle"]:
            mesures[f"surface_px_{seuil}"] = (images > seuil).sum((1, 2))
        morceaux.append(pd.DataFrame(mesures))
    return pd.concat(morceaux, ignore_index=True)


def situer(commande: pd.DataFrame, mesures: pd.DataFrame, lignes: pd.DataFrame, coins: pd.DataFrame,
           couche: int, regles: dict) -> pd.DataFrame:
    """Pour chaque déclenchement : ligne, pièce, position dans la pièce et couches de métal dessous."""
    instants = np.flatnonzero(commande["declenchement"].to_numpy() > 0)
    ligne = np.searchsorted(lignes["debut"].to_numpy(), instants, side="right") - 1
    table = pd.DataFrame({"couche": couche, "ligne": ligne, "piece": lignes["piece"].to_numpy()[ligne],
                          "type": lignes["type"].to_numpy()[ligne]})
    table["rang"] = table.groupby("ligne").cumcount()
    # Quand la caméra prend l'image, les miroirs sont en retard de quelques points sur la commande.
    ici = np.maximum(instants - (regles["retard_miroirs_points"] - regles["retard_camera_points"]), 0)
    for axe in "xy":
        table[f"{axe}_mm"] = commande[axe].to_numpy()[ici] - coins[f"{axe}_mm"].reindex(table["piece"]).to_numpy()
    apres = np.minimum(instants + regles["retard_camera_points"], len(mesures) - 1)
    table["puissance_mesuree_w"] = mesures["puissance"].to_numpy()[apres]
    table["couches_dessous"] = couches_dessous(table["x_mm"].to_numpy(), table["y_mm"].to_numpy(), couche,
                                               regles["couches_metal_min_temoin"])
    return table


def ranger(table: pd.DataFrame, couche: int, couches_metal_max: int, couches_metal_temoin: int) -> np.ndarray:
    """Nom de la zone de chaque image, ou chaîne vide.

    Le témoin a la même largeur que le surplomb, le long de la paroi verticale opposée, du même côté de la pièce.
    """
    x, y, dessous = (table[c].to_numpy() for c in ("x_mm", "y_mm", "couches_dessous"))
    droite, gauche = x > DEBUT_SURPLOMB_MM, x < FIN_CYLINDRE_MM
    paroi = np.minimum(np.abs(y), np.abs(LARGEUR_MM - y))  # distance à la paroi verticale la plus proche
    zone = np.full(len(table), "", dtype=object)
    interieur = ~droite & ~gauche & (np.abs(y - CENTRE_MM) < LARGEUR_MM / 2 - 1)
    zone[interieur] = "massif"
    zone[droite & (dessous <= couches_metal_max)] = "surplomb_45"
    zone[gauche & (dessous <= couches_metal_max)] = "cylindre"
    solide = dessous >= couches_metal_temoin
    zone[droite & solide & (np.abs(y) < largeur_zone_45(couches_metal_max) - MARGE_MM)] = "temoin_45"
    zone[gauche & solide & (paroi < largeur_zone_cylindre(couche, couches_metal_max) - MARGE_MM)] = "temoin_cylindre"
    return zone


def mettre_en_zones(table: pd.DataFrame, largeur: int, temoin: int) -> np.ndarray:
    """Même rangement que ranger, sur plusieurs couches à la fois."""
    zone = np.empty(len(table), dtype=object)
    for couche, place in table.groupby("couche").indices.items():
        zone[place] = ranger(table.iloc[place], couche, largeur, temoin)
    return zone


def par_piece(table: pd.DataFrame, zone: np.ndarray, surface: str = "surface_px") -> pd.DataFrame:
    """Une valeur par pièce et par zone : surface moyenne, intensité moyenne, dispersion de la surface (%)."""
    g = table[zone != ""].groupby(["piece", zone[zone != ""]])
    return pd.DataFrame({"surface": g[surface].mean(), "intensite": g["intensite"].mean(),
                         "dispersion": 100 * g[surface].std() / g[surface].mean(), "images": g.size()})
