"""Brouillons de prospection : un mail et une note LinkedIn par contact, à partir de modèles modifiables.

Rien n'est envoyé : les messages vont dans le classeur, et l'onglet Publipostage sert au publipostage
Word → Outlook, que l'utilisateur lance lui-même.
"""
import shutil
import tomllib
from pathlib import Path

DEFAUT = Path(__file__).with_name("modeles_messages.toml")
LIMITE_LINKEDIN = 300
# Envois par lot : un gros volume d'un coup, surtout vers des adresses devinées, fait classer l'expéditeur en spam.
TAILLE_LOT = 50
EXPEDITEUR_A_REMPLIR = "[Votre"


class _Vide(dict):
    def __missing__(self, cle):  # une variable inconnue reste visible au lieu de faire échouer tout le classeur
        return "{" + cle + "}"


def copier_modeles(sortie: Path) -> None:
    shutil.copyfile(DEFAUT, sortie)


def charger(chemin: Path | None = None) -> dict:
    """Modèles par défaut, complétés et remplacés par ceux du fichier de l'utilisateur."""
    modeles = tomllib.loads(DEFAUT.read_text(encoding="utf-8"))
    if chemin:
        perso = tomllib.loads(Path(chemin).read_text(encoding="utf-8"))
        for section in ("expediteur", "commun"):
            modeles[section].update(perso.get(section, {}))
        for nom, modele in perso.get("modeles", {}).items():
            modeles["modeles"].setdefault(nom, {}).update(modele)
    return modeles


def choisir(c: dict) -> str:
    if c.get("famille_service") in ("SI / IT", "Data"):
        return "si_data"
    if c.get("famille_service") == "Achats":
        return "achats"
    if c.get("familles_role"):
        return "role_client"
    return "defaut"


def _remplir(texte: str, valeurs: dict) -> str:
    return texte.format_map(_Vide(valeurs)).strip()


def rediger(contacts: list[dict], modeles: dict) -> dict:
    """Remplit modèle, objet, mail et note LinkedIn. Renvoie des compteurs pour l'onglet Contrôle."""
    expediteur = {f"expediteur_{k}": v for k, v in modeles["expediteur"].items()}
    commun = modeles["commun"]
    trop_longues = 0
    for c in contacts:
        nom_modele = choisir(c)
        modele = modeles["modeles"].get(nom_modele) or modeles["modeles"]["defaut"]
        valeurs = {"prenom": c.get("prenom", ""), "nom": c.get("nom", ""), "entreprise": c.get("entreprise", ""),
                   "poste": c.get("poste", ""), **expediteur}
        valeurs["salutation"] = f"Bonjour {valeurs['prenom']}," if valeurs["prenom"] else "Bonjour,"
        valeurs["accroche"] = _remplir(commun["accroche"], valeurs) + " " if c.get("poste") else ""
        valeurs["signature"] = _remplir(commun["signature"], valeurs)
        c["modele_message"] = nom_modele
        c["objet"] = _remplir(modele["objet"], valeurs)
        c["message_mail"] = _remplir(modele["mail"], valeurs) + "\n\n" + commun["mention_opposition"]
        c["note_linkedin"] = _remplir(modele["linkedin"], valeurs)
        if len(c["note_linkedin"]) > LIMITE_LINKEDIN:
            trop_longues += 1
    a_remplir = [k for k, v in modeles["expediteur"].items() if str(v).startswith(EXPEDITEUR_A_REMPLIR)]
    return {"trop_longues": trop_longues, "expediteur_a_remplir": a_remplir}


def publipostage(contacts: list[dict]) -> list[dict]:
    """Contacts à contacter qui ont une adresse : le mail connu, sinon le mail probable."""
    lignes = []
    for c in contacts:
        if (c.get("statut") or "À contacter") != "À contacter":
            continue
        adresse = c.get("email") if c.get("email") and not c.get("mail_invalide") else c.get("mail_probable", "")
        if adresse:
            lignes.append({"Modèle": c.get("modele_message", ""), "Priorité": c.get("priorite", 0),
                           "Fiabilité du mail": c.get("fiabilite_mail", ""), "Prénom": c.get("prenom", ""),
                           "Nom": c.get("nom", ""), "Entreprise": c.get("entreprise", ""), "Poste": c.get("poste", ""),
                           "Adresse": adresse, "Objet": c.get("objet", ""), "Message": c.get("message_mail", "")})
    ordre = {"connu": 0, "indiquée": 1, "déduite": 2, "ambiguë": 3, "par défaut": 4}
    lignes.sort(key=lambda l: (l["Modèle"], -l["Priorité"], ordre.get(l["Fiabilité du mail"], 5)))
    rang: dict[str, int] = {}
    for l in lignes:
        rang[l["Modèle"]] = rang.get(l["Modèle"], 0) + 1
        l["Lot"] = (rang[l["Modèle"]] - 1) // TAILLE_LOT + 1
    return lignes
