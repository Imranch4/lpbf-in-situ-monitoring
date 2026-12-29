# Préparation

| Élément | Choix | Pourquoi |
|---|---|---|
| Données | Jamais sur GitHub, mode d'emploi dans [data/README.md](../data/README.md) | Trop lourdes, et disponibles sur les pages officielles |
| Partie B | Un seul lot de 25 couches pour commencer | Le jeu complet pèse 103,67 Go |
| Python | 3.13, versions fixées dans `requirements.txt` | Même résultat sur un autre ordinateur |
| Calculs | Sur un PC portable, sans carte graphique | Statistiques et traitement du signal, pas de réseau de neurones |
| Tests | `pytest`, lancés par GitHub Actions à chaque envoi | Une erreur se voit tout de suite |

Le script `src/verifier_poste.py` contrôle le PC, les dossiers et les bibliothèques.

## Espace disque

Mesuré le 29 décembre 2026 : 268,9 Go libres, pour 14,2 Go à télécharger au plus. Le script demande 40 Go libres, une marge choisie large parce que la taille des archives décompressées n'est pas annoncée.

## À vérifier dans les notices avant toute analyse

1. **Ce qui varie entre les 55 plots.** La fiche annonce un réglage laser différent par plot et renvoie à un article dont le titre parle de stratégie de balayage et de compensation de la chaleur résiduelle ([Yeung et Lane, 2020](https://doi.org/10.1016/j.mfglet.2020.07.005)). Il faut savoir si la puissance et la vitesse varient vraiment, et séparément. Sinon, leurs effets ne pourront pas être distingués.
2. **La fabrication décrite par l'article de référence.** [Lane et Yeung, 2020](https://doi.org/10.6028/jres.125.027) décrit la fabrication « Overhang Part X4 », pas X16. La fiche X16 y renvoie pour la structure des fichiers. Les réglages propres à X16 sont à lire dans sa notice.
3. **Les couches qui contiennent le surplomb**, pour choisir le lot de 25 couches à télécharger.
4. **La taille des voxels de la tomographie** (un voxel est un pixel en 3D), qui fixe la taille du plus petit pore visible.
