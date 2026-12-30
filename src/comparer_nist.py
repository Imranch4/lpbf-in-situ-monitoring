"""Partie A : compare nos mesures du bain à celles du NIST et résume chaque plot.

Usage : python src/comparer_nist.py   (après src/mesurer_bain.py)
Écrit docs/resultats/05_plots.csv et docs/resultats/05_accord_nist.json.
"""
import io
import json
import zipfile

import numpy as np
import pandas as pd

from lpbf_monitoring.io import charger
from mesurer_bain import IMAGES, a_garder
from verifier_commandes import ARCHIVE, RESULTATS, reglages

MESURES_NIST = ARCHIVE.parent / "RHF_Analysis_Results.zip"
# Colonnes 5 à 8 du fichier du NIST. Sa notice annonce des pixels, mais ce sont des mm² et des mm.
COLONNES = {4: "surface_px", 5: "longueur_px", 6: "largeur_px", 7: "intensite"}


def lire_nist(archive: zipfile.ZipFile, plot: int, pixel_um: float) -> pd.DataFrame:
    contenu = archive.read(f"DAQ_RHF_P{plot:02d}_layer0001_T80_XYPVALWI.csv")
    table = pd.read_csv(io.BytesIO(contenu), header=None, usecols=list(COLONNES)).rename(columns=COLONNES)
    pixel_mm = pixel_um / 1000
    table["surface_px"] /= pixel_mm**2
    table[["longueur_px", "largeur_px"]] /= pixel_mm
    return table


def accord(nous: pd.Series, eux: pd.Series) -> dict:
    """Écart médian en % et corrélation, image par image."""
    return {"ecart_median_pct": float((100 * (nous - eux).abs() / eux).median()),
            "correlation": float(np.corrcoef(nous, eux)[0, 1])}


def resumer_plot(plot: int, bain: pd.DataFrame, nist: pd.DataFrame, pixel_um: float) -> dict:
    r, t = reglages(plot)
    surface = bain["surface_px"]
    ligne = {"plot": plot, "r_mm": r, "t_ms_annonce": t, "images": len(bain),
             "puissance_moyenne_w": bain["puissance_w"].mean(),
             "surface_moyenne_px": surface.mean(), "surface_moyenne_um2": surface.mean() * pixel_um**2,
             "surface_ecart_type_px": surface.std(), "surface_dispersion_pct": 100 * surface.std() / surface.mean(),
             "longueur_moyenne_um": bain["longueur_px"].mean() * pixel_um,
             "largeur_moyenne_um": bain["largeur_px"].mean() * pixel_um,
             "intensite_moyenne": bain["intensite"].mean(),
             "pixels_satures_pct": 100 * bain["pixels_satures"].sum() / surface.sum(),
             "images_plusieurs_taches": int((bain["taches"] > 1).sum())}
    for nom in COLONNES.values():
        for cle, valeur in accord(bain[nom], nist[nom]).items():
            ligne[f"nist_{nom.removesuffix('_px')}_{cle}"] = valeur
    return ligne


def main() -> None:
    regles = charger()["bain"]
    images = pd.read_parquet(IMAGES)
    garde = a_garder(images, regles["images_ignorees_au_debut"])
    lignes = []
    with zipfile.ZipFile(MESURES_NIST) as archive:
        for plot, bain in images.groupby("plot"):
            nist = lire_nist(archive, plot, regles["pixel_um"]).set_axis(bain.index)
            lignes.append(resumer_plot(plot, bain[garde.loc[bain.index]], nist[garde.loc[bain.index]], regles["pixel_um"]))
    table = pd.DataFrame(lignes)

    ecarts, correlations = table["nist_surface_ecart_median_pct"], table["nist_surface_correlation"]
    limites = regles["accord_nist"]
    premieres = images[images["rang"] < regles["images_ignorees_au_debut"]]
    par_rang = images[garde].groupby("rang")
    gardees = images[garde]
    resume = {
        "images_mesurees": len(images), "images_gardees": len(gardees),
        "images_gardees_par_plot": sorted(table["images"].unique().tolist()),
        "images_gardees_sans_bain": int((gardees["surface_px"] == 0).sum()),
        "premieres_images": len(premieres), "premieres_images_noires": int((premieres["surface_px"] == 0).sum()),
        "images_plusieurs_taches_pct": round(100 * float((gardees["taches"] > 1).mean()), 1),
        "pixels_satures_pct": round(100 * float(gardees["pixels_satures"].sum() / gardees["surface_px"].sum()), 1),
        "accord_surface_atteint": bool((ecarts <= limites["ecart_median_max_pct"]).all()
                                       and (correlations >= limites["correlation_min"]).all()),
        "accord": {nom: {"ecart_median_pct_pire_plot": round(float(table[f"nist_{nom}_ecart_median_pct"].max()), 2),
                         "correlation_pire_plot": round(float(table[f"nist_{nom}_correlation"].min()), 4),
                         "correlation_mediane": round(float(table[f"nist_{nom}_correlation"].median()), 4)}
                   for nom in ("surface", "longueur", "largeur", "intensite")},
        "surface_mediane_px_selon_rang": par_rang["surface_px"].median().head(40).round(1).tolist(),
        "puissance_mesuree_mediane_w_selon_rang": par_rang["puissance_mesuree_w"].median().head(8).round(1).tolist(),
        "puissance_commandee_mediane_w_selon_rang": par_rang["puissance_w"].median().head(8).round(1).tolist(),
    }
    table.round(4).to_csv(RESULTATS / "05_plots.csv", index=False, lineterminator="\n")
    (RESULTATS / "05_accord_nist.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resume, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
