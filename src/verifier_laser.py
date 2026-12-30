"""Partie A : la puissance mesurée suit-elle la puissance commandée ?

Usage : python src/verifier_laser.py
Écrit docs/resultats/05_laser.json. Aucune image du bain n'est utilisée.
"""
import json
import zipfile

import numpy as np

from lpbf_monitoring.signal import PAS_S, passages
from mesurer_bain import CODEURS, lire_codeurs
from verifier_commandes import ARCHIVE, RESULTATS, lire_commande

PAS_US = PAS_S * 1e6
MONTEE = 30        # points (300 µs) laissés de côté au début de chaque ligne pour mesurer le retard
RETARD_MAX = 20    # points
PART_ATTEINTE = 0.95
VARIATION_MIN_W = 1  # en dessous, la puissance est trop stable pour voir un décalage


def retard(commande: np.ndarray, mesure: np.ndarray, lignes: np.ndarray) -> tuple[int, float, float] | None:
    """Décalage (en points) qui aligne le mieux les deux puissances, et corrélations avec et sans lui.

    Renvoie None si la puissance varie trop peu.
    """
    points = np.concatenate([np.arange(d + MONTEE, f - RETARD_MAX) for d, f in lignes if f - d > 2 * MONTEE])
    if commande[points].std() < VARIATION_MIN_W:
        return None
    r = [float(np.corrcoef(commande[points], mesure[points + s])[0, 1]) for s in range(RETARD_MAX)]
    return int(np.argmax(r)), max(r), r[0]


def montee(commande: np.ndarray, mesure: np.ndarray, lignes: np.ndarray) -> list[int]:
    """Nombre de points avant d'atteindre 95 % de la puissance commandée, ligne par ligne."""
    return [int(np.argmax(mesure[d:f + 1] >= PART_ATTEINTE * commande[d])) for d, f in lignes
            if (mesure[d:f + 1] >= PART_ATTEINTE * commande[d]).any()]


def main() -> None:
    retards, avec, sans, montees = [], [], [], []
    with zipfile.ZipFile(ARCHIVE) as commandes, zipfile.ZipFile(CODEURS) as codeurs:
        for plot in range(1, 56):
            c = lire_commande(commandes, plot)
            p = passages(c)
            lignes = p.loc[p["type"] == "remplissage", ["debut", "fin"]].to_numpy()
            puissance, mesure = c["puissance"].to_numpy(), lire_codeurs(codeurs, plot)["puissance"].to_numpy()
            if puissance[puissance > 0].std() == 0:  # référence : puissance constante, on mesure la montée
                montees += montee(puissance, mesure, lignes)
            elif resultat := retard(puissance, mesure, lignes):
                retards.append(resultat[0])
                avec.append(resultat[1])
                sans.append(resultat[2])
    resume = {
        "plots_utilises_retard": len(retards),
        "retard_us": {"median": float(np.median(retards)) * PAS_US, "min": min(retards) * PAS_US, "max": max(retards) * PAS_US},
        "correlation_mediane_avec_retard": round(float(np.median(avec)), 4),
        "correlation_mediane_sans_retard": round(float(np.median(sans)), 4),
        "lignes_mesurees_montee": len(montees),
        "montee_a_95_pct_us": {"median": float(np.median(montees)) * PAS_US,
                               "min": min(montees) * PAS_US, "max": max(montees) * PAS_US},
    }
    (RESULTATS / "05_laser.json").write_text(json.dumps(resume, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resume, indent=2))


if __name__ == "__main__":
    main()
