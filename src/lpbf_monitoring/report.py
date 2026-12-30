"""Écrit les résultats : tableaux CSV, figures et rapport en Markdown."""
from collections.abc import Iterable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessine dans un fichier, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.colors import LinearSegmentedColormap

from . import __version__
from .geometry import CENTRE_MM, DEBUT_SURPLOMB_MM, FIN_CYLINDRE_MM, LARGEUR_MM, LONGUEUR_MM, bord_45, demi_ouverture
from .io import charger
from .stats import FAIBLE, INDICATEURS, NET

ENCRE, GRIS, GRILLE, BLEU, ORANGE, METAL = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230", "#c9d1da"
CARTE_BLEUE = LinearSegmentedColormap.from_list("bleu", ["#eaf3fd", "#84b9f3", "#338ced", "#1b64be", "#0a2a57"])  # clair = petit
NOMS = {"surplomb_45": "Surplomb à 45°", "cylindre": "Haut du cylindre"}
CASE_MM = 0.1
IMAGES_MIN_PAR_CASE = 4


# --- Écriture des nombres et des noms ---

def plages(couches: Iterable[int]) -> str:
    """Liste courte : [201, 202, 203, 207] devient « 201 à 203, 207 »."""
    groupes = []
    for c in sorted(couches):
        if groupes and c == groupes[-1][1] + 1:
            groupes[-1][1] = c
        else:
            groupes.append([c, c])
    return ", ".join(str(a) if a == b else f"{a} à {b}" for a, b in groupes)


def nombre(valeur: float, chiffres: int = 1, signe: bool = False) -> str:
    """Nombre écrit à la française : virgule, vrai signe moins."""
    arrondi = round(float(valeur), chiffres) + 0.0  # + 0.0 : évite d'écrire « −0,0 »
    return f"{arrondi:{'+' if signe and arrondi else ''}.{chiffres}f}".replace(".", ",").replace("-", "−")


def nom_du_controle(cle: str) -> str:
    """« seuil_gris_60 » devient « Seuil de gris 60 »."""
    texte = cle.replace("zone_", "zone_de_").replace("sans_", "sans_les_").replace("seuil_gris", "seuil_de_gris").replace("premieres", "premières")
    return texte.replace("_", " ").capitalize()


def differences(regles: dict, defaut: dict, chemin: str = "") -> list[str]:
    """Réglages qui ne sont pas ceux du cahier des charges."""
    trouvees = []
    for nom, valeur in defaut.items():
        if isinstance(valeur, dict):
            trouvees += differences(regles[nom], valeur, f"{chemin}{nom}.")
        elif regles[nom] != valeur:
            trouvees.append(f"`{chemin}{nom}` : {regles[nom]} au lieu de {valeur}")
    return trouvees


# --- Figures ---

def sobre(ax) -> None:
    for bord in ("top", "right"):
        ax.spines[bord].set_visible(False)
    for bord in ("left", "bottom"):
        ax.spines[bord].set_color("#c2c2c2")
    ax.tick_params(colors=GRIS, length=0, labelsize=9)


def titre(ax, texte: str, taille: float = 12) -> None:
    ax.set_title(texte, loc="left", fontsize=taille, fontweight="bold", color=ENCRE)


