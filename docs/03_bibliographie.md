# Étude bibliographique

**Ce qu'on en retient :**

1. **La question B est déjà en partie étudiée.** Des auteurs du NIST ont publié sur les surplombs avec les 4 pièces de la fabrication X4 [7, 8]. Nos recherches n'ont pas trouvé de résultat publié sur la comparaison surplomb / zone massive avec les 16 pièces X16, ce qui ne prouve pas qu'il n'en existe pas.
2. **Le lien entre le bain et les défauts n'est pas garanti.** Une étude ne trouve pas de corrélation significative [8]. Une autre relie les défauts à la variabilité du bain, mais son capteur ne voit pas cette variabilité [10].
3. **L'intensité lumineuse ne se lit pas comme une taille ni comme une température** [2]. Il faut étudier surface et intensité séparément.

## Vue d'ensemble

| N° | Référence | Sujet | Sert à | Lu |
|---:|---|---|---|---|
| 1 | Grasso et al., 2021 | Synthèse sur la surveillance pendant la fabrication | Contexte | Résumé |
| 2 | Lane et al., 2020 | Que mesure un capteur coaxial ? | Parties A et B | Passages |
| 3 | Scime et Beuth, 2019 | Reconnaître les bains anormaux, dont les surplombs | Partie B | Résumé |
| 4 | Scime et al., 2020 | Repérer les anomalies sur les photos de couche | Contexte | Résumé |
| 5 | Yeung et Lane, 2020 | Adapter la puissance à la chaleur accumulée | Partie A | En entier |
| 6 | Yeung, Lane et Fox, 2019 | Adapter la puissance à la géométrie | Partie B | Passages |
| 7 | Yang et al., 2021 | Refusion au-dessus des surplombs | Partie B | Résumé |
| 8 | Yang et al., 2024 | Bavures sous les surplombs et taille du bain | Partie B | Résumé |
| 9 | Kim, Yeung et Garboczi, 2021 | Relier images du bain et pores en tomographie | Tomographie | Passages |
| 10 | Schwerz et Nyborg, 2021 | Variabilité du bain et défauts internes | Tomographie | Passages |
| 11 | Praniewicz et al., 2020 | Tomographie des pièces X4 | Tomographie | Passages |
| 12 | Lazic, 2010 | Erreur de compter des mesures liées comme indépendantes | Statistiques | Passages |

« Résumé » veut dire que l'article entier n'a pas été lu : on ne cite alors que ce que dit le résumé.

## Fiches

### Surveiller le bain de fusion

**[1] Grasso, Remani, Dickins, Colosimo et Leach (2021).** *In-situ measurement and monitoring methods for metal powder bed fusion: an updated review.* Measurement Science and Technology, 32, 112001. https://doi.org/10.1088/1361-6501/ac0b6b

- **Contenu** : synthèse des capteurs, des méthodes et des défauts détectables pendant la fabrication.
- **Résultat** : beaucoup de méthodes proposées, mais un écart demeure avec leur usage réel en industrie.
- **Pour nous** : situer le projet, et rester prudent sur l'usage industriel.

**[2] Lane, Zhirnov, Mekhontsev, Grantham, Ricker, Rauniyar et Chou (2020).** *Transient Laser Energy Absorption, Co-axial Melt Pool Monitoring, and Relationship to Melt Pool Morphology.* Additive Manufacturing, 36, 101504. https://doi.org/10.1016/j.addma.2020.101504

- **Méthode** : lignes simples sur Inconel 625, avec et sans poudre, à 9 puissances et une seule vitesse. L'énergie absorbée et la lumière du bain sont mesurées en même temps.
- **Résultat** : le signal lumineux est lié à la formation du keyhole plus qu'à la température ou à la taille du bain.
- **Limite** : le capteur est une cellule qui donne une seule valeur, pas une caméra.
- **Pour nous** : ne pas traduire « plus lumineux » par « plus chaud » ou « plus grand ».

