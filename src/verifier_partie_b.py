"""Partie B : lit les commandes des couches 201 à 225 et contrôle la géométrie des 16 pièces.

Usage : python src/verifier_partie_b.py
Écrit docs/resultats/07_commandes_b.json. Aucune image du bain n'est utilisée.
"""
import json
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from pieces import CENTRE_MM, DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM, LARGEUR_MM, LONGUEUR_MM, bord_45, demi_ouverture
from regles import charger
from verifier_commandes import PAS_S, RACINE, RESULTATS, passages

DOSSIER = RACINE / "data" / "raw" / "partie_b"
COMMANDES = DOSSIER / "XYPT_L201-225.zip"
PUISSANCE_CONTOUR_W = 100


def lire_xypt(couche: int) -> pd.DataFrame:
    with zipfile.ZipFile(COMMANDES) as archive, archive.open(f"XYPT_L{couche:04d}.csv") as f:
        return pd.read_csv(f, header=None, names=["x", "y", "puissance", "declenchement"], dtype=np.float64)


def lignes_et_pieces(commande: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Une ligne par passage du laser, avec le numéro de sa pièce (1 à 16, dans l'ordre de fabrication).

    Chaque pièce commence par son contour. Deuxième tableau : le coin en bas à gauche de chaque pièce.
    """
    p = passages(commande)
    x, y, puissance = (commande[c].to_numpy() for c in ("x", "y", "puissance"))
    contour = puissance[p["debut"]] == PUISSANCE_CONTOUR_W
    p["type"] = np.where(contour, "contour", "remplissage")
    p["piece"] = np.cumsum(contour & ~np.r_[False, contour[:-1]])
    for nom, points in (("0", p["debut"]), ("1", p["fin"])):
        p["x" + nom], p["y" + nom] = x[points], y[points]
    c = p[contour].groupby("piece")
    coins = pd.DataFrame({"x_mm": np.minimum(c["x0"].min(), c["x1"].min()), "y_mm": np.minimum(c["y0"].min(), c["y1"].min())})
    return p, coins


def controler(couche: int) -> dict:
    commande = lire_xypt(couche)
    p, coins = lignes_et_pieces(commande)
    r = p[p["type"] == "remplissage"].copy()
    for axe in "xy":
        for bout in "01":
            r[axe + bout] -= coins[f"{axe}_mm"].reindex(r["piece"]).to_numpy()
    selon_y = np.abs(r["y1"] - r["y0"]) > np.abs(r["x1"] - r["x0"])
    resultat = {
        "couche": couche, "pieces": len(coins), "coins": coins.round(3).to_numpy().tolist(),
        "lignes_selon_y": float(selon_y.mean()), "lignes_par_piece": sorted(r.groupby("piece").size().unique().tolist()),
        "vitesse_mm_s": float((r["longueur_mm"].sum() / ((r["fin"] - r["debut"]).sum() * PAS_S))),
        "puissances_w": sorted(commande.loc[commande["puissance"] > 0, "puissance"].unique().tolist()),
        "images": int((commande["declenchement"] > 0).sum()),
        "images_laser_eteint": int(((commande["declenchement"] > 0) & (commande["puissance"] == 0)).sum()),
        "duree_s": len(commande) * PAS_S}
    if selon_y.all():
        piece = r[r["piece"] == 1]
        resultat["ecart_lignes_mm"] = float(np.median(np.diff(np.unique(piece["x0"].round(3)))))
        haut, bas = np.maximum(r["y0"], r["y1"]), np.minimum(r["y0"], r["y1"])
        encoche, trou = r["x0"] > DEBUT_SURPLOMB_MM + 1e-3, r["x0"] < FIN_CYLINDRE_MM - 1e-3
        # Écart entre le bout des lignes et le bord attendu : surplomb à 45°, puis cylindre.
        cote_bas = trou & (haut < CENTRE_MM)
        resultat["ecart_max_bord_45_mm"] = float(np.abs(haut[encoche] - bord_45(couche)).max())
        resultat["ecart_max_cylindre_mm"] = float(max(
            np.abs(haut[cote_bas] - (CENTRE_MM - demi_ouverture(couche))).max(),
            np.abs(bas[trou & ~cote_bas] - (CENTRE_MM + demi_ouverture(couche))).max()))
        # Autant de débuts que de fins de ligne sur le surplomb et sur la paroi témoin ?
        resultat["part_debuts_surplomb_45"] = float((r["y0"] > r["y1"])[encoche].mean())
    else:
        piece = r[r["piece"] == 1]
        resultat["ecart_lignes_mm"] = float(np.median(np.diff(np.unique(piece["y0"].round(3)))))
    resultat["etendue_mm"] = [float(r[["x0", "x1"]].to_numpy().max()), float(r[["y0", "y1"]].to_numpy().max())]
    return resultat


def main() -> None:
    debut, fin = charger()["partie_b"]["couches"]
    with ProcessPoolExecutor(max_workers=6) as equipe:
        couches = pd.DataFrame(equipe.map(controler, range(debut, fin + 1)))
    impaires = couches["couche"] % 2 == 1
    resume = {
        "couches": [debut, fin], "pieces_par_couche": couches["pieces"].unique().tolist(),
        "memes_coins_partout": bool(all(c == couches["coins"][0] for c in couches["coins"])),
        "coins_mm": {str(i + 1): c for i, c in enumerate(couches["coins"][0])},
        "couches_impaires_selon_y": bool((couches.loc[impaires, "lignes_selon_y"] == 1).all()),
        "couches_paires_selon_x": bool((couches.loc[~impaires, "lignes_selon_y"] == 0).all()),
        "ecart_lignes_mm": sorted(couches["ecart_lignes_mm"].round(3).unique().tolist()),
        "vitesse_mm_s": sorted(couches["vitesse_mm_s"].round(0).unique().tolist()),
        "puissances_w": couches["puissances_w"][0],
        "images_par_couche_min_max": [int(couches["images"].min()), int(couches["images"].max())],
        "images_total": int(couches["images"].sum()), "images_laser_eteint": int(couches["images_laser_eteint"].sum()),
        "ecart_max_bord_45_mm": round(float(couches["ecart_max_bord_45_mm"].max()), 4),
        "ecart_max_cylindre_mm": round(float(couches["ecart_max_cylindre_mm"].max()), 4),
        "part_debuts_surplomb_45_min_max": [round(float(couches["part_debuts_surplomb_45"].min()), 3),
                                            round(float(couches["part_debuts_surplomb_45"].max()), 3)]}
    (RESULTATS / "07_commandes_b.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resume, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
