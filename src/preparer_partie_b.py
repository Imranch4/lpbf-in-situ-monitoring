"""Partie B : mesure le bain sur 2,1 millions d'images et place chaque image dans sa pièce.

Usage : python src/preparer_partie_b.py
Écrit data/processed/partie_b/L0201.parquet à L0225.parquet (non publiés, on les recalcule)
et docs/resultats/07_alignement.csv : le contrôle de chaque couche.

Les archives du NIST sont compressées en Deflate64, que Python ne lit pas. On utilise unzip,
installé avec Git. Une couche décompressée pèse 1,2 Go : on la supprime dès qu'elle est lue.
"""
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from bain import mesurer
from pieces import couches_dessous
from regles import charger
from signaux import aligner_images, filtrer
from verifier_commandes import PAS_S, RACINE, RESULTATS
from verifier_partie_b import DOSSIER, lignes_et_pieces, lire_xypt

IMAGES_ZIP, MESURES_ZIP = DOSSIER / "MPMcameraTIF_L201-225.zip", DOSSIER / "DAQ_L201-L250.zip"
SORTIE = RACINE / "data" / "processed" / "partie_b"
LOT = 4000  # images lues à la fois : 58 Mo
CADENCE_HZ = 10_000


def trouver_unzip() -> str:
    """unzip est dans le dossier de Git, qui n'est pas toujours visible depuis PowerShell."""
    if trouve := shutil.which("unzip"):
        return trouve
    if git := shutil.which("git"):
        for dossier in Path(git).resolve().parents:
            if (dossier / "usr" / "bin" / "unzip.exe").exists():
                return str(dossier / "usr" / "bin" / "unzip.exe")
    raise FileNotFoundError("unzip est introuvable : installez Git pour Windows, ou unzip")


def isoler(archive: Path, nom: str, dossier: Path) -> Path:
    """Copie un seul fichier, encore compressé, dans une petite archive.

    unzip 6.0 lit mal les archives de plus de 4 Go : on ne lui donne donc que ce morceau.
    """
    with zipfile.ZipFile(archive) as z:
        info = z.getinfo(nom)
    petite, nom_brut = dossier / "un_seul.zip", nom.encode()
    commun = struct.pack("<HHHHIIIHH", 0, info.compress_type, 0, 0x21, info.CRC, info.compress_size, info.file_size, len(nom_brut), 0)
    with archive.open("rb") as entree, petite.open("wb") as sortie:
        entree.seek(info.header_offset + 26)
        entree.seek(sum(struct.unpack("<HH", entree.read(4))), 1)  # saute le nom et les options
        sortie.write(b"PK\x03\x04" + struct.pack("<H", 45) + commun + nom_brut)
        reste = info.compress_size
        while reste:
            morceau = entree.read(min(1 << 22, reste))
            if not morceau:
                raise ValueError(f"{archive.name} : fichier incomplet")
            sortie.write(morceau)
            reste -= len(morceau)
        table = sortie.tell()
        sortie.write(b"PK\x01\x02" + struct.pack("<HH", 45, 45) + commun + struct.pack("<HHHII", 0, 0, 0, 0, 0) + nom_brut)
        sortie.write(b"PK\x05\x06" + struct.pack("<HHHHIIH", 0, 0, 1, 1, sortie.tell() - table, table, 0))
    return petite


def extraire(archive: Path, nom: str, dossier: Path) -> Path:
    destination = dossier / nom
    petite = isoler(archive, nom, dossier)
    with destination.open("wb") as f:
        # unzip contrôle la somme CRC : il s'arrête en erreur si un seul octet est faux.
        subprocess.run([trouver_unzip(), "-p", str(petite)], stdout=f, check=True)
    petite.unlink()
    return destination


def ouvrir_pile(fichier: Path) -> np.ndarray:
    """Pile d'images TIFF d'ImageJ : les images se suivent sans rien entre elles. Lecture à la demande."""
    with fichier.open("rb") as f:
        ordre = {b"II": "<", b"MM": ">"}[f.read(2)]
        f.seek(4)
        f.seek(struct.unpack(ordre + "I", f.read(4))[0])
        champs = {}
        for _ in range(struct.unpack(ordre + "H", f.read(2))[0]):
            brut = f.read(12)
            numero, genre, nombre = struct.unpack(ordre + "HHI", brut[:8])
            court = genre == 3 and nombre == 1
            champs[numero] = (nombre, struct.unpack(ordre + ("H" if court else "I"), brut[8:10] if court else brut[8:])[0])
        taille, place = champs[270]
        f.seek(place)
        images = int(re.search(rb"images=(\d+)", f.read(taille)).group(1))
    bits = champs[258][1]
    if bits not in (8, 16) or champs.get(259, (1, 1))[1] != 1:  # 259 : compression, 1 = aucune
        raise ValueError(f"{fichier.name} : image compressée, ou ni en 8 ni en 16 bits")
    largeur, hauteur, debut = champs[256][1], champs[257][1], champs[273][1]
    if fichier.stat().st_size < debut + images * hauteur * largeur * bits // 8:
        raise ValueError(f"{fichier.name} : fichier incomplet")
    return np.memmap(fichier, dtype=f"{ordre}u{bits // 8}", mode="r", offset=debut, shape=(images, hauteur, largeur))


def lire_mesures(fichier: Path) -> pd.DataFrame:
    """Positions et puissance mesurées, toutes les 10 µs."""
    return pd.read_csv(fichier, sep="\t", skiprows=29, header=None, names=["x", "y", "lentille", "puissance"])


