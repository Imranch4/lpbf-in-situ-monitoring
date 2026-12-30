"""Aligner les images sur les commandes du laser, puis filtrer les signaux ligne par ligne."""
import numpy as np
from scipy import signal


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
