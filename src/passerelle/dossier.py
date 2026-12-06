"""Dossier de compétences au format de la société, à partir d'une fiche candidat (JSON) et d'un gabarit Word.

Le gabarit est un .docx dont le corps contient un paragraphe modèle par type de bloc, repéré par un marqueur :
{{initiales}} {{titre}} {{section}} {{puce}} {{categorie}}/{{valeurs}} (tableau) {{formation}} {{diplome}}
{{texte}} {{poste}}/{{periode}} {{sous_titre}} {{paragraphe}} {{realisation}} {{environnement}}.
Chaque bloc est recopié autant de fois que nécessaire, avec sa mise en forme ; en-tête, pied de page, styles et
logo restent ceux du gabarit. Le dossier est anonyme : initiales seulement, ni coordonnées ni donnée personnelle.
"""
import json
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from .texte import fiches_json, propre, sans_accents

GABARIT_DEFAUT = Path(__file__).with_name("gabarit_dossier.docx")
MARQUEURS = {"initiales", "titre", "section", "puce", "categorie", "formation", "diplome", "texte", "poste",
             "sous_titre", "paragraphe", "realisation", "environnement"}
SECTIONS = {"savoir_faire": "Savoir-faire clés", "competences": "Compétences techniques",
            "formations": "Formations et langues", "experiences": "Expériences professionnelles",
            "projets": "Projets"}


def initiales(prenom: str, nom: str) -> str:
    """Trigramme : initiale du prénom et deux premières lettres du nom (Yohan NZI → YNZ)."""
    p = re.sub(r"[^A-Za-z]", "", sans_accents(prenom or ""))
    n = re.sub(r"[^A-Za-z]", "", sans_accents(nom or ""))
    return (p[:1] + n[:2]).upper()


def _prototypes(document: str) -> tuple[str, str, dict[str, str]]:
    debut = document.index("<w:body>") + len("<w:body>")
    fin = document.rindex("<w:sectPr")
    protos = {}
    dernier = None  # bloc modèle auquel se rattachent les éléments décoratifs vides qui le suivent (filet, espace)
    for m in re.finditer(r"<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>|<w:p [^>]*/>", document[debut:fin], re.S):
        bloc = m.group()
        cles = [c for c in re.findall(r"\{\{(\w+)\}\}", bloc) if c in MARQUEURS]
        if cles:
            dernier = None
            for marqueur in cles:
                if marqueur not in protos:
                    protos[marqueur] = bloc
                    dernier = dernier or marqueur
        elif dernier and not re.sub(r"<[^>]+>", "", bloc).strip():
            protos[dernier] += bloc
        else:
            dernier = None
    manquants = MARQUEURS - set(protos)
    if manquants:
        raise ValueError(f"Gabarit incomplet, marqueurs absents : {', '.join(sorted(manquants))}")
    return document[:debut], document[fin:], protos


def _remplir(bloc: str, **valeurs) -> str:
    for cle, valeur in valeurs.items():
        bloc = bloc.replace("{{" + cle + "}}", escape(propre(valeur)))
    return bloc


def _liste(valeur) -> list[str]:
    if isinstance(valeur, str):
        return [v for v in (propre(x) for x in re.split(r"\n+", valeur)) if v]
    return [propre(v) for v in valeur or [] if propre(v)]


def _categories(valeur) -> list[tuple[str, str]]:
    """{"Langages": "Python, SQL"} ou [{"categorie": …, "valeurs": …}] → [(catégorie, valeurs)]."""
    if isinstance(valeur, dict):
        paires = valeur.items()
    else:
        paires = [(v.get("categorie", ""), v.get("valeurs", "")) for v in valeur or [] if isinstance(v, dict)]
    return [(propre(c), ", ".join(v) if isinstance(v, list) else propre(v)) for c, v in paires if propre(c)]


def _experience(e: dict, p: dict) -> list[str]:
    titre = " — ".join(x for x in (propre(e.get("poste")), propre(e.get("societe")).upper()) if x)
    lieu = ", ".join(x for x in (propre(e.get("client")), propre(e.get("lieu"))) if x)
    periode = " | ".join(x for x in (propre(e.get("periode")), lieu) if x)
    blocs = [_remplir(p["poste"], poste=titre, periode=periode)]
    if propre(e.get("contexte")):
        blocs += [_remplir(p["sous_titre"], sous_titre="Contexte"), _remplir(p["paragraphe"], paragraphe=e["contexte"])]
    realisations = _liste(e.get("realisations"))
    if realisations:
        blocs.append(_remplir(p["sous_titre"], sous_titre="Réalisations"))
        blocs += [_remplir(p["realisation"], realisation=r) for r in realisations]
    if propre(e.get("environnement")):
        env = e["environnement"]
        env = ", ".join(env) if isinstance(env, list) else env
        blocs += [_remplir(p["sous_titre"], sous_titre="Environnement technique"),
                  _remplir(p["environnement"], environnement=env)]
    return blocs


