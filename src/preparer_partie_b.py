"""Partie B : mesure le bain sur 2,1 millions d'images et place chaque image dans sa pièce.

Usage : python src/preparer_partie_b.py
Écrit data/processed/partie_b/L0201.parquet à L0225.parquet (non publiés, on les recalcule)
et docs/resultats/07_alignement.csv : le contrôle de chaque couche.
Le calcul d'une couche est dans lpbf_monitoring/prepare.py.
"""
import pandas as pd

from lpbf_monitoring.io import charger, trouver_couches
from lpbf_monitoring.prepare import preparer_couches
from verifier_commandes import RACINE, RESULTATS
from verifier_partie_b import DOSSIER

SORTIE = RACINE / "data" / "processed" / "partie_b"


def main() -> None:
    regles = charger()
    debut, fin = regles["partie_b"]["couches"]
    trouvees = trouver_couches(DOSSIER)
    controles = []
    # Quatre couches à la fois : environ 7 Go de fichiers provisoires et 3 Go de mémoire.
    for c in preparer_couches({c: trouvees[c] for c in range(debut, fin + 1)}, SORTIE, regles, processus=4):
        if "erreur" in c:
            raise SystemExit(f"couche {c['couche']} : {c['erreur']}")
        c.pop("reprise", None)
        controles.append(c)
        print(f"couche {c['couche']} : {c['images']} images, {c['images_perdues']} perdues", flush=True)
    pd.DataFrame(controles).round(4).to_csv(RESULTATS / "07_alignement.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
