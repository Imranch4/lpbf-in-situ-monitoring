# Périmètre et suite

Ce que le projet couvre, comment lire ses résultats, et ce qui vient ensuite.

## Ce que le projet couvre

- **Une machine, un alliage et une seule fabrication** de 16 pièces aux mêmes réglages. L'effet du surplomb est confirmé sur d'autres couches de ces pièces, pas encore sur une autre fabrication.
- **Le bain de fusion, pas les défauts.** Un bain différent n'est pas un défaut, et le lien avec les pores n'est pas établi.
- **Un outil pour la pièce Overhang X16**, après la fabrication. Il a tourné sur un lot réel, les couches 201 à 225. Une autre forme demande d'écrire sa géométrie.

## Comment lire les résultats

| Sujet | À savoir |
|---|---|
| Surface du bain | La caméra voit de la lumière, pas une température ni la vraie taille du métal liquide. Plus de puissance rend aussi le bain plus lumineux. |
| Effet de la puissance | Il est mesuré sur une plaque nue, sans poudre. Un plot qui reçoit moins de puissance en a souvent reçu moins juste avant : les 9,5 % contiennent les deux effets. |
| Régularité | 5 plots de référence, dans une seule colonne : une différence peut venir de leur position. |
| Paroi témoin | Ses deux bords diffèrent un peu, même sans surplomb. |
| Position | Elle est connue à quelques dizaines de micromètres près, pour une zone de 80 µm. L'effet s'étend sur environ 0,5 mm. |
| Pores | Ceux de moins de 30 µm sont invisibles en tomographie. Dans une étude du NIST sur la même machine et le même alliage, les tailles les plus fréquentes étaient de 23 à 24 µm ([détail](01_comprendre_le_procede.md)). Le tri a été fait à l'œil : un second avis serait utile. |
| Forme des pièces | Le bas manque sur environ 0,5 mm, enlevé par la découpe. Le métal en trop est mesuré avec un écart typique de 25 à 28 µm. |

## La suite

1. Répéter la mesure sur une autre fabrication.
2. Comparer des pièces avec et sans défauts, pour relier la surface du bain à la qualité.
3. Essayer l'outil sur une autre forme de pièce.