**[3] Scime et Beuth (2019).** *Using machine learning to identify in-situ melt pool signatures indicative of flaw formation in a laser powder bed fusion additive manufacturing process.* Additive Manufacturing, 25, 151-165. https://doi.org/10.1016/j.addma.2018.11.010

- **Méthode** : caméra rapide fixe, Inconel 718. La forme du bain est décrite puis classée par apprentissage automatique.
- **Résultat** : certaines formes de bain peuvent signaler des défauts. Le modèle est ensuite appliqué à des géométries comme les surplombs.
- **Pour nous** : la forme du bain (longueur, largeur) compte, pas seulement sa surface.

**[4] Scime, Siddel, Baird et Paquit (2020).** *Layer-wise anomaly detection and classification for powder bed additive manufacturing processes: A machine-agnostic algorithm for real-time pixel-wise semantic segmentation.* Additive Manufacturing, 36, 101453. https://doi.org/10.1016/j.addma.2020.101453

- **Méthode** : un réseau de neurones classe chaque pixel des photos de couche, sur six machines.
- **Pour nous** : une autre échelle de surveillance, la couche entière au lieu du bain. Les deux se complètent.

### Chaleur, puissance et surplombs

**[5] Yeung et Lane (2020).** *A residual heat compensation based scan strategy for powder bed fusion additive manufacturing.* Manufacturing Letters, 25, 56-59. https://doi.org/10.1016/j.mfglet.2020.07.005

- **Méthode** : les 55 plots de notre partie A. La puissance baisse là où le métal est encore chaud.
- **Résultat** : l'écart type de la surface du bain passe de 76,7 à 60,5 pixels pour le meilleur réglage.
- **Limite** : ce réglage est choisi parmi 50 essais, avec un seul plot par essai. Une partie du gain peut venir du hasard.
- **Pour nous** : refaire le calcul, et comparer l'ensemble des plots adaptés aux 5 références, pas seulement le meilleur.

**[6] Yeung, Lane et Fox (2019).** *Part geometry and conduction-based laser power control for powder bed fusion additive manufacturing.* Additive Manufacturing, 30, 100844. https://doi.org/10.1016/j.addma.2019.100844

- **Méthode** : six pièces avec surplombs. La puissance baisse quand il y a peu de métal solide autour du bain.
- **Résultat** : la pièce où la puissance varie le plus a l'intensité de bain la plus régulière.
- **Pour nous** : l'explication physique de la question B. La poudre évacue mal la chaleur, le bain grossit.

**[7] Yang, Lu, Lane, Kim, Ndiaye et Krishnamurty (2021).** *Analyzing Remelting Conditions based on In-Situ Melt Pool Data Fusion for Overhang Building in Powder Bed Fusion Process.* Solid Freeform Fabrication Symposium. https://doi.org/10.26153/tsw/17559

- **Méthode** : les images du bain sont assemblées en cartes, couche par couche.
- **Résultat** : la part refondue est d'environ 30 % dans une couche normale et 10 % dans un surplomb. Il faut trois couches de plus pour revenir à la normale.
- **Pour nous** : l'effet dure plusieurs couches. La zone « surplomb » doit donc avoir une épaisseur, pas une seule couche.

**[8] Yang, Kim, Lane et Lu (2024).** *Measuring Overhang Down-Skin Dross Depth and the Inter-Dependency on Melt Pool for Laser Powder Bed Fusion Additive Manufacturing.* ASME MSEC 2024, V001T01A020. https://doi.org/10.1115/MSEC2024-124322

- **Méthode** : quatre pièces identiques. La profondeur des bavures sous le surplomb est mesurée en tomographie, puis comparée au bain.
- **Résultat** : le comportement se répète sur les quatre pièces, mais la profondeur des bavures et la taille du bain n'ont pas de corrélation significative.
- **Pour nous** : l'étude la plus proche de la nôtre. Une absence de lien en tomographie serait cohérente avec elle.

