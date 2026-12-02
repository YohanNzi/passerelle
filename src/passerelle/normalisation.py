"""Nettoyage : noms, mails, régions, doublons."""
import re

from .texte import cle, contient

PARTICULES = {"de", "du", "des", "la", "le", "van", "von", "der", "di", "da", "d'"}

REGIONS = [
    "Auvergne-Rhône-Alpes", "Bourgogne-Franche-Comté", "Bretagne", "Centre-Val de Loire", "Corse",
    "Grand Est", "Hauts-de-France", "Île-de-France", "Normandie", "Nouvelle-Aquitaine", "Occitanie",
    "Pays de la Loire", "Provence-Alpes-Côte d'Azur",
]
# Repères anglais fréquents sur les profils.
ALIAS_REGIONS = {"paris area": "Île-de-France", "greater paris": "Île-de-France", "ile de france": "Île-de-France",
                 "paca": "Provence-Alpes-Côte d'Azur", "aura": "Auvergne-Rhône-Alpes"}
VILLES = {
    "paris": "Île-de-France", "la defense": "Île-de-France", "boulogne billancourt": "Île-de-France",
    "issy les moulineaux": "Île-de-France", "nanterre": "Île-de-France", "saint denis": "Île-de-France",
    "courbevoie": "Île-de-France", "massy": "Île-de-France", "velizy": "Île-de-France", "roissy": "Île-de-France",
    "toulouse": "Occitanie", "blagnac": "Occitanie", "colomiers": "Occitanie", "montpellier": "Occitanie",
    "lyon": "Auvergne-Rhône-Alpes", "grenoble": "Auvergne-Rhône-Alpes", "clermont ferrand": "Auvergne-Rhône-Alpes",
    "marseille": "Provence-Alpes-Côte d'Azur", "nice": "Provence-Alpes-Côte d'Azur", "sophia antipolis": "Provence-Alpes-Côte d'Azur",
    "aix en provence": "Provence-Alpes-Côte d'Azur", "bordeaux": "Nouvelle-Aquitaine", "pau": "Nouvelle-Aquitaine",
    "nantes": "Pays de la Loire", "angers": "Pays de la Loire", "rennes": "Bretagne", "brest": "Bretagne",
    "lille": "Hauts-de-France", "strasbourg": "Grand Est", "nancy": "Grand Est", "metz": "Grand Est",
    "rouen": "Normandie", "caen": "Normandie", "dijon": "Bourgogne-Franche-Comté", "tours": "Centre-Val de Loire",
    "orleans": "Centre-Val de Loire", "ajaccio": "Corse", "annecy": "Auvergne-Rhône-Alpes",
    "merignac": "Nouvelle-Aquitaine", "vannes": "Bretagne", "trappes": "Île-de-France",
}
MAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def nom_propre(valeur: str) -> str:
    def mot(m: str, premier: bool) -> str:
        if not premier and m.lower() in PARTICULES:
            return m.lower()
        return "-".join(p[:1].upper() + p[1:].lower() for p in m.split("-"))
    mots = valeur.split()
    return " ".join(mot(m, i == 0) for i, m in enumerate(mots))


def separer_nom_complet(complet: str) -> tuple[str, str]:
    """« Jean DUPONT » ou « Jean Dupont » → (prénom, nom). Les mots en capitales sont le nom."""
    mots = complet.split()
    if len(mots) < 2:
        return "", complet
    capitales = [m for m in mots if m.isupper() and len(m) > 1]
    if capitales and len(capitales) < len(mots):
        return " ".join(m for m in mots if m not in capitales), " ".join(capitales)
    return mots[0], " ".join(mots[1:])


def region(localisation: str) -> str:
    k = cle(localisation)
    if not k:
        return ""
    for r in REGIONS:
        if contient(k, cle(r)):
            return r
    for alias, r in ALIAS_REGIONS.items():
        if contient(k, alias):
            return r
    for ville, r in VILLES.items():
        if contient(k, ville):
            return r
    return ""


def mail_valide(mail: str) -> bool:
    return bool(MAIL.match(mail.lower())) if mail else False


