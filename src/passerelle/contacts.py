"""Chaîne complète : lecture → nettoyage → qualification → rattachement → classeur."""
from collections import Counter

from .export import STATUTS, ecrire
from .fonctions import qualifier
from .formats_mail import appliquer, deduire, resume
from .messages import charger, publipostage, rediger
from .suivi import calculer_relances
from .texte import cle
from .lecture import lire, lire_decisions
from .normalisation import dedoublonner, normaliser
from .organigramme import rattacher


DIFFERENTES = "Personnes différentes"


def traiter(entree, sortie, entreprise: str = "", decisions=None, lignes_en_plus=(), notes=(),
            contacts_modifies=None, formats_imposes=None, domaines=None,
            modeles=None, aujourd_hui=None) -> list[tuple[str, object]]:
    fichier = contacts_modifies or lire(entree)
    fichier.lignes.extend(lignes_en_plus)
    # Relecture d'un classeur Passerelle : les boîtes génériques sont dans leur propre onglet.
    for boite in lire(entree, "Boîtes génériques").lignes:
        boite["type"] = "Boîte générique"
        fichier.lignes.append(boite)
    precedentes = lire_decisions(entree) | (lire_decisions(decisions) if decisions else {})
    separes = frozenset(k for k, l in precedentes.items() if l.get("Décision") == DIFFERENTES)
    nettoyes = [normaliser(l, entreprise) for l in fichier.lignes]
    uniques, groupes = dedoublonner(nettoyes, separes)
    fusions = sum(len(g["membres"]) - 1 for g in groupes if g["cle"] not in separes)
    lignes_doublons = lignes_a_valider(groupes, precedentes)
    generiques = [c for c in uniques if c.get("generique")]
    contacts = rattacher([qualifier(c) for c in uniques if not c.get("generique")])
    formats = deduire(contacts, formats_imposes, domaines)
    mails_probables = appliquer(contacts, formats)
    statuts = {cle(s): s for s in STATUTS}
    for c in contacts:  # « contacté » saisi à la main vaut « Contacté »
        c["statut"] = statuts.get(cle(c.get("statut", "")), c.get("statut")) or "À contacter"
    relances = calculer_relances(contacts, aujourd_hui)
    redaction = rediger(contacts, charger(modeles))
    envois = publipostage(contacts)
    par_modele = Counter(c["modele_message"] for c in contacts)
    roles = Counter(f for c in contacts for f in c.get("familles_role", "").split(", ") if f)
    services = Counter(c.get("service_retenu") or "(non déterminé)" for c in contacts)
    controle = [
        ("Lignes lues", len(fichier.lignes)),
        ("Doublons fusionnés", fusions),
        ("Groupes de doublons à valider", sum(1 for l in lignes_doublons if l["Décision"] == "À valider")),
        ("Personnes uniques", len(contacts)),
        ("Boîtes génériques (onglet à part)", len(generiques)),
        ("Rôles repérés", ", ".join(f"{r} : {n}" for r, n in roles.most_common()) or "aucun"),
        ("Mails invalides (surlignés)", sum(1 for c in contacts if c.get("mail_invalide"))),
        ("Contacts sans mail", sum(1 for c in contacts if not c.get("email"))),
        ("Formats de mail par entreprise", resume(formats)),
        ("Mails probables proposés (à vérifier)",
         ", ".join(f"{f} : {n}" for f, n in mails_probables.most_common()) or "aucun"),
        ("Entreprises sans domaine connu (pas de mail probable)",
         ", ".join(sorted({c["entreprise"] for c in contacts if c.get("entreprise") and c["entreprise"] not in formats})) or "aucune"),
        ("Messages préparés, par modèle", ", ".join(f"{m} : {n}" for m, n in par_modele.most_common())),
        ("Notes LinkedIn de plus de 300 caractères (raccourcir le modèle)", redaction["trop_longues"]),
        ("Expéditeur à renseigner dans le fichier de modèles",
         ", ".join(redaction["expediteur_a_remplir"]) or "non, renseigné"),
        ("Lignes de publipostage (à contacter, avec une adresse)", len(envois)),
        ("Relances dues aujourd'hui", len(relances)),
        ("Contacts sans poste", sum(1 for c in contacts if not c.get("poste"))),
        ("Rattachements à vérifier", sum(1 for c in contacts if "vérifier" in c.get("confiance_rattachement", ""))),
        ("Colonnes reconnues", ", ".join(f"{v} → {k}" for k, v in fichier.association.items())),
        ("Colonnes recopiées telles quelles", ", ".join(fichier.ignorees) or "aucune"),
        ("Répartition par service", ", ".join(f"{s} : {n}" for s, n in services.most_common())),
        *notes,
        ("Avertissement", "Service, niveau, région et rattachement marqués « déduit » sont des hypothèses à vérifier."),
    ]
    ecrire(contacts, controle, sortie, generiques, lignes_doublons, envois, relances)
    return controle


def _liste(membres, champ):
    vus = []
    for m in membres:
        for v in str(m.get(champ, "")).split(" | "):
            if v.strip() and v.strip() not in vus:
                vus.append(v.strip())
    return " | ".join(vus)


def lignes_a_valider(groupes: list[dict], precedentes: dict[str, dict]) -> list[dict]:
    """Un groupe par ligne ; les décisions déjà prises sont reprises, y compris celles d'un classeur précédent."""
    lignes = {}
    for g in groupes:
        m = g["membres"]
        lignes[g["cle"]] = {
            "Décision": precedentes.get(g["cle"], {}).get("Décision") or "À valider",
            "Prénom": m[0].get("prenom", ""), "Nom": m[0].get("nom", ""), "Entreprise": m[0].get("entreprise", ""),
            "Motif": g["motif"], "Lignes": len(m), "Libellés d'origine": _liste(m, "nom_complet"),
            "Rôles": _liste(m, "role"), "Localisations": _liste(m, "localisation"), "Mails": _liste(m, "email"),
            "Clé": g["cle"],
        }
    for cle_, ligne in precedentes.items():
        lignes.setdefault(cle_, ligne)
    ordre = {"À valider": 0, DIFFERENTES: 1}
    return sorted(lignes.values(), key=lambda l: (ordre.get(l.get("Décision"), 2), l.get("Nom", ""), l.get("Prénom", "")))
