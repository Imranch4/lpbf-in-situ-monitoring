"""Compare la durée de tracé d'une couche au volume d'images qu'elle produit.

Usage : python src/mesurer_cadence.py   (environ 20 secondes)

La durée vient du fichier de commande XYPT : une ligne toutes les 10 µs. Elle ne compte
pas l'étalement de la poudre, qui n'est pas dans ces fichiers.
"""
import json
import subprocess
import zipfile
from pathlib import Path

from lpbf_monitoring.io import RACINE, trouver_couches, trouver_unzip
from lpbf_monitoring.signal import PAS_S

SORTIE = RACINE / "docs" / "resultats" / "11_cadence.json"


def compter_lignes(archive: Path, nom: str) -> int:
    with subprocess.Popen([trouver_unzip(), "-p", str(archive), nom], stdout=subprocess.PIPE) as p:
        total = sum(bloc.count(b"\n") for bloc in iter(lambda: p.stdout.read(1 << 20), b""))
    if p.returncode:
        raise ValueError(f"{nom} est illisible dans {archive.name}")
    return total


def resumer(valeurs: list[float], decimales: int) -> dict:
    return {"min": round(min(valeurs), decimales), "moyenne": round(sum(valeurs) / len(valeurs), decimales),
            "max": round(max(valeurs), decimales)}


def main() -> None:
    couches = trouver_couches(RACINE / "data" / "raw" / "partie_b")
    couches = {n: f for n, f in couches.items() if "commande" in f and "images" in f}
    durees = [compter_lignes(f["commande"].archive, f["commande"].nom) * PAS_S for f in couches.values()]
    archive = next(iter(couches.values()))["images"].archive
    with zipfile.ZipFile(archive) as z:
        images = [z.getinfo(f["images"].nom).file_size / 1e9 for f in couches.values()]
    mesures = [f.stat().st_size / 1e6 for f in sorted((RACINE / "data" / "processed" / "partie_b").glob("L0*.parquet"))]
    resultat = {"couches": len(couches), "duree_trace_s": resumer(durees, 1), "images_go": resumer(images, 2),
                "mesures_mo": resumer(mesures, 1)}
    SORTIE.write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resultat, ensure_ascii=False))


if __name__ == "__main__":
    main()
