"""Écrit le rapport (docs/rapport.pdf) à partir du texte de rapport/rapport.html.

Usage : python src/ecrire_rapport.py   (Windows, avec le navigateur Edge)

Dans le texte, les résultats ne sont pas recopiés à la main. Chacun indique où le lire :
    {{06_partie_a:A2_effet_puissance.effet_10w_pct|1}}   un fichier .json de docs/resultats, un chemin, 1 décimale
    {{08_debut_et_fin:surplomb_45/début/surface/ecart_pct|+1}}   un fichier .csv, une ligne, une colonne, signe affiché
Une référence s'écrit [@nom]. Les numéros suivent l'ordre d'apparition.
"""
import csv
import functools
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from lpbf_monitoring.io import RACINE

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
MODELE = RACINE / "rapport" / "rapport.html"
SORTIE = RACINE / "docs" / "rapport.pdf"
EMPREINTE = RACINE / "rapport" / "empreinte.txt"
PAGES = range(10, 16)
FIGURE = r'src="(\w+\.png)"'

DOI = "https://doi.org/"
REFERENCES = {
    "katagiri": ("Katagiri, J. et al. (2023). Melt Pool Shape Evaluation by Single-Track Experiments and Finite-Element Thermal Analysis. <i>Materials</i>, 16(4), 1729.", DOI + "10.3390/ma16041729"),
    "huang": ("Huang, Y. et al. (2022). Keyhole fluctuation and pore formation mechanisms during laser powder bed fusion additive manufacturing. <i>Nature Communications</i>, 13, 1170.", DOI + "10.1038/s41467-022-28694-x"),
    "zhang": ("Zhang, S., Lane, B., Whiting, J., Chou, K. (2019). On thermal properties of metallic powder in laser powder bed fusion additive manufacturing. <i>Journal of Manufacturing Processes</i>, 47, 382-392.", DOI + "10.1016/j.jmapro.2019.09.012"),
    "yeung19": ("Yeung, H., Lane, B., Fox, J. (2019). Part geometry and conduction-based laser power control for powder bed fusion additive manufacturing. <i>Additive Manufacturing</i>, 30, 100844.", DOI + "10.1016/j.addma.2019.100844"),
    "nasa": ("Duquette, D., Lanigan, E., Mavo, J. (2023). In Situ Monitoring for Defect Detection and Certification of AM. Présentation, NASA Marshall Space Flight Center.", "https://ntrs.nasa.gov/citations/20230008450"),
    "grasso": ("Grasso, M. et al. (2021). In-situ measurement and monitoring methods for metal powder bed fusion: an updated review. <i>Measurement Science and Technology</i>, 32, 112001. <b>Résumé lu.</b>", DOI + "10.1088/1361-6501/ac0b6b"),
    "lane20": ("Lane, B. et al. (2020). Transient Laser Energy Absorption, Co-axial Melt Pool Monitoring, and Relationship to Melt Pool Morphology. <i>Additive Manufacturing</i>, 36, 101504.", DOI + "10.1016/j.addma.2020.101504"),
    "schwerz": ("Schwerz, C., Nyborg, L. (2021). Linking In Situ Melt Pool Monitoring to Melt Pool Size Distributions and Internal Flaws in Laser Powder Bed Fusion. <i>Metals</i>, 11(11), 1856.", DOI + "10.3390/met11111856"),
    "scime": ("Scime, L., Beuth, J. (2019). Using machine learning to identify in-situ melt pool signatures indicative of flaw formation in a laser powder bed fusion additive manufacturing process. <i>Additive Manufacturing</i>, 25, 151-165. <b>Résumé lu.</b>", DOI + "10.1016/j.addma.2018.11.010"),
    "yeung20": ("Yeung, H., Lane, B. (2020). A residual heat compensation based scan strategy for powder bed fusion additive manufacturing. <i>Manufacturing Letters</i>, 25, 56-59.", DOI + "10.1016/j.mfglet.2020.07.005"),
    "yang21": ("Yang, Z. et al. (2021). Analyzing Remelting Conditions based on In-Situ Melt Pool Data Fusion for Overhang Building in Powder Bed Fusion Process. <i>Solid Freeform Fabrication Symposium</i>. <b>Résumé lu.</b>", DOI + "10.26153/tsw/17559"),
    "yang24": ("Yang, Z. et al. (2024). Measuring Overhang Down-Skin Dross Depth and the Inter-Dependency on Melt Pool for Laser Powder Bed Fusion Additive Manufacturing. <i>ASME MSEC 2024</i>, V001T01A020. <b>Résumé lu.</b>", DOI + "10.1115/MSEC2024-124322"),
    "kim": ("Kim, F. H., Yeung, H., Garboczi, E. J. (2021). Characterizing the effects of laser control in laser powder bed fusion on near-surface pore formation via combined analysis of in-situ melt pool monitoring and X-ray computed tomography. <i>Additive Manufacturing</i>, 48, 102372.", DOI + "10.1016/j.addma.2021.102372"),
    "praniewicz": ("Praniewicz, M. et al. (2020). X-ray Computed Tomography Data of Additive Manufacturing Metrology Testbed (AMMT) Parts: “Overhang Part X4”. <i>Journal of Research of NIST</i>, 125, 125031.", DOI + "10.6028/jres.125.031"),
    "lazic": ("Lazic, S. E. (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? <i>BMC Neuroscience</i>, 11, 5.", DOI + "10.1186/1471-2202-11-5"),
    "donnees_a": ("Yeung, H., Lane, B. Residual Heat Factor (RHF) Experiment. Jeu de données, NIST.", DOI + "10.18434/mds2-2507"),
    "donnees_b": ("Lane, B., Yeung, H. Overhang Part X16. Jeu de données, NIST.", DOI + "10.18434/mds2-2309"),
    "donnees_c": ("Praniewicz, M., Lane, B., Kim, F., Yeung, H., Saldana, C. X-ray Computed Tomography Data of AMMT Parts: Overhang Part X16. Jeu de données, NIST.", DOI + "10.18434/mds2-2514"),
    "iso": ("ISO/ASTM TR 52958:2026. Additive manufacturing of metals. Powder bed fusion (PBF). In-situ coaxial photodiode monitoring for lack of fusion flaw detection in PBF-LB. Rapport technique. <b>Résumé lu.</b>", "https://www.iso.org/standard/85968.html"),
}


