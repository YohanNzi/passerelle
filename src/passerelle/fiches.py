"""Vivier de candidats et liste de missions : lire des fiches, les normaliser, les fusionner dans un classeur.

Les fiches arrivent en JSON (rédigées par Claude après lecture d'un CV, d'une fiche de mission ou d'un mail),
ou en Excel / CSV (un classeur Passerelle déjà produit, ou un export). Une fiche déjà connue est complétée,
jamais écrasée : le suivi saisi à la main (statut, notes) est conservé.
"""
import json
import re
from datetime import date
from pathlib import Path

from openpyxl import Workbook

from . import competences
from .lecture import _tableau
from .normalisation import mail_valide, nom_propre
from .suivi import lire_date
from .texte import cle, fiches_json, propre

# Données qui n'ont rien à faire dans un rapprochement (discrimination à l'embauche) : jamais gardées.
SENSIBLES = {"age", "date de naissance", "date naissance", "naissance", "nationalite", "photo", "sexe", "genre",
             "situation familiale", "enfants", "religion", "handicap", "sante", "origine", "adresse postale",
             "adresse", "domicile", "lieu de naissance", "ne le", "nee le", "numero de securite sociale",
             "securite sociale", "photo url"}

# (champ, titre de colonne, largeur, synonymes d'en-tête ou de clé JSON)
CANDIDAT = [
    ("ref", "Réf", 8, ["ref", "reference", "id"]),
    ("prenom", "Prénom", 14, ["prenom", "first name", "firstname"]),
    ("nom", "Nom", 16, ["nom", "last name", "lastname"]),
    ("titre", "Titre", 30, ["titre", "intitule", "poste", "title", "profil", "metier"]),
    ("competences", "Compétences", 50, ["competences", "skills", "technologies", "stack"]),
    ("experience", "Années d'expérience", 10, ["experience", "annees d experience", "annees experience",
                                              "years of experience"]),
    ("disponibilite", "Disponibilité", 14, ["disponibilite", "disponible", "dispo", "availability"]),
    ("tjm", "TJM souhaité", 10, ["tjm", "tjm souhaite", "taux journalier", "daily rate"]),
    ("localisation", "Localisation", 18, ["localisation", "ville", "lieu", "location", "city"]),
    ("mobilite", "Mobilité", 18, ["mobilite", "mobility"]),
    ("langues", "Langues", 18, ["langues", "languages"]),
    ("certifications", "Certifications", 24, ["certifications", "certification"]),
    ("secteurs", "Secteurs", 22, ["secteurs", "secteur", "domaines", "industries"]),
    ("email", "Email", 26, ["email", "e mail", "mail"]),
    ("telephone", "Téléphone", 14, ["telephone", "tel", "phone", "mobile"]),
    ("source", "Source", 24, ["source", "fichier", "fichier source"]),
    ("statut", "Statut", 14, ["statut", "status"]),
    ("notes", "Notes", 30, ["notes", "note", "commentaire", "commentaires"]),
    ("maj", "Mis à jour", 12, ["mis a jour", "maj", "mise a jour"]),
]
MISSION = [
    ("ref", "Réf", 8, ["ref", "reference", "id", "numero"]),
    ("titre", "Titre", 30, ["titre", "intitule", "poste", "title", "profil recherche"]),
    ("client", "Client", 18, ["client", "entreprise", "societe", "company"]),
    ("lieu", "Lieu", 16, ["lieu", "localisation", "ville", "location", "site"]),
    ("teletravail", "Télétravail", 14, ["teletravail", "remote", "full remote"]),
    ("debut", "Début", 12, ["debut", "date de debut", "demarrage", "start", "date debut", "date de demarrage",
                            "date de debut souhaitee"]),
    ("fin", "Fin", 12, ["fin", "date de fin", "date de fin souhaitee", "end"]),
    ("duree", "Durée", 12, ["duree", "duration"]),
    ("tjm_max", "TJM max", 10, ["tjm max", "tjm", "budget", "taux journalier", "tarif"]),
    ("requises", "Compétences requises", 45, ["competences requises", "requises", "obligatoires", "must have",
                                              "competences"]),
    ("souhaitees", "Compétences souhaitées", 35, ["competences souhaitees", "souhaitees", "nice to have",
                                                  "appreciees", "plus"]),
    ("experience_min", "Expérience min (ans)", 10, ["experience min", "experience minimum", "experience",
                                                    "annees d experience"]),
    ("langues", "Langues", 16, ["langues", "languages"]),
    ("diplome", "Diplôme", 18, ["diplome", "diplomes", "formation", "niveau d etudes"]),
    ("savoir_etre", "Savoir-être", 24, ["savoir etre", "soft skills", "soft skill", "qualites"]),
    ("contraintes", "Contraintes", 30, ["contraintes", "contrainte operationnelle", "conditions", "exigences",
                                        "habilitation"]),
    ("source", "Source", 24, ["source", "fichier", "mail"]),
    ("statut", "Statut", 12, ["statut", "status"]),
    ("notes", "Notes", 30, ["notes", "note", "commentaire", "commentaires"]),
    ("maj", "Mis à jour", 12, ["mis a jour", "maj", "mise a jour"]),
]
# Contenu du dossier de compétences (commande `dossier`) : lu ailleurs, ni recopié en notes ni dans le vivier.
DOSSIER = {"savoir faire", "competences techniques", "formations", "experiences", "projets", "initiales"}
STATUTS = {"candidat": ["Disponible", "En mission", "Placé", "Inactif"],
           "mission": ["Ouverte", "Pourvue", "Perdue", "Abandonnée"]}
