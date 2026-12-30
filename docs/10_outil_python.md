# L'outil Python

`lpbf_monitoring` refait toute l'analyse de la partie B avec une seule commande : lire les archives, mesurer le bain de fusion sur chaque image, comparer les surplombs aux parois témoins, écrire un rapport.

## Lancer une analyse

À taper dans PowerShell, depuis le dossier du projet, une fois [l'installation](../README.md#installation-windows) faite :

```powershell
.venv\Scripts\python -m lpbf_monitoring analyse --build data\raw\partie_b
```

Le dossier `--build` contient les archives du NIST, sans les décompresser. Une couche est analysée si ses trois fichiers sont là : commande du laser (`XYPT`), mesures de la machine (`DAQ`) et images (`MPMcameraTIF`).

| Option | Effet |
|---|---|
| `--couches 201-205,210` | N'analyse que ces couches. Par défaut : toutes celles qui sont complètes |
| `--sortie dossier` | Où écrire les résultats. Par défaut : `sorties/<nom du dossier>` |
| `--config fichier.yaml` | Change certains réglages |
| `--processus 3` | Nombre de couches traitées en même temps. Par défaut : 2 |

**Temps et place.** Les 25 couches ont demandé de 20 à 28 minutes sur notre PC portable, avec les options par défaut. Une deuxième analyse, sans relire les images, prend environ 30 secondes. Chaque processus demande 0,8 Go de mémoire, et 1,8 Go de disque le temps de lire sa couche (mesuré sur la plus grosse, la 225).

## Ce qu'il écrit

| Fichier | Contenu |
|---|---|
| `rapport.md` | Le résumé : couches écartées, tests, carte de contrôle, figures |
| `tests.csv` | Chaque comparaison, pour le test prévu et pour chaque contrôle |
| `pieces.csv` | Une ligne par pièce et par zone |
| `couches.csv` | Contrôle de l'alignement de chaque couche, avec la raison si elle est écartée |
| `carte_de_controle.csv` | Moyenne de chaque couche et limites |
| `figures/` | Écarts, cartes du bain, cartes de contrôle |
| `reglages.yaml` | Tous les réglages utilisés |
| `couches/` | Mesures image par image, au format Parquet |

## Changer un réglage

Les réglages par défaut sont ceux du [cahier des charges](04_cahier_des_charges.md), dans [regles.yaml](../config/regles.yaml). Pour en changer un, on écrit un petit fichier avec ce seul réglage :

```yaml
partie_b:
  carte_de_controle_k: 2
```

Un nom inconnu est refusé, car c'est sans doute une faute de frappe. Le rapport liste les réglages changés. Changer un seuil après avoir vu les résultats fausserait la conclusion : au moins, cela se voit.

## Comment il est construit

| Module | Rôle |
|---|---|
| `io` | Lire les réglages, les archives, les commandes et les images |
| `signal` | Découper la commande en lignes, aligner les images, filtrer |
| `geometry` | Forme de la pièce et nombre de couches de métal dessous |
| `features` | Mesurer le bain, ranger chaque image dans une zone |
| `stats` | Comparer les pièces, corriger avec Holm, conclure, carte de contrôle |
| `report` | Tableaux, figures et rapport |
| `prepare`, `pipeline` | Préparer une couche, puis enchaîner toute l'analyse |

- **Lecture par lots.** Les images d'une couche pèsent plus de 1,1 Go une fois décompressées. Elles sont lues par paquets de 1000, et la couche est supprimée du disque dès qu'elle est mesurée.
- **Reprise.** Une couche déjà préparée n'est pas refaite, sauf si ses fichiers ou un réglage de la mesure ont changé. Si le PC s'éteint, on relance la même commande.
- **Un seul code.** Les programmes des étapes précédentes utilisent maintenant ce package. Un calcul n'est écrit qu'à un endroit.

## Quand il refuse de conclure

Une couche est écartée, avec sa raison dans le rapport, dans les cas suivants :

- un fichier est abîmé ;
- plus de 20 images sont perdues ;
- les lignes ne suivent pas la forme ou le sens attendus ;
- le retard des miroirs mesuré s'éloigne de plus de 0,05 ms du réglage.

Un surplomb avec trop peu d'images est comparé sur une zone plus large, comme prévu. S'il en manque encore, il n'est pas testé. Et si un effet change de sens dans un contrôle, le rapport le signale.

## Vérifications

**Sur les vraies données.** L'outil est reparti des archives brutes des couches 201 à 225 :

- les 25 couches mesurées sont identiques, valeur par valeur, à celles de [l'étape 7](07_aligner_et_filtrer.md) ;
- les 42 comparaisons (6 tests et 6 séries de contrôles) donnent les mêmes chiffres que [l'étape 8](08_surplomb_contre_massif.md) ;
- la couche 223 est de nouveau écartée, pour la même raison.

C'est attendu, puisque le code est le même. Cela prouve que rien n'a été perdu en le regroupant, pas que la méthode est juste.

**Sur une fabrication inventée.** Le test automatique fabrique un petit dossier au format du NIST : 8 pièces, avec un bain agrandi de 20 % près du surplomb à 45° et inchangé près du cylindre. L'outil doit retrouver ces deux réponses. Il doit aussi écarter une couche qui a perdu 25 images et une couche d'une autre forme. Ce test tourne à chaque envoi sur GitHub.

## Limites

- **Il ne connaît que la pièce Overhang X16**, filmée par la machine du NIST. Une autre forme est refusée : il faudrait écrire sa géométrie.
- **Il n'a tourné que sur un lot réel**, les couches 201 à 225.
- **Il n'est pas en temps réel.** Il analyse une fabrication terminée.
- **Il décrit le bain, pas les défauts.** La [tomographie](09_tomographie.md) reste une analyse séparée.
