# Partie A : mesurer le bain de fusion

**Résultats de cette étape :**

1. Le bain est mesuré sur les **82 390 images** des 55 plots.
2. Nos surfaces sont **presque les mêmes que celles du NIST** : 0,79 % d'écart médian sur le pire des 55 plots.
3. Le laser **réagit avec un retard** d'environ 70 µs sur la commande. Nous utiliserons donc la puissance mesurée.

Aucune comparaison entre plots n'est faite ici : c'est le sujet de l'étape suivante.

## De la vidéo aux chiffres

Chaque image est prise par une caméra qui suit le laser. Elle fait 120 × 120 pixels de 8 µm, soit un carré de 0,96 mm. Chaque pixel a un niveau de gris, de 0 (noir) à 255 (blanc).

![Le bain au début d'une ligne](../figures/05_images_bain.png)

1. **Seuil** : on garde les pixels au-dessus de 80. Ils forment le bain, entouré en orange.
2. **Surface** : on compte ces pixels.
3. **Longueur et largeur** : on cherche l'ellipse qui ressemble le plus à la tache.
4. **Intensité** : on fait la moyenne de tous les pixels de l'image.

Chaque image est ensuite reliée au laser : position, puissance, numéro de la ligne et rang dans la ligne. Le fichier de commande contient un déclenchement par image, et les nombres correspondent pour les 55 plots.

**Images gardées** : 1209 par plot, soit 66 495. On retire le contour (254 images) et la première image de chaque ligne (35). Les 2145 premières images de ligne, contour compris, sont bien toutes noires, comme l'annonce la notice.

### Ordres de grandeur

| Moyenne d'un plot | Plus petite | Médiane | Plus grande |
|---|---:|---:|---:|
| Surface (µm²) | 16 163 | 17 549 | 21 306 |
| Longueur (µm) | 197 | 210 | 258 |
| Largeur (µm) | 107 | 111 | 118 |

Le détail par plot est dans [05_plots.csv](resultats/05_plots.csv).

## Sommes-nous d'accord avec le NIST ?

Le cahier des charges demandait un écart médian de 5 % au plus et une corrélation d'au moins 0,95 pour la surface. **C'est atteint sur les 55 plots.**

| Mesure | Écart médian, pire plot | Corrélation, pire plot | Corrélation médiane |
|---|---:|---:|---:|
| **Surface** | 0,79 % | 0,996 | 0,9985 |
| Longueur | 0,79 % | 0,954 | 0,998 |
| Largeur | 0,73 % | 0,938 | 0,990 |
| Intensité | 0,17 % | 0,998 | > 0,999 |

La comparaison est faite image par image, dans chaque plot.

![Accord avec le NIST et début de ligne](../figures/05_mesures.png)

- **Il reste de petits écarts**, souvent de quelques pixels par image. Nous n'en connaissons pas la cause. Le NIST a peut-être travaillé sur une version un peu différente des images.
- **Gouttes éjectées** : 3,7 % des images montrent plusieurs taches. Pour la longueur et la largeur, on ne garde que la plus grande. La surface compte tous les pixels, comme celle du NIST.
- **Erreur d'unité dans la notice** : elle annonce des dimensions en pixels, mais le fichier est en mm et en mm².

## Trois constats pour la suite

**Le bain gonfle au début de chaque ligne.** Sur les plots de référence, la puissance commandée est constante. Pourtant, la surface monte jusqu'à environ 400 pixels à 0,40 ms, puis redescend vers 315 pixels. Il faut donc comparer des images prises au même endroit du trajet.

**Le laser n'obéit pas instantanément** ([chiffres](resultats/05_laser.json)).

- Il lui faut 160 µs pour atteindre 95 % de la puissance demandée. La notice annonce environ 50 µs pour la puissance maximale.
- Il suit ensuite la commande avec 70 µs de retard (de 50 à 100 µs selon le plot), soit une à deux images. Ce chiffre vient des 39 plots où la puissance varie assez pour le mesurer.
- Une partie du retard peut venir du capteur de puissance lui-même : nos données ne permettent pas de le savoir.

**La caméra est éblouie au centre du bain.** 35 % des pixels du bain sont à 255, la valeur maximale. Au-delà, la caméra ne voit plus de différence. L'intensité est donc limitée vers le haut, et ne peut pas être lue comme une température.

## Refaire les calculs

```powershell
.venv\Scripts\python src\telecharger.py partie_a --oui
.venv\Scripts\python src\mesurer_bain.py
.venv\Scripts\python src\comparer_nist.py
.venv\Scripts\python src\verifier_laser.py
.venv\Scripts\python src\figure_bain.py
```

Le téléchargement pèse 3,6 Go. La mesure des 55 plots prend environ 35 secondes sur notre poste.

## Source

Yeung, H., Lane, B. *Residual Heat Factor (RHF) Experiment*. NIST. https://doi.org/10.18434/mds2-2507. Images recadrées et annotées par nos soins le 29 décembre 2026.
