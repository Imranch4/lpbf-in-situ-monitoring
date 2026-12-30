# Vérifier les données

**Trois constats changent le projet :**

1. En partie A, la vitesse est la même pour les 55 plots. Son effet ne peut pas être mesuré.
2. Les 5 plots de référence sont tous dans la même colonne de la plaque. Une différence avec les autres peut aussi venir de leur position.
3. En partie B, les 16 pièces ont les mêmes réglages. Seule la géométrie change, à l'intérieur de chaque pièce.

## Ce qui varie et ce qui ne varie pas

| | Partie A : 55 plots | Partie B : 16 pièces X16 | Tomographie des 16 pièces |
|---|---|---|---|
| **Varie** | Puissance à l'intérieur des plots : 146,25 à 195 W | Zone de la pièce (massive, surplomb, cylindre), couche, position sur la plaque | Niveaux de gris d'une pièce à l'autre, traces de découpe |
| **Ne varie pas** | Vitesse, trajet, taille du faisceau, alliage | Puissance et vitesse prévues, épaisseur de couche, forme, alliage | Machine, réglages, voxel de 11,953 µm |
| **Unité d'analyse** | Le plot : 5 références et 50 plots adaptés | La pièce : 16 | La pièce : 16 |
| **Vérifié dans** | Notice et 55 fichiers de commande | Notice seulement, fichiers à vérifier après téléchargement | Notice seulement |

## Partie A : les 55 plots

![Plan des plots et puissance moyenne](../figures/02_plots.png)

Mesuré dans les fichiers de commande par `src/verifier_commandes.py` :

- **Vitesse** : 800 mm/s pour le contour (4 passages), 1000 mm/s pour le remplissage (35 lignes en diagonale). Ces deux valeurs sont les mêmes pour tous les plots. Le contour n'est pas décrit dans la notice.
- **Trajet** : identique partout, à 0,0014 mm près.
- **Références** : plots 1, 12, 23, 34 et 45, à 195 W constants.
- **Plots adaptés** : la puissance va de 146,25 à 195 W dans chacun, mais leur moyenne varie peu, de 166,9 à 170,9 W.
- **Images** : 1498 par plot, soit 82 390 au total, à 20 000 images par seconde.

Le détail par plot est dans [02_plots.csv](resultats/02_plots.csv).

### Les deux paramètres R et T

La machine baisse la puissance là où le métal est encore chaud. Pour l'estimer, elle regarde les points déjà fondus à moins de **R** millimètres et depuis moins de **T** millisecondes. La notice ne donne pas ces valeurs plot par plot : elles sont lues sur la figure 4 de l'article [1].

**Limite importante.** R change avec la colonne, T avec la ligne. L'effet de R ne peut donc pas être séparé de celui de la position gauche-droite sur la plaque, ni l'effet de T de la position haut-bas.

**Une étiquette douteuse.** Le laser s'arrête au moins 3,98 ms entre deux lignes. Avec T = 1 ms, la machine devrait donc oublier la ligne précédente, et toutes les lignes devraient suivre le même programme. Ce n'est pas le cas :

| T annoncé | 1 ms | 2 ms | 4 ms | 6 ms | 8 ms |
|---|---:|---:|---:|---:|---:|
| Plus grand écart de puissance entre deux lignes voisines (R ≥ 0,19 mm) | 48,75 W | 3,42 W | 3,45 W | 34,10 W | 48,16 W |

La première ligne de plots se comporte comme celle à 8 ms. Nous utiliserons donc la puissance réellement commandée, et pas T, dans les calculs.

### Ce que cela change pour la question A

La question de départ portait sur l'effet de la puissance **et de la vitesse**. Elle devient :

> Adapter la puissance du laser à la chaleur accumulée rend-il le bain de fusion plus régulier ?

- **Entre les plots** : comparer la régularité du bain, en montrant la dispersion des 5 références et en gardant en tête leur position commune.
- **Dans chaque plot** : mesurer le lien entre puissance et taille du bain, puis le résumer par une valeur par plot. Attention, la puissance est plus basse là où le métal est plus chaud : les deux effets se mélangent.

Le NIST fournit déjà ses propres mesures (surface, longueur, largeur et intensité du bain) dans `RHF_Analysis_Results.zip`. Elles serviront à contrôler les nôtres. Son seuil est un niveau de gris de 80, sur une échelle de 0 à 255.