# --- Lire et afficher un résultat ---

@functools.cache
def fichier(nom: str):
    chemin = RACINE / "docs" / "resultats" / nom
    if (texte := chemin.with_suffix(".json")).exists():
        return json.loads(texte.read_text(encoding="utf-8"))
    with chemin.with_suffix(".csv").open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def valeur(source: str) -> float:
    nom, chemin = source.split(":", 1)
    contenu = fichier(nom)
    if isinstance(contenu, list):
        *debut, colonne = chemin.split("/")
        lignes = [ligne for ligne in contenu[1:] if ligne[:len(debut)] == debut]
        if len(lignes) != 1:
            raise ValueError(f"{source} : {len(lignes)} lignes trouvées au lieu d'une")
        return float(lignes[0][contenu[0].index(colonne)])
    for cle in chemin.split("."):
        contenu = contenu[int(cle)] if isinstance(contenu, list) else contenu[cle]
    return float(contenu)


def afficher(nombre: float, forme: str) -> str:
    """« 1 » : 1 décimale. « +1 » : avec son signe. « abs1 » : sans signe. « mm2 » : des µm affichés en mm."""
    genre, decimales = re.fullmatch(r"(\+|abs|mm)?(\d)", forme).groups()
    nombre = abs(nombre) if genre == "abs" else nombre / 1000 if genre == "mm" else nombre
    texte = f"{nombre:{'+' if genre == '+' else ''},.{decimales}f}"
    return texte.replace(",", "\u202f").replace(".", ",").replace("-", "−")


# --- Assembler ---

def numeroter(texte: str) -> str:
    """Remplace [@nom] par un numéro et ajoute la liste des références."""
    ordre = list(dict.fromkeys(re.findall(r"@(\w+)", " ".join(re.findall(r"\[(@[^\]]+)\]", texte)))))
    if inconnues := set(ordre) ^ set(REFERENCES):
        raise ValueError(f"Références citées mais absentes de la liste, ou l'inverse : {sorted(inconnues)}")
    texte = re.sub(r"\[(@[^\]]+)\]", lambda m: "[" + ", ".join(
        f'<a href="#{n}">{ordre.index(n) + 1}</a>' for n in re.findall(r"@(\w+)", m[1])) + "]", texte)
    liste = "".join(f'<li id="{n}">{REFERENCES[n][0]} <a href="{REFERENCES[n][1]}">{REFERENCES[n][1].removeprefix("https://")}</a></li>'
                    for n in ordre)
    return texte.replace("{{references}}", liste)


