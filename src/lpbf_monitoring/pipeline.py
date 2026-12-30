"""Enchaîne toute l'analyse : préparer les couches, comparer les zones, écrire le rapport."""
from pathlib import Path

import numpy as np
import pandas as pd

from . import report
from .features import mettre_en_zones, par_piece
from .io import trouver_couches, trouver_unzip
from .prepare import preparer_couches
from .stats import SURPLOMBS, assez_d_images, carte_de_controle, comparer_tout

COLONNES = ["couche", "ligne", "piece", "type", "rang", "x_mm", "y_mm", "couches_dessous", "surface_px", "intensite",
            "longueur_px", "largeur_px"]


def colonnes_a_lire(regles: dict) -> list[str]:
    return [*COLONNES, *(f"surface_px_{seuil}" for seuil in regles["bain"]["seuils_de_controle"])]


def lire(dossier: Path, couches: list[int], colonnes: list[str]) -> pd.DataFrame:
    """Images de remplissage des couches demandées."""
    morceaux = [pd.read_parquet(dossier / f"L{c:04d}.parquet", columns=colonnes) for c in couches]
    table = pd.concat(morceaux, ignore_index=True)
    return table[table["type"] == "remplissage"].reset_index(drop=True)


def etudier(table: pd.DataFrame, regles: dict) -> dict:
    """Compare chaque surplomb à sa paroi témoin, refait le calcul avec chaque contrôle, puis trace la carte de contrôle.

    Les tests portent sur les couches du sens principal. La zone est élargie s'il y a trop peu d'images,
    sans regarder le bain. Un surplomb qui n'a jamais assez d'images n'est pas testé.
    """
    b, bain = regles["partie_b"], regles["bain"]
    if b["sens_principal"] not in ("impair", "pair"):
        raise ValueError(f"réglage partie_b.sens_principal : « {b['sens_principal']} », il faut « impair » ou « pair »")
    impair = b["sens_principal"] == "impair"
    principal = (table["couche"] % 2 == int(impair)).to_numpy()
    minimum, temoin = b["images_min_par_zone"], b["couches_metal_min_temoin"]
    zones = {n: mettre_en_zones(table, n, temoin) for n in [b["couches_metal_max_surplomb"], *b["controles_couches_metal"]]}
    largeurs = {}
    for n, z in zones.items():
        for surplomb in assez_d_images(par_piece(table[principal], z[principal]), minimum):
            largeurs.setdefault(surplomb, n)
    zone = np.where(zones[b["couches_metal_max_surplomb"]] == "massif", "massif", "").astype(object)
    for surplomb, n in largeurs.items():
        ici = np.isin(zones[n], [surplomb, SURPLOMBS[surplomb]])
        zone[ici] = zones[n][ici]

    def refaire(garder: np.ndarray, z: np.ndarray, surface: str = "surface_px") -> dict:
        v = par_piece(table[garder], z[garder], surface)
        assez = assez_d_images(v, minimum)
        return comparer_tout(v[v.index.get_level_values(1).isin([x for s in assez for x in (s, SURPLOMBS[s])])], regles)

    tard = principal & (table["rang"] >= bain["images_ignorees_controle"]).to_numpy()
    controles = {"couches_paires" if impair else "couches_impaires": refaire(~principal, zone),
                 f"sans_{bain['images_ignorees_controle']}_premieres_images": refaire(tard, zone),
                 **{f"seuil_gris_{x}": refaire(principal, zone, f"surface_px_{x}") for x in bain["seuils_de_controle"]},
                 **{f"zone_{n}_couches": refaire(principal, zones[n]) for n in b["controles_couches_metal"]}}
    valeurs = par_piece(table[principal], zone[principal])
    return {"couches": sorted(table.loc[principal, "couche"].unique().tolist()), "principal": principal, "zone": zone,
            "largeurs": largeurs, "valeurs": valeurs, "tests": comparer_tout(valeurs, regles), "controles": controles,
            "carte": carte_de_controle(table, zone, b["carte_de_controle_k"])}


def analyser(build: Path, sortie: Path, regles: dict, couches: list[int] | None = None, processus: int = 2, dire=print) -> Path:
    """Analyse complète d'un dossier de fabrication. Renvoie le chemin du rapport."""
    if not Path(build).is_dir():
        raise ValueError(f"dossier introuvable : {build}")
    trouver_unzip()  # mieux vaut le savoir avant de commencer
    trouvees = trouver_couches(build)
    completes = {c: f for c, f in trouvees.items() if len(f) == 3}
    if not completes:
        raise ValueError(f"{build} : aucune couche avec ses trois fichiers (XYPT, DAQ et images TIF, dans leurs archives .zip)")
    if absentes := sorted(set(couches or []) - set(completes)):
        raise ValueError(f"couches absentes ou incomplètes : {report.plages(absentes)}. Couches complètes : {report.plages(completes)}")
    if incompletes := sorted(set(trouvees) - set(completes)):
        dire(f"Couches ignorées, car il leur manque un fichier : {report.plages(incompletes)}")
    choisies = {c: completes[c] for c in sorted(set(couches or completes))}
    dire(f"Couches à analyser : {report.plages(choisies)}")

    limite, controles = regles["partie_b"]["images_perdues_max_par_couche"], []
    for c in preparer_couches(choisies, sortie / "couches", regles, processus):
        reprise = c.pop("reprise", False)
        c["ecartee"] = c.pop("erreur", "") or (f"{c['images_perdues']} images perdues, limite {limite}" if c["images_perdues"] > limite else "")
        controles.append(c)
        etat = f"écartée, {c['ecartee']}" if c["ecartee"] else f"{c['images']} images, {c['images_perdues']} perdues"
        dire(f"  couche {c['couche']} : {etat}{' (déjà prête)' if reprise else ''}")
    controles = pd.DataFrame(controles)
    gardees = controles.loc[controles["ecartee"] == "", "couche"].tolist()
    if not gardees:
        raise ValueError(f"aucune couche utilisable. Première raison : {controles['ecartee'].iloc[0]}")

    table = lire(sortie / "couches", gardees, [*colonnes_a_lire(regles), "surface_px_filtree"])
    return report.ecrire(sortie, Path(build).resolve().name, table, etudier(table, regles), controles, regles)
