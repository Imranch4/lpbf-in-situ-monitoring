"""L'outil complet, lancé comme dans un terminal, sur une fabrication inventée dont on connaît la réponse."""
import argparse

import pandas as pd
import pytest
import yaml

from fabrication_inventee import fabriquer
from lpbf_monitoring.__main__ import lire_couches, main
from lpbf_monitoring.io import REGLES, RACINE, charger, fusionner, trouver_couches
from lpbf_monitoring.report import cartes_de_controle, differences, nom_du_controle, nombre, plages

EFFET = 1.20


@pytest.fixture(scope="module")
def essai(tmp_path_factory):
    """Une seule analyse pour tous les tests qui lisent ses résultats."""
    dossier = tmp_path_factory.mktemp("fabrication")
    build, sortie = dossier / "essai", dossier / "sortie"
    build.mkdir()
    fabriquer(build, EFFET)
    assert main(["analyse", "--build", str(build), "--sortie", str(sortie)]) == 0
    return build, sortie


def resultats_prevus(sortie) -> pd.DataFrame:
    t = pd.read_csv(sortie / "tests.csv")
    return t[t["analyse"] == "test_prevu"].set_index(["zone", "indicateur"])


# --- L'analyse complète ---

def test_l_outil_retrouve_l_effet_connu(essai):
    t = resultats_prevus(essai[1])
    surplomb, cylindre = t.loc[("surplomb_45", "surface")], t.loc[("cylindre", "surface")]
    assert surplomb["ecart_pct"] == pytest.approx(100 * (EFFET - 1), abs=2)
    assert surplomb["pieces_en_hausse"] == surplomb["pieces"] == 8
    assert surplomb["conclusion"] == "effet net"
    assert abs(cylindre["ecart_pct"]) < 2
    assert cylindre["conclusion"] == "pas d'effet important"


def test_couches_ecartees_avec_leur_raison(essai):
    c = pd.read_csv(essai[1] / "couches.csv", keep_default_na=False).set_index("couche")["ecartee"]
    assert c[[201, 202, 203, 205]].tolist() == [""] * 4
    assert "25 images perdues" in c[204]
    assert "forme attendue" in c[207]


def test_fichiers_de_sortie(essai):
    sortie = essai[1]
    attendus = {"rapport.md", "tests.csv", "pieces.csv", "couches.csv", "carte_de_controle.csv", "reglages.yaml", "figures", "couches"}
    assert {f.name for f in sortie.iterdir()} == attendus
    texte = (sortie / "rapport.md").read_text(encoding="utf-8")
    assert "4 (201 à 203, 205)" in texte and "204 (25 images perdues, limite 20)" in texte
    assert "Pas assez de couches" in texte  # trois couches impaires : pas de carte de contrôle
    for figure in ("ecarts", "cartes"):
        assert f"figures/{figure}.png" in texte and (sortie / "figures" / f"{figure}.png").stat().st_size > 10_000
    # Il ne reste aucun fichier provisoire à côté des couches préparées.
    assert {f.suffix for f in (sortie / "couches").iterdir()} == {".json", ".parquet"}


def test_deuxieme_passage_plus_rapide_et_identique(essai, capsys):
    build, sortie = essai
    avant = (sortie / "tests.csv").read_bytes()
    assert main(["analyse", "--build", str(build), "--sortie", str(sortie)]) == 0
    assert capsys.readouterr().out.count("déjà prête") == 5  # la couche 207 est en erreur : elle est réessayée
    assert (sortie / "tests.csv").read_bytes() == avant


def test_reglage_change_visible_dans_le_rapport(essai, tmp_path, capsys):
    build, sortie = essai
    reglages = tmp_path / "mes_reglages.yaml"
    reglages.write_text("partie_b:\n  seuil_surface_pct: 30\n", encoding="utf-8")
    assert main(["analyse", "--build", str(build), "--sortie", str(sortie), "--config", str(reglages)]) == 0
    assert "déjà prête" in capsys.readouterr().out  # ce réglage n'oblige pas à relire les images
    assert resultats_prevus(sortie).loc[("surplomb_45", "surface"), "conclusion"] == "effet réel mais faible"
    assert "`partie_b.seuil_surface_pct` : 30 au lieu de 5" in (sortie / "rapport.md").read_text(encoding="utf-8")


def test_reglage_du_bain_relit_les_images(essai, tmp_path, capsys):
    build, _ = essai
    reglages = tmp_path / "seuil.yaml"
    sortie = tmp_path / "sortie"
    options = ["analyse", "--build", str(build), "--sortie", str(sortie), "--couches", "201"]
    assert main(options) == 0
    reglages.write_text("bain:\n  seuil_gris: 90\n", encoding="utf-8")
    capsys.readouterr()
    assert main([*options, "--config", str(reglages)]) == 0
    assert "déjà prête" not in capsys.readouterr().out


