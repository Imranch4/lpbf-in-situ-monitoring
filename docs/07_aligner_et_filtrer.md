# Partie B : aligner et filtrer les signaux

**Résultats de cette étape :**

1. Chaque image du bain est **reliée à sa position dans la pièce**, pour 16 pièces et 24 couches. La couche 223 est écartée.
2. La zone de surplomb, large de 80 µm, contient **304 images par pièce**. C'est assez pour les tests prévus.
3. Le filtre nettoie les courbes, mais il efface les détails de moins de 0,8 mm environ. **Il ne servira donc pas aux tests.**

Aucune comparaison entre surplomb et zone massive n'est faite ici : c'est le sujet de l'étape suivante.

## Trois fichiers à mettre d'accord

| Fichier | Contenu | Rythme |
|---|---|---|
| **XYPT** (commande) | Où le laser doit aller, avec quelle puissance, et quand la caméra se déclenche | Toutes les 10 µs |
| **DAQ** (mesure) | Où les miroirs étaient vraiment, et la puissance réelle | Toutes les 10 µs |
| **Images** | Le bain de fusion | Toutes les 100 µs |

Les images n'ont ni date ni position. Tout passe par les déclenchements notés dans la commande.

## Aligner

### Quelle image pour quel déclenchement ?

La caméra a perdu quelques images : de 0 à 22 par couche, soit 242 sur 2 149 808. Une seule image perdue au milieu décalerait toutes les suivantes.

Un détail permet de le vérifier : **la première image de chaque ligne est noire**, car le laser vient à peine de s'allumer. On contrôle donc que chaque ligne commence bien par une image noire. Si ce n'est pas le cas, le programme cherche le décalage et écarte la ligne douteuse.

**Résultat** ([contrôle par couche](resultats/07_alignement.csv)) :

- 40 799 lignes sur 40 800 commencent par une image noire à la bonne place. Le début de la dernière ligne manque, car il fait partie des images perdues.
- Toutes les images perdues sont à la fin des couches. Rien n'est décalé.
- **La couche 223 est écartée** : elle a perdu 22 images, et la règle en permet 20.
- La dernière image de chaque vidéo est vide. Elle est retirée.
- « Noire » veut dire 40 pixels au plus au-dessus du seuil : dans 9 cas, une petite goutte brillante passe dans l'image.

### Où était le laser à cet instant ?

![Alignement](../figures/07_alignement.png)

| Retard sur la commande | Valeur | Source |
|---|---:|---|
| Laser | 1,31 ou 1,33 ms selon la couche | Mesuré, identique pour toutes les lignes d'une couche |
| Miroirs | 1,28 ou 1,29 ms | Mesuré |
| Caméra | 1,23 ms | Notice de la partie A, même machine |

Quand la caméra prend une image, les miroirs sont donc à l'endroit commandé 50 µs plus tôt, soit 40 µm avant. La position de chaque image tient compte de cet écart.

**Limite.** Le retard de la caméra n'est pas mesuré dans ces fichiers. D'après les images noires, il est compris entre 1,2 et 1,3 ms environ. L'erreur de position est donc de quelques dizaines de micromètres au plus. Elle est la même sur le surplomb et sur la paroi témoin, car les lignes les parcourent autant dans un sens que dans l'autre.

**Autre constat** : la puissance mesurée est de 186 W, au lieu des 195 W commandés. La description de l'expérience précédente signale déjà cette différence [1].

## La vraie géométrie

Les fichiers de commande confirment l'essentiel, et corrigent deux points ([chiffres](resultats/07_commandes_b.json)) :

| Point | Attendu | Trouvé |
|---|---|---|
| Couches impaires | Lignes perpendiculaires aux bords comparés | Oui, sur les 13 couches |
| Bord des surplombs | Calculé d'après la forme de la pièce | Exact à 6 µm près |
| Espacement des lignes | 0,1 mm | **0,093 mm** |
| Hauteur de coupe | Haut de la couche | **Bas de la couche** |

Les 16 pièces sont disposées en quinconce : chaque pièce est décalée de 4 mm par rapport à sa voisine du dessus.

Le dernier point du tableau change la largeur de la zone du cylindre. Elle est corrigée dans le [cahier des charges](04_cahier_des_charges.md).

## Assez d'images dans chaque zone ?

Images par pièce, sur les 12 couches impaires gardées, sans la première de chaque ligne ([détail](resultats/07_images_par_zone.csv)) :

| Zone | Surplomb | Paroi témoin |
|---|---:|---:|
| Bord à 45° | 304 | 304 |
| Haut du cylindre | 1184 | 1120 |

La règle demandait au moins 30 images par pièce. La zone n'a donc pas besoin d'être élargie.

## Filtrer

![Avant et après le filtre](../figures/07_avant_apres.png)

1. **Couper.** Chaque ligne du laser est traitée séparément. Sinon, le filtre mélangerait la fin d'une ligne et le début de la suivante, prises à des endroits différents.
2. **Filtre médian (5 images).** Chaque valeur est remplacée par la valeur du milieu parmi ses 5 voisines. Un pic isolé disparaît.
3. **Filtre de Butterworth (ordre 2, 1000 Hz).** Il garde les variations lentes et enlève les rapides. On le passe dans un sens puis dans l'autre : la courbe n'est pas décalée dans le temps.

Les lignes de moins de 15 images sont trop courtes pour le Butterworth. Elles gardent seulement le filtre médian.

**Ce que le filtre fait perdre.** Le laser avance de 0,8 mm en un millième de seconde. Une variation plus courte est donc effacée, alors que la zone de surplomb à 45° ne fait que 0,08 mm. Filtrer avant de comparer mélangerait le surplomb et le reste de la ligne. Les tests utiliseront les valeurs brutes, et le filtre servira aux courbes et aux cartes.

## Refaire les calculs

```powershell
.venv\Scripts\python src\telecharger.py partie_b --oui
.venv\Scripts\python src\verifier_partie_b.py
.venv\Scripts\python src\preparer_partie_b.py
.venv\Scripts\python src\zones.py
.venv\Scripts\python src\figure_signaux.py
```

Le téléchargement pèse 5,8 Go. Le calcul principal prend environ 8 minutes sur notre poste. Il lit une couche à la fois et supprime ensuite le fichier provisoire. Il lui faut `unzip`, installé avec Git pour Windows.

## Sources

- Lane, B., Yeung, H. *Overhang Part X16*. NIST. https://doi.org/10.18434/mds2-2309
- **[1]** Lane, B., Yeung, H. (2020). *Process Monitoring Dataset from the AMMT: Overhang Part X4*. https://doi.org/10.6028/jres.125.027