def mesurer_pile(pile: np.ndarray, regles: dict) -> pd.DataFrame:
    morceaux = []
    for debut in range(0, len(pile), LOT):
        images = np.asarray(pile[debut:debut + LOT])
        mesures = mesurer(images, regles["seuil_gris"])
        for seuil in regles["seuils_de_controle"]:
            mesures[f"surface_px_{seuil}"] = (images > seuil).sum((1, 2))
        morceaux.append(pd.DataFrame(mesures))
    return pd.concat(morceaux, ignore_index=True)


def retards(commande: pd.DataFrame, mesures: pd.DataFrame, lignes: pd.DataFrame) -> dict:
    """Retard du laser et des miroirs sur la commande, en points de 10 µs."""
    d, f = lignes["debut"].to_numpy(), lignes["fin"].to_numpy()
    puissance = mesures["puissance"].to_numpy()
    fin_max = len(puissance) - 400
    allumage = np.array([50 + np.argmax(puissance[a + 50:a + 400] > 10) for a in d if a < fin_max])
    # Miroirs : décalage qui donne le plus petit écart de position, une fois enlevé le décalage moyen.
    points = np.concatenate([np.arange(a, b + 1) for a, b in zip(d, f) if b < fin_max])
    axe = "y" if np.abs(lignes["y1"] - lignes["y0"]).sum() > np.abs(lignes["x1"] - lignes["x0"]).sum() else "x"
    voulu, mesure = commande[axe].to_numpy(), mesures[axe].to_numpy()
    pente = np.polyfit(voulu[points], mesure[points + 128], 1)  # la machine réduit les distances d'environ 1 %
    essais = range(110, 146)
    ecarts = [np.std(mesure[points + s] - np.polyval(pente, voulu[points])) for s in essais]
    return {"retard_laser_min": int(allumage.min()), "retard_laser_max": int(allumage.max()),
            "retard_miroirs": int(essais[int(np.argmin(ecarts))]), "ecart_position_um": float(1000 * min(ecarts)),
            "echelle_mesuree": float(pente[0]), "puissance_palier_w": float(np.median(puissance[points + 150]))}


def situer(commande: pd.DataFrame, mesures: pd.DataFrame, lignes: pd.DataFrame, coins: pd.DataFrame,
           couche: int, regles: dict) -> pd.DataFrame:
    """Pour chaque déclenchement : ligne, pièce, position dans la pièce et couches de métal dessous."""
    instants = np.flatnonzero(commande["declenchement"].to_numpy() > 0)
    ligne = np.searchsorted(lignes["debut"].to_numpy(), instants, side="right") - 1
    table = pd.DataFrame({"couche": couche, "ligne": ligne, "piece": lignes["piece"].to_numpy()[ligne],
                          "type": lignes["type"].to_numpy()[ligne]})
    table["rang"] = table.groupby("ligne").cumcount()
    # Quand la caméra prend l'image, les miroirs sont en retard de quelques points sur la commande.
    ici = np.maximum(instants - (regles["retard_miroirs_points"] - regles["retard_camera_points"]), 0)
    for axe in "xy":
        table[f"{axe}_mm"] = commande[axe].to_numpy()[ici] - coins[f"{axe}_mm"].reindex(table["piece"]).to_numpy()
    apres = np.minimum(instants + regles["retard_camera_points"], len(mesures) - 1)
    table["puissance_mesuree_w"] = mesures["puissance"].to_numpy()[apres]
    table["couches_dessous"] = couches_dessous(table["x_mm"].to_numpy(), table["y_mm"].to_numpy(), couche)
    return table


def preparer(couche: int, images_zip: Path = IMAGES_ZIP, mesures_zip: Path = MESURES_ZIP, sortie: Path = SORTIE) -> dict:
    regles = charger()
    b = regles["partie_b"]
    commande = lire_xypt(couche)
    lignes, coins = lignes_et_pieces(commande)
    sortie.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=sortie) as dossier:
        mesures = lire_mesures(extraire(mesures_zip, f"DAQ_{couche:04d}.txt", Path(dossier)))
        pile = ouvrir_pile(extraire(images_zip, f"MPMcamera_L{couche:04d}.tif", Path(dossier)))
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
                "autres_images_noires": int((noire & ~premiere).sum()),
                **retards(commande, mesures, lignes[lignes["type"] == "remplissage"])}
    table = table[table["rang"] >= regles["bain"]["images_ignorees_au_debut"]].reset_index(drop=True)
    for nom in ("surface_px", "intensite"):
        table[nom + "_filtree"] = filtrer(table[nom].to_numpy(), table["ligne"].to_numpy(), CADENCE_HZ, b["filtre"])
    reels = table.select_dtypes("float").columns
    table[reels] = table[reels].astype("float32")
    table.to_parquet(sortie / f"L{couche:04d}.parquet", index=False)
    return controle


def main() -> None:
    debut, fin = charger()["partie_b"]["couches"]
    # Quatre couches à la fois : environ 5 Go de fichiers provisoires et 2 Go de mémoire.
    with ProcessPoolExecutor(max_workers=4) as equipe:
        controles = []
        for c in equipe.map(preparer, range(debut, fin + 1)):
            controles.append(c)
            print(f"couche {c['couche']} : {c['images']} images, {c['images_perdues']} perdues", flush=True)
    pd.DataFrame(controles).round(4).to_csv(RESULTATS / "07_alignement.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
