"""Classeur de sortie : Contacts, Organigramme, Contrôle."""
from urllib.parse import quote_plus

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .organigramme import arbre, nom_affiche

DECISIONS = ["À valider", "Même personne", "Personnes différentes"]
COLONNES_DOUBLONS = [("Décision", 22), ("Prénom", 14), ("Nom", 18), ("Entreprise", 16), ("Motif", 26), ("Lignes", 8),
                     ("Libellés d'origine", 50), ("Rôles", 30), ("Localisations", 20), ("Mails", 30), ("Clé", 30)]
STATUTS = ["À contacter", "Contacté", "Relance J+7", "Réponse", "RDV", "Refus", "Ne pas contacter"]

COLONNES = [
    ("Priorité", "priorite", 9), ("Raison", "raison", 34), ("Prénom", "prenom", 14), ("Nom", "nom", 16),
    ("Entreprise", "entreprise", 20), ("Rôle (fichier)", "role", 22), ("Famille de rôle", "familles_role", 26),
    ("Poste", "poste", 36), ("Service", "service_retenu", 20),
    ("Source service", "source_service", 16), ("Niveau", "niveau", 18), ("Équipe", "equipe", 16),
    ("Région", "region", 22), ("Source région", "source_region", 22), ("Homonyme", "homonyme", 14),
    ("Rattachement probable", "rattachement", 26),
    ("Confiance rattachement", "confiance_rattachement", 30), ("Source poste", "source_poste", 18), ("Origine du contact", "origine", 18), ("Email", "email", 28), ("Mail probable", "mail_probable", 28), ("Fiabilité du mail", "fiabilite_mail", 13), ("Autres pistes", "autres_pistes", 40), ("Format de mail", "format_mail", 30), ("Domaine", "domaine", 20), ("Téléphone", "telephone", 15),
    ("LinkedIn", "linkedin", 30), ("Recherche LinkedIn", None, 12), ("Recherche web", None, 12),
    ("Statut", "statut", 14), ("Date de contact", "date_contact", 14), ("Relance prévue", "relance", 14),
    ("Notes", "notes", 30), ("Modèle", "modele_message", 12), ("Objet", "objet", 36),
    ("Message mail", "message_mail", 60), ("Note LinkedIn", "note_linkedin", 50),
]
COLONNES_PUBLIPOSTAGE = [("Modèle", 12), ("Lot", 6), ("Priorité", 9), ("Fiabilité du mail", 13), ("Prénom", 14), ("Nom", 16),
                         ("Entreprise", 18), ("Poste", 30), ("Adresse", 32), ("Objet", 40), ("Message", 80)]
COLONNES_RELANCES = [("Relance prévue", "relance", 14), ("Priorité", "priorite", 9), ("Prénom", "prenom", 14),
                     ("Nom", "nom", 16), ("Entreprise", "entreprise", 18), ("Poste", "poste", 30),
                     ("Statut", "statut", 14), ("Date de contact", "date_contact", 14), ("Email", "email", 28),
                     ("Mail probable", "mail_probable", 28), ("Notes", "notes", 40)]
FORMAT_DATE = "DD/MM/YYYY"
LIEN = Font(color="0563C1", underline="single")
ENTETE = Font(bold=True, color="FFFFFF")


def recherches(c: dict) -> tuple[str, str]:
    """Liens de recherche à ouvrir à la main : rien n'est collecté automatiquement."""
    personne = " ".join(p for p in (c.get("prenom"), c.get("nom")) if p)
    if not personne:
        return "", ""
    entreprise = c.get("entreprise", "")
    linkedin = "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(f"{personne} {entreprise}".strip())
    web = "https://www.google.com/search?q=" + quote_plus(f'"{personne}" {entreprise}'.strip())
    return linkedin, web
FOND = PatternFill("solid", fgColor="1F4E78")
ALERTE = PatternFill("solid", fgColor="FCE4D6")


def _entete(feuille, titres, largeurs):
    feuille.append(titres)
    for i, largeur in enumerate(largeurs, start=1):
        cellule = feuille.cell(row=1, column=i)
        cellule.font, cellule.fill = ENTETE, FOND
        cellule.alignment = Alignment(vertical="center", wrap_text=True)
        feuille.column_dimensions[get_column_letter(i)].width = largeur
    feuille.freeze_panes = "A2"


