"""Lecture d'un intitulé de poste : service, niveau hiérarchique, priorité de prospection.

Règles provisoires, à valider avec l'équipe commerciale. Chaque résultat garde sa source ;
rien n'est présenté comme une donnée vérifiée.
"""
from .texte import cle, contient

# Du plus haut (1) au plus bas (5). La première règle qui correspond l'emporte.
NIVEAUX = [
    (5, "Opérationnel", ["assistant", "assistante", "stagiaire", "alternant", "alternante", "apprenti", "intern"]),
    (1, "Direction générale", ["pdg", "ceo", "president", "presidente", "directeur general", "directrice generale",
                               "dg", "dga", "managing director", "general manager", "coo", "chief executive officer",
                               "chief operating officer"]),
    (2, "Direction", ["directeur", "directrice", "director", "head of", "head", "vp", "vice president", "vice presidente",
                      "chief", "cto", "cio", "cdo", "cfo", "cpo", "ciso", "rssi", "dsi", "drh", "daf"]),
    (3, "Management", ["responsable", "manager", "chef de", "cheffe de", "lead", "team lead", "leader", "superviseur",
                       "superviseure", "coordinateur", "coordinatrice", "pmo"]),
    (4, "Expert", ["architecte", "architect", "expert", "experte", "principal", "senior", "referent", "referente",
                   "consultant senior", "staff"]),
]
NIVEAU_DEFAUT = (5, "Opérationnel")

# L'ordre compte : Data avant SI pour « data engineer », Achats avant SI pour « acheteur IT ».
SERVICES = [
    ("Data", ["data", "donnees", "donnee", "bi", "business intelligence", "analytics", "machine learning", "ia", "ai",
              "intelligence artificielle", "cdo", "data science", "dataviz"]),
    ("Achats", ["achat", "achats", "acheteur", "acheteuse", "procurement", "purchasing", "sourcing", "cpo"]),
    ("RH", ["rh", "ressources humaines", "hr", "human resources", "talent", "talents", "recrutement", "recruteur",
            "recruteuse", "recruiter", "drh", "people"]),
    ("SI / IT", ["si", "dsi", "it", "informatique", "systeme d information", "systemes d information",
                 "digital", "numerique", "cto", "cio", "developpement", "developpeur", "developpeuse", "developer",
                 "software", "logiciel", "infrastructure", "cloud", "devops", "securite", "cyber", "ciso", "rssi",
                 "architecte", "architect", "tech", "technique", "engineering", "ingenierie logicielle", "applicatif",
                 "applications", "product owner", "scrum"]),
    ("Finance", ["finance", "financier", "financiere", "cfo", "daf", "comptable", "comptabilite", "controle de gestion",
                 "controller", "controlling", "tresorerie"]),
    ("Commercial", ["commercial", "commerciale", "sales", "vente", "ventes", "business development",
                    "business developer", "account", "key account", "grands comptes"]),
    ("Marketing / Communication", ["marketing", "communication", "brand", "marque"]),
    ("Juridique", ["juridique", "legal", "juriste", "compliance", "conformite"]),
    ("Opérations / Production", ["operations", "production", "supply", "supply chain", "logistique", "industriel",
                                 "industrielle", "qualite", "maintenance", "usine", "methodes"]),
]

# Cible d'une ESN qui place des consultants : décideurs SI et Data, puis Achats.
POINTS_SERVICE = {"SI / IT": 3, "Data": 3, "Achats": 2, "Opérations / Production": 1}
POINTS_NIVEAU = {1: 1, 2: 3, 3: 2, 4: 1, 5: 0}
# Direction générale trop haute pour un premier contact, sauf quand le titre porte la direction SI ou Data
# (ex. « DGA Produits (DSI | CIO) ») : elle compte alors comme une direction.
TITRES_DIRECTION_SI = ["dsi", "cio", "cto", "cdo"]
# Rôle indiqué dans le fichier (achats côté client) : le plus fort l'emporte.
POINTS_ROLE = {"Signataire": 3, "Appels d'offres / consultations": 3, "Commandes": 2, "Administratif": 1, "Facturation": 0}


def niveau(poste: str) -> tuple[int, str]:
    k = cle(poste)
    for rang, libelle, mots in NIVEAUX:
        if any(contient(k, cle(m)) for m in mots):
            return rang, libelle
    return NIVEAU_DEFAUT


def service(poste: str) -> str:
    k = cle(poste)
    for nom, mots in SERVICES:
        if any(contient(k, cle(m)) for m in mots):
            return nom
    return ""


def qualifier(contact: dict) -> dict:
    c = dict(contact)
    poste = c.get("poste", "")
    c["rang"], c["niveau"] = niveau(poste) if poste else (0, "Inconnu")
    service_fichier = c.get("service", "")
    deduit = service(poste) or service(service_fichier)
    if service_fichier:
        c["service_retenu"], c["source_service"] = service_fichier, "fichier"
        c["famille_service"] = service(service_fichier) or deduit
    elif deduit:
        c["service_retenu"], c["source_service"], c["famille_service"] = deduit, "déduit du poste", deduit
    elif c["rang"] == 1:
        c["service_retenu"], c["source_service"], c["famille_service"] = "Direction générale", "déduit du poste", "Direction générale"
    else:
        c["service_retenu"], c["source_service"], c["famille_service"] = "", "", ""
    pts_s = POINTS_SERVICE.get(c["famille_service"], 0)
    pts_n = POINTS_NIVEAU.get(c["rang"], 0)
    libelle_niveau = c["niveau"]
    if c["rang"] == 1 and any(contient(cle(poste), m) for m in TITRES_DIRECTION_SI):
        pts_n, libelle_niveau = POINTS_NIVEAU[2], f"{c['niveau']}, direction SI / Data"
    familles = [f for f in c.get("familles_role", "").split(", ") if f]
    pts_r, role_retenu = max(((POINTS_ROLE.get(f, 0), f) for f in familles), default=(0, ""))
    c["priorite"] = pts_s + pts_n + pts_r
    raisons = [f"rôle {role_retenu} (+{pts_r})"] if pts_r else []
    if pts_s:
        raisons.append(f"service {c['famille_service']} (+{pts_s})")
    if pts_n:
        raisons.append(f"niveau {libelle_niveau} (+{pts_n})")
    if not poste and not pts_r:
        raisons.append("poste inconnu")
    c["raison"] = ", ".join(raisons) or "hors cible"
    return c