LISTES = {"competences", "requises", "souhaitees"}
NOMBRES = {"experience", "tjm", "tjm_max", "experience_min"}


def _schema(genre: str):
    return CANDIDAT if genre == "candidat" else MISSION


def _index(genre: str) -> dict[str, str]:
    index = {}
    for champ, titre, _, synonymes in _schema(genre):
        for s in [champ, titre] + synonymes:
            index.setdefault(cle(s), champ)
    return index


def nombre(valeur) -> float | None:
    """« 550 € », « 8 ans », « 5+ » → 550, 8, 5 ; None si rien de lisible."""
    if isinstance(valeur, (int, float)):
        return float(valeur)
    texte = re.sub(r"(?<=\d)[\s\u202f\u00a0](?=\d{3}\b)", "", str(valeur or ""))  # « 1 200 » → « 1200 »
    m = re.search(r"\d+(?:[.,]\d+)?", texte)  # premier nombre : « 5 à 8 ans » → 5
    return float(m.group().replace(",", ".")) if m else None


def _brutes(chemin: Path) -> list[dict]:
    if chemin.suffix.lower() == ".json":
        return fiches_json(json.loads(chemin.read_text(encoding="utf-8")))
    tableau = _tableau(chemin)
    if not tableau:
        return []
    entetes = [propre(e) for e in tableau[0]]
    return [dict(zip(entetes, ligne)) for ligne in tableau[1:] if any(propre(v) for v in ligne)]