def corps(fiche: dict, p: dict) -> tuple[list[str], list[str]]:
    """Blocs du document et points à signaler (sections vides)."""
    blocs, manques = [], []
    code = propre(fiche.get("initiales")) or initiales(fiche.get("prenom", ""), fiche.get("nom", ""))
    if not code:
        manques.append("initiales (ni prénom ni nom)")
    blocs += [_remplir(p["initiales"], initiales=code), _remplir(p["titre"], titre=fiche.get("titre", ""))]

    savoir_faire = _liste(fiche.get("savoir_faire"))
    if savoir_faire:
        blocs.append(_remplir(p["section"], section=SECTIONS["savoir_faire"]))
        blocs += [_remplir(p["puce"], puce=s) for s in savoir_faire]
    else:
        manques.append("savoir-faire clés")

    categories = _categories(fiche.get("competences_techniques"))
    if not categories and fiche.get("competences"):
        valeurs = fiche["competences"]
        categories = [("Compétences", ", ".join(valeurs) if isinstance(valeurs, list) else propre(valeurs))]
    if categories:
        tableau = p["categorie"]
        ligne = next(l for l in re.findall(r"<w:tr[ >].*?</w:tr>", tableau, re.S) if "{{categorie}}" in l)
        lignes = "".join(_remplir(ligne, categorie=c, valeurs=v) for c, v in categories)
        blocs += [_remplir(p["section"], section=SECTIONS["competences"]), tableau.replace(ligne, lignes)]
    else:
        manques.append("compétences techniques")

    formations = [f for f in fiche.get("formations") or [] if isinstance(f, dict)]
    langues = fiche.get("langues")
    langues = ", ".join(langues) if isinstance(langues, list) else propre(langues)
    if formations or langues:
        blocs.append(_remplir(p["section"], section=SECTIONS["formations"] if langues else "Formations"))
        for f in formations:
            periode, ecole, diplome = propre(f.get("periode")), propre(f.get("ecole")), propre(f.get("diplome"))
            if not ecole:  # sans école, le diplôme monte sur la ligne de la date
                ecole, diplome = diplome, ""
            if "{{periode}}" in p["formation"]:  # gabarit à deux colonnes : école à gauche, période à droite
                blocs.append(_remplir(p["formation"], formation=ecole, periode=periode))
            else:
                blocs.append(_remplir(p["formation"], formation=" — ".join(x for x in (periode, ecole) if x)))
            if diplome:
                blocs.append(_remplir(p["diplome"], diplome=diplome))
        if propre(fiche.get("certifications")):
            blocs.append(_remplir(p["texte"], texte="Certifications : " + propre(fiche["certifications"])))
        if langues:
            blocs.append(_remplir(p["texte"], texte=langues))
    else:
        manques.append("formations")

    for champ in ("experiences", "projets"):
        liste = [e for e in fiche.get(champ) or [] if isinstance(e, dict)]
        if liste:
            blocs.append(_remplir(p["section"], section=SECTIONS[champ]))
            for e in liste:
                blocs += _experience(e, p)
        elif champ == "experiences":
            manques.append("expériences")
    return blocs, manques


def _renumeroter(xml: str) -> str:
    """Les formes recopiées (filets des titres) doivent garder des identifiants uniques, sinon Word répare le fichier."""
    compteur = iter(range(5000, 10 ** 6))
    xml = re.sub(r'(<wp:docPr [^>]*?id=")\d+', lambda m: m.group(1) + str(next(compteur)), xml)
    return re.sub(r' w14:(?:paraId|textId)="[0-9A-Fa-f]+"', "", xml)


def generer(fiche: dict, sortie, gabarit=None) -> list[str]:
    gabarit = Path(gabarit) if gabarit else GABARIT_DEFAUT
    if not gabarit.exists():
        raise FileNotFoundError(f"Gabarit introuvable : {gabarit} (préciser --gabarit)")
    with zipfile.ZipFile(gabarit) as source:
        tete, pied, protos = _prototypes(source.read("word/document.xml").decode("utf-8"))
        blocs, manques = corps(fiche, protos)
        document = _renumeroter(tete + "".join(blocs) + pied)
        if "{{" in re.sub(r"<[^>]+>", "", document):
            manques.append("marqueur non rempli dans le gabarit")
        with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as cible:
            for element in source.infolist():
                contenu = document.encode("utf-8") if element.filename == "word/document.xml" \
                    else source.read(element.filename)
                cible.writestr(element, contenu)
    return manques


def lire_fiches(chemin) -> list[dict]:
    fiches = fiches_json(json.loads(Path(chemin).read_text(encoding="utf-8")))
    if not fiches:
        raise ValueError(f"Aucune fiche lisible dans {chemin}")
    return fiches


def traiter(entree, dossier_sortie=None, gabarit=None, prefixe="DC") -> list[tuple[str, str]]:
    """Un dossier par fiche du JSON. Renvoie (fichier produit, points à compléter)."""
    dossier_sortie = Path(dossier_sortie or ".")
    dossier_sortie.mkdir(parents=True, exist_ok=True)
    produits = []
    for fiche in lire_fiches(entree):
        code = propre(fiche.get("initiales")) or initiales(fiche.get("prenom", ""), fiche.get("nom", "")) or "XXX"
        titre = "_".join(re.sub(r"[^\w\- ]+", " ", sans_accents(propre(fiche.get("titre")))).split())[:40]
        nom = f"{prefixe}_{code}" + (f"_{titre}" if titre else "") + ".docx"
        cible = dossier_sortie / nom
        n = 2
        while any(cible == Path(p) for p, _ in produits):
            cible = dossier_sortie / nom.replace(".docx", f"_{n}.docx")
            n += 1
        manques = generer(fiche, cible, gabarit)
        produits.append((str(cible), ", ".join(manques) or "complet"))
    return produits
