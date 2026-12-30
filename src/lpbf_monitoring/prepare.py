"""Prépare les couches une par une : lire, mesurer le bain, placer chaque image, filtrer, enregistrer.

Ce module est chargé par chaque processus : il n'importe ni les figures ni les tests statistiques, longs à charger.
"""
import hashlib
import json
import tempfile
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__
from .features import mesurer_pile, situer
from .geometry import LARGEUR_MM, LONGUEUR_MM, metal
from .io import Fichier, extraire, lire_mesures, lire_xypt, ouvrir_pile
from .signal import CADENCE_HZ, aligner_images, filtrer, lignes_et_pieces, retards

# Réglages utilisés seulement après la préparation : les changer n'oblige pas à relire les images.
APRES_LA_PREPARATION = {"couches", "sens_principal", "couches_metal_max_surplomb", "controles_couches_metal", "images_min_par_zone",
                        "seuil_surface_pct", "seuil_intensite_pct", "seuil_dispersion_pct", "carte_de_controle_k", "accord_nist"}
MARGE_FORME_MM = 0.02    # écart accepté entre le bout d'une ligne et la forme attendue
ECART_RETARD_MAX = 5     # en points de 10 µs, soit 40 µm sur la pièce


def controler_forme(couche: int, lignes: pd.DataFrame, coins: pd.DataFrame) -> None:
    """Refuse une couche qui n'a pas la forme X16 ou le sens de lignes attendus : ses zones seraient fausses."""
    r = lignes[lignes["type"] == "remplissage"]
    selon_y = np.abs(r["y1"] - r["y0"]) > np.abs(r["x1"] - r["x0"])
    if selon_y.mean() != couche % 2:
        raise ValueError("les lignes ne suivent pas le sens attendu (selon y si la couche est impaire, selon x sinon)")
    for part in (0, 0.5, 1):
        x, y = ((1 - part) * r[f"{axe}0"] + part * r[f"{axe}1"] - coins[f"{axe}_mm"].reindex(r["piece"]).to_numpy() for axe in "xy")
        dans = metal(x, y, couche, MARGE_FORME_MM) & x.between(-MARGE_FORME_MM, LONGUEUR_MM + MARGE_FORME_MM) & y.between(-MARGE_FORME_MM, LARGEUR_MM + MARGE_FORME_MM)
        if not dans.all():
            raise ValueError(f"{(~dans).sum()} lignes sortent de la forme attendue (pièce Overhang X16)")


def preparer_couche(couche: int, fichiers: dict[str, Fichier], sortie: Path, regles: dict) -> dict:
    """Mesure le bain sur toutes les images d'une couche, écrit un fichier Parquet et renvoie le contrôle de l'alignement.

    Une couche décompressée pèse 1,2 Go : elle est supprimée dès qu'elle est lue.
    """
    b = regles["partie_b"]
    with tempfile.TemporaryDirectory(dir=sortie) as dossier:
        commande = lire_xypt(extraire(*fichiers["commande"][:2], Path(dossier)))
        lignes, coins = lignes_et_pieces(commande)
        controler_forme(couche, lignes, coins)
        mesures = lire_mesures(extraire(*fichiers["mesures"][:2], Path(dossier)))
        delais = retards(commande, mesures, lignes[lignes["type"] == "remplissage"])
        if abs(delais["retard_miroirs"] - b["retard_miroirs_points"]) > ECART_RETARD_MAX:
            raise ValueError(f"retard des miroirs : {delais['retard_miroirs']} points mesurés, {b['retard_miroirs_points']} dans les réglages")
        pile = ouvrir_pile(extraire(*fichiers["images"][:2], Path(dossier)))
        bain = mesurer_pile(pile, regles["bain"])
        del pile  # Windows refuse de supprimer un fichier encore ouvert
    table = situer(commande, mesures, lignes, coins, couche, b)
    premieres = np.flatnonzero(table["rang"].to_numpy() == 0)
    # « Noire » : une petite goutte brillante peut passer dans l'image avant que le bain n'existe.
    noires = bain["surface_px"].to_numpy() <= b["surface_max_image_noire_px"]
    numero = aligner_images(noires, premieres, len(table), b["images_perdues_max_par_couche"])
    connue = numero >= 0
    table = pd.concat([table[connue].reset_index(drop=True), bain.iloc[numero[connue]].reset_index(drop=True)], axis=1)
    noire, premiere = noires[numero[connue]], table["rang"] == 0
    controle = {"couche": couche, "declenchements": len(connue), "images": len(bain), "images_perdues": len(connue) - len(bain),
                "declenchements_ecartes": int((~connue).sum()), "lignes": len(lignes),
                "premieres_images_noires": int((noire & premiere).sum()),
                "premieres_images_avec_goutte": int((premiere & (table["surface_px"] > 0)).sum()),
                "autres_images_noires": int((noire & ~premiere).sum()), **delais}
    table = table[table["rang"] >= regles["bain"]["images_ignorees_au_debut"]].reset_index(drop=True)
    for nom in ("surface_px", "intensite"):
        table[nom + "_filtree"] = filtrer(table[nom].to_numpy(), table["ligne"].to_numpy(), CADENCE_HZ, b["filtre"])
    reels = table.select_dtypes("float").columns
    table[reels] = table[reels].astype("float32")
    table.to_parquet(sortie / f"L{couche:04d}.parquet", index=False)
    return controle


