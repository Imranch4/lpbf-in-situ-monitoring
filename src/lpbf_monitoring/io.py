"""Lit les fichiers d'une fabrication : réglages, commandes du laser, mesures de la machine, images du bain.

Les archives du NIST sont en partie compressées en Deflate64, que Python ne lit pas. On utilise unzip,
installé avec Git.
"""
import re
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path, PurePosixPath
from typing import NamedTuple

import numpy as np
import pandas as pd
import yaml

RACINE = Path(__file__).resolve().parents[2]
REGLES = RACINE / "config" / "regles.yaml"
LIGNES_PAR_MORCEAU = 200_000

# Une couche = trois fichiers, reconnus à leur nom dans les archives du NIST.
NOMS = {"commande": r"XYPT_L(\d{4})\.csv", "mesures": r"DAQ_(\d{4})\.txt", "images": r"MPMcamera_L(\d{4})\.tif"}


# --- Réglages ---

def fusionner(regles: dict, changements: dict, chemin: str = "") -> dict:
    """Remplace seulement les réglages donnés. Un nom inconnu est une erreur : c'est sans doute une faute de frappe."""
    if not isinstance(changements, dict):
        raise ValueError(f"réglages : « {chemin.rstrip('.') or 'fichier'} » doit contenir des noms et des valeurs")
    resultat = dict(regles)
    for nom, valeur in changements.items():
        if nom not in regles:
            raise ValueError(f"réglage inconnu : {chemin}{nom}")
        ancienne = regles[nom]
        if isinstance(ancienne, dict):
            valeur = fusionner(ancienne, valeur, f"{chemin}{nom}.")
        elif isinstance(ancienne, (int, float)) and (isinstance(valeur, bool) or not isinstance(valeur, (int, float))):
            raise ValueError(f"réglage {chemin}{nom} : il faut un nombre, pas « {valeur} »")
        elif isinstance(ancienne, (list, str)) and type(valeur) is not type(ancienne):
            raise ValueError(f"réglage {chemin}{nom} : « {valeur} » n'a pas la bonne forme, exemple : {ancienne}")
        resultat[nom] = valeur
    return resultat


def charger(changements: Path | None = None) -> dict:
    """Règles du projet, avec au besoin un second fichier YAML qui ne contient que les réglages à changer."""
    regles = yaml.safe_load(REGLES.read_text(encoding="utf-8"))
    if changements is None:
        return regles
    try:
        contenu = yaml.safe_load(Path(changements).read_text(encoding="utf-8"))
    except yaml.YAMLError as erreur:
        raise ValueError(f"{changements} : fichier YAML mal écrit. {erreur}") from erreur
    return fusionner(regles, contenu or {})


# --- Archives ---

class Fichier(NamedTuple):
    """Un fichier rangé dans une archive. crc : somme de contrôle, qui change si le contenu change."""
    archive: Path
    nom: str
    crc: int


def trouver_couches(build: Path) -> dict[int, dict[str, Fichier]]:
    """Cherche dans les archives .zip du dossier les fichiers de chaque couche."""
    couches = {}
    for archive in sorted(Path(build).glob("*.zip")):
        try:
            with zipfile.ZipFile(archive) as z:
                contenu = z.infolist()
        except zipfile.BadZipFile as erreur:
            raise ValueError(f"{archive.name} : archive illisible, retéléchargez-la") from erreur
        for info in contenu:
            for genre, motif in NOMS.items():
                if trouve := re.fullmatch(motif, PurePosixPath(info.filename).name):
                    couches.setdefault(int(trouve[1]), {})[genre] = Fichier(archive, info.filename, info.CRC)
    return dict(sorted(couches.items()))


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
    destination = dossier / PurePosixPath(nom).name
    petite = isoler(archive, nom, dossier)
    with destination.open("wb") as f:
        # unzip contrôle la somme CRC : il s'arrête en erreur si un seul octet est faux.
        resultat = subprocess.run([trouver_unzip(), "-p", str(petite)], stdout=f, stderr=subprocess.DEVNULL)
    petite.unlink()
    if resultat.returncode:
        raise ValueError(f"{nom} est abîmé dans {archive.name} : retéléchargez l'archive")
    return destination


# --- Contenu des fichiers ---

def lire_tableau(source, colonnes: list[str], **options) -> pd.DataFrame:
    """Fichier texte sans noms de colonnes, lu par morceaux : lu d'un coup, il demande plus de 1 Go de mémoire."""
    morceaux = pd.read_csv(source, header=None, names=colonnes, dtype=np.float64, chunksize=LIGNES_PAR_MORCEAU, **options)
    return pd.concat(morceaux, ignore_index=True)


def lire_xypt(source) -> pd.DataFrame:
    """Commande du laser, toutes les 10 µs. source : un chemin ou un fichier déjà ouvert."""
    return lire_tableau(source, ["x", "y", "puissance", "declenchement"])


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
    return lire_tableau(fichier, ["x", "y", "lentille", "puissance"], sep="\t", skiprows=29)


def lire_video(fichier: Path) -> np.ndarray:
    """Renvoie toutes les images d'un AVI non compressé : tableau (images, lignes, colonnes), 0 à 255.

    Un AVI est une suite de blocs : 4 lettres (le type), la taille, puis le contenu.
    """
    octets = np.fromfile(fichier, dtype=np.uint8)
    brut = octets.tobytes()[:200_000]  # les en-têtes sont au début
    format_image = brut.index(b"strf") + 8
    _, largeur, hauteur, _, bits, compression = struct.unpack("<IiiHHI", brut[format_image:format_image + 20])
    if bits != 24 or compression != 0:
        raise ValueError(f"{fichier.name} : format inattendu ({bits} bits, compression {compression})")
    nombre = struct.unpack("<I", brut[brut.index(b"avih") + 24:brut.index(b"avih") + 28])[0]
    debut = brut.index(b"movi") + 4
    ligne = (largeur * 3 + 3) // 4 * 4  # chaque ligne est complétée à un multiple de 4 octets
    bloc = 8 + ligne * hauteur
    if octets.size < debut + nombre * bloc:
        raise ValueError(f"{fichier.name} : fichier incomplet")
    blocs = octets[debut:debut + nombre * bloc].reshape(nombre, bloc)
    if not (blocs[:, :4] == np.frombuffer(b"00db", dtype=np.uint8)).all():
        raise ValueError(f"{fichier.name} : les images ne se suivent pas")
    couleurs = blocs[:, 8:].reshape(nombre, hauteur, ligne)[:, :, :largeur * 3].reshape(nombre, hauteur, largeur, 3)
    if not ((couleurs[..., 0] == couleurs[..., 1]).all() and (couleurs[..., 0] == couleurs[..., 2]).all()):
        raise ValueError(f"{fichier.name} : les images ne sont pas en niveaux de gris")
    return couleurs[:, ::-1, :, 0].copy()  # dans un AVI, la première ligne enregistrée est celle du bas
