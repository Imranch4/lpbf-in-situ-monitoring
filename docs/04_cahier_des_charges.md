# Cahier des charges

Ce document fixe ce qu'on mesure, comment on compare et comment on conclut, **avant** de regarder les résultats. Sinon, on peut toujours trouver après coup le test ou le seuil qui donne raison.

Les valeurs sont dans [regles.yaml](../config/regles.yaml), lu par tous les programmes. Elles ont été fixées le 29 décembre 2026.

**Ce que nous savions déjà ce jour-là.** Aucun calcul n'avait été fait sur les images. En revanche, nous avions lu l'article de la partie A, qui annonce un bain plus régulier avec la puissance adaptée, et les études sur les surplombs des pièces X4 ([bibliographie](03_bibliographie.md), n° 5, 7 et 8). Nos hypothèses ne sont donc pas neuves : nous les vérifions avec notre propre méthode.

## Les tests en bref

| | Question | Unité | Comparaison | Test | Écart jugé utile |
|---|---|---|---|---|---:|
| **A1** | La puissance adaptée rend-elle le bain plus régulier ? | Plot | 5 références, 50 adaptés | Mann-Whitney | 10 % de dispersion en moins |
| **A2** | Plus de puissance donne-t-il un bain plus grand au même endroit ? | Plot | 50 adaptés entre eux | Bootstrap sur les plots | 2 % de surface pour 10 W |
| **B1 à B3** | Le bain change-t-il au-dessus du surplomb à 45° ? | Pièce | Surplomb, paroi témoin | Wilcoxon apparié | 5 % (surface, intensité), 10 % (dispersion) |
| **B4 à B6** | Même question en haut du cylindre | Pièce | Surplomb, paroi témoin | Wilcoxon apparié | Les mêmes |
| **C1** | Y a-t-il plus de pores dans le surplomb à 45° ? | Pièce | Surplomb, paroi témoin | Wilcoxon apparié | Corrélation de rang de 0,5 |
| **C2** | Les pièces au bain le plus modifié ont-elles plus de pores ? | Pièce | 16 pièces entre elles | Spearman | Corrélation de 0,5 |

Les « écarts jugés utiles » sont nos choix, pas des normes. Ils séparent un effet qui mérite l'attention d'un effet trop petit pour changer une décision.

## Les mots techniques

- **Unité d'analyse** : ce qu'on compte comme une observation. Les images d'un même plot se ressemblent, donc 1498 images ne valent pas 1498 preuves. On résume chaque plot ou chaque pièce par une valeur, puis on compare ces valeurs.
- **p-value** : probabilité d'observer un écart au moins aussi grand s'il n'y avait aucun effet.
- **Correction de Holm** : plus on fait de tests, plus on risque une fausse alerte. Holm rend chaque test plus sévère pour garder ce risque à 5 % sur l'ensemble.
- **Test apparié** : on compare deux zones de la même pièce. Les différences entre pièces ne gênent plus.
- **Bootstrap** : on tire au sort des plots ou des pièces, avec remise, 10 000 fois. La variation du résultat donne un intervalle à 95 %.
- **Dispersion** : ici, l'écart type divisé par la moyenne.

## Mesurer le bain sur une image

| Indicateur | Définition |
|---|---|
| **Surface** | Nombre de pixels au-dessus de 80 (sur 255). Un pixel vaut 8 × 8 = 64 µm² |
| **Longueur, largeur** | Grand et petit axes de l'ellipse qui ressemble le plus au bain |
| **Intensité** | Niveau de gris moyen de l'image entière, comme le NIST |

- L'intensité **n'est pas une température**. Elle dépend aussi de la surface du bain : un bain plus grand éclaire plus de pixels.
- Longueur et largeur sont décrites, mais pas testées, pour ne pas multiplier les tests.
- La première image de chaque ligne est ignorée : le laser s'allume et le bain n'est pas formé.
- Le contour est exclu : il a ses propres réglages.
- Les calculs sont refaits avec les seuils 60 et 100. Si la conclusion change, on le dit.

**Contrôle avant d'aller plus loin.** En partie A, nos surfaces sont comparées à celles du NIST, plot par plot : écart médian de 5 % au plus et corrélation d'au moins 0,95. Sinon, on cherche l'erreur avant de continuer.

## Partie A : 55 plots

**A1. Régularité.** On calcule la dispersion de la surface dans chaque plot, puis on compare les 5 références aux 50 adaptés. L'écart type seul est aussi donné, pour comparer avec l'article.

