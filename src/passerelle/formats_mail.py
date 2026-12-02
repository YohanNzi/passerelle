"""Déduction du format des adresses mail d'une entreprise à partir de quelques mails connus.

Quelques mails vérifiés (fichier ou enrichissement) suffisent souvent à repérer la règle
de l'entreprise (« prenom.nom », « 2 lettres du prénom + nom »…). Les adresses produites
sont des hypothèses : elles vont dans une colonne à part et ne remplacent jamais un mail connu.
"""
import re
from collections import Counter

from .texte import sans_accents

# Nom lisible → construction à partir du prénom (p) et du nom (n) déjà nettoyés.
FORMATS = {
    "prenom.nom": lambda p, n: f"{p}.{n}",
    "p.nom": lambda p, n: f"{p[0]}.{n}",
    "pnom": lambda p, n: f"{p[0]}{n}",
    "pr+nom": lambda p, n: f"{p[:2]}{n}",
    "prenomnom": lambda p, n: f"{p}{n}",
    "prenom_nom": lambda p, n: f"{p}_{n}",
    "prenom-nom": lambda p, n: f"{p}-{n}",
    "nom.prenom": lambda p, n: f"{n}.{p}",
    "nomprenom": lambda p, n: f"{n}{p}",
    "nom.p": lambda p, n: f"{n}.{p[0]}",
    "nomp": lambda p, n: f"{n}{p[0]}",
    "prenom": lambda p, n: p,
    "nom": lambda p, n: n,
}


def _variantes(texte: str) -> list[str]:
    """Forme d'adresse d'un prénom ou d'un nom : la première garde les tirets, la seconde les retire."""
    t = re.sub(r"[\s'’.]+", "", sans_accents(texte or "").lower())
    t = re.sub(r"[^a-z0-9-]", "", t)
    return list(dict.fromkeys([t, t.replace("-", "")])) if len(t.replace("-", "")) >= 2 else []


def formats_correspondants(prenom: str, nom: str, partie_locale: str) -> set[str]:
    return {nom_f for nom_f, f in FORMATS.items()
            for p in _variantes(prenom) for n in _variantes(nom) if f(p, n) == partie_locale}


def deduire(contacts: list[dict]) -> dict[str, dict]:
    """Par entreprise : format retenu, domaine, nombre de mails qui l'appuient. Rien si c'est ambigu."""
    par_entreprise: dict[str, list[dict]] = {}
    for c in contacts:
        if c.get("email") and not c.get("mail_invalide") and c.get("entreprise"):
            par_entreprise.setdefault(c["entreprise"], []).append(c)
    resultats = {}
    for entreprise, connus in par_entreprise.items():
        domaine, _ = Counter(c["email"].split("@")[1] for c in connus).most_common(1)[0]
        sur_domaine = [c for c in connus if c["email"].endswith("@" + domaine)]
        votes = Counter(f for c in sur_domaine
                        for f in formats_correspondants(c.get("prenom", ""), c.get("nom", ""), c["email"].split("@")[0]))
        classes = votes.most_common()
        if not classes:
            continue
        meilleur, appuis = classes[0]
        if len(classes) > 1 and classes[1][1] == appuis:  # deux règles expliquent autant les exemples
            continue
        resultats[entreprise] = {"format": meilleur, "domaine": domaine, "appuis": appuis, "total": len(sur_domaine)}
    return resultats


def lire_imposes(valeurs: list[str], source: str) -> dict[str, dict]:
    """« Entreprise=prenom.nom@domaine.fr » → règle imposée, qui l'emporte sur la déduction."""
    imposes = {}
    for v in valeurs or []:
        entreprise, _, regle = v.rpartition("=")
        fmt, _, domaine = regle.partition("@")
        if not entreprise.strip() or fmt not in FORMATS or "." not in domaine:
            raise ValueError(f"Format de mail illisible : « {v} ». Attendu : Entreprise=format@domaine, "
                             f"avec un format parmi {', '.join(FORMATS)}.")
        imposes[entreprise.strip()] = {"format": fmt, "domaine": domaine.strip().lower(), "source": source}
    return imposes


def appliquer(contacts: list[dict], formats: dict[str, dict]) -> int:
    """Remplit « mail probable » pour les contacts sans mail. Renvoie le nombre d'adresses proposées."""
    proposes = 0
    for c in contacts:
        regle = formats.get(c.get("entreprise", ""))
        c["mail_probable"], c["format_mail"] = "", ""
        if not regle or c.get("email"):
            continue
        prenoms, noms = _variantes(c.get("prenom", "")), _variantes(c.get("nom", ""))
        if not prenoms or not noms:
            continue
        locale = FORMATS[regle["format"]](prenoms[0], noms[0])
        c["mail_probable"] = f"{locale}@{regle['domaine']}"
        brut = f"{c.get('prenom', '')}|{c.get('nom', '')}".strip()
        compose = " ; nom composé, à vérifier" if re.search(r"[\s'’-]", brut) else ""
        origine = regle.get("source") or f"déduit de {regle['appuis']}/{regle['total']} mails connus"
        c["format_mail"] = f"{regle['format']}@{regle['domaine']} ({origine}{compose})"
        proposes += 1
    return proposes


def resume(formats: dict[str, dict]) -> str:
    return ", ".join(f"{e} : {r['format']}@{r['domaine']} ({r.get('source') or str(r['appuis']) + '/' + str(r['total'])})"
                     for e, r in sorted(formats.items())) or "aucun"
