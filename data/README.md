# Données

Aucune donnée n'est publiée dans ce dépôt. Les trois jeux viennent du National Institute of Standards and Technology (NIST, États-Unis). Ils se téléchargent gratuitement, sans compte.

| | Partie A | Partie B, signaux | Partie B, tomographie X |
|---|---|---|---|
| **Jeu** | RHF Experiment | Overhang Part X16 | XCT Data, Overhang Part X16 |
| **Page** | [10.18434/mds2-2507](https://doi.org/10.18434/mds2-2507) | [10.18434/mds2-2309](https://doi.org/10.18434/mds2-2309) | [10.18434/mds2-2514](https://doi.org/10.18434/mds2-2514) |
| **Contenu** | 55 plots tracés au laser sur une plaque nue, sans poudre | 16 pièces fabriquées ensemble | les 16 mêmes pièces, scannées après fabrication |
| **Taille totale** | 3,99 Go | 103,67 Go | 11,29 Go |
| **Dossier** | `data/raw/partie_a/` | `data/raw/partie_b/` | `data/raw/tomographie/` |

## Ce qu'on prévoit de télécharger

| Fichiers | Taille |
|---|---:|
| Partie A : 55 vidéos du bain de fusion | 3,57 Go |
| Partie A : 5 archives (d'après leur nom : commandes, positions, surfaces du bain, images au microscope, résultats) | 0,10 Go |
| Partie B : images du bain, un seul lot de 25 couches | 3,07 à 5,74 Go selon le lot |
| Partie B : fichiers XYPT du même lot (position, puissance, déclenchement de la caméra) | 0,15 à 0,17 Go |
| Partie B : fichier DAQ, couches 201 à 250 (position et puissance mesurées) | 1,08 Go |
| Tomographie : 16 volumes d'images | 4,62 Go |
| **Total au plus** | **15,3 Go** |

La [version 2](../docs/12_regles_de_la_version_2.md) ajoute les couches 76 à 100 de la partie B, dans `data/raw/confirmation/` : 3,07 Go d'images, 0,15 Go de fichiers XYPT et 0,46 Go de fichiers DAQ.

Un programme télécharge les fichiers utiles, puis contrôle l'empreinte de chacun (3,6 Go pour la partie A, 5,8 Go pour la partie B, 4,6 Go pour la tomographie, 3,7 Go pour la version 2) :

```powershell
.venv\Scripts\python src\telecharger.py partie_a --oui
.venv\Scripts\python src\telecharger.py partie_b --oui
.venv\Scripts\python src\telecharger.py tomographie --oui
.venv\Scripts\python src\telecharger.py confirmation --oui
```

Les tailles viennent du catalogue du NIST, consulté le 29 décembre 2026 (1 Go = 1 milliard d'octets). La taille des archives une fois décompressées n'y figure pas.

## Conditions d'usage

[Conditions du NIST](https://www.nist.gov/open/license) : réutilisation et diffusion gratuites. Il faut citer le NIST et signaler toute modification des données, avec sa date. Les données sont fournies sans garantie.

Les images de tomographie ont été mesurées par Maxwell Praniewicz au Georgia Institute of Technology.
