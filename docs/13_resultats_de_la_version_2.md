# Version 2 : les résultats

**Question : le bain de fusion grossit-il surtout au début des lignes qui partent du bord d'un surplomb à 45° ?**

**Réponse : oui. L'effet est confirmé sur les couches 76 à 100, que nous n'avions jamais regardées.**

1. **Au début des lignes, le surplomb ajoute 13 points** à la surface du bain, dans les 16 pièces.
2. **À la fin des lignes, il n'ajoute rien**, même quand le laser revient deux fois plus vite. L'explication par la chaleur de la ligne voisine n'est pas soutenue.
3. **Le grand test de la version 1 ne se retrouve pas.** L'écart de +10,1 %, toutes lignes mélangées, devient −1,4 % sur ces couches. Il ne faut pas le généraliser.

Les questions, le seuil et le verdict étaient [écrits avant le téléchargement](12_regles_de_la_version_2.md). Aucune règle n'a changé depuis. Tous les chiffres sont dans [12_confirmation.json](resultats/12_confirmation.json).

## Les trois questions prévues

16 pièces, 12 couches impaires, de 0,08 à 0,48 mm du bord. Un « point » est une différence entre deux pourcentages ([définition](12_regles_de_la_version_2.md#ce-que-nous-savons-déjà)).

| | Couches 201 à 225 (effet trouvé) | **Couches 76 à 100 (effet testé)** | Pièces en hausse | p (Holm) | Conclusion |
|---|---:|---:|---:|---:|---|
| **1. Début de ligne** | +17,8 | **+13,1** [12,2 ; 14,4] | 16 sur 16 | 0,0001 | Effet net |
| **2. Début moins fin** | +16,2 | **+13,0** [9,8 ; 14,2] | 16 sur 16 | 0,0001 | Effet net |
| **3. Fin de ligne** | +1,5 | **0,0** [−1,4 ; 3,9] | 8 sur 16 | 0,46 | Pas d'effet important |

*Médiane des 16 pièces, en points, et intervalle à 95 %. Test de Wilcoxon apparié. Taille d'effet, en corrélation de rang : 1,00 ; 1,00 ; 0,22.*

**Verdict prévu par les règles : confirmé.** Le résultat n'est pas fragile : dans les trois contrôles, l'effet en début de ligne reste entre 12,1 et 13,5 points, au-dessus du seuil de 5.

![Effet du surplomb selon la distance au bord](../figures/12_confirmation.png)

*Point : médiane des 16 pièces. Bande : intervalle à 95 %.*

La forme est la même dans les deux lots : l'effet est fort jusqu'à un demi-millimètre du bord, puis il tombe près de zéro.

## La chaleur de la ligne voisine n'explique pas l'effet

La version 1 proposait une explication : en début de ligne, la ligne voisine vient de passer, et le métal serait encore chaud. Les lignes courtes des couches 76 à 100 permettent de la tester.

| La ligne finit au bord | Passage de la ligne voisine | Effet du surplomb |
|---|---:|---:|
| Couches 201 à 225 | 12,8 ms plus tôt | +1,5 point |
| Couches 76 à 100 | 6,7 ms plus tôt | 0,0 point |

Un retour deux fois plus rapide ne suffit pas à faire apparaître l'effet. **L'explication n'est pas soutenue, sans être exclue** : en début de ligne, le laser revient en 3,7 ms, et l'effet pourrait disparaître entre 3,7 et 6,7 ms. D'autres causes liées au départ de la ligne sont possibles. Nous ne les avons pas testées.

## Le test principal de la version 1 ne se retrouve pas

Ce test compare le surplomb à la paroi témoin sur 80 µm, **sans séparer début et fin de ligne**. L'outil le refait tout seul. Les règles prévoyaient de le montrer, sans effet sur le verdict.

| Surplomb à 45° contre paroi témoin | Couches 201 à 225 | Couches 76 à 100 |
|---|---:|---:|
| Surface | +10,1 % [8,3 ; 10,5] | **−1,4 %** [−1,8 ; 0,2] |
| Intensité | +8,3 % [7,4 ; 9,0] | **−0,2 %** [−1,1 ; 1,0] |
| Dispersion | −14,9 % [−16,2 ; −11,5] | **+0,3 %** [−2,7 ; 6,7] |

Sur les nouvelles couches, la conclusion est « pas d'effet important » pour les trois mesures.

**Ce que nous voyons en cherchant pourquoi** (analyse faite après coup, sans verdict) :

- **Dans ces 80 µm, le surplomb a deux effets contraires.** Il agrandit le bain en début de ligne (+6,6 points) et le réduit en fin de ligne (−6,1 points). Les couches 201 à 225 montrent la même chose (+9,5 et −6,6). Quand on mélange les deux, il ne reste presque rien.
- **Le +10,1 % venait en bonne partie d'autre chose.** Dans les couches 201 à 225, le bain est 6 à 7 % plus grand du côté haut dans ces 80 µm, même sans surplomb. Dans les couches 76 à 100, il y est environ 1 % plus petit. Nous ne connaissons pas la cause de ce changement.

**La leçon** : le test de la version 1 était juste pour ses couches, mais il mesurait un mélange. Sa réserve « effet net, mais il dépend du trajet du laser » était justifiée. Il aurait fallu comparer des images prises au même moment de la ligne.

## L'effet n'a pas la même taille partout

*Description ajoutée après avoir vu le résultat.*

Couche par couche, l'effet en début de ligne passe d'environ 7 points à la couche 77 à 17 points à la couche 99. Il est de 14 à 23 points dans les couches 201 à 225. Il semble donc grandir quand le surplomb s'éloigne de sa base. Nous n'avons pas testé pourquoi.

## Qualité des données

- **1 455 192 images** ont été mesurées dans les 25 couches.
- **Deux couches sont écartées**, la 84 et la 96 : elles ont perdu 24 et 26 images, pour une limite de 20. Ce sont des couches paires, donc le test garde ses 12 couches impaires.
- **La forme des 16 pièces et le retour du laser** ont été contrôlés dans les fichiers de commande avant de mesurer la moindre image.
- **Un deuxième calcul**, écrit séparément sans aucune fonction du projet, donne les mêmes effets à 0,1 point près.

## Limites

- **Les 16 pièces sont les mêmes que dans la version 1.** L'effet est confirmé sur d'autres couches, pas sur une autre fabrication, une autre machine ou un autre alliage.
- **La caméra voit de la lumière**, pas la vraie taille du métal liquide.
- **Un bain plus grand n'est pas un défaut.** Aucun lien avec les pores n'est testé.

## Ce qu'un ingénieur procédé peut en retenir

- Au bord d'un surplomb à 45°, surveiller **le premier demi-millimètre des lignes qui commencent au bord**.
- Ne pas faire la moyenne de tout le bord : les débuts et les fins de ligne s'annulent.
- Ne pas fixer une seule limite pour toute la pièce : l'effet change avec la hauteur.

## Refaire les calculs

```powershell
.venv\Scripts\python src\telecharger.py confirmation --oui
.venv\Scripts\python -m lpbf_monitoring analyse --build data\raw\confirmation
.venv\Scripts\python src\confirmer_surplomb.py confirmation
.venv\Scripts\python src\figure_version_2.py
```

Le téléchargement pèse 3,7 Go. La mesure a pris 10 minutes sur notre PC portable, avec 3 couches à la fois (`--processus 3`), et le test environ une minute.

## Source

- Lane, B., Yeung, H. *Overhang Part X16*. NIST. https://doi.org/10.18434/mds2-2309