def ecrire(contacts: list[dict], controle: list[tuple[str, object]], chemin, generiques: list[dict] = (),
           doublons: list[dict] = (), envois: list[dict] = (), relances: list[dict] = ()) -> None:
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Contacts"
    autres = sorted({k for c in contacts for k in c.get("_autres", {})})
    _entete(feuille, [t for t, _, _ in COLONNES] + autres, [w for _, _, w in COLONNES] + [18] * len(autres))
    tries = sorted(contacts, key=lambda c: (-c.get("priorite", 0), c.get("entreprise", ""), c.get("rang") or 9, c.get("nom", "")))
    i_statut = [t for t, _, _ in COLONNES].index("Statut") + 1
    i_email = [t for t, _, _ in COLONNES].index("Email") + 1
    i_lk = [t for t, _, _ in COLONNES].index("Recherche LinkedIn") + 1
    for n, c in enumerate(tries, start=2):
        valeurs = [c.get(champ, "") if champ else "" for _, champ, _ in COLONNES]
        valeurs[i_statut - 1] = c.get("statut") or "À contacter"
        feuille.append(valeurs + [c.get("_autres", {}).get(k, "") for k in autres])
        for decalage, url in enumerate(recherches(c)):
            if url:
                cellule = feuille.cell(row=n, column=i_lk + decalage, value="Ouvrir")
                cellule.hyperlink, cellule.font = url, LIEN
        if c.get("mail_invalide"):
            feuille.cell(row=n, column=i_email).fill = ALERTE
        for titre in ("Date de contact", "Relance prévue"):
            feuille.cell(row=n, column=[t for t, _, _ in COLONNES].index(titre) + 1).number_format = FORMAT_DATE
    if tries:
        lettre = get_column_letter(i_statut)
        validation = DataValidation(type="list", formula1='"' + ",".join(STATUTS) + '"', allow_blank=True)
        feuille.add_data_validation(validation)
        validation.add(f"{lettre}2:{lettre}{len(tries) + 1}")
        feuille.auto_filter.ref = feuille.dimensions

    pub = classeur.create_sheet("Publipostage")
    _entete(pub, [t for t, _ in COLONNES_PUBLIPOSTAGE], [w for _, w in COLONNES_PUBLIPOSTAGE])
    for ligne in envois:
        pub.append([ligne.get(t, "") for t, _ in COLONNES_PUBLIPOSTAGE])
    if envois:
        pub.auto_filter.ref = pub.dimensions

    rel = classeur.create_sheet("À relancer")
    _entete(rel, [t for t, _, _ in COLONNES_RELANCES], [w for _, _, w in COLONNES_RELANCES])
    for c in relances:
        rel.append([c.get(champ, "") for _, champ, _ in COLONNES_RELANCES])
        for col in (1, 8):
            rel.cell(row=rel.max_row, column=col).number_format = FORMAT_DATE

    org = classeur.create_sheet("Organigramme")
    _entete(org, ["Entreprise", "Organigramme probable", "Poste", "Service", "Confiance"], [22, 50, 40, 22, 34])
    for profondeur, c in arbre(contacts):
        org.append([c.get("entreprise", ""), "    " * profondeur + ("└ " if profondeur else "") + nom_affiche(c),
                    c.get("poste", ""), c.get("service_retenu", ""), c.get("confiance_rattachement", "")])

    if generiques:
        boites = classeur.create_sheet("Boîtes génériques")
        _entete(boites, ["Libellé d'origine", "Rôle (fichier)", "Famille de rôle", "Entreprise", "Email"], [45, 30, 30, 20, 30])
        for c in generiques:
            boites.append([c.get("nom_complet", ""), c.get("role", ""), c.get("familles_role", ""),
                           c.get("entreprise", ""), c.get("email", "")])

    if doublons:
        dbl = classeur.create_sheet("Doublons à valider")
        _entete(dbl, [t for t, _ in COLONNES_DOUBLONS], [w for _, w in COLONNES_DOUBLONS])
        for ligne in doublons:
            dbl.append([ligne.get(t, "") for t, _ in COLONNES_DOUBLONS])
            if ligne.get("Décision") == "À valider":
                dbl.cell(row=dbl.max_row, column=1).fill = ALERTE
        validation = DataValidation(type="list", formula1='"' + ",".join(DECISIONS) + '"', allow_blank=False)
        dbl.add_data_validation(validation)
        validation.add(f"A2:A{len(doublons) + 1}")
        dbl.auto_filter.ref = dbl.dimensions
        dbl.column_dimensions["K"].hidden = True  # clé technique, utilisée pour reprendre les décisions

    ctrl = classeur.create_sheet("Contrôle")
    _entete(ctrl, ["Point", "Valeur"], [40, 70])
    for point, valeur in controle:
        ctrl.append([point, str(valeur)])
    _neutraliser_formules(classeur)
    classeur.save(chemin)


def _neutraliser_formules(classeur) -> None:
    """Passerelle n'écrit aucune formule : une valeur qui commence par « = » (venue d'un fichier ou d'un
    enrichissement) reste du texte, pour qu'Excel ne l'exécute pas à l'ouverture."""
    for feuille in classeur.worksheets:
        for ligne in feuille.iter_rows():
            for cellule in ligne:
                if cellule.data_type == "f":
                    cellule.data_type = "s"
