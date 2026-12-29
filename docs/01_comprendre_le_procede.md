# Comprendre le procédé

![Schéma des notions de base](../figures/01_schema_procede.png)

## Le bain de fusion

Le **bain de fusion** est la petite flaque de métal liquide créée par le laser. Il se déplace avec lui, puis se solidifie. Sa forme agit sur les pores et sur la structure du métal : c'est pourquoi on le surveille [1, 4].

Dans l'expérience de la partie A, il mesure environ 0,75 mm de long et 0,1 mm de large, pour des réglages semblables [1].

## Ce que voit la caméra coaxiale

**Coaxiale** veut dire « sur le même axe » : la caméra regarde par le même chemin que le laser. Le bain reste donc à peu près immobile dans l'image, même quand le laser se déplace [3].

Sur la machine du NIST, un filtre ne laisse passer que la lumière proche de 850 nm, un infrarouge invisible à l'œil. Un pixel couvre 8 µm [1].

- **Le niveau de gris n'est pas une température.** Le signal dépend de la température, de la surface qui émet et de sa capacité à émettre [4].
- **La surface du bain est mesurée en pixels.** Elle dépend du seuil choisi pour séparer le bain du fond.
- **La profondeur ne se voit pas.** La caméra regarde du dessus.

## L'énergie volumique

L'**énergie volumique** résume quatre réglages en un seul nombre [8] :

> VED = P / (v × h × t)
>
> P : puissance du laser · v : vitesse · h : distance entre deux passages · t : épaisseur de couche

Exemple avec les réglages de la fabrication X4 [3] : 195 / (800 × 0,1 × 0,02) = **121,9 J/mm³**.

Ce nombre aide à comparer, mais il ne décrit pas la physique du bain [8]. Doubler la puissance et la vitesse donne la même énergie volumique, sans garantir le même bain.

## Trop peu ou trop d'énergie

| | Manque de fusion | Keyhole instable |
|---|---|---|
| **Réglage typique** | Puissance faible ou vitesse élevée [9] | Puissance élevée et vitesse faible [9] |
| **Ce qui se passe** | Le bain ne descend pas assez, de la poudre reste mal fondue | Le métal s'évapore et creuse une cavité profonde, qui peut se refermer en piégeant du gaz [7] |
| **Forme des pores** | Plutôt irréguliers [2] | Peuvent être ronds, par exemple quand le laser s'arrête brusquement [2] |

Le **keyhole** (« trou de serrure ») est cette cavité de vapeur. Ce n'est pas toujours un défaut : on travaille souvent dans ce mode pour bien souder les couches entre elles [7]. Le problème commence quand la cavité devient instable.

## Pourquoi un surplomb chauffe davantage

Un **surplomb** est une partie de la pièce construite au-dessus de la poudre, sans métal solide dessous.

La chaleur du bain s'évacue par le métal solide autour et en dessous. Or la poudre conduit très mal la chaleur : pour l'Inconel 625, elle conduit **4,2 % à 6,9 %** de ce que conduit le métal solide, entre 100 et 500 °C [6]. Près d'un surplomb, la chaleur s'accumule et le bain grossit [5].

## La tomographie X

La **tomographie X** est un scanner : des radios prises sous plusieurs angles donnent une image 3D de l'intérieur, sans couper la pièce. Un **voxel** est un pixel en 3D.

Un pore plus petit qu'un voxel se perd dans la moyenne. Dans une étude du NIST [2], un pore n'est compté qu'à partir de 8 voxels (2 × 2 × 2), et sa forme n'est analysée qu'à partir de 512 (8 × 8 × 8).

## Conséquences pour ce projet