- **Limite** : les 5 références sont peu nombreuses et dans la même colonne. Un écart peut donc venir de leur position.
- **Contrôle** : on les compare aussi à la colonne voisine (R = 0,09 mm). C'est une description : avec 5 paires, la plus petite p-value possible est 0,0625.

**A2. Effet de la puissance.** La machine baisse la puissance là où le métal est chaud, et la chaleur agrandit aussi le bain. Comparer deux endroits du trajet mélangerait les deux effets. On compare donc **le même endroit du trajet** dans des plots qui y ont reçu des puissances différentes, après avoir retiré la moyenne de chaque plot.

- La p-value est le double de la part des tirages bootstrap où l'effet change de signe.
- Le calcul est refait avec les 5 références, pour voir si le résultat tient.
- Les corrélations simples de Pearson et de Spearman dans chaque plot sont aussi montrées. Une corrélation proche de zéro ne prouverait pas que la puissance est sans effet : elle peut signifier que la machine a bien compensé la chaleur.

**A3. Prédiction (sans test).** Une régression prédit la surface du bain sur des plots qu'elle n'a jamais vus, en 5 parties. On compare un modèle qui connaît seulement l'endroit du trajet à un modèle qui connaît aussi la puissance. La puissance est jugée utile si l'erreur moyenne baisse d'au moins 5 %.

## Partie B : 16 pièces, couches 201 à 225

![Zones comparées](../figures/04_zones.png)

*Schéma d'après les notices. En orange, les surplombs ; en bleu, les parois témoins.*

- **Surplomb** : endroits avec au plus 3 couches de métal dessous. D'après le résumé d'une étude sur les surplombs, il faut trois couches de plus pour que la refusion redevienne normale (bibliographie, n° 7).
- **Paroi témoin** : même distance au bord, même côté de la pièce, mais au moins 50 couches de métal dessous. La comparer au surplomb évite de confondre l'effet du surplomb avec celui du bord.
- **Zone massive** : l'intérieur de la pièce, montré comme repère.

**La zone est très étroite** : 80 µm à 45°, et de 86 à 342 µm en haut du cylindre selon la couche. S'il y a moins de 30 images par pièce dans une zone, elle est élargie à 5 couches, puis à 10. Ce choix se fait sur le nombre d'images, sans regarder le bain. Les résultats à 5 et 10 couches sont montrés dans tous les cas.

**Couches utilisées.** Le test porte sur les 13 couches impaires, où les lignes sont perpendiculaires aux bords comparés. Les 12 couches paires servent de contrôle. Ce sens a été vérifié dans les fichiers de position.

**Ce qu'on attend** : un bain plus grand au-dessus de la poudre, qui évacue mal la chaleur. Les tests acceptent quand même les deux sens.

**Filtrage.** Un filtre médian (5 images) puis un filtre de Butterworth (1000 Hz, sans décalage) nettoient les courbes et les cartes. Les tests utilisent les valeurs **non filtrées** : dans une zone large d'une à quelques images, le filtre mélangerait surplomb et massif.

**Carte de contrôle.** Pour chaque pièce, les limites sont la moyenne de la paroi témoin plus ou moins 3 écarts types, séparément pour chaque sens de lignes. Un point est la moyenne d'une couche. On compte les couches du surplomb hors limites, sans en faire un test.

**Images perdues.** Une couche avec plus de 20 images manquantes est écartée et signalée.

## Tomographie : seulement s'il y a assez de pores

- **Un pore** : au moins 8 voxels, soit environ 30 µm de diamètre. Sa forme n'est décrite qu'à partir de 512 voxels.
- **Zone étudiée** : de 60 à 500 µm sous la surface. Plus près, le bord de la pièce fausse l'image.
- **Faux pores** : un « pore » présent au même endroit dans au moins 4 pièces est écarté, car il vient sans doute de l'appareil.

**Règle d'arrêt.** Il faut au moins 12 pièces avec au moins 5 pores chacune, dans les deux zones réunies. Sinon, on ne fait pas le test et on l'écrit. Cette règle s'applique à chaque test :

- **C1** compare le nombre de pores par mm³ sur toute la hauteur du surplomb à 45° (couches 51 à 250).
- **C2** relie l'écart de surface du bain (surplomb moins témoin) au nombre de pores par mm³ du surplomb, sur les couches 201 à 225 seulement.

## Comment on conclut

La correction de Holm est appliquée dans chaque famille : 2 tests en partie A, 6 en partie B, 2 en tomographie.