ROLES = [  # (famille, mots) : un libellé peut en cumuler plusieurs (« AO et Commandes »)
    ("Signataire", ["sign", "signataire", "signature"]),
    ("Appels d'offres / consultations", ["ao", "consultation", "consultations", "appel d offres", "appels d offres"]),
    ("Commandes", ["commande", "commandes", "cde", "cdes", "adv"]),
    ("Facturation", ["facturation", "factures", "facture"]),
    ("Administratif", ["adm", "administratif", "administration"]),
]


def roles(texte: str) -> list[str]:
    k = cle(texte)
    return [famille for famille, mots in ROLES if any(contient(k, m) for m in mots)]


def est_generique(c: dict) -> bool:
    return cle(c.get("type", "")).startswith(("boite", "generique")) or (
        not c.get("prenom") and not c.get("nom") and c.get("nom_complet", "").lstrip().startswith(("_", "(")))


def normaliser(ligne: dict, entreprise: str = "") -> dict:
    c = dict(ligne)
    if entreprise and not c.get("entreprise"):
        c["entreprise"] = entreprise
    # Relecture d'un classeur Passerelle : un service déduit n'est pas une donnée du fichier.
    if c.get("source_service_import") and c["source_service_import"] != "fichier":
        c["service"] = ""
    c["origine"] = c.get("origine") or "fichier"
    c["generique"] = est_generique(c)
    c["familles_role"] = ", ".join(roles(c.get("role", "")))
    if c.get("nom_complet") and not (c.get("nom") or c.get("prenom")) and not c["generique"]:
        c["prenom"], c["nom"] = separer_nom_complet(c["nom_complet"])
    c["prenom"] = nom_propre(c.get("prenom", ""))
    c["nom"] = nom_propre(c.get("nom", ""))
    c["email"] = c.get("email", "").strip().lower()
    c["mail_invalide"] = bool(c["email"]) and not mail_valide(c["email"])
    loc = c.get("localisation", "")
    trouvee = region(loc)
    if trouvee:
        c["region"], c["source_region"] = trouvee, "déduit de la localisation"
    else:
        c["region"], c["source_region"] = loc, ("fichier" if loc else "")
    return c


def cle_contact(c: dict) -> str:
    if c.get("email") and not c.get("mail_invalide"):
        return c["email"]
    return "|".join(cle(c.get(k, "")) for k in ("prenom", "nom", "entreprise"))


def dedoublonner(contacts: list[dict], separes=frozenset()) -> tuple[list[dict], list[dict]]:
    """Garde la première occurrence et complète ses champs vides avec les doublons.

    Renvoie les contacts et les groupes de doublons (pour validation). Les clés de `separes`
    ont été déclarées « personnes différentes » : leurs lignes restent séparées.
    """
    gardes: dict[str, dict] = {}
    groupes: dict[str, dict] = {}
    for c in contacts:
        k = cle_contact(c)
        if k.strip("|") == "" or c.get("generique"):
            gardes[f"_vide{len(gardes)}"] = c
            continue
        if k in gardes or k in groupes:
            groupe = groupes.setdefault(k, {"cle": k, "membres": [dict(gardes[k])],
                                            "motif": "même mail" if "@" in k else "même prénom, nom et entreprise"})
            groupe["membres"].append(dict(c))
            if k in separes:
                c["homonyme"] = "oui (validé)"
                gardes[k]["homonyme"] = "oui (validé)"
                gardes[f"{k}#{len(groupe['membres'])}"] = c
                continue
            for champ in ("role", "familles_role", "nom_complet"):
                deja = [v.strip() for v in str(gardes[k].get(champ, "")).split(" | ") if v.strip()]
                if c.get(champ) and c[champ] not in deja:
                    gardes[k][champ] = " | ".join(deja + [c[champ]])
            for champ, valeur in c.items():
                if valeur and not gardes[k].get(champ):
                    gardes[k][champ] = valeur
        else:
            gardes[k] = c
    return list(gardes.values()), list(groupes.values())