def typographie(texte: str) -> str:
    for signe in ":;?!%»":
        texte = texte.replace(f" {signe}", f"\u00a0{signe}")
    texte = texte.replace("« ", "«\u00a0")
    texte = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u202f", texte)
    return re.sub(r"(\d) (?=(?:mm|µm|ms|µs|W|Go|Mo|pixels|images|couches|pièces|plots|points)\b)", "\\1\u00a0", texte)


def assembler(pages: dict[str, int]) -> str:
    entete, corps = MODELE.read_text(encoding="utf-8").split("<body>")
    corps = numeroter(corps)
    corps = re.sub(r"\{\{([^|{}]+)\|([^{}]+)\}\}", lambda m: afficher(valeur(m[1]), m[2]), corps)
    if "{{" in corps:
        raise ValueError("Il reste un repère non rempli : " + corps[corps.index("{{"):][:80])
    corps = re.sub(r'<li><a href="#(\w+)">', lambda m: f'<li><a href="#{m[1]}" data-page="{pages.get(m[1], "")}">', corps)
    return entete + "<body>" + typographie(corps)


def empreinte() -> str:
    """Change dès que le texte, un résultat ou une figure change : un test vérifie ainsi que le PDF est à jour."""
    html = assembler({})
    somme = hashlib.sha256(html.encode("utf-8"))
    for figure in re.findall(FIGURE, html):
        somme.update((RACINE / "figures" / figure).read_bytes())
    return somme.hexdigest()


def imprimer(html: str) -> bytes:
    html = re.sub(FIGURE, lambda m: f'src="{(RACINE / "figures" / m[1]).as_uri()}"', html)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
        page, pdf = Path(dossier) / "rapport.html", Path(dossier) / "rapport.pdf"
        page.write_text(html, encoding="utf-8")
        subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--user-data-dir={dossier}/edge", f"--print-to-pdf={pdf}", page.as_uri()],
                       check=True, timeout=120, capture_output=True)
        return pdf.read_bytes()


def corriger_signets(pdf: bytes) -> bytes:
    """Edge écrit deux fois le signet d'un titre placé en haut de page. On garde une fois, sans changer la longueur du fichier."""
    def une_fois(m: re.Match) -> bytes:
        debut, texte, fin = m.groups()
        return debut + texte + fin + b" " * len(texte)
    pdf = re.sub(rb"(/Title \()([^()\\\n]+)\2(\)\n)", une_fois, pdf)
    return re.sub(rb"(/Title <FEFF)([0-9A-F]+)\2(>\n)", une_fois, pdf)


def objets_page(pdf: bytes) -> list[bytes]:
    """Numéros internes des pages, dans l'ordre du fichier."""
    return re.findall(rb"(?m)^(\d+) 0 obj\s*<<\s*/Type\s*/Page\b", pdf)


def pages_des_titres(pdf: bytes) -> dict[str, int]:
    """Page où tombe chaque titre visé par le sommaire."""
    ordre = objets_page(pdf)
    return {nom.decode(): ordre.index(objet) + 1 for nom, objet in re.findall(rb"/(s\d+|ref) \[(\d+) 0 R", pdf)}


def main() -> None:
    # Le navigateur ne sait pas écrire les numéros du sommaire : on imprime une fois pour les lire, une fois avec.
    pages = pages_des_titres(imprimer(assembler({})))
    contenu = corriger_signets(imprimer(assembler(pages)))
    if not pages or pages_des_titres(contenu) != pages:
        raise RuntimeError("Les numéros de page du sommaire sont faux")
    total = len(objets_page(contenu))
    if total not in PAGES:
        print(f"Attention : {total} pages, au lieu de {PAGES[0]} à {PAGES[-1]}")
    SORTIE.write_bytes(contenu)
    EMPREINTE.write_text(empreinte() + "\n", encoding="utf-8")
    print(f"{SORTIE.relative_to(RACINE)} : {total} pages, {len(contenu) / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
