"""Vérifie que les liens internes des documents mènent à de vrais fichiers."""
import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
DOCUMENTS = [RACINE / "README.md", RACINE / "data" / "README.md", *sorted((RACINE / "docs").glob("*.md"))]


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda d: d.name if d.parent != RACINE / "data" else "data")
def test_liens_internes(document):
    liens = re.findall(r"\]\(([^)#]+)", document.read_text(encoding="utf-8"))
    casses = [l for l in liens if not l.startswith("http") and not (document.parent / l).exists()]
    assert not casses, f"Liens cassés : {casses}"