def normaliser(brute: dict, genre: str) -> tuple[dict, list[str]]:
    """Fiche aux champs du schéma ; renvoie aussi les clés sensibles écartées."""
    index = _index(genre)
    fiche, ecartees, autres, deduites = {}, [], [], ""
    for cle_brute, valeur in brute.items():
        k = cle(cle_brute)
        if k in SENSIBLES:
            ecartees.append(str(cle_brute))
            continue
        champ = index.get(k)
        if champ is None and k == "competences techniques" and genre == "candidat":
            categories = valeur.values() if isinstance(valeur, dict) else \
                [v.get("valeurs", "") for v in valeur or [] if isinstance(v, dict)]
            deduites = ", ".join(", ".join(v) if isinstance(v, list) else str(v) for v in categories)
            continue
        if champ is None and k in DOSSIER:
            continue
        if champ is None:
            if propre(valeur):
                autres.append(f"{cle_brute} : {propre(valeur)}")
            continue
        if champ in fiche and fiche[champ]:
            continue
        fiche[champ] = valeur
    if deduites and not fiche.get("competences"):  # compétences du vivier tirées du tableau du dossier
        fiche["competences"] = deduites
    for champ in LISTES:
        if champ in fiche or genre == ("candidat" if champ == "competences" else "mission"):
            fiche[champ] = competences.liste(fiche.get(champ, ""))
    for champ in NOMBRES & fiche.keys():
        fiche[champ] = nombre(fiche[champ])
    for champ in ("langues", "certifications", "secteurs", "savoir_etre", "contraintes", "diplome"):
        if isinstance(fiche.get(champ), (list, tuple)):
            fiche[champ] = ", ".join(str(v) for v in fiche[champ])
    for champ, valeur in list(fiche.items()):
        if champ not in LISTES and champ not in NOMBRES:
            fiche[champ] = propre(valeur) if not isinstance(valeur, date) else valeur
    for champ in ("prenom", "nom"):
        if fiche.get(champ):
            fiche[champ] = nom_propre(fiche[champ])
    if fiche.get("email") and not mail_valide(fiche["email"]):
        autres.append(f"mail illisible : {fiche.pop('email')}")
    for champ in ("disponibilite", "debut", "fin"):
        if fiche.get(champ):
            fiche[champ] = lire_date(fiche[champ]) or fiche[champ]
    if autres:
        fiche["notes"] = " ; ".join(filter(None, [fiche.get("notes", "")] + autres))
    return fiche, ecartees


def _cles_fiche(f: dict, genre: str) -> list[str]:
    """Clés qui identifient la fiche, la plus sûre d'abord (mail, puis nom ; référence, puis titre et client)."""
    if genre == "candidat":
        cles = ["mail:" + f["email"].lower()] if f.get("email") else []
        nom = f"{cle(f.get('prenom'))}|{cle(f.get('nom'))}"
    else:
        cles = ["ref:" + cle(f["ref"])] if f.get("ref") else []
        nom = f"{cle(f.get('titre'))}|{cle(f.get('client'))}"
    return cles + ([nom] if nom.strip("|") else [])


def fusionner(existantes: list[dict], nouvelles: list[dict], genre: str, aujourd_hui: date | None = None):
    """Ajoute ou complète les fiches. Renvoie (fiches, ajoutées, complétées)."""
    aujourd_hui = aujourd_hui or date.today()
    fiches, par_cle = [], {}

    def indexer(f):
        for k in _cles_fiche(f, genre):
            par_cle.setdefault(k, f)

    for f in existantes:
        fiches.append(f)
        indexer(f)
    ajoutees = completees = 0
    for f in nouvelles:
        cles = _cles_fiche(f, genre)
        if not cles:
            continue
        cible = next((par_cle[k] for k in cles if k in par_cle), None)
        if cible is None:
            if not f.get("statut"):
                f["statut"] = STATUTS[genre][0]
            f["maj"] = aujourd_hui
            fiches.append(f)
            indexer(f)
            ajoutees += 1
            continue
        change = False
        for champ, valeur in f.items():
            if champ in LISTES:
                union = list(dict.fromkeys(list(cible.get(champ) or []) + list(valeur or [])))
                change |= union != list(cible.get(champ) or [])
                cible[champ] = union
            elif champ == "notes" and valeur and valeur not in (cible.get("notes") or ""):
                cible["notes"] = " ; ".join(filter(None, [cible.get("notes"), valeur]))
                change = True
            elif valeur not in (None, "") and cible.get(champ) in (None, ""):
                cible[champ] = valeur
                change = True
        indexer(cible)
        if change:
            cible["maj"] = aujourd_hui
            completees += 1
    prefixe = "C" if genre == "candidat" else "M"
    numeros = [int(f["ref"][1:]) for f in fiches if str(f.get("ref", "")).startswith(prefixe)
               and str(f["ref"])[1:].isdigit()]
    suivant = max(numeros, default=0) + 1
    for f in fiches:
        if not f.get("ref"):
            f["ref"] = f"{prefixe}{suivant:03d}"
            suivant += 1
    return fiches, ajoutees, completees


