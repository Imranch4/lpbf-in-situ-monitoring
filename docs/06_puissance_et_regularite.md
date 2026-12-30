# Partie A : puissance adaptée et bain de fusion

**Question : adapter la puissance du laser à la chaleur accumulée rend-il le bain de fusion plus régulier ?**

**Réponse : nous ne l'avons pas montré.**

1. **Régularité : pas de conclusion.** La dispersion de la surface est de 17,3 % sur les références et de 18,8 % sur les plots adaptés.
2. **Effet de la puissance : net.** Au même endroit du trajet, 10 W de plus donnent un bain 9,5 % plus grand.
3. **Pourquoi l'écart type est trompeur.** Il baisse avec la puissance adaptée, mais surtout parce que le bain est plus petit.

Les règles étaient [fixées à l'avance](04_cahier_des_charges.md). Tous les chiffres sont dans [06_partie_a.json](resultats/06_partie_a.json).

## A1. Le bain est-il plus régulier ?

![Régularité du bain](../figures/06_regularite.png)

| | 5 références | 50 plots adaptés |
|---|---:|---:|
| Surface moyenne (pixels) | 330 | 274 |
| Écart type (pixels) | 57,4 | 50,5 |
| **Dispersion** (écart type / moyenne) | **17,3 %** | **18,8 %** |

*Médianes des plots.*

- **Écart mesuré** : la dispersion augmente de 8 %, alors qu'on attendait une baisse d'au moins 10 %. L'intervalle va d'une hausse de 31 % à une baisse de 0,4 %.
- **Test** : p = 0,22 (Mann-Whitney, corrigé). Delta de Cliff : −0,34. Si on tire une référence et un plot adapté au hasard, la référence est la plus régulière environ deux fois sur trois.
- **Conclusion prévue par les règles** : pas de conclusion. Rien n'indique une amélioration, mais 5 références ne suffisent pas à prouver le contraire.

**Le résultat dépend un peu des images gardées.** Sans les 4 premières images de chaque ligne, les plots adaptés sont nettement moins réguliers (21 % de dispersion en plus, p = 0,03 avant correction). Avec les seuils de gris 60 et 100, l'écart va dans le même sens, sans être prouvé (p = 0,06 et 0,43). Aucun de ces contrôles ne montre d'amélioration.

**Contrôle de la position.** La colonne voisine des références (R = 0,09 mm) a la même dispersion médiane : 17,3 %. Elle est un peu plus régulière dans 4 paires de plots sur 5, de 0,03 à 2,5 points. C'est une description, pas un test.

### L'écart type seul raconte une autre histoire

L'écart type passe de 57,4 à 50,5 pixels. On pourrait y voir un progrès. Mais un bain plus petit varie aussi de moins de pixels : 17 % de 274 pixels font moins que 17 % de 330 pixels.

Les plots à R = 0,09 mm le montrent bien. Leur puissance est réduite mais presque constante (3,4 W d'écart type commandé) : la machine n'y adapte presque rien. Leur écart type baisse déjà à 48,5 pixels, avec la même dispersion que les références (17,3 %). **Baisser la puissance suffit donc à réduire l'écart type.**

### Certains réglages semblent meilleurs

Ces remarques viennent de la carte ci-dessus. Elles n'étaient pas prévues, et n'ont pas été testées.

- La dispersion augmente avec R : 17,3 % à 0,19 mm, 25,1 % à 0,99 mm.
- Les plots à T = 6 ms, avec R entre 0,19 et 0,59 mm, sont plus réguliers que la référence de leur ligne (13,9 à 16,5 % contre 18,4 %).
- La première ligne de plots est la plus régulière, **y compris sa référence**. La position sur la plaque joue donc peut-être un rôle.

Comme R et T changent avec la position, on ne peut pas dire si ces écarts viennent du réglage ou de l'endroit.

## A2. Que fait la puissance sur le bain ?

![Effet de la puissance](../figures/06_puissance.png)

On compare le même endroit du trajet dans des plots différents. On évite ainsi de confondre l'effet de la puissance avec celui de la chaleur déjà accumulée à cet endroit.

- **Effet** : +9,5 % de surface pour 10 W, avec un intervalle de 9,0 à 10,1 %.
- **Test** : p = 0,0004 après correction. C'est la plus petite valeur possible avec 10 000 tirages.
- **Conclusion prévue par les règles** : effet net, bien au-dessus du seuil utile de 2 %.
- **Contrôles** : l'effet reste entre 7,9 et 9,8 % dans les cinq variantes.

**Corrélations simples.** Dans chaque plot adapté, la surface et la puissance montent et descendent ensemble (corrélation médiane de 0,61 avec Pearson, 0,62 avec Spearman). Si la machine compensait exactement la chaleur, la surface serait stable et ce lien serait faible. **Elle semble donc trop corriger** : là où elle baisse la puissance, le bain devient plus petit qu'ailleurs. C'est une interprétation, pas un test. Le détail est dans [06_correlations_par_plot.csv](resultats/06_correlations_par_plot.csv).

## A3. La puissance aide-t-elle à prédire le bain ?

Oui. Sur des plots que le modèle n'a jamais vus, l'erreur moyenne passe de 28,5 à 21,3 pixels, soit **25 % de moins**. Le seuil utile était de 5 %. La prédiction s'améliore pour 46 plots sur 50.

| Modèle | Ce qu'il connaît | Erreur moyenne |
|---|---|---:|
| Simple | L'endroit du trajet | 28,5 pixels |
| Avec puissance | L'endroit et la puissance mesurée | 21,3 pixels |

## Comparaison avec l'article d'origine

L'article de Yeung et Lane ([bibliographie](03_bibliographie.md), n° 5) annonce un écart type qui passe de 76,7 à 60,5 pixels pour son meilleur réglage, le plot 37.

**Nous retrouvons ses chiffres** : 76,7 pixels en moyenne sur les références, et 60,3 pour le plot 37. Il faut pour cela garder toutes les images, y compris le contour et les images noires. Notre lecture est différente :

| | Références | Plot 37 | Écart |
|---|---:|---:|---:|
| Écart type, toutes les images | 76,7 | 60,3 | −21 % |
| Dispersion (médiane des références), toutes les images | 24,1 % | 23,1 % | −4 % |
| Dispersion (médiane des références), remplissage sans images noires | 17,3 % | 13,9 % | −20 % |

Le plot 37 est donc bien plus régulier pendant le remplissage. Mais il a été choisi parmi 50 essais : le meilleur de 50 essais est toujours flatteur. Il faudrait le refaire plusieurs fois, à différents endroits de la plaque, pour le confirmer.

## Limites

- **5 références, dans une seule colonne.** Une différence peut venir de leur position.
- **Une surface vue par la caméra.** Plus de puissance rend aussi le bain plus lumineux, donc plus de pixels dépassent le seuil. La vraie taille du métal liquide n'est pas mesurée.
- **Puissance du moment et puissance d'avant.** Un plot qui reçoit moins de puissance à un endroit en a souvent reçu moins juste avant. L'effet de 9,5 % contient les deux.
- **Une plaque nue, sans poudre.** Rien ne dit que le résultat serait le même pendant une vraie fabrication.

## Ce qu'un ingénieur procédé peut en retenir

- Suivre **la dispersion** du bain, pas seulement son écart type.
- La surface du bain réagit fortement à la puissance : elle pourrait servir à repérer une dérive du laser. Cela reste à confirmer avec de la poudre.
- Une correction de puissance trop forte peut rendre le bain moins régulier.

## Refaire les calculs

```powershell
.venv\Scripts\python src\analyser_partie_a.py
.venv\Scripts\python src\figure_partie_a.py
```
