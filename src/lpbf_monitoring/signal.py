"""Découpe la commande en lignes, aligne les images dessus, puis filtre les signaux ligne par ligne."""
import numpy as np
import pandas as pd
from scipy import signal

PAS_S = 1e-5            # une ligne du fichier de commande = 10 µs
CADENCE_HZ = 10_000     # images par seconde
PUISSANCE_CONTOUR_W = 100


def passages(commande: pd.DataFrame) -> pd.DataFrame:
    """Un passage = une période où le laser reste allumé. Une ligne par passage."""
    allume = np.r_[0, (commande["puissance"].to_numpy() > 0).astype(int), 0]
    debuts, fins = np.flatnonzero(np.diff(allume) == 1), np.flatnonzero(np.diff(allume) == -1) - 1
    x, y = commande["x"].to_numpy(), commande["y"].to_numpy()
    dx, dy = x[fins] - x[debuts], y[fins] - y[debuts]
    longueur = np.hypot(dx, dy)
    # Les bords du rectangle sont droits (dx ou dy nul), le remplissage est en diagonale.
    droit = np.minimum(np.abs(dx), np.abs(dy)) < 0.01
    return pd.DataFrame({"debut": debuts, "fin": fins, "longueur_mm": longueur,
                         "vitesse_mm_s": longueur / ((fins - debuts) * PAS_S),
                         "type": np.where(droit, "contour", "remplissage")})


def lignes_et_pieces(commande: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Une ligne par passage du laser, avec le numéro de sa pièce (1 à 16, dans l'ordre de fabrication).

    Chaque pièce commence par son contour. Deuxième tableau : le coin en bas à gauche de chaque pièce.
    """
    p = passages(commande)
    x, y, puissance = (commande[c].to_numpy() for c in ("x", "y", "puissance"))
    contour = puissance[p["debut"]] == PUISSANCE_CONTOUR_W
    p["type"] = np.where(contour, "contour", "remplissage")
    p["piece"] = np.cumsum(contour & ~np.r_[False, contour[:-1]])
    for nom, points in (("0", p["debut"]), ("1", p["fin"])):
        p["x" + nom], p["y" + nom] = x[points], y[points]
    c = p[contour].groupby("piece")
    coins = pd.DataFrame({"x_mm": np.minimum(c["x0"].min(), c["x1"].min()), "y_mm": np.minimum(c["y0"].min(), c["y1"].min())})
    return p, coins


def aligner_images(noires: np.ndarray, premieres: np.ndarray, attendues: int, perte_max: int) -> np.ndarray:
    """Pour chaque déclenchement de la caméra, numéro de son image dans la vidéo, ou -1 si on ne sait pas.

    noires : vrai pour les images sans bain. premieres : déclenchements qui ouvrent une ligne.
    La première image d'une ligne est toujours noire. Si elle n'est pas à sa place, des images ont été
    perdues dans la ligne d'avant : on décale la suite, et on écarte cette ligne d'avant.
    """
    numero = np.arange(attendues)
    perdues, precedente = 0, 0
    for debut in premieres:
        place = debut - perdues
        if place >= len(noires):
            break  # la vidéo s'arrête avant cette ligne
        if not noires[place]:
            candidats = [j for j in range(1, perte_max + 1) if place - j >= 0 and noires[place - j]]
            if not candidats:
                raise ValueError(f"déclenchement {debut} : début de ligne introuvable")
            numero[debut:] -= candidats[0]
            numero[precedente:debut] = -1
            perdues += candidats[0]
        precedente = debut
    numero[numero >= len(noires)] = -1
    # La vidéo se termine par une image vide, qui ne montre aucun bain.
    derniere = len(noires) - 1
    if noires[derniere] and derniere + perdues not in premieres:
        numero[numero == derniere] = -1
    return numero


def filtrer(valeurs: np.ndarray, segments: np.ndarray, cadence_hz: float, reglages: dict) -> np.ndarray:
    """Filtre chaque segment séparément : médian, puis Butterworth aller-retour.

    segments : numéro du segment de chaque valeur (mêmes numéros à la suite). Un segment = une ligne
    du laser, sans arrêt au milieu. Le médian enlève les pics isolés. Le Butterworth enlève les variations
    rapides ; passé dans les deux sens, il ne décale pas le signal dans le temps.
    Un segment trop court pour le Butterworth garde seulement le médian.
    """
    sos = signal.butter(reglages["butterworth_ordre"], reglages["butterworth_coupure_hz"], fs=cadence_hz, output="sos")
    demi = reglages["mediane_images"] // 2
    resultat = np.empty(len(valeurs), dtype=float)
    limites = np.r_[0, np.flatnonzero(np.diff(segments)) + 1, len(valeurs)]
    for a, b in zip(limites[:-1], limites[1:]):
        # Aux deux bouts, on répète la valeur du bord pour garder la même longueur.
        borde = np.pad(np.asarray(valeurs[a:b], dtype=float), demi, mode="edge")
        lisse = np.median(np.lib.stride_tricks.sliding_window_view(borde, 2 * demi + 1), axis=1)
        if b - a >= reglages["images_min_par_segment"]:
            lisse = signal.sosfiltfilt(sos, lisse)
        resultat[a:b] = lisse
    return resultat


def retards(commande: pd.DataFrame, mesures: pd.DataFrame, lignes: pd.DataFrame) -> dict:
    """Retard du laser et des miroirs sur la commande, en points de 10 µs."""
    d, f = lignes["debut"].to_numpy(), lignes["fin"].to_numpy()
    puissance = mesures["puissance"].to_numpy()
    fin_max = len(puissance) - 400
    allumage = np.array([50 + np.argmax(puissance[a + 50:a + 400] > 10) for a in d if a < fin_max])
    # Miroirs : décalage qui donne le plus petit écart de position, une fois enlevé le décalage moyen.
    points = np.concatenate([np.arange(a, b + 1) for a, b in zip(d, f) if b < fin_max])
    axe = "y" if np.abs(lignes["y1"] - lignes["y0"]).sum() > np.abs(lignes["x1"] - lignes["x0"]).sum() else "x"
    voulu, mesure = commande[axe].to_numpy(), mesures[axe].to_numpy()
    pente = np.polyfit(voulu[points], mesure[points + 128], 1)  # la machine réduit les distances d'environ 1 %
    essais = range(110, 146)
    ecarts = [np.std(mesure[points + s] - np.polyval(pente, voulu[points])) for s in essais]
    return {"retard_laser_min": int(allumage.min()), "retard_laser_max": int(allumage.max()),
            "retard_miroirs": int(essais[int(np.argmin(ecarts))]), "ecart_position_um": float(1000 * min(ecarts)),
            "echelle_mesuree": float(pente[0]), "puissance_palier_w": float(np.median(puissance[points + 150]))}