def test_une_seule_couche_paire(essai, tmp_path):
    """Rien à tester dans le sens principal : le rapport le dit, sans planter."""
    sortie = tmp_path / "sortie"
    assert main(["analyse", "--build", str(essai[0]), "--sortie", str(sortie), "--couches", "202"]) == 0
    texte = (sortie / "rapport.md").read_text(encoding="utf-8")
    assert texte.count("pas de test") == 2 and "figures/ecarts.png" not in texte
    assert not (sortie / "figures" / "ecarts.png").exists()


# --- Messages d'erreur ---

@pytest.mark.parametrize("options, message", [
    (["--couches", "201-203,300"], "couches absentes ou incomplètes : 300. Couches complètes : 201 à 205, 207"),
    (["--couches", "208"], "incomplètes : 208"),
    (["--couches", "204"], "aucune couche utilisable"),
    (["--config", "absent.yaml"], "absent.yaml"),
])
def test_erreurs_claires(essai, tmp_path, capsys, options, message):
    assert main(["analyse", "--build", str(essai[0]), "--sortie", str(tmp_path / "s"), *options]) == 1
    assert message in capsys.readouterr().err


def test_dossier_sans_donnees(tmp_path, capsys):
    assert main(["analyse", "--build", str(tmp_path / "rien"), "--sortie", str(tmp_path / "s")]) == 1
    assert "dossier introuvable" in capsys.readouterr().err
    assert main(["analyse", "--build", str(tmp_path), "--sortie", str(tmp_path / "s")]) == 1
    assert "aucune couche" in capsys.readouterr().err
    (tmp_path / "XYPT.zip").write_bytes(b"archive coupee")
    with pytest.raises(ValueError, match="illisible"):
        trouver_couches(tmp_path)


def test_couches_choisies_au_mauvais_endroit(tmp_path, capsys):
    reglages = tmp_path / "r.yaml"
    reglages.write_text("partie_b:\n  couches: [1, 25]\n", encoding="utf-8")
    assert main(["analyse", "--build", str(tmp_path), "--config", str(reglages)]) == 1
    assert "--couches" in capsys.readouterr().err


# --- Petites fonctions ---

def test_lire_couches():
    assert lire_couches("201-203,210") == [201, 202, 203, 210]
    for faux in ("abc", "205-201", "201-", "", "1,,2", "-3"):
        if faux == "201-":
            assert lire_couches(faux) == [201]
            continue
        with pytest.raises(argparse.ArgumentTypeError):
            lire_couches(faux)


def test_fusionner_les_reglages():
    regles = charger()
    neuf = fusionner(regles, {"partie_b": {"filtre": {"mediane_images": 7}}})
    assert neuf["partie_b"]["filtre"] == regles["partie_b"]["filtre"] | {"mediane_images": 7}
    assert differences(neuf, regles) == ["`partie_b.filtre.mediane_images` : 7 au lieu de 5"]
    assert differences(regles, regles) == [] and regles["partie_b"]["filtre"]["mediane_images"] == 5
    for faux, message in (({"partie_b": {"seuil_surfaces_pct": 5}}, "inconnu : partie_b.seuil_surfaces_pct"),
                          ({"alpha": "petit"}, "il faut un nombre"), ({"bain": 80}, "bain"), ({"bain": {"seuils_de_controle": 60}}, "forme")):
        with pytest.raises(ValueError, match=message):
            fusionner(regles, faux)


def test_yaml_mal_ecrit(tmp_path):
    (tmp_path / "r.yaml").write_text("bain: [1, 2", encoding="utf-8")
    with pytest.raises(ValueError, match="mal écrit"):
        charger(tmp_path / "r.yaml")


def test_regles_dans_le_depot():
    assert REGLES.is_file() and yaml.safe_load(REGLES.read_text(encoding="utf-8")) == charger()


def test_ecriture_des_nombres_et_des_noms():
    assert plages([205, 201, 202, 203]) == "201 à 203, 205"
    assert [nombre(-0.04, signe=True), nombre(-5.23), nombre(8, signe=True)] == ["0,0", "−5,2", "+8,0"]
    assert nom_du_controle("sans_4_premieres_images") == "Sans les 4 premières images"
    assert nom_du_controle("seuil_gris_60") == "Seuil de gris 60" and nom_du_controle("zone_5_couches") == "Zone de 5 couches"


def test_figure_de_carte_de_controle(tmp_path):
    """Avec les résultats publiés de l'étape 8, dont certains points sont très loin des limites."""
    fig = cartes_de_controle(pd.read_csv(RACINE / "docs" / "resultats" / "08_carte_de_controle.csv"), 3)
    for ax in fig.axes:
        bas, haut = ax.get_ylim()
        assert all(bas <= y <= haut for ligne in ax.lines[1:] for y in ligne.get_ydata())
        assert 4 <= len(ax.get_yticks()) <= 14
