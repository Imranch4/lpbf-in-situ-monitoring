"""Vérifie le rapport sans navigateur : résultats lus, références, PDF à jour."""
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import ecrire_rapport as er  # noqa: E402


def test_tous_les_reperes_sont_remplis():
    html = er.assembler({})
    assert "{{" not in html and "}}" not in html and "[@" not in html
    assert "9,5\u00a0% plus grand" in html and "ajoute 13\u00a0points" in html
    assert "+10,1\u00a0% sur le premier lot, −1,4\u00a0% sur le second" in html  # jamais l'un sans l'autre dans le résumé


def test_le_pdf_correspond_au_texte_et_aux_figures():
    assert er.EMPREINTE.read_text(encoding="utf-8").strip() == er.empreinte(), "Relancer python src/ecrire_rapport.py"


def test_le_pdf_a_la_longueur_prevue_et_un_sommaire_juste():
    pdf = er.SORTIE.read_bytes()
    assert len(er.objets_page(pdf)) in er.PAGES
    pages = er.pages_des_titres(pdf)
    dans_l_ordre = [pages[nom] for nom in [*(f"s{n}" for n in range(1, 11)), "ref"]]
    assert dans_l_ordre == sorted(dans_l_ordre) and 1 < dans_l_ordre[0] and dans_l_ordre[-1] <= len(er.objets_page(pdf))


def test_signets_en_double():
    pdf = b"/Title (1. Contexte1. Contexte)\n/Title <FEFF00E900E9>\n/Title (Un titre)\n"
    corrige = er.corriger_signets(pdf)
    assert len(corrige) == len(pdf)
    assert corrige.split() == b"/Title (1. Contexte) /Title <FEFF00E9> /Title (Un titre)".split()


def test_chaque_figure_existe_et_les_numeros_se_suivent():
    html = er.assembler({})
    figures = re.findall(er.FIGURE, html)
    assert all((RACINE / "figures" / f).exists() for f in figures)
    assert [int(n) for n in re.findall(r"<b>Figure (\d+)\.</b>", html)] == list(range(1, len(figures) + 1))


def test_references_numerotees_dans_l_ordre():
    html = er.assembler({})
    texte, liste = html.split('id="ref"')
    cites = [int(n) for n in re.findall(r'<a href="#\w+">(\d+)</a>', texte)]
    assert list(dict.fromkeys(cites)) == list(range(1, len(er.REFERENCES) + 1))
    assert liste.count("<li id=") == len(er.REFERENCES)


@pytest.mark.parametrize("nombre, forme, attendu", [
    (9.54, "1", "9,5"), (10.0763, "+1", "+10,1"), (-17.7, "+1", "−17,7"), (-8.27, "abs0", "8"),
    (426, "mm2", "0,43"), (2149808, "0", "2\u202f149\u202f808")])
def test_affichage_des_nombres(nombre, forme, attendu):
    assert er.afficher(nombre, forme) == attendu


def test_resultat_introuvable_refuse():
    with pytest.raises(KeyError):
        er.valeur("06_partie_a:inconnu")
    with pytest.raises(ValueError, match="0 lignes"):
        er.valeur("08_debut_et_fin:inconnu/début/surface/ecart_pct")


def test_cadence_annoncee():
    """« 48 à 67 secondes par couche, soit 3 à 4 fois plus » : 20 à 28 minutes pour 25 couches."""
    trace = er.valeur("11_cadence:duree_trace_s.moyenne")
    par_couche = [minutes * 60 / er.valeur("11_cadence:couches") for minutes in (20, 28)]
    assert [round(s) for s in par_couche] == [48, 67]
    assert [round(s / trace) for s in par_couche] == [3, 4]