def empreinte(fichiers: dict[str, Fichier], regles: dict) -> str:
    """Change dès qu'un fichier source ou un réglage de la préparation change."""
    utiles = {partie: {n: v for n, v in regles[partie].items() if n not in APRES_LA_PREPARATION} for partie in ("bain", "partie_b")}
    contenu = json.dumps([__version__, utiles, {genre: f.crc for genre, f in fichiers.items()}], sort_keys=True)
    return hashlib.sha256(contenu.encode()).hexdigest()


def reprendre(couche: int, fichiers: dict[str, Fichier], sortie: Path, regles: dict) -> dict | None:
    """Contrôle d'une couche déjà préparée avec les mêmes fichiers et les mêmes réglages, sinon rien."""
    fiche = sortie / f"L{couche:04d}.json"
    if not fiche.exists() or not fiche.with_suffix(".parquet").exists():
        return None
    ancienne = json.loads(fiche.read_text(encoding="utf-8"))
    return ancienne["controle"] | {"reprise": True} if ancienne["empreinte"] == empreinte(fichiers, regles) else None


def essayer(couche: int, fichiers: dict[str, Fichier], sortie: Path, regles: dict) -> dict:
    """Prépare une couche. Si elle est inutilisable, renvoie la raison : elle n'arrête pas les autres."""
    fiche = sortie / f"L{couche:04d}.json"
    fiche.unlink(missing_ok=True)
    try:
        controle = preparer_couche(couche, fichiers, sortie, regles)
    except Exception as erreur:  # la raison est écrite dans couches.csv et dans le rapport
        return {"couche": couche, "erreur": str(erreur) or type(erreur).__name__}
    # Écrite en dernier : si le programme est coupé avant, la couche sera refaite.
    fiche.write_text(json.dumps({"empreinte": empreinte(fichiers, regles), "controle": controle}, indent=2), encoding="utf-8")
    return controle


def preparer_couches(couches: dict[int, dict[str, Fichier]], sortie: Path, regles: dict, processus: int) -> Iterator[dict]:
    """Prépare plusieurs couches à la fois. Compter 0,8 Go de mémoire et 1,8 Go de disque par processus."""
    sortie.mkdir(parents=True, exist_ok=True)
    pretes = {c: r for c, f in couches.items() if (r := reprendre(c, f, sortie, regles))}
    a_faire = [(c, f, sortie, regles) for c, f in couches.items() if c not in pretes]
    if processus == 1 or len(a_faire) < 2:  # démarrer d'autres processus prend quelques secondes : inutile ici
        faites = (essayer(*x) for x in a_faire)
        yield from (pretes.get(c) or next(faites) for c in couches)
        return
    with ProcessPoolExecutor(max_workers=processus) as equipe:
        faites = equipe.map(essayer, *zip(*a_faire))
        yield from (pretes.get(c) or next(faites) for c in couches)