## Partie B : les 16 pièces X16

![Coupes de la pièce](../figures/02_piece_x16.png)

D'après les notices [2, 3], les réglages sont ceux de la fabrication X4 [4] :

| | Puissance | Vitesse |
|---|---:|---:|
| Contour | 100 W | 900 mm/s |
| Remplissage | 195 W | 800 mm/s |

Les lignes sont espacées de 0,1 mm d'après la notice (0,093 mm dans les fichiers, [vérifié ensuite](07_aligner_et_filtrer.md)), une couche fait 20 µm, et la pièce en compte 250. Le sens des lignes tourne de 90° à chaque couche.

- **Deux surplombs, pas un seul.** Le surplomb à 45° concerne les couches 51 à 250. Le haut du cylindre est aussi au-dessus de la poudre, et devient presque horizontal vers la couche 225. La zone massive de comparaison est donc le milieu de la pièce.
- **Le contour est à exclure.** Ses réglages sont différents, et il longe justement les surplombs.
- **Comparer des couches de même sens.** Le sens des lignes change leur longueur, donc le temps de refroidissement entre deux passages.
- **Des images peuvent manquer** : en général moins de 20 par couche, sur plus de 50 000, surtout à la fin. Il faudra comparer le nombre d'images au nombre de déclenchements.
- **Les pixels sombres ont été simplifiés** : un groupe de 8 pixels tous inférieurs à 10 est mis à zéro.

### Lot de couches conseillé : 201 à 225

Ce lot contient les deux surplombs et la zone massive. Il est aussi loin du bas de la pièce, abîmé par la découpe. Il pèse 4,58 Go d'images et 0,17 Go de fichiers XYPT.

Une fois décompressées, les images d'une couche occupent environ 0,7 Go (50 000 images de 120 × 120 pixels), donc au moins 18 Go pour le lot. On les lira couche par couche, directement dans l'archive.

## Tomographie X

- **Voxel de 11,953 µm.** Avec un minimum de 8 voxels, le plus petit pore compté fait environ 30 µm de diamètre.
- **Un seuil par pièce.** La notice prévient que les niveaux de gris diffèrent d'une pièce à l'autre [3].
- **Le bas de la pièce n'est pas un repère fiable.** La découpe a enlevé une partie de la hauteur. Le recalage se fera sur le cylindre et le surplomb.

## Incohérences relevées dans les sources

| Point | Ce que disent les sources | Ce que nous retenons |
|---|---|---|
| Cadence de la caméra, partie A | « Jusqu'à 10 000 Hz » dans un tableau de la notice, 20 000 images par seconde dans son texte | 20 000, mesuré dans les commandes |
| Puissance minimale, partie A | 145 W dans la notice, 146,25 W dans l'article | 146,25 W, mesuré |
| Baisse de la dispersion du bain | L'article annonce 27 %, avec un écart type de 76,7 puis 60,5 pixels | Ces deux chiffres donnent 21 %. [Recalculé ensuite](06_puissance_et_regularite.md) : 76,7 et 60,3 pixels |
| Pièces cachées sur les photos de couche, X16 | Pièces 1-1 à 1-4 ou 4-1 à 4-4 selon la figure | Sans effet : nous n'utilisons pas ces photos |

## Sources

- **[1]** Yeung, H., Lane, B. (2020). *A residual heat compensation based scan strategy for powder bed fusion additive manufacturing*. https://doi.org/10.1016/j.mfglet.2020.07.005
- **[2]** Lane, B., Yeung, H. *Overhang Part X16, User Notes*. Notice du jeu https://doi.org/10.18434/mds2-2309
- **[3]** Praniewicz, M. et al. *X-ray Computed Tomography Data of AMMT Parts: Overhang Part X16*. Notice du jeu https://doi.org/10.18434/mds2-2514
- **[4]** Lane, B., Yeung, H. (2020). *Process Monitoring Dataset from the AMMT: Overhang Part X4*. https://doi.org/10.6028/jres.125.027
- **[5]** Yeung, H., Lane, B. *Residual Heat Factor (RHF) Experiment*. Notice du jeu https://doi.org/10.18434/mds2-2507

La géométrie de la pièce est lue sur les figures des notices, puis [contrôlée avec les fichiers XYPT](07_aligner_et_filtrer.md).