1. **La question A devra sans doute être reformulée.** D'après l'article qui décrit les 55 plots [1], tous sont tracés avec la même vitesse, 1000 mm/s. Cinq plots servent de référence, avec 195 W constants. Dans les 50 autres, la puissance est ajustée en continu, entre 146,25 et 195 W, selon deux paramètres : un rayon R et une durée T. L'effet de la vitesse ne pourra donc pas être mesuré. Confirmé depuis dans les fichiers de commande : voir [Vérifier les données](02_verifier_les_donnees.md).
2. **La puissance et la chaleur accumulée sont liées par construction.** La machine baisse la puissance là où la plaque est déjà chaude. Une simple corrélation entre puissance et taille du bain mélangerait les deux effets.
3. **Pas d'énergie volumique en partie A.** Sans poudre, il n'y a pas d'épaisseur de couche. On peut utiliser l'énergie par longueur, P / v : de 0,146 à 0,195 J/mm.
4. **En partie B, on attend un bain plus grand dans les surplombs.** Cette attente est écrite avant d'ouvrir les données. Un autre effet peut donner le même résultat : après un demi-tour, le laser repasse près d'une zone encore chaude, et le bain est plus grand au début des lignes [1]. Il faudra comparer des endroits situés à la même distance du bord.
5. **La tomographie risque de montrer trop peu de pores.** Avec des voxels de 12 µm (à vérifier), le seuil de 8 voxels correspond à un pore d'environ 30 µm de diamètre. Dans l'étude [2], sur la même machine et le même alliage mais avec d'autres pièces, les tailles les plus fréquentes étaient de 23 à 24 µm. De tels pores seraient invisibles ici.

Les points 2 à 5 sont nos déductions à partir des sources.

## Sources

Références vérifiées dans Crossref, le registre des DOI, le 29 décembre 2026. Passages utiles lus, pas les articles entiers, sauf [1], lu en entier.

- **[1]** Yeung, H., Lane, B. (2020). *A residual heat compensation based scan strategy for powder bed fusion additive manufacturing*. Manufacturing Letters, 25, 56-59. https://doi.org/10.1016/j.mfglet.2020.07.005 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC8191405/))
- **[2]** Kim, F. H., Yeung, H., Garboczi, E. J. (2021). *Characterizing the effects of laser control in laser powder bed fusion on near-surface pore formation via combined analysis of in-situ melt pool monitoring and X-ray computed tomography*. Additive Manufacturing, 48, 102372. https://doi.org/10.1016/j.addma.2021.102372 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC9890601/))
- **[3]** Lane, B., Yeung, H. (2020). *Process Monitoring Dataset from the Additive Manufacturing Metrology Testbed (AMMT): Overhang Part X4*. Journal of Research of NIST, 125, 125027. https://doi.org/10.6028/jres.125.027 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC10871811/))
- **[4]** Lane, B. et al. (2020). *Transient Laser Energy Absorption, Co-axial Melt Pool Monitoring, and Relationship to Melt Pool Morphology*. Additive Manufacturing, 36, 101504. https://doi.org/10.1016/j.addma.2020.101504 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC8204327/))
- **[5]** Yeung, H., Lane, B., Fox, J. (2019). *Part geometry and conduction-based laser power control for powder bed fusion additive manufacturing*. Additive Manufacturing, 30, 100844. https://doi.org/10.1016/j.addma.2019.100844 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC8207528/))
- **[6]** Zhang, S., Lane, B., Whiting, J., Chou, K. (2019). *On thermal properties of metallic powder in laser powder bed fusion additive manufacturing*. Journal of Manufacturing Processes, 47, 382-392. https://doi.org/10.1016/j.jmapro.2019.09.012 ([texte gratuit](https://pmc.ncbi.nlm.nih.gov/articles/PMC7448231/))
- **[7]** Huang, Y. et al. (2022). *Keyhole fluctuation and pore formation mechanisms during laser powder bed fusion additive manufacturing*. Nature Communications, 13, 1170. https://doi.org/10.1038/s41467-022-28694-x
- **[8]** Caiazzo, F., Alfieri, V., Casalino, G. (2020). *On the Relevance of Volumetric Energy Density in the Investigation of Inconel 718 Laser Powder Bed Fusion*. Materials, 13(3), 538. https://doi.org/10.3390/ma13030538
- **[9]** Katagiri, J. et al. (2023). *Melt Pool Shape Evaluation by Single-Track Experiments and Finite-Element Thermal Analysis: Balling and Lack of Fusion Criteria for Generating Process Window of Inconel738LC*. Materials, 16(4), 1729. https://doi.org/10.3390/ma16041729
