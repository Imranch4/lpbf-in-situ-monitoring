# Partie B : surplomb contre zone massive

**Question : le bain de fusion se comporte-t-il autrement au-dessus des surplombs ?**

**Réponse : oui, mais l'effet dépend du trajet du laser.**

1. **Surplomb à 45°.** Le bain y est 10,1 % plus grand, dans les 16 pièces. L'écart vient des lignes qui **commencent** au bord. Il disparaît pour celles qui y finissent.
2. **Haut du cylindre.** Le bain y est 5,2 % plus petit et plus irrégulier. Cette irrégularité est le seul signal qui garde le même sens dans tous nos contrôles.
3. **Un piège pour la surveillance.** Le trajet du laser change la taille du bain au moins autant que le surplomb. Une alarme qui l'ignore se déclencherait souvent pour rien.

> **Mise à jour du 31 décembre 2026.** Nous avons refait la mesure sur les couches 76 à 100. L'effet au début des lignes est **confirmé**. L'écart de 10,1 %, toutes lignes mélangées, **ne se retrouve pas** (−1,4 %), et l'explication par la chaleur de la ligne voisine n'est pas soutenue. Voir [les résultats de la version 2](13_resultats_de_la_version_2.md). Le texte ci-dessous est celui de la version 1.

Les tests étaient [fixés à l'avance](04_cahier_des_charges.md). Tous les chiffres sont dans [08_partie_b.json](resultats/08_partie_b.json).

## Les six tests prévus

Chaque surplomb est comparé à la paroi témoin de la même pièce : même distance au bord, mais du métal dessous. Le test porte sur 16 pièces et 12 couches impaires.

| | Surplomb | Témoin | Écart [intervalle à 95 %] | Pièces en hausse | Conclusion prévue par les règles |
|---|---:|---:|---:|---:|---|
| **45°**, surface (pixels) | 303 | 275 | +10,1 % [+8,3 ; +10,5] | 16 sur 16 | Effet net |
| **45°**, intensité (niveau de gris) | 6,2 | 5,7 | +8,3 % [+7,4 ; +9,0] | 16 sur 16 | Effet net |
| **45°**, dispersion (%) | 19,2 | 22,7 | −14,9 % [−16,2 ; −11,5] | 1 sur 16 | Effet net |
| **Cylindre**, surface (pixels) | 321 | 336 | −5,2 % [−6,2 ; −3,8] | 1 sur 16 | Effet net |
| **Cylindre**, intensité (niveau de gris) | 6,6 | 6,7 | −1,7 % [−2,4 ; −0,6] | 4 sur 16 | Effet réel mais faible |
| **Cylindre**, dispersion (%) | 28,6 | 24,1 | +17,9 % [+16,1 ; +22,3] | 16 sur 16 | Effet net |

*Médianes des 16 pièces. L'écart est calculé dans chaque pièce, puis résumé par sa médiane. Test de Wilcoxon apparié, corrigé avec Holm : p = 0,0002 partout, sauf pour l'intensité du cylindre (p = 0,016). Taille d'effet, de haut en bas, en corrélation de rang : +1,00 ; +1,00 ; −0,99 ; −0,99 ; −0,68 ; +1,00. À 1 ou −1, toutes les pièces vont dans le même sens.*

À titre de repère, l'intérieur de la pièce donne 352 pixels, une intensité de 7,4 et une dispersion de 14,5 %.

**Ces conclusions ne suffisent pas.** Les contrôles prévus changent parfois le résultat, et même son sens :

![Contrôles](../figures/08_controles.png)

*Point : écart médian de surface. Barre : intervalle à 95 %. Bande grise : écart jugé trop petit pour être utile.*

- À 45°, le résultat garde le même sens quand on change le seuil de gris ou la largeur de la zone (+6,7 à +12,2 %).
- **Sans les 4 premières images de chaque ligne, l'effet à 45° disparaît.**
- **Dans les couches paires, il s'inverse.**
- Sur le cylindre, l'écart de surface passe de −5,2 à +3,3 % quand on élargit la zone.
- La dispersion du cylindre, elle, augmente dans tous les contrôles, de 17 à 73 %.

## Pourquoi le résultat change-t-il ?

Les analyses de cette partie ont été **ajoutées après avoir vu les tests**. Elles servent à comprendre. Elles ne prouvent rien à elles seules, et ne donnent pas de verdict.

### À 45°, tout se joue au début des lignes

Les couches impaires sont remplies en aller-retour. Au bord du surplomb, certaines lignes commencent et d'autres finissent ([détail](resultats/08_debut_et_fin.csv)) :

| Dans la zone de 80 µm | Surplomb | Témoin | Écart |
|---|---:|---:|---:|
| La ligne commence au bord | 282 pixels | 239 pixels | +17,7 % |
| La ligne finit au bord | 328 pixels | 329 pixels | −0,5 % |

La zone prévue est très étroite : une ligne qui commence n'y laisse qu'une image. Nous avons donc regardé plus loin du bord. Nous avons aussi ajouté une comparaison **sans surplomb** : les deux mêmes bords, mais au milieu de la pièce, où les deux parois sont verticales ([détail](resultats/08_distance_au_bord.csv)).

![Distance au bord](../figures/08_distance_au_bord.png)

*Écart de surface entre le bord haut, où se trouve le surplomb, et le bord bas. Bande : intervalle à 95 %.*

- **Même sans surplomb, le bain est 4 à 8 % plus grand du côté haut**, à moins de 1 mm du bord. Nous n'en connaissons pas la cause. Une partie des 10,1 % du test prévu vient donc de là.
- **Le surplomb ajoute 17 à 20 points**, de 0,08 à 0,48 mm du bord, quand la ligne commence. Cela se voit dans les 16 pièces.
- L'effet tombe à 3 points vers 0,6 mm, puis disparaît.
- Quand la ligne finit au bord, le surplomb n'agrandit pas le bain.

**Une explication possible.** Quand une ligne commence au bord, la ligne d'avant vient d'y finir, 3 ms plus tôt. Quand elle finit au bord, la voisine y est passée 13,5 ms plus tôt ([temps de retour](resultats/08_retour_du_laser.csv)). La poudre évacue mal la chaleur ([bibliographie](03_bibliographie.md), n° 6) : après 3 ms, le métal du surplomb serait encore chaud. Nos données ne peuvent pas le prouver, car un début de ligne et un retour rapide vont toujours ensemble.

**La dispersion à 45° est trompeuse.** Elle baisse de 14,9 %, mais le bain n'est pas plus régulier. La zone mélange des débuts et des fins de ligne, et ces deux groupes se ressemblent plus sur le surplomb (282 et 328 pixels) que sur le témoin (239 et 329). En fin de ligne seulement, la dispersion est au contraire plus forte sur le surplomb (+29 %).

### Dans les couches paires, la comparaison n'est pas équitable

Les lignes y sont parallèles aux bords comparés. Tout dépend alors de la ligne voisine :

- **Paroi témoin** : la ligne voisine est toujours déjà passée. Le métal est chaud.
- **Surplomb** : dans 5 couches sur 10, le bord est la toute première ligne tracée à cet endroit. Le métal est froid, et le bain plus petit.

L'écart de −17,7 % mesure donc surtout l'ordre des lignes. Il ne contredit pas le résultat des couches impaires, mais il montre à quel point le trajet compte.

### Sur le cylindre, la chaleur n'explique pas tout

La paroi témoin et le bord du cylindre ne sont pas parcourus de la même façon. Cette réserve était notée avant les tests.

| | Retour du laser, cylindre | Retour du laser, témoin | Écart de surface | Écart de dispersion |
|---|---:|---:|---:|---:|
| La ligne commence au bord | 15,2 ms | 3,1 ms | −2,3 % | +5,5 % |
| La ligne finit au bord | 7,1 ms | 18,4 ms | −8,8 % | +81,7 % |

En fin de ligne, le laser revient plus vite sur le cylindre. On attendrait un bain plus grand, et il est plus petit et bien plus irrégulier. Le surplomb joue donc sans doute un rôle, mais nous ne pouvons pas dire lequel, ni donner son ampleur.

## Cartes du bain, couche par couche

![Cartes par couche](../figures/08_cartes.png)

*Moyenne des 16 pièces par case de 0,1 mm, avec les valeurs filtrées. En orange, les bords en surplomb.*

- **Couches impaires (en haut)** : une bande foncée longe le surplomb à 45°, juste après le bord.
- **Côté cylindre** : le bain est plus grand dans toute cette partie étroite, et plus petit au ras du trou. Le contraste est le plus fort à la couche 225, quand le trou est presque refermé.
- **Couches paires (en bas)** : le motif suit les lignes, pas les surplombs.

## Carte de contrôle

Une carte de contrôle est un outil d'atelier : on fixe des limites normales, et on signale les points qui en sortent. Ici, les limites sont la moyenne de la paroi témoin, plus ou moins 3 écarts types. Un point est la moyenne d'une couche dans une pièce.

![Cartes de contrôle](../figures/08_cartes_de_controle.png)

| | Points hors limites |
|---|---:|
| 45°, couches impaires | 23 sur 192, tous au-dessus |
| Cylindre, couches impaires | 0 sur 192 |
| 45°, couches paires | 98 sur 160, dont 91 en dessous |
| Cylindre, couches paires | 35 sur 192, dont 31 en dessous |

- À 45°, le surplomb décale le bain, mais 88 % des points restent dans les limites. **La moyenne d'une couche est un signal trop grossier** : elle mélange débuts et fins de ligne.
- Dans les couches paires, 76 des 91 points trop bas viennent des 5 couches où le métal est froid. L'alarme signale le trajet du laser, pas un défaut.
- Les limites sont approximatives : elles reposent sur 12 couches par pièce, et 6 seulement pour les couches paires à 45°.

## Limites

- **L'explication vient après coup.** Pour la confirmer, il faudrait la tester sur d'autres couches, avec une règle écrite à l'avance.
- **La paroi témoin n'est pas parfaite**, puisque les deux bords diffèrent même sans surplomb.
- **La position est connue à quelques dizaines de micromètres près**, pour une zone de 80 µm. L'effet, lui, s'étend sur environ 0,5 mm.
- **Une seule fabrication.** Les 16 pièces viennent de la même plaque et de la même machine.
- **La caméra voit de la lumière**, pas une température ni la vraie taille du métal liquide.
- **Un bain différent n'est pas un défaut.** Le lien avec les pores est l'objet de l'étape suivante.

## Ce qu'un ingénieur procédé peut en retenir

- Près d'un surplomb à 45°, regarder d'abord **le premier demi-millimètre des lignes qui commencent au bord**.
- Comparer des images prises **au même moment de la ligne**. Sur une simple paroi verticale, le bain passe déjà de 239 pixels au début à 329 à la fin.
- Tenir compte de **l'ordre des lignes** avant de fixer des limites d'alarme.
- Piste à essayer : éviter qu'une ligne commence au bord du surplomb juste après la fin de la précédente.

## Refaire les calculs

```powershell
.venv\Scripts\python src\retour_du_laser.py
.venv\Scripts\python src\analyser_partie_b.py
.venv\Scripts\python src\expliquer_partie_b.py
.venv\Scripts\python src\figure_partie_b.py
```

Il faut d'abord avoir préparé les signaux ([étape précédente](07_aligner_et_filtrer.md)). Chaque programme prend moins d'une minute.

## Source

- Lane, B., Yeung, H. *Overhang Part X16*. NIST. https://doi.org/10.18434/mds2-2309
