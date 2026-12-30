"""Vérifie que ni secret ni donnée ne peut partir sur GitHub."""
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
TAILLE_MAX_MO = 5


def est_ignore(chemin: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", chemin], cwd=RACINE)
    assert r.returncode in (0, 1), "git check-ignore n'a pas fonctionné"
    return r.returncode == 0


@pytest.mark.parametrize(
    "chemin",
    [".env", ".env.local", "data/raw/notice.pdf", "data/raw/partie_a/RHF_MPM_P01.avi", "data/processed/bain.parquet",
     "docs/couche.tif", "figures/film.mp4", "notebooks/piece.stl", "src/XYPT_L001-025.zip",
     "sorties/partie_b/tests.csv"],
)
def test_fichier_bloque(chemin):
    assert est_ignore(chemin)


@pytest.mark.parametrize(
    "chemin",
    ["README.md", "data/README.md", "src/verifier_poste.py", "figures/exemple.png", "notebooks/exploration.ipynb",
     "docs/rapport.pdf"],
)
def test_fichier_autorise(chemin):
    assert not est_ignore(chemin)


def test_aucun_fichier_lourd():
    suivis = subprocess.run(
        ["git", "ls-files", "-z"], cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.split("\0")
    lourds = [f for f in suivis if f and (RACINE / f).is_file() and (RACINE / f).stat().st_size > TAILLE_MAX_MO * 1e6]
    assert not lourds, f"Fichiers de plus de {TAILLE_MAX_MO} Mo : {lourds}"
