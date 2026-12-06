"""Fabrique le gabarit à marqueurs à partir d'un dossier de compétences Word de la société (mise en page Audensiel).

Usage : python outils/gabarit_depuis_dossier.py dossier-modele.docx donnees/modeles/gabarit-dossier-audensiel.docx

Le dossier source reste hors du dépôt (données personnelles). On garde un exemplaire de chaque bloc, on remplace son
texte par un marqueur ({{titre}}, {{puce}}…), et en-tête, pied de page, logo et styles sont conservés tels quels.
La structure attendue est celle du dossier « Audensiel » : titre, rubriques soulignées d'un filet, tableau des
compétences, formations et postes en tableau à deux colonnes. Un contrôle de structure échoue sinon.
"""
import re
import sys
import zipfile
from pathlib import Path


def elements(corps: str) -> list[str]:
    return [m.group() for m in re.finditer(r"<w:tbl>.*?</w:tbl>|<w:p [^>]*/>|<w:p[ >].*?</w:p>", corps, re.S)]


def texte(bloc: str) -> str:
    return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", bloc))


def runs(paragraphe: str) -> list[str]:
    return re.findall(r"<w:r>.*?</w:r>|<w:r [^>]*>.*?</w:r>", paragraphe, re.S)


def avec_marqueur(bloc: str, marqueur: str, garder: int = -1) -> str:
    """Remplace le texte du bloc par {{marqueur}} ; pour un paragraphe à plusieurs segments, ne garde que le segment `garder`."""
    r = runs(bloc)
    if len(r) > 1:
        for i, seg in enumerate(r):
            if i != (garder % len(r)):
                bloc = bloc.replace(seg, "", 1)
        r = [r[garder % len(r)]]
    seg = r[0]
    neuf = re.sub(r"<w:t[^>]*>[^<]*</w:t>", f'<w:t xml:space="preserve">{{{{{marqueur}}}}}</w:t>', seg, count=1)
    return bloc.replace(seg, neuf, 1)


def cellules(tableau: str, marqueurs: list[str]) -> str:
    """Tableau à une ligne : garde la première ligne, un marqueur par cellule."""
    ligne = re.search(r"<w:tr[ >].*?</w:tr>", tableau, re.S).group()
    cases = re.findall(r"<w:tc>.*?</w:tc>", ligne, re.S)
    if len(cases) != len(marqueurs):
        raise SystemExit("Structure inattendue : tableau à un nombre de colonnes différent.")
    neuve = ligne
    for case, m in zip(cases, marqueurs):
        neuve = neuve.replace(case, re.sub(r"<w:p[ >].*?</w:p>", lambda p: avec_marqueur(p.group(), m, 0), case, count=1, flags=re.S), 1)
    debut = tableau[:tableau.index(ligne)]
    return debut + neuve + "</w:tbl>"


def fabriquer(source: Path, sortie: Path) -> None:
    with zipfile.ZipFile(source) as z:
        fichiers = {n: z.read(n) for n in z.namelist()}
    doc = fichiers["word/document.xml"].decode("utf-8")
    debut = doc.index("<w:body>") + len("<w:body>")
    fin = doc.rindex("<w:sectPr")
    e = elements(doc[debut:fin])
    est_tableau = lambda i: e[i].startswith("<w:tbl")
    attendu_tableaux = (5, 15, 17, 20, 25, 27, 29, 31, 33)
    if len(e) < 60 or not all(est_tableau(i) for i in attendu_tableaux):
        raise SystemExit("Structure inattendue : ce n'est pas un dossier au format Audensiel.")
    corps = [
        avec_marqueur(e[0], "initiales"),
        avec_marqueur(e[1], "titre"),
        avec_marqueur(e[4], "section"), e[5], e[6],                  # rubrique + filet + espace
        avec_marqueur(e[7], "puce"),
        cellules(e[17], ["categorie", "valeurs"]), e[18],            # tableau des compétences + espace
        cellules(e[27], ["formation", "periode"]), e[28],
        avec_marqueur(e[34], "diplome"),
        avec_marqueur(e[22], "texte"),
        cellules(e[33], ["poste", "periode"]),
        avec_marqueur(e[35], "sous_titre"),
        avec_marqueur(e[34], "paragraphe"),
        avec_marqueur(e[36], "realisation"),
        avec_marqueur(e[42], "environnement"),
    ]
    corps = "".join(corps)
    corps = re.sub(r' w14:(paraId|textId)="[^"]*"', "", corps)  # identifiants dupliqués à la copie : inutiles
    fichiers["word/document.xml"] = (doc[:debut] + corps + doc[fin:]).encode("utf-8")
    core = fichiers.get("docProps/core.xml", b"").decode("utf-8")
    core = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "<cp:lastModifiedBy></cp:lastModifiedBy>", core)
    fichiers["docProps/core.xml"] = core.encode("utf-8")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fabriquer(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Gabarit écrit : {sys.argv[2]}")
