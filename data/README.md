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
| Tomographie : 16 volumes d'images | 4,62 Go |
| **Total au plus** | **14,2 Go** |

Pour la partie A, un programme télécharge les vidéos et les archives utiles, puis contrôle l'empreinte de chaque fichier :

```powershell
.venv\Scripts\python src\telecharger_partie_a.py --oui
```

Les tailles viennent du catalogue du NIST, consulté le 29 décembre 2026 (1 Go = 1 milliard d'octets). La taille des archives une fois décompressées n'y figure pas.

## Conditions d'usage

[Conditions du NIST](https://www.nist.gov/open/license) : réutilisation et diffusion gratuites. Il faut citer le NIST et signaler toute modification des données, avec sa date. Les données sont fournies sans garantie.

Les images de tomographie ont été mesurées par Maxwell Praniewicz au Georgia Institute of Technology.
