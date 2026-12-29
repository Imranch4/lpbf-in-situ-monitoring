"""Télécharge les fichiers de la partie A et contrôle chacun d'eux.

Usage : python src/telecharger_partie_a.py            (affiche la taille, ne télécharge rien)
        python src/telecharger_partie_a.py --oui      (télécharge environ 3,6 Go)

Le NIST publie l'empreinte SHA-256 de chaque fichier : une suite de caractères qui change
si un seul octet est abîmé. Un fichier n'est gardé que si son empreinte est la bonne.
"""
import argparse
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CATALOGUE = "https://data.nist.gov/rmm/records/mds2-2507"
DOSSIER = Path(__file__).resolve().parent.parent / "data" / "raw" / "partie_a"
ARCHIVES = {"RHF_Command.zip", "RHF_Encoder.zip", "RHF_Analysis_Results.zip"}
MORCEAU = 1 << 20  # lecture par morceaux de 1 Mo, pour ne pas remplir la mémoire


def lire_catalogue() -> list[dict]:
    with urllib.request.urlopen(CATALOGUE, timeout=60) as reponse:
        catalogue = json.load(reponse)
    return [c for c in catalogue["ResultData"][0]["components"] if "downloadURL" in c]


def a_prendre(composants: list[dict]) -> list[dict]:
    return [c for c in composants if c["filepath"] in ARCHIVES or c["filepath"].endswith(".avi")]


def empreinte(fichier: Path) -> str:
    with fichier.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def telecharger(composant: dict, dossier: Path = DOSSIER, essais: int = 3) -> str:
    destination = dossier / Path(composant["filepath"]).name
    if composant["filepath"].endswith(".avi"):
        destination = dossier / "videos" / destination.name
    attendue = composant["checksum"]["hash"].lower()
    if destination.exists() and empreinte(destination) == attendue:
        return f"{destination.name} : déjà là"
    destination.parent.mkdir(parents=True, exist_ok=True)
    provisoire = destination.with_suffix(".partiel")
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(composant["downloadURL"], timeout=60) as reponse, provisoire.open("wb") as f:
                while bloc := reponse.read(MORCEAU):
                    f.write(bloc)
            if empreinte(provisoire) == attendue:
                provisoire.replace(destination)
                return f"{destination.name} : ok"
        except OSError as erreur:
            if essai == essais:
                raise RuntimeError(f"{destination.name} : {erreur}") from erreur
    raise RuntimeError(f"{destination.name} : empreinte différente de celle du NIST après {essais} essais")


def main() -> None:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--oui", action="store_true", help="lance vraiment le téléchargement")
    options = analyseur.parse_args()
    composants = a_prendre(lire_catalogue())
    total = sum(c["size"] for c in composants) / 1e9
    print(f"{len(composants)} fichiers, {total:.2f} Go au total", flush=True)
    if not options.oui:
        print("Rien n'a été téléchargé. Ajoutez --oui pour lancer.")
        return
    with ThreadPoolExecutor(max_workers=4) as equipe:
        for message in equipe.map(telecharger, composants):
            print(message, flush=True)


if __name__ == "__main__":
    main()
