"""Partie A : lit les 55 fichiers de commande et mesure ce qui varie vraiment.

Un fichier de commande (XYPT) dit au laser quoi faire toutes les 10 µs :
position X et Y en mm, puissance en watts, déclenchement de la caméra.

Usage : python src/verifier_commandes.py
Écrit docs/resultats/02_plots.csv et docs/resultats/02_commandes.json.
"""
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
ARCHIVE = RACINE / "data" / "raw" / "partie_a" / "RHF_Command.zip"
RESULTATS = RACINE / "docs" / "resultats"
PAS_S = 1e-5  # une ligne du fichier = 10 µs

# Réglages lus sur la figure 4 de Yeung et Lane (2020) : la notice du jeu ne les donne pas.
# Le plan de la plaque est une grille : R change avec la colonne, T avec la ligne.
RAYONS_MM = [0, 0.09, 0.19, 0.29, 0.39, 0.49, 0.59, 0.69, 0.79, 0.89, 0.99]
DUREES_MS = [1, 2, 4, 6, 8]


def reglages(plot: int) -> tuple[float, int]:
    """Renvoie (R en mm, T en ms) annoncés pour un plot numéroté de 1 à 55."""
    ligne, colonne = divmod(plot - 1, len(RAYONS_MM))
    return RAYONS_MM[colonne], DUREES_MS[ligne]


def lire_commande(archive: zipfile.ZipFile, plot: int) -> pd.DataFrame:
    contenu = archive.read(f"RHF_Command/RHF_P{plot:02d}_layer0001.csv")
    return pd.read_csv(io.BytesIO(contenu), header=None, names=["x", "y", "puissance", "declenchement"])


def passages(commande: pd.DataFrame) -> pd.DataFrame:
    """Un passage = une période où le laser reste allumé. Une ligne par passage."""
    allume = np.r_[0, (commande["puissance"].to_numpy() > 0).astype(int), 0]
    debuts, fins = np.flatnonzero(np.diff(allume) == 1), np.flatnonzero(np.diff(allume) == -1) - 1
    x, y = commande["x"].to_numpy(), commande["y"].to_numpy()
    dx, dy = x[fins] - x[debuts], y[fins] - y[debuts]
    longueur = np.hypot(dx, dy)
    # Les bords du rectangle sont droits (dx ou dy nul), le remplissage est en diagonale.
    droit = np.minimum(np.abs(dx), np.abs(dy)) < 0.01
    return pd.DataFrame({"debut": debuts, "fin": fins, "longueur_mm": longueur,
                         "vitesse_mm_s": longueur / ((fins - debuts) * PAS_S),
                         "type": np.where(droit, "contour", "remplissage")})


def ecart_entre_lignes(commande: pd.DataFrame, p: pd.DataFrame) -> float:
    """Plus grand écart de puissance (W) entre deux lignes diagonales voisines, au même instant.

    Zéro veut dire que toutes les lignes suivent le même programme : la machine
    ne tient pas compte des passages précédents.
    """
    puissance = commande["puissance"].to_numpy()
    lignes = [puissance[d:f + 1] for d, f in p.loc[p["type"] == "remplissage", ["debut", "fin"]].to_numpy()]
    ecarts = []
    for a, b in zip(lignes, lignes[1:]):
        n = min(len(a), len(b)) - 1  # le dernier point peut être arrondi autrement
        ecarts.append(np.abs(a[:n] - b[:n]).max())
    return float(max(ecarts))


def resumer(plot: int, commande: pd.DataFrame) -> dict:
    p = passages(commande)
    allume = commande[commande["puissance"] > 0]
    images = np.flatnonzero(commande["declenchement"].to_numpy() > 0)
    r, t = reglages(plot)
    vitesse = p.groupby("type").apply(lambda g: g["longueur_mm"].sum() / ((g["fin"] - g["debut"]).sum() * PAS_S),
                                      include_groups=False)
    return {
        "plot": plot, "r_mm": r, "t_ms_annonce": t,
        "x_centre_mm": round((allume["x"].min() + allume["x"].max()) / 2, 2),
        "y_centre_mm": round((allume["y"].min() + allume["y"].max()) / 2, 2),
        "puissance_moyenne_w": round(allume["puissance"].mean(), 2),
        "puissance_min_w": allume["puissance"].min(), "puissance_max_w": allume["puissance"].max(),
        "puissance_ecart_type_w": round(allume["puissance"].std(ddof=0), 2),
        "vitesse_contour_mm_s": round(vitesse["contour"], 1),
        "vitesse_remplissage_mm_s": round(vitesse["remplissage"], 1),
        "passages_contour": int((p["type"] == "contour").sum()),
        "passages_remplissage": int((p["type"] == "remplissage").sum()),
        "arret_min_ms": round((p["debut"].iloc[1:].to_numpy() - p["fin"].iloc[:-1].to_numpy()).min() * PAS_S * 1e3, 2),
        "images": len(images),
        "ecart_entre_lignes_w": round(ecart_entre_lignes(commande, p), 2),
    }


def main() -> None:
    with zipfile.ZipFile(ARCHIVE) as archive:
        commandes = {plot: lire_commande(archive, plot) for plot in range(1, 56)}
    table = pd.DataFrame([resumer(plot, c) for plot, c in commandes.items()])

    # Même trajet partout ? On compare chaque plot au premier, une fois ramenés à la même origine.
    trajets = {n: c[["x", "y"]].to_numpy() - c[["x", "y"]].to_numpy()[0] for n, c in commandes.items()}
    ecart_trajet = max(np.abs(t - trajets[1]).max() for t in trajets.values())
    declenche = np.flatnonzero(commandes[1]["declenchement"].to_numpy() > 0)

    reference = table["puissance_ecart_type_w"] == 0
    adaptes = table[~reference]
    resume = {
        "plots": len(table),
        "plots_reference": table.loc[reference, "plot"].tolist(),
        "colonnes_x_des_references_mm": sorted(table.loc[reference, "x_centre_mm"].unique().tolist()),
        "puissance_reference_w": float(table.loc[reference, "puissance_moyenne_w"].iloc[0]),
        "plots_adaptes": len(adaptes),
        "puissance_adaptee_w": [float(adaptes["puissance_min_w"].min()), float(adaptes["puissance_max_w"].max())],
        "puissance_moyenne_adaptes_w": [float(adaptes["puissance_moyenne_w"].min()), float(adaptes["puissance_moyenne_w"].max())],
        "vitesse_contour_mm_s": sorted(table["vitesse_contour_mm_s"].unique().tolist()),
        "vitesse_remplissage_mm_s": sorted(table["vitesse_remplissage_mm_s"].unique().tolist()),
        "ecart_max_entre_trajets_mm": round(float(ecart_trajet), 4),
        "arret_min_entre_passages_ms": float(table["arret_min_ms"].min()),
        "images_par_plot": sorted(table["images"].unique().tolist()),
        "images_total": int(table["images"].sum()),
        "images_par_seconde": round(1 / (float(np.median(np.diff(declenche))) * PAS_S)),
        "ecart_entre_lignes_w_par_t_annonce": {
            str(t): [float(g.min()), float(g.max())]
            for t, g in adaptes[adaptes["r_mm"] >= 0.19].groupby("t_ms_annonce")["ecart_entre_lignes_w"]},
    }
    RESULTATS.mkdir(parents=True, exist_ok=True)
    table.to_csv(RESULTATS / "02_plots.csv", index=False, lineterminator="\n")
    (RESULTATS / "02_commandes.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resume, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
