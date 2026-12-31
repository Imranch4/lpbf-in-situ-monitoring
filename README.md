# Du laser à la pièce : analyse statistique des signaux in situ en LPBF

[![Tests](https://github.com/Imranch4/lpbf-in-situ-monitoring/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/lpbf-in-situ-monitoring/actions/workflows/tests.yml) · [**Rapport de 14 pages (PDF)**](docs/rapport.pdf)

**Quels signaux un ingénieur procédé doit-il surveiller pendant la fabrication ?**

En fusion laser sur lit de poudre (LPBF), un laser fait fondre une fine couche de poudre métallique, puis la suivante, jusqu'à former la pièce. Le métal liquide sous le laser s'appelle le bain de fusion. Une caméra rapide le filme : c'est un signal in situ, c'est-à-dire mesuré pendant la fabrication. Ce projet analyse plus de 3,6 millions de ces images, publiées par le NIST.

![Le bain de fusion au début d'une ligne](figures/05_images_bain.png)

## La réponse

**La surface du bain est un bon signal pour suivre le procédé, à condition de comparer des images prises au même moment du trajet. Elle ne permet pas de dire qu'une pièce est bonne.**

| Question | Résultat | Conclusion |
|---|---|---|
| La puissance change-t-elle la taille du bain ? | +9,5 % de surface pour 10 W, au même endroit du trajet | Effet net |
| Adapter la puissance à la chaleur accumulée rend-il le bain plus régulier ? | Dispersion de 17,3 % sans adaptation, 18,8 % avec | Pas de conclusion |
| Le bain grossit-il au bord d'un surplomb à 45°, quand la ligne y commence ? | +13 points de surface, dans 16 pièces sur 16 | Confirmé sur des couches jamais regardées |
| Et si on mélange toutes les lignes ? | +10,1 % dans les couches 201 à 225, −1,4 % dans les couches 76 à 100 | Ne se généralise pas |
| Le bain permet-il de prévoir les pores ? | Trop peu de pores visibles en tomographie | Test non fait, comme prévu par nos règles |

La dispersion est l'écart type divisé par la moyenne : plus elle est basse, plus le bain est régulier. Un surplomb est une partie de la pièce construite au-dessus de la poudre, sans métal solide dessous. Un point est une différence entre deux pourcentages : ici, on a retiré l'écart qui existe aussi sans surplomb. La tomographie est un scanner à rayons X.

## Ce qu'on a appris

![Effet du surplomb sur la surface du bain, selon la distance au bord](figures/12_confirmation.png)

- **À 45°, tout se joue au début des lignes.** Le bain grossit dans le premier demi-millimètre quand la ligne commence au bord du surplomb. Quand elle y finit, il ne grossit pas. Nous l'avions vu après coup sur 12 couches. Nous l'avons ensuite [confirmé sur 12 autres](docs/13_resultats_de_la_version_2.md), avec une [règle écrite avant de les télécharger](docs/12_regles_de_la_version_2.md).
- **Un résultat net peut ne pas se répéter.** Notre premier test, toutes lignes mélangées, donnait +10,1 % dans 16 pièces sur 16. Sur les nouvelles couches, l'écart disparaît : ce test mélangeait plusieurs effets.
- **Une alarme qui ignore le trajet du laser se déclenche pour rien.** Dans une couche sur deux, l'ordre des lignes change le bain plus que le surplomb.
- **L'écart type seul est trompeur.** Il baisse quand le bain rétrécit, même si le bain n'est pas plus régulier.
- **Un comptage automatique de pores peut être faux.** Les 52 candidats trouvés au cœur du métal sont des défauts du scanner.
- **Le vrai défaut était ailleurs.** Au plafond du trou, 0,43 à 0,50 mm de métal dépasse de la forme prévue, dans les 16 pièces.

![Trois coupes d'une pièce en tomographie](figures/09_coupes.png)

*En clair, le métal. En orange, la forme prévue.*

## Comment ça marche

```mermaid
flowchart LR
  A["Commande du laser<br/>position, puissance"] --> C["Aligner<br/>corriger les retards"]
  B["Images du bain<br/>10 000 par seconde"] --> M["Mesurer<br/>surface, intensité"] --> C
  C --> Z["Ranger par zone<br/>surplomb, paroi témoin"]
  Z --> T["Comparer 16 pièces<br/>tests et contrôles"] --> R["Rapport"]
```

1. **Les règles d'abord.** Zones, tests, seuils et conclusions possibles sont [écrits avant les résultats](docs/04_cahier_des_charges.md).
2. **Une pièce compte pour une observation**, même si elle a des milliers d'images. Sinon, tout paraît prouvé.
3. **Chaque surplomb est comparé à une paroi témoin** de la même pièce, à la même distance du bord.
4. **Les mesures sont contrôlées.** Sur les 55 plots de la première expérience, elles diffèrent de celles du NIST de 0,79 % au plus (écart médian par plot).

**Outils :** Python, SciPy, statsmodels, scikit-learn, scikit-image, pandas, pytest, GitHub Actions.

## Limites

- **Une seule machine et un seul alliage.** Les 16 pièces ont les mêmes réglages : on ne peut pas comparer de bonnes et de mauvaises pièces.
- **L'effet de la puissance est mesuré sans poudre**, sur une plaque nue.
- **Les pores de moins de 30 µm sont invisibles** en tomographie.
- **L'intensité n'est pas une température**, et aucun lien de cause à effet avec un défaut n'est établi.

Le [rapport](docs/rapport.pdf) explique ce qu'il faudrait pour utiliser ces signaux en assurance qualité. Il décrit la version 1 : les résultats sur les couches 76 à 100 n'y sont pas encore.

## Relancer le projet (Windows)

Il faut Python 3.13 et Git.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest -q
```

Pour analyser les couches 201 à 225, il faut d'abord [télécharger les données](data/README.md) (5,8 Go pour cette partie) :

```powershell
.venv\Scripts\python src\telecharger.py partie_b --oui
.venv\Scripts\python -m lpbf_monitoring analyse --build data\raw\partie_b
```

L'analyse prend 20 à 28 minutes sur un PC portable et écrit ses tableaux et ses figures dans `sorties/partie_b/` ([mode d'emploi](docs/10_outil_python.md)). Les commandes des autres analyses sont à la fin de chaque document. Le rapport PDF se refait avec `src/ecrire_rapport.py`, à partir de `rapport/rapport.html`.

## La documentation

[Préparation](docs/00_preparation.md) · [Procédé](docs/01_comprendre_le_procede.md) · [Données](docs/02_verifier_les_donnees.md) · [Bibliographie](docs/03_bibliographie.md) · [Règles](docs/04_cahier_des_charges.md) · [Mesure du bain](docs/05_mesurer_le_bain.md) · [Puissance et régularité](docs/06_puissance_et_regularite.md) · [Alignement et filtre](docs/07_aligner_et_filtrer.md) · [Surplomb](docs/08_surplomb_contre_massif.md) · [Tomographie](docs/09_tomographie.md) · [Outil Python](docs/10_outil_python.md) · Version 2 : [règles](docs/12_regles_de_la_version_2.md) et [résultats](docs/13_resultats_de_la_version_2.md) · [Rapport](docs/rapport.pdf)

## Données et mentions

Données du National Institute of Standards and Technology (NIST, États-Unis), recadrées et annotées en décembre 2026 : [plots sur plaque nue](https://doi.org/10.18434/mds2-2507), [signaux des 16 pièces](https://doi.org/10.18434/mds2-2309), [tomographie](https://doi.org/10.18434/mds2-2514).

Projet personnel, **sans lien officiel** avec le NIST.
