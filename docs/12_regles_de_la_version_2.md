# Version 2 : les règles, avant les données

**Question : le bain de fusion grossit-il surtout au début des lignes qui partent du bord d'un surplomb à 45° ?**

La version 1 a trouvé cet effet [en cherchant à comprendre un résultat](08_surplomb_contre_massif.md). Une explication trouvée après coup peut être un hasard. Elle doit donc être testée sur des couches qui n'ont pas servi à la trouver.

Ces règles ont été écrites le **31 décembre 2026, avant de télécharger les nouvelles couches**. Le [programme du test](../src/confirmer_surplomb.py) aussi. L'historique du dépôt montre qu'ils ont été publiés avant les résultats. Les [résultats](13_resultats_de_la_version_2.md) sont dans un document séparé.

## Ce que nous savons déjà

Mesuré sur les couches impaires de 201 à 225, de 0,08 à 0,48 mm du bord ([détail](resultats/12_decouverte.json)) :

| | Effet du surplomb sur la surface du bain | Passage de la ligne voisine |
|---|---:|---:|
| La ligne **commence** au bord | +17,8 points [17,3 ; 18,7] | 3,7 ms plus tôt |
| La ligne **finit** au bord | +1,5 point [0,4 ; 2,6] | 12,8 ms plus tôt |

**Comment lire l'effet.** Dans chaque pièce, on calcule de combien de pour cent le bain est plus grand au bord du surplomb qu'au bord opposé, qui est vertical. On fait le même calcul au milieu de la pièce, où les deux bords sont verticaux. L'effet du surplomb est la différence entre ces deux pourcentages, en **points**.

Ces chiffres viennent des couches où l'effet a été trouvé. Ils ne comptent pas comme une preuve.

## Pourquoi les couches 76 à 100

Le choix s'est fait sur la géométrie et la taille des fichiers. Nous n'avons vu aucune de leurs images du bain.

- **Elles sont loin des premières.** Elles se trouvent 2,5 mm plus bas dans la pièce. Retrouver l'effet à cet endroit est plus convaincant que sur les couches voisines.
- **Leurs lignes sont plus courtes** à cet endroit : de 1,5 à 2 mm, au lieu de 4 à 4,5 mm. Le laser revient donc plus vite au bord. Cela permet de tester l'explication par la chaleur (question 3).
- **Elles pèsent moins** : 3,7 Go, contre 5,6 Go pour les couches 226 à 250.

## Les trois questions

Une valeur par pièce, 16 pièces, 12 couches impaires, de 0,08 à 0,48 mm du bord.

| | Question | Ce qu'on calcule |
|---|---|---|
| **1. Principale** | Le surplomb agrandit-il le bain quand la ligne commence au bord ? | Effet du surplomb en début de ligne |
| **2.** | L'effet est-il plus fort au début qu'à la fin ? | Effet en début de ligne moins effet en fin de ligne |
| **3.** | Un retour plus rapide du laser fait-il apparaître l'effet en fin de ligne ? | Effet du surplomb en fin de ligne |

- **Test** : Wilcoxon apparié, avec la correction de Holm sur les trois questions.
- **Incertitude** : intervalle à 95 % par bootstrap sur les 16 pièces, avec 10 000 tirages.
- **Écart jugé utile** : 5 points. C'est notre choix, pas une norme.
- **Conclusions possibles** : les quatre du [cahier des charges](04_cahier_des_charges.md#comment-on-conclut).

**Seize pièces suffisent-elles ?** Oui. Sur les premières couches, l'écart type entre pièces va de 1,8 à 2,7 points selon la question. Avec 16 pièces, on voit 8 fois sur 10 un effet de 1,1 écart type, soit 3 points au plus.

## Le verdict, écrit à l'avance

| Question 1 | Question 2 | Nous écrirons |
|---|---|---|
| Effet net, vers le haut | Effet net, vers le haut | **Confirmé** |
| Effet net, vers le haut | Autre résultat | **Confirmé en partie** : le surplomb agrandit le bain, mais pas surtout au début des lignes |
| Pas de conclusion | Peu importe | **Pas de conclusion** |
| Autre résultat | Peu importe | **Non retrouvé** |

« Autre résultat » : effet faible, pas d'effet important, ou effet net vers le bas.

**Contrôles.** Le calcul est refait avec les seuils de gris 60 et 100, puis sans les 4 premières images de chaque ligne. Si l'effet de la question 1 passe sous 5 points dans un seul de ces contrôles, nous écrirons que le résultat est **fragile**.

**Montré, mais sans effet sur le verdict** : l'intensité, l'effet à chaque distance du bord, et les tests B1 à B3 de la version 1, que [l'outil](10_outil_python.md) refait tout seul sur ces couches.

## La question de la chaleur

Dans la version 1, « début de ligne » et « retour rapide du laser » allaient toujours ensemble. On ne pouvait pas savoir lequel des deux comptait.

Dans les couches 76 à 100, le laser devrait revenir au bout des lignes en un peu moins de 7 ms, au lieu de 13 ms. Ce temps est calculé avec la longueur des lignes et la vitesse du laser. Il sera vérifié dans les fichiers de commande. Si la chaleur laissée par la ligne voisine est la cause, l'effet en fin de ligne devrait être plus fort que les 1,5 point de la version 1.

| Effet en fin de ligne | Ce que nous en dirons |
|---|---|
| Effet net, vers le haut | Compatible avec l'explication par la chaleur |
| Pas d'effet important, ou effet faible | Un retour deux fois plus rapide ne suffit pas. L'explication n'est pas soutenue, sans être exclue |
| Autre résultat | On ne peut rien en dire |

**Ce sera un indice, pas une preuve.** D'autres choses changent avec la hauteur : l'épaisseur de poudre sous le surplomb, la chaleur accumulée dans la pièce, la durée d'une couche.

## Quand on s'arrête

- Une couche est écartée si elle a perdu plus de 20 images ou si sa forme n'est pas celle attendue, comme dans la version 1.
- S'il reste moins de 8 couches impaires sur 12, ou moins de 30 images par pièce dans une des zones comparées, on ne conclut pas.
- **Si l'effet n'est pas retrouvé**, on ne saura pas s'il était dû au hasard ou s'il dépend de la hauteur. Les couches 226 à 250 pourraient aider à trancher, mais elles ne changeront pas le verdict.

## Ce que ce test ne pourra pas dire

- **Les 16 pièces sont les mêmes que dans la version 1.** Le test porte sur d'autres couches, pas sur une autre fabrication, une autre machine ou un autre alliage.
- **Un bain plus grand n'est pas un défaut.** Aucun lien avec les pores n'est testé.

## Modifier ces règles

Comme dans la version 1, une règle peut changer à cause des positions, du nombre d'images ou des réglages de la machine, jamais à cause des valeurs du bain. Tout changement sera noté ici.

| Date | Règle modifiée | Raison |
|---|---|---|
| | Aucune pour le moment | |

## Refaire le calcul sur les premières couches

```powershell
.venv\Scripts\python -m lpbf_monitoring analyse --build data\raw\partie_b
.venv\Scripts\python src\confirmer_surplomb.py decouverte
```

Le deuxième programme prend environ une minute.
