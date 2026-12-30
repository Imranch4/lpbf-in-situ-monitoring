"""Partie B : le bain est-il différent au-dessus des surplombs ? (tests B1 à B6)

Usage : python src/analyser_partie_b.py   (après src/preparer_partie_b.py)
Écrit docs/resultats/08_partie_b.json, 08_pieces.csv et 08_carte_de_controle.csv.
Les calculs sont dans lpbf_monitoring/stats.py et lpbf_monitoring/pipeline.py.
"""
import json

import pandas as pd

from analyser_partie_a import arrondir
from lpbf_monitoring import pipeline
from lpbf_monitoring.io import charger
from lpbf_monitoring.stats import INDICATEURS, SURPLOMBS
from preparer_partie_b import SORTIE
from verifier_commandes import RESULTATS
from zones import couches_gardees


def lire(couches: list[int], colonnes: list[str] | None = None) -> pd.DataFrame:
    """Images de remplissage des couches demandées."""
    return pipeline.lire(SORTIE, couches, colonnes or pipeline.colonnes_a_lire(charger()))


def main() -> None:
    regles = charger()
    t = lire(couches_gardees())
    etude = pipeline.etudier(t, regles)
    if set(etude["largeurs"].values()) != {regles["partie_b"]["couches_metal_max_surplomb"]}:
        raise SystemExit("une zone a été élargie : le document 08 ne le prévoit pas")
    valeurs, carte, dedans = etude["valeurs"], etude["carte"], etude["principal"] & (etude["zone"] != "")
    formes = t[dedans].groupby(["piece", etude["zone"][dedans]])[["longueur_px", "largeur_px"]].mean().groupby(level=1).median()
    resultat = {
        "couches": etude["couches"], "images_par_piece": valeurs["images"].groupby(level=1).median().astype(int).to_dict(),
        "tests": etude["tests"], "controles": etude["controles"],
        "massif": {i: float(valeurs[i].unstack()["massif"].median()) for i in INDICATEURS},
        "forme_mediane_px": formes.round(2).to_dict("index"),
        "carte_de_controle": {
            f"{z}_{s}": {"points": int(g["surplomb_px"].count()), "points_du_temoin": int(g["temoin_px"].count()),
                         "hors_limites": int(g["hors_limites"].sum()), "au_dessus": int((g["surplomb_px"] > g["haut"]).sum()),
                         "temoin_hors_limites": int(g["temoin_hors_limites"].sum())} for (z, s), g in carte.groupby(["zone", "sens"])}}
    valeurs.round(4).rename_axis(["piece", "zone"]).to_csv(RESULTATS / "08_pieces.csv", lineterminator="\n")
    carte.round(2).to_csv(RESULTATS / "08_carte_de_controle.csv", index=False, lineterminator="\n")
    texte = json.dumps(arrondir(resultat), indent=2, ensure_ascii=False)
    (RESULTATS / "08_partie_b.json").write_text(texte + "\n", encoding="utf-8")
    for nom, r in {"TESTS": resultat["tests"], **resultat["controles"]}.items():
        print(nom)
        for z in SURPLOMBS:
            for i in INDICATEURS:
                x = r[z][i]
                print(f"  {z:12s} {i:10s} {x['surplomb']:8.2f} {x['temoin']:8.2f}  {x['ecart_pct']:+6.1f} % [{x['intervalle'][0]:+.1f} ; {x['intervalle'][1]:+.1f}]"
                      f"  hausse {x['pieces_en_hausse']}/16  r={x['correlation_de_rang']:+.2f}  p={x['p_holm']:.5f}  {x['conclusion']}")
    print("massif", resultat["massif"], "\nforme", resultat["forme_mediane_px"], "\ncarte", resultat["carte_de_controle"])


if __name__ == "__main__":
    main()
