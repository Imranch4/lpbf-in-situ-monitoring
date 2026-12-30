"""Ligne de commande.

Exemple : python -m lpbf_monitoring analyse --build data/raw/partie_b
"""
import argparse
import sys
import time
from pathlib import Path

from .io import charger


def lire_couches(texte: str) -> list[int]:
    """« 201-205,210 » devient [201, 202, 203, 204, 205, 210]."""
    couches = []
    for morceau in texte.split(","):
        debut, _, fin = morceau.partition("-")
        if not debut.strip().isdigit() or (fin and not fin.strip().isdigit()) or int(fin or debut) < int(debut):
            raise argparse.ArgumentTypeError(f"« {texte} » n'est pas une liste de couches. Exemple : 201-205,210")
        couches += range(int(debut), int(fin or debut) + 1)
    return sorted(set(couches))


def au_moins_un(texte: str) -> int:
    if not texte.isdigit() or int(texte) < 1:
        raise argparse.ArgumentTypeError("il faut un nombre entier, 1 ou plus")
    return int(texte)


def options() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m lpbf_monitoring", description="Analyse les signaux in situ d'une fabrication LPBF.")
    a = parser.add_subparsers(dest="commande", required=True).add_parser(
        "analyse", help="mesure le bain de fusion, compare les surplombs aux parois témoins et écrit un rapport")
    a.add_argument("--build", type=Path, required=True, help="dossier qui contient les archives .zip du NIST (XYPT, DAQ et images TIF)")
    a.add_argument("--sortie", type=Path, help="dossier des résultats (par défaut : sorties/<nom du dossier>)")
    a.add_argument("--couches", type=lire_couches, help="couches à analyser, par exemple 201-205,210 (par défaut : toutes)")
    a.add_argument("--config", type=Path, help="fichier YAML avec seulement les réglages à changer")
    a.add_argument("--processus", type=au_moins_un, default=2, help="couches traitées en même temps (par défaut : 2)")
    return parser


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(errors="replace")  # certaines consoles Windows ne savent pas tout afficher
    o = options().parse_args(arguments)
    debut = time.perf_counter()
    try:
        regles = charger(o.config)
        if regles["partie_b"]["couches"] != charger()["partie_b"]["couches"]:
            raise ValueError("les couches se choisissent avec --couches, pas dans le fichier de réglages")
        from .pipeline import analyser  # chargé ici : « --help » répond tout de suite
        rapport = analyser(o.build, o.sortie or Path("sorties") / o.build.resolve().name, regles, o.couches, o.processus,
                           dire=lambda texte: print(texte, flush=True))
    except (ValueError, OSError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    print(f"Rapport écrit en {time.perf_counter() - debut:.0f} s : {rapport}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