def ecarts(tests: dict, controles: dict, seuil: float) -> plt.Figure:
    """Écart de surface entre surplomb et paroi témoin, pour le test prévu et chaque contrôle."""
    analyses = {"Test prévu": tests, **{nom_du_controle(c): r for c, r in controles.items()}}
    bornes = [x for r in analyses.values() for zone in r.values() for x in zone["surface"]["intervalle"]] or [0]
    limite = max(23, -1.08 * min(bornes), 1.5 * max(bornes))  # à droite, il faut la place d'écrire les valeurs
    pas = next((p for p in (10, 20, 50, 100) if limite / p <= 4), 200)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.9), sharey=True, sharex=True, layout="constrained")
    for ax, (zone, nom) in zip(axes, NOMS.items()):
        ax.axvspan(-seuil, seuil, color="#f3f3f3", zorder=0)
        ax.axvline(0, color=GRIS, lw=1)
        for i, resultats in enumerate(analyses.values()):
            if zone not in resultats:
                ax.text(limite * 17 / 23, i, "trop peu d'images", va="center", ha="center", fontsize=9, color=GRIS)
                continue
            x, couleur = resultats[zone]["surface"], BLEU if i else ORANGE
            ax.plot(x["intervalle"], [i, i], color=couleur, lw=2.5, solid_capstyle="round")
            ax.plot(x["ecart_pct"], i, "o", ms=9, color=couleur, mec="white", mew=1.2)
            ax.text(limite * 17 / 23, i, f"{nombre(x['ecart_pct'], signe=True)} %", va="center", fontsize=9, color=ENCRE)
        ax.set(xlim=(-limite, limite), ylim=(len(analyses) - 0.5, -0.5))
        ax.set_yticks(range(len(analyses)), analyses, color=ENCRE)
        reperes = [x for x in range(-10 * pas, 10 * pas, pas) if -limite < x < 0.65 * limite]
        ax.set_xticks(reperes, [nombre(x, 0, signe=True) for x in reperes])
        ax.set_xlabel("écart de surface, surplomb moins témoin (%)", fontsize=10, color=GRIS)
        titre(ax, nom)
        sobre(ax)
    axes[0].text(-seuil + 0.3, len(analyses) - 0.58, f"± {seuil:g} %", fontsize=8, color=GRIS)
    return fig


def carte(table: pd.DataFrame, couche: int) -> np.ndarray:
    """Surface filtrée moyenne par case de 0,1 mm, sur toutes les pièces."""
    t = table[(table["couche"] == couche) & table["surface_px_filtree"].notna()]
    cases = [np.linspace(0, LARGEUR_MM, round(LARGEUR_MM / CASE_MM) + 1), np.linspace(0, LONGUEUR_MM, round(LONGUEUR_MM / CASE_MM) + 1)]
    somme = np.histogram2d(t["y_mm"], t["x_mm"], cases, weights=t["surface_px_filtree"])[0]
    total = np.histogram2d(t["y_mm"], t["x_mm"], cases)[0]
    return np.where(total >= IMAGES_MIN_PAR_CASE, somme / np.maximum(total, 1), np.nan)


