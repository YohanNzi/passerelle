"""Reconnaissance des en-têtes, quel que soit le fichier d'origine."""
from .texte import cle

SYNONYMES = {
    "prenom": ["prenom", "first name", "firstname", "given name"],
    "nom": ["nom", "last name", "lastname", "surname", "nom de famille"],
    "nom_complet": ["libelle d origine", "libelle", "nom complet", "full name", "name", "contact", "nom et prenom", "prenom nom"],
    "entreprise": ["entreprise", "societe", "company", "organisation", "organization", "employeur", "compte", "company name"],
    "poste": ["poste", "fonction", "titre", "title", "job title", "job_title", "current title", "intitule", "intitule de poste", "position", "headline"],
    "service": ["service", "departement", "department", "function", "sub function", "subfunction", "direction", "bu", "business unit", "pole"],
    "equipe": ["equipe", "team"],
    "localisation": ["localisation indiquee dans le libelle", "localisation", "location", "ville", "city", "lieu", "region", "zone geographique", "site"],
    "email": ["email", "e mail", "mail", "courriel", "adresse mail", "adresse e mail", "email address"],
    "role": ["role fichier", "role", "role precision", "precision", "role fonction"],
    "type": ["type", "type de contact"],
    "statut": ["statut", "statut de suivi"],
    "date_contact": ["date de contact"],
    "relance": ["relance prevue", "relance"],
    "notes": ["notes", "note"],
    "source_service_import": ["source service"],
    "source_poste": ["source poste"],
    "origine": ["origine du contact", "origine"],
    "seniorite": ["seniority", "seniorite", "niveau de seniorite"],
    "telephone": ["telephone", "phone", "tel", "mobile", "portable"],
    "domaine": ["domaine", "domain", "domaine mail", "domaine entreprise", "company domain", "site web", "website",
                "company website", "url site", "employment current company domain", "employment current company website"],
    "linkedin": ["linkedin", "url linkedin", "profil linkedin", "linkedin url", "linkedin profile", "profile url", "url"],
}

_INDEX = {cle(s): champ for champ, liste in SYNONYMES.items() for s in liste}

# Colonnes calculées par Passerelle : ignorées quand on relit un classeur qu'il a produit.
CALCULEES = {cle(t) for t in ["Priorité", "Raison", "Famille de rôle", "Niveau", "Source région",
                                  "Rattachement probable", "Confiance rattachement", "Recherche LinkedIn",
                                  "Recherche web", "Homonyme", "Mail probable", "Format de mail", "Fiabilité du mail", "Autres pistes",
                                  "Modèle", "Objet", "Message mail", "Note LinkedIn"]}


def champ_pour(entete) -> str | None:
    return _INDEX.get(cle(entete))


def associer(entetes: list) -> tuple[dict[int, str], list[str]]:
    """Renvoie {indice de colonne: champ} et la liste des colonnes non reconnues."""
    association: dict[int, str] = {}
    ignorees: list[str] = []
    for i, entete in enumerate(entetes):
        if entete is None or str(entete).strip() == "":
            continue
        if cle(entete) in CALCULEES:
            association[i] = "_calcule"
            continue
        champ = champ_pour(entete)
        if champ and champ not in association.values():
            association[i] = champ
        else:
            ignorees.append(str(entete).strip())
    return association, ignorees
