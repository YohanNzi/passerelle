"""Suivi des prises de contact : dates lisibles et relances à J+7."""
import re
from datetime import date, datetime, timedelta

DELAI_RELANCE = 7
A_RELANCER = {"Contacté", "Relance J+7"}


def lire_date(valeur) -> date | None:
    """Date saisie dans Excel (cellule date, « 2026-12-02 », « 02/12/2026 ») ; None si illisible ou vide."""
    if isinstance(valeur, datetime):
        return valeur.date()
    if isinstance(valeur, date):
        return valeur
    texte = str(valeur or "").strip()
    for motif, ordre in ((r"(\d{4})-(\d{1,2})-(\d{1,2})", "amj"), (r"(\d{1,2})/(\d{1,2})/(\d{4})", "jma")):
        m = re.match(motif, texte)
        if m:
            a, b, c = (int(x) for x in m.groups())
            annee, mois, jour = (a, b, c) if ordre == "amj" else (c, b, a)
            try:
                return date(annee, mois, jour)
            except ValueError:
                return None
    return None


def calculer_relances(contacts: list[dict], aujourd_hui: date | None = None) -> list[dict]:
    """Convertit les dates, propose une relance à J+7 après un contact, renvoie les relances dues."""
    aujourd_hui = aujourd_hui or date.today()
    dues = []
    for c in contacts:
        c["date_contact"] = lire_date(c.get("date_contact")) or c.get("date_contact") or ""
        c["relance"] = lire_date(c.get("relance")) or c.get("relance") or ""
        if isinstance(c["date_contact"], date) and not c["relance"] and c.get("statut") in A_RELANCER:
            c["relance"] = c["date_contact"] + timedelta(days=DELAI_RELANCE)
        if c.get("statut") in A_RELANCER and isinstance(c["relance"], date) and c["relance"] <= aujourd_hui:
            dues.append(c)
    return sorted(dues, key=lambda c: (c["relance"], -c.get("priorite", 0)))