def couches_a_dessiner(couches: Iterable[int]) -> dict[str, list[int]]:
    """Première, milieu et dernière couche de chaque sens de lignes."""
    choix = {}
    for reste, sens in ((1, "lignes verticales"), (0, "lignes horizontales")):
        c = sorted(x for x in couches if x % 2 == reste)
        if c:
            choix[sens] = sorted({c[0], c[len(c) // 2], c[-1]})
    return choix


def cartes(table: pd.DataFrame, echelle: tuple[float, float] | None = None) -> plt.Figure:
    """Surface du bain vue de dessus, moyenne des pièces. echelle : surfaces du bleu le plus clair et du plus foncé."""
    choix = couches_a_dessiner(table["couche"].unique())
    images = {c: carte(table, c) for couches in choix.values() for c in couches}
    if echelle is None:
        valeurs = np.concatenate([i[np.isfinite(i)] for i in images.values()])
        bas, haut = np.percentile(valeurs, [2, 98]) if len(valeurs) else (0, 1)
        echelle = float(np.floor(bas / 10) * 10), float(np.ceil(haut / 10) * 10)
    colonnes = max(len(c) for c in choix.values())
    fig, axes = plt.subplots(len(choix), colonnes, figsize=(0.8 + 3.15 * colonnes, 2.3 * len(choix)), sharex=True, sharey=True, squeeze=False, layout="constrained")
    for rangee, (sens, couches) in zip(axes, choix.items()):
        for ax in rangee[len(couches):]:
            ax.set_visible(False)
        for ax, couche in zip(rangee, couches):
            image = ax.imshow(images[couche], origin="lower", extent=(0, LONGUEUR_MM, 0, LARGEUR_MM), cmap=CARTE_BLEUE, vmin=echelle[0], vmax=echelle[1])
            trou, bord = float(demi_ouverture(couche)), float(bord_45(couche))
            if bord < LARGEUR_MM:
                ax.plot([DEBUT_SURPLOMB_MM, LONGUEUR_MM], [bord, bord], color=ORANGE, lw=2)
            for y in (CENTRE_MM - trou, CENTRE_MM + trou) if trou else ():
                ax.plot([0, FIN_CYLINDRE_MM], [y, y], color=ORANGE, lw=2)
            ax.set_xticks([0, 3, 6, 9])
            ax.set_yticks([0, 2.5, 5], ["0", "2,5", "5"])
            titre(ax, f"Couche {couche}, {sens}", taille=10)
            sobre(ax)
    for ax in axes[-1]:
        ax.set_xlabel("x (mm)", fontsize=10, color=GRIS)
    for ax in axes[:, 0]:
        ax.set_ylabel("y (mm)", fontsize=10, color=GRIS)
    barre = fig.colorbar(image, ax=axes, shrink=0.8, pad=0.01, extend="both")
    barre.set_label("surface du bain (pixels)", fontsize=9, color=GRIS)
    barre.ax.tick_params(colors=GRIS, labelsize=9)
    barre.outline.set_visible(False)
    return fig


def points_de_controle(carte: pd.DataFrame) -> pd.DataFrame:
    """Points qu'on peut juger : ceux qui ont une valeur et des limites."""
    return carte.dropna(subset=["surplomb_px", "bas"]) if len(carte) else carte


def cartes_de_controle(carte: pd.DataFrame, k: float, bornes: tuple[float, float] | None = None) -> plt.Figure:
    """Chaque point : la moyenne d'une couche d'une pièce, en écarts types de sa paroi témoin."""
    c = points_de_controle(carte).copy()
    c["ecart"] = k * (c["surplomb_px"] - (c["haut"] + c["bas"]) / 2) / ((c["haut"] - c["bas"]) / 2)
    bas, haut = bornes or (min(-3 * k, c["ecart"].min() - 2 * k), max(3 * k, c["ecart"].max() + k))
    pas = next((p for p in (2, 5, 10, 25, 50, 100) if (haut - bas) / (p * k) <= 10), 200) * k
    reperes = [r for r in {-k, 0, k, *np.arange(k, haut, pas), *-np.arange(k, -bas, pas)} if bas < r < haut]
    couche_max, piece_milieu = c["couche"].max(), (c["piece"].min() + c["piece"].max()) / 2
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 5.4), sharex=True, sharey=True, layout="constrained")
    for rangee, (sens, lignes) in zip(axes, (("impair", "couches impaires"), ("pair", "couches paires"))):
        for ax, (zone, nom) in zip(rangee, NOMS.items()):
            g = c[(c["zone"] == zone) & (c["sens"] == sens)]
            ax.axhspan(-k, k, color="#f3f3f3", zorder=0)
            ax.axhline(0, color=GRIS, lw=1)
            for dehors, couleur in ((False, BLEU), (True, ORANGE)):
                p = g[g["hors_limites"] == dehors]
                ax.plot(p["couche"] + (p["piece"] - piece_milieu) * 0.06, p["ecart"], "o", ms=5, color=couleur, mec="white", mew=0.5)
            titre(ax, f"{nom}, {lignes}")
            texte = f"{int(g['hors_limites'].sum())} points sur {len(g)} hors limites" if len(g) else "pas assez de couches ou d'images"
            ax.text(couche_max + 0.5, bas + 0.06 * (haut - bas), texte, ha="right", fontsize=10, color=ENCRE)
            ax.set(ylim=(bas, haut))
            ax.set_yticks(sorted(reperes), [nombre(r, 0, signe=True) for r in sorted(reperes)])
            sobre(ax)
    for ax in axes[:, 0]:
        ax.set_ylabel("écarts types du témoin", fontsize=10, color=GRIS)
    for ax in axes[1]:
        ax.set_xlabel("couche", fontsize=10, color=GRIS)
        ax.xaxis.get_major_locator().set_params(integer=True)
    return fig


def enregistrer(fig: plt.Figure, fichier: Path) -> None:
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
    fig.savefig(fichier, dpi=165, facecolor="white")
    plt.close(fig)


# --- Tableaux et rapport ---

def tableau_des_tests(tests: dict, controles: dict) -> pd.DataFrame:
    """Une ligne par comparaison : le test prévu, puis chaque contrôle."""
    lignes = []
    for analyse, resultats in {"test_prevu": tests, **controles}.items():
        for zone, indicateurs in resultats.items():
            for indicateur, x in indicateurs.items():
                bas, haut = x["intervalle"]
                lignes.append({"analyse": analyse, "zone": zone, "indicateur": indicateur, "surplomb": x["surplomb"], "temoin": x["temoin"],
                               "ecart_pct": x["ecart_pct"], "bas_pct": bas, "haut_pct": haut, "pieces_en_hausse": x["pieces_en_hausse"],
                               "pieces": x["pieces"], "correlation_de_rang": x["correlation_de_rang"], "p_holm": x["p_holm"],
                               "conclusion": x["conclusion"]})
    return pd.DataFrame(lignes)


def en_desaccord(controles: dict, zone: str, indicateur: str, ecart: float) -> tuple[int, list[str]]:
    """Nombre de contrôles possibles, et ceux où l'écart va dans l'autre sens."""
    faits = {c: r[zone][indicateur]["ecart_pct"] for c, r in controles.items() if zone in r}
    return len(faits), [nom_du_controle(c).lower() for c, e in faits.items() if e * ecart < 0]


def texte_des_tests(etude: dict, regles: dict) -> list[str]:
    b, noms = regles["partie_b"], {"surface": "Surface", "intensite": "Intensité", "dispersion": "Dispersion"}
    lignes, alertes = [], []
    for zone, nom in NOMS.items():
        if zone not in etude["tests"]:
            alertes.append(f"- **{nom}** : pas de test. Il faut au moins {b['images_min_par_zone']} images par pièce sur le surplomb et sur sa paroi témoin.")
            continue
        if etude["largeurs"][zone] != b["couches_metal_max_surplomb"]:
            alertes.append(f"- **{nom}** : zone élargie à {etude['largeurs'][zone]} couches de métal, car il y avait trop peu d'images.")
        for i in INDICATEURS:
            x = etude["tests"][zone][i]
            faits, contraires = en_desaccord(etude["controles"], zone, i, x["ecart_pct"])
            confirme = x["conclusion"] in (NET, FAIBLE)  # sans effet prouvé, il n'y a pas de sens à confirmer
            p = "< 0,001" if x["p_holm"] < 0.001 else nombre(x["p_holm"], 3)
            lignes.append(f"| {nom} | {noms[i]} | {nombre(x['ecart_pct'], signe=True)} % | {nombre(x['intervalle'][0], signe=True)} à {nombre(x['intervalle'][1], signe=True)} % "
                          f"| {x['pieces_en_hausse']} sur {x['pieces']} | {p} | {x['conclusion']} | {f"{faits - len(contraires)} sur {faits}" if confirme else "—"} |")
            if contraires and confirme:
                alertes.append(f"- **{nom}, {noms[i].lower()}** : l'écart change de sens dans {len(contraires)} contrôle{'s' * (len(contraires) > 1)} sur {faits} ({', '.join(contraires)}). À expliquer avant de s'en servir.")
    entete = ["| Zone | Indicateur | Écart médian | Intervalle | Pièces en hausse | p (Holm) | Conclusion | Contrôles de même sens |",
              "|---|---|---:|---:|---:|---:|---|---:|"]
    return (entete + lignes + [""] if lignes else []) + (alertes + [""] if alertes else [])


def texte_du_controle(carte: pd.DataFrame, k: float) -> list[str]:
    c = points_de_controle(carte)
    if not len(c):
        return ["Pas assez de couches ou d'images pour calculer des limites.", ""]
    lignes = ["| Zone | Couches | Points | Au-dessus | En dessous |", "|---|---|---:|---:|---:|"]
    for zone, nom in NOMS.items():
        for sens in ("impair", "pair"):
            g = c[(c["zone"] == zone) & (c["sens"] == sens)]
            if len(g):
                lignes.append(f"| {nom} | {sens}es | {len(g)} | {int((g['surplomb_px'] > g['haut']).sum())} | {int((g['surplomb_px'] < g['bas']).sum())} |")
    return [f"Un point est la surface moyenne d'une couche, dans une pièce. Limites : la paroi témoin, plus ou moins {k:g} écarts types.", "",
            *lignes, ""]


def rapport(nom: str, table: pd.DataFrame, etude: dict, controles: pd.DataFrame, regles: dict) -> str:
    gardees = controles.loc[controles["ecartee"] == "", "couche"]
    ecartees = [f"{x.couche} ({x.ecartee})" for x in controles[controles["ecartee"] != ""].itertuples()]
    changes = differences(regles, charger())
    sens = {"impair": "impaires", "pair": "paires"}[regles["partie_b"]["sens_principal"]]
    return "\n".join([
        f"# Rapport d'analyse : {nom}", "",
        "| | |", "|---|---|",
        f"| Couches analysées | {len(gardees)} ({plages(gardees)}) |",
        f"| Couches écartées | {' ; '.join(ecartees) or 'aucune'} |",
        f"| Pièces | {table['piece'].nunique()} |",
        f"| Images du bain | {len(table):,} |".replace(",", " "),
        f"| Réglages changés | {' ; '.join(changes) or 'aucun'} |", "",
        "## Le bain change-t-il au-dessus des surplombs ?", "",
        f"Chaque surplomb est comparé à la paroi témoin de la même pièce, sur les {len(etude['couches'])} couches {sens}. L'unité est la pièce, pas l'image.", "",
        *texte_des_tests(etude, regles),
        *(["![Écarts entre surplomb et paroi témoin](figures/ecarts.png)", ""] if etude["tests"] else []),
        "## Carte de contrôle", "", *texte_du_controle(etude["carte"], regles["partie_b"]["carte_de_controle_k"]),
        *(["![Cartes de contrôle](figures/cartes_de_controle.png)", ""] if len(points_de_controle(etude["carte"])) else []),
        "## Cartes du bain", "", "![Surface du bain vue de dessus](figures/cartes.png)", "",
        "En orange, les bords en surplomb. Les cartes utilisent les valeurs filtrées, les tests les valeurs brutes.", "",
        "## Avant de conclure", "",
        "- Un bain différent n'est pas un défaut : ce rapport ne regarde pas l'intérieur des pièces.",
        "- L'intensité est un niveau de gris, pas une température.",
        "- L'ordre des lignes du laser change aussi le bain. Un écart ne vient donc pas forcément du surplomb.",
        "- « Pas de conclusion » veut dire que les données ne permettent pas de trancher, pas qu'il n'y a pas d'effet.", "",
        f"Tableaux : `tests.csv`, `pieces.csv`, `couches.csv`, `carte_de_controle.csv`. Réglages utilisés : `reglages.yaml`. lpbf_monitoring {__version__}.", ""])


def ecrire(sortie: Path, nom: str, table: pd.DataFrame, etude: dict, controles: pd.DataFrame, regles: dict) -> Path:
    """Écrit tous les résultats dans le dossier de sortie et renvoie le chemin du rapport."""
    figures = sortie / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    tableau_des_tests(etude["tests"], etude["controles"]).round(4).to_csv(sortie / "tests.csv", index=False, lineterminator="\n")
    etude["valeurs"].round(4).rename_axis(["piece", "zone"]).to_csv(sortie / "pieces.csv", lineterminator="\n")
    etude["carte"].round(2).to_csv(sortie / "carte_de_controle.csv", index=False, lineterminator="\n")
    controles.round(4).to_csv(sortie / "couches.csv", index=False, lineterminator="\n")
    (sortie / "reglages.yaml").write_text(yaml.safe_dump(regles, allow_unicode=True, sort_keys=False), encoding="utf-8")
    dessins = {"cartes": lambda: cartes(table)}
    if etude["tests"]:
        dessins["ecarts"] = lambda: ecarts(etude["tests"], etude["controles"], regles["partie_b"]["seuil_surface_pct"])
    if len(points_de_controle(etude["carte"])):
        dessins["cartes_de_controle"] = lambda: cartes_de_controle(etude["carte"], regles["partie_b"]["carte_de_controle_k"])
    for ancienne in ("cartes", "ecarts", "cartes_de_controle"):
        (figures / f"{ancienne}.png").unlink(missing_ok=True)  # une figure d'une analyse précédente ne doit pas rester
    for fichier, dessin in dessins.items():
        enregistrer(dessin(), figures / f"{fichier}.png")
    chemin = sortie / "rapport.md"
    chemin.write_text(rapport(nom, table, etude, controles, regles), encoding="utf-8")
    return chemin