def lire(chemin, genre: str) -> tuple[list[dict], list[str]]:
    fiches, ecartees = [], []
    for brute in _brutes(Path(chemin)):
        fiche, sensibles = normaliser(brute, genre)
        fiches.append(fiche)
        ecartees += sensibles
    return fiches, ecartees


def valeur_cellule(fiche: dict, champ: str):
    v = fiche.get(champ)
    if champ in LISTES:
        return ", ".join(v or [])
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return "" if v is None else v


def ecrire(fiches: list[dict], genre: str, chemin, controle: list[tuple[str, object]]) -> None:
    from openpyxl.worksheet.datavalidation import DataValidation

    from .export import _entete, _neutraliser_formules
    schema = _schema(genre)
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Vivier" if genre == "candidat" else "Missions"
    _entete(feuille, [t for _, t, _, _ in schema], [w for _, _, w, _ in schema])
    for f in sorted(fiches, key=lambda f: f.get("ref", "")):
        feuille.append([valeur_cellule(f, champ) for champ, _, _, _ in schema])
        for i, (champ, _, _, _) in enumerate(schema, start=1):
            if isinstance(f.get(champ), date):
                feuille.cell(row=feuille.max_row, column=i).number_format = "DD/MM/YYYY"
    if fiches:
        colonne = [c for c, _, _, _ in schema].index("statut") + 1
        from openpyxl.utils import get_column_letter
        lettre = get_column_letter(colonne)
        validation = DataValidation(type="list", formula1='"' + ",".join(STATUTS[genre]) + '"', allow_blank=True)
        feuille.add_data_validation(validation)
        validation.add(f"{lettre}2:{lettre}{len(fiches) + 1}")
        feuille.auto_filter.ref = feuille.dimensions
    ctrl = classeur.create_sheet("Contrôle")
    _entete(ctrl, ["Point", "Valeur"], [40, 70])
    for point, valeur in controle:
        ctrl.append([point, str(valeur)])
    _neutraliser_formules(classeur)
    classeur.save(chemin)


def traiter(entrees: list, genre: str, existant=None, sortie=None, aujourd_hui: date | None = None):
    """Fusionne les fiches des entrées dans le classeur existant (s'il y en a un) et écrit le résultat."""
    anciennes = lire(existant, genre)[0] if existant and Path(existant).exists() else []
    nouvelles, ecartees = [], []
    for e in entrees:
        f, s = lire(e, genre)
        nouvelles += f
        ecartees += s
    fiches, ajoutees, completees = fusionner(anciennes, nouvelles, genre, aujourd_hui)
    nom = "candidats" if genre == "candidat" else "missions"
    controle = [
        ("Fiches lues", len(nouvelles)),
        (f"{nom.capitalize()} ajoutés" if genre == "candidat" else "Missions ajoutées", ajoutees),
        ("Fiches complétées", completees),
        (f"Total {nom}", len(fiches)),
        ("Sans compétence" if genre == "candidat" else "Sans compétence requise",
         sum(1 for f in fiches if not f.get("competences" if genre == "candidat" else "requises"))),
        ("Données sensibles écartées (jamais conservées)", ", ".join(sorted(set(ecartees))) or "aucune"),
    ]
    if genre == "candidat":
        hors = sorted({c for f in fiches for c in f.get("competences", []) if c not in competences.SYNONYMES})
        controle.append(("Compétences hors référentiel (comparées telles quelles)", ", ".join(hors) or "aucune"))
    ecrire(fiches, genre, sortie, controle)
    return controle
