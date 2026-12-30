# Partie B : tomographie X

**Question : y a-t-il plus de pores sous les surplombs, et le bain de fusion permet-il de les prévoir ?**

**Réponse : ces données ne permettent pas de le dire. Elles montrent en revanche un défaut bien plus net : le plafond du cylindre s'est affaissé.**

1. **Trop peu de pores.** La règle d'arrêt s'applique : les deux tests prévus ne sont pas faits.
2. **Beaucoup de « pores » n'en sont pas.** Les 52 candidats trouvés au cœur du métal sont des défauts du scanner.
3. **Le vrai défaut est ailleurs.** Au plafond du cylindre, 0,43 à 0,50 mm de métal dépasse de la forme prévue, dans les 16 pièces.

Les règles étaient [fixées à l'avance](04_cahier_des_charges.md). Tous les chiffres sont dans [09_tomographie.json](resultats/09_tomographie.json).

## Poser chaque volume sur la forme prévue

La tomographie est un scanner : elle donne une image en 3D de chaque pièce. Un voxel est un point de cette image. Ici, il mesure 11,953 µm de côté.

Les pièces sont un peu penchées dans l'image, et la découpe a enlevé leur bas. Un programme cherche donc la position, l'angle et l'échelle qui posent la surface mesurée sur la forme prévue ([détail par pièce](resultats/09_recalage.csv)).

![Trois coupes d'une pièce](../figures/09_coupes.png)

*Pièce 12, choisie car son plafond est le plus proche de la médiane. En clair, le métal. En orange, la forme prévue.*

| Contrôle | Résultat sur les 16 pièces |
|---|---|
| Écart médian entre la surface mesurée et la forme prévue | 25 à 28 µm, soit environ 2 voxels |
| Angle corrigé | 0,4 à 0,8° |
| Échelle | De −0,3 à +1,2 % |
| Niveaux de gris de l'air et du métal | Les mêmes que dans le tableau du NIST, à 1,2 case de son histogramme près |
| Bruit | Le seuil est à plus de 6 écarts types du métal : pas besoin de filtre |

**Trois tailles de voxel dans les fichiers.** 14 fichiers sur 16 indiquent 11,953 µm, comme la notice. Les deux autres indiquent 11,593 et 11,1953 µm. Ces pièces ont pourtant la bonne taille avec 11,953 : ce sont sans doute des fautes de frappe. Lire ces fichiers sans contrôle fausserait leurs dimensions de 3 et 6 %.

## Les deux tests prévus ne sont pas faits

La règle demandait au moins 12 pièces avec 5 pores ou plus. Un pore compte au moins 8 voxels, soit environ 30 µm de diamètre.

| Test | Couches | Candidats, surplomb | Candidats, témoin | Pièces avec assez de pores | Conclusion |
|---|---|---:|---:|---:|---|
| **C1** : plus de pores sous le surplomb à 45° ? | 51 à 250 | 94 | 0 | 11 sur 12 demandées | Test non fait |
| **C2** : liés au bain de fusion ? | 201 à 225 | 0 | 0 | 0 sur 12 demandées | Test non fait |

**94 contre 0 : pourquoi ne pas conclure quand même ?** Il ne manque qu'une pièce, et l'écart est frappant. Mais une règle qu'on assouplit après avoir vu le résultat ne protège plus de rien. Surtout, les images montrent que ces 94 candidats ne sont pas ce qu'on cherchait.

## Regarder chaque candidat

Nous avons agrandi un par un les 180 candidats du cœur du métal, du surplomb et du plafond. Ce tri se fait à l'œil. Il n'était pas prévu, et chacun peut le vérifier sur les planches.

![Vrai vide et défaut du scanner](../figures/09_vrai_ou_faux.png)

- **Au cœur du métal : 52 candidats, tous faux** ([planche](../figures/09_planche_coeur.png)). Ce sont des morceaux d'arcs, avec souvent un trait blanc collé au trait noir. C'est le dessin typique des anneaux d'un scanner. Le NIST en signale dans une fabrication précédente, faite avec la même forme de pièce ([bibliographie](03_bibliographie.md), n° 11).
- **Sous le surplomb à 45° : aucun pore net dans le métal** ([planche](../figures/09_planche_surplomb.png)). Une quinzaine de candidats sur 96 sont aussi des arcs. Les autres sont des creux de la peau rugueuse, entre des grains de poudre collés.
- **Au plafond du cylindre : de vrais vides** ([planche](../figures/09_planche_plafond.png)). On voit des petits trous ronds et des creux entre les coulures. Il y en a 32 dans les 16 pièces, de 0 à 5 par pièce.

**Notre règle contre les faux pores n'a pas suffi.** Elle écarte un candidat présent au même endroit dans 4 pièces. Elle en a retiré 8 sur 500. Elle venait de cette fabrication précédente, où les anneaux sont au même endroit dans les 4 pièces. Ici, ils changent de place d'une pièce à l'autre : elle ne les voit presque pas.

## Le défaut visible : le métal qui dépasse

En surplomb, le métal liquide repose sur de la poudre. Il coule un peu dedans, et forme des bavures. Nous avons mesuré leur épaisseur. Cette mesure a été **ajoutée après avoir vu une première image** : c'est une description, sans test.

![Candidats et bavures](../figures/09_pores_et_bavures.png)

*À gauche et au centre : les candidats des 16 pièces, faux pores compris. À droite : un point est la médiane d'une pièce.*

| Surface | Métal en trop, médiane des pièces | De la plus petite à la plus grande |
|---|---:|---:|
| Paroi témoin, verticale | 30 µm | 18 à 48 µm |
| Surplomb à 45° | 99 µm, soit 5 couches | 78 à 120 µm |
| Plafond du cylindre, presque horizontal | **474 µm, soit 24 couches** | 426 à 498 µm |

Plus la surface est penchée vers l'horizontale, plus le métal déborde. Les 16 pièces se ressemblent beaucoup : ce n'est pas un accident isolé, mais un effet de la forme et des réglages.

## Quel lien avec le bain de fusion ?

[L'étape précédente](08_surplomb_contre_massif.md) a montré un bain plus irrégulier au bord du cylindre. C'est aussi là que le métal s'affaisse. Les deux observations vont dans le même sens.

**Nous ne pouvons pas aller plus loin.** Pour relier un signal à un défaut, il faut des pièces où ce défaut varie. Ici, les 16 pièces ont les mêmes réglages, et leurs plafonds s'affaissent presque de la même façon. Une étude du NIST sur quatre pièces de même forme n'a pas trouvé non plus de lien significatif entre bavures et taille du bain ([bibliographie](03_bibliographie.md), n° 8).

## Une observation à creuser

Le long du surplomb à 45°, les candidats reviennent aux mêmes hauteurs d'une pièce à l'autre. Entre 2,7 et 2,8 mm, par exemple, on en compte 38, répartis dans 14 pièces sur 16. Nous n'en connaissons pas la cause. Cela peut venir de la fabrication, par exemple de la place des lignes par rapport au bord, ou du scanner. Nos signaux couvrent les couches 201 à 225, donc d'autres hauteurs.

## Limites

- **Les pores de moins de 30 µm sont invisibles.** « Aucun pore net » ne veut pas dire « aucun pore ». Dans une étude du NIST sur la même machine et le même alliage, les tailles les plus fréquentes étaient de 23 à 24 µm ([comprendre le procédé](01_comprendre_le_procede.md)).
- **Le tri à l'œil dépend de la personne.** Il faudrait un second avis, ou une méthode automatique.
- **Le bas de la pièce manque** : la découpe en a enlevé environ 0,5 mm sur les coupes ci-dessus.
- **Le métal en trop est mesuré par rapport à la forme posée au mieux** sur chaque pièce, avec un écart typique de 25 à 28 µm.

## Ce qu'un ingénieur procédé peut en retenir

- Sur cette pièce, le premier risque n'est pas la porosité interne, mais **la forme du plafond**. Un trou de 4 mm perd près d'un demi-millimètre en haut.
- **Regarder les images avant de compter les pores.** Un comptage automatique aurait annoncé 52 pores au cœur d'un métal qui n'en montre aucun.
- Pour relier les signaux aux défauts, prévoir **des pièces volontairement différentes**, avec des réglages qui vont du bon au mauvais.

## Refaire les calculs

```powershell
.venv\Scripts\python src\telecharger.py tomographie --oui
.venv\Scripts\python src\preparer_tomographie.py
.venv\Scripts\python src\analyser_tomographie.py
.venv\Scripts\python src\planches_pores.py
.venv\Scripts\python src\figure_tomographie.py
```

Le téléchargement pèse 4,6 Go. Le calcul principal prend environ 20 minutes sur notre poste, et 2 Go de mémoire.

## Source

- Praniewicz, M., Lane, B., Kim, F., Yeung, H., Saldana, C. *X-ray Computed Tomography Data of AMMT Parts: Overhang Part X16*. NIST. https://doi.org/10.18434/mds2-2514