| Conclusion écrite | Condition |
|---|---|
| **Effet net** | p corrigée < 0,05, intervalle sans zéro, effet au moins égal au seuil utile |
| **Effet réel mais faible** | p corrigée < 0,05, intervalle sans zéro, effet sous le seuil |
| **Pas d'effet important** | Effet non prouvé, et l'intervalle exclut un effet au moins égal au seuil |
| **Pas de conclusion** | Tous les autres cas : les données ne permettent pas de trancher |

Chaque résultat donne aussi une taille d'effet et son intervalle. « Pas de conclusion » est un résultat acceptable.

## Ce que nos effectifs permettent de voir

Des milliers d'expériences inventées, avec un effet connu, donnent le plus petit effet trouvé au moins 8 fois sur 10 (`src/effet_minimal.py`) :

| Comparaison | Plus petit effet visible |
|---|---:|
| A1 : 5 plots contre 50 | 1,7 écart type |
| B : 16 pièces, test le plus sévère de Holm | 1,1 écart type |
| B : 16 pièces, test le moins sévère | 0,8 écart type |

Pour A et B, l'effet est compté en écarts types entre plots, ou entre les différences des pièces. Avec seulement 5 références, **A1 ne peut montrer qu'un effet très marqué**.

Pour C2, une corrélation calculée sur 16 pièces doit atteindre environ 0,50 pour être significative.

## Ce que nous ne dirons pas

- Qu'un signal **cause** un défaut : nous n'observons que des liens.
- Que l'intensité mesure la température.
- Que les résultats valent pour un autre alliage ou une autre machine.
- Que la partie A explique la partie B : ce sont deux expériences différentes.

## Modifier ces règles

Une règle peut changer à cause des **positions, du nombre d'images ou des réglages de la machine**, par exemple si la géométrie réelle diffère des notices. Elle ne change jamais à cause des **valeurs du bain ou des pores**. Tout changement est noté ici.

| Date | Règle modifiée | Raison |
|---|---|---|
| 29/12/2026 | A2 et A3 utilisent la puissance **mesurée** par la machine. Le calcul avec la puissance commandée devient un contrôle | Le laser suit la commande avec environ 70 µs de retard ([mesure](05_mesurer_le_bain.md)) |
| 29/12/2026 | Contrôle ajouté : les calculs sont refaits sans les 4 premières images de chaque ligne | Le laser met 160 µs à atteindre 95 % de sa puissance |
| 29/12/2026 | La puissance mesurée par la machine devient une raison acceptée de modifier une règle | Le texte d'origine ne citait que les positions et le nombre d'images |
| 29/12/2026 | Longueur et largeur sont mesurées sur la plus grande tache de l'image | Une goutte éjectée à côté du bain faussait l'ellipse. Ces deux mesures ne sont pas testées |
| 30/12/2026 | Largeur de la zone du cylindre : 86 à 342 µm, au lieu de 88 à 560 µm | La machine coupe la pièce au bas de chaque couche. Nous avions pris le haut ([contrôle](07_aligner_et_filtrer.md)) |
| 30/12/2026 | La position d'une image tient compte du retard de la caméra (1,23 ms) et des miroirs (1,28 ms) | Retards lus dans la notice et mesurés dans les fichiers de la machine |
| 30/12/2026 | Réserve ajoutée sur B4 à B6 : la paroi témoin du cylindre est plus chaude que son surplomb. Les tests restent les mêmes | La ligne voisine est passée 3 ms plus tôt sur la paroi témoin, contre 14 ms sur le surplomb ([contrôle](08_surplomb_contre_massif.md)). Vu sur les positions, avant les tests |
| 30/12/2026 | Précisions pour la tomographie. Seuil : à mi-chemin entre les gris de l'air et du métal, pièce par pièce. « Même endroit » : centres à moins de 60 µm. Le bas du surplomb, où il touche la zone de la paroi témoin, n'est compté dans aucune des deux | Points que les règles ne disaient pas. Choisis avant de compter le moindre pore |
| 30/12/2026 | Mesure ajoutée : l'épaisseur des bavures sous les deux surplombs, et les pores du plafond du cylindre. Description seulement, sans test | La première image de tomographie montre un plafond affaissé, que les règles n'avaient pas prévu |

Aucune de ces modifications ne vient d'un résultat de test. Les quatre premières ont été écrites avant les tests de la partie A, les suivantes avant toute comparaison entre zones de la partie B.
