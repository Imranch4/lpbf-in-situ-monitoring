# Du laser à la pièce : analyse statistique des signaux in situ en LPBF

[![Tests](https://github.com/Imranch4/lpbf-in-situ-monitoring/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/lpbf-in-situ-monitoring/actions/workflows/tests.yml)

**Quels signaux un ingénieur procédé doit-il surveiller pendant la fabrication ?**

En fusion laser sur lit de poudre (LPBF), un laser fait fondre une fine couche de poudre métallique, puis la suivante, jusqu'à former la pièce. Le métal liquide sous le laser s'appelle le bain de fusion. Une caméra rapide le filme : ce sont des signaux in situ, c'est-à-dire mesurés pendant la fabrication.

Le projet pose deux questions, sur deux expériences du NIST analysées séparément :

- **A.** Adapter la puissance du laser à la chaleur accumulée rend-il le bain de fusion plus régulier ? (55 plots tracés sur une plaque nue)
- **B.** Le bain de fusion se comporte-t-il autrement dans les surplombs, et cela se voit-il dans la tomographie X ? (16 pièces)

## Avancement

- [x] 0. Préparation ([détails](docs/00_preparation.md))
- [x] 1. Comprendre le procédé ([détails](docs/01_comprendre_le_procede.md))
- [x] 2. Vérifier les données ([détails](docs/02_verifier_les_donnees.md))
- [x] 3. Étude bibliographique ([détails](docs/03_bibliographie.md))
- [x] 4. Cahier des charges ([détails](docs/04_cahier_des_charges.md))
- [x] 5. Partie A : mesurer le bain de fusion ([détails](docs/05_mesurer_le_bain.md))
- [x] 6. Partie A : puissance adaptée et bain de fusion ([détails](docs/06_puissance_et_regularite.md))
- [x] 7. Partie B : aligner et filtrer les signaux ([détails](docs/07_aligner_et_filtrer.md))
- [x] 8. Partie B : surplomb contre zone massive ([détails](docs/08_surplomb_contre_massif.md))
- [x] 9. Partie B : tomographie X ([détails](docs/09_tomographie.md))
- [x] 10. Outil Python ([détails](docs/10_outil_python.md))
- [ ] 11. Rapport

## Installation (Windows)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python src\verifier_poste.py
.venv\Scripts\python -m pytest -q
```

Les données se téléchargent à part : voir [data/README.md](data/README.md).

## Analyser une fabrication

```powershell
.venv\Scripts\python -m lpbf_monitoring analyse --build data\raw\partie_b
```

Le programme mesure le bain de fusion sur chaque image, compare les surplombs aux parois témoins, puis écrit un rapport avec ses tableaux et ses figures dans `sorties/partie_b/`. Options, fichiers produits et limites : [mode d'emploi](docs/10_outil_python.md).

Projet personnel, sans lien officiel avec le NIST, qui a produit les données.