### Tomographie et pores

**[9] Kim, Yeung et Garboczi (2021).** *Characterizing the effects of laser control in laser powder bed fusion on near-surface pore formation via combined analysis of in-situ melt pool monitoring and X-ray computed tomography.* Additive Manufacturing, 48, 102372. https://doi.org/10.1016/j.addma.2021.102372

- **Méthode** : cinq cylindres en Inconel 625, images du bain et tomographie à 3,63 µm par voxel, recalées l'une sur l'autre.
- **Résultat** : les pores se concentrent près du contour. Un mauvais réglage de l'accélération du laser en crée davantage.
- **Pour nous** : la règle des 8 voxels minimum, et un avertissement. Nos voxels sont environ 3,3 fois plus grands.

**[10] Schwerz et Nyborg (2021).** *Linking In Situ Melt Pool Monitoring to Melt Pool Size Distributions and Internal Flaws in Laser Powder Bed Fusion.* Metals, 11(11), 1856. https://doi.org/10.3390/met11111856

- **Méthode** : 72 pièces en Hastelloy X, avec des puissances, vitesses et épaisseurs différentes.
- **Résultat** : la variabilité des dimensions du bain est liée aux défauts internes, mais le capteur utilisé ne voit pas cette variabilité.
- **Limite** : le capteur est une cellule, pas une caméra.
- **Pour nous** : étudier la dispersion du bain, pas seulement sa moyenne.

**[11] Praniewicz, Lane, Kim et Saldana (2020).** *X-ray Computed Tomography Data of Additive Manufacturing Metrology Testbed (AMMT) Parts: "Overhang Part X4".* Journal of Research of NIST, 125, 125031. https://doi.org/10.6028/jres.125.031

- **Contenu** : méthode de tomographie, reprise à l'identique pour nos 16 pièces.
- **Avertissement** : des artefacts en anneau restent dans les images et peuvent être pris pour des pores. Ils sont au même endroit dans les quatre pièces.
- **Pour nous** : un « pore » présent au même endroit dans toutes les pièces est suspect.

### Statistiques

**[12] Lazic (2010).** *The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis?* BMC Neuroscience, 11, 5. https://doi.org/10.1186/1471-2202-11-5

- **Contenu** : la pseudo-réplication consiste à traiter des mesures liées entre elles comme si elles étaient indépendantes. Exemple de l'article : dix mesures sur chacun de deux rats ne font pas vingt mesures.
- **Solutions** : faire la moyenne par individu, ou utiliser un modèle qui tient compte des groupes.
- **Pour nous** : le même piège avec des milliers d'images par pièce. On résume donc par plot ou par pièce avant tout test. L'article vient des neurosciences, mais la règle est générale.

## Ce que ce projet peut apporter

| Déjà publié | Ce que nous ajoutons |
|---|---|
| Un meilleur réglage choisi parmi 50 plots [5] | La comparaison de tous les plots adaptés aux 5 références, avec l'incertitude |
| Surplombs étudiés sur 4 pièces X4 [7, 8] | Un test apparié sur 16 pièces X16, avec la taille de l'effet |
| Bain et bavures sans corrélation significative [8] | La recherche de pores dans les deux zones, avec la limite de détection affichée |

C'est un travail de vérification sur des données publiques, pas une découverte.

## Ce que cela change pour la suite

1. Mesurer séparément la surface, la forme et l'intensité du bain [2, 3].
2. Donner une épaisseur de plusieurs couches à la zone « surplomb » [7].
3. Analyser la dispersion en plus de la moyenne [5, 10].
4. Écarter les anneaux de la tomographie avant de compter les pores [11].
5. Accepter d'avance un résultat « pas de lien visible », déjà obtenu par d'autres [8].

---

*Recherche faite le 29 décembre 2026 dans Crossref, DataCite, Europe PMC, OpenAlex et le site du NIST. Chaque DOI a été testé : il est actif, et le titre enregistré correspond à la fiche.*
