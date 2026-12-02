"""Mail probable : deviner l'adresse d'un contact à partir du domaine et du format de son entreprise.

Pour chaque entreprise, du plus fiable au moins fiable :
- domaine : celui indiqué (option -D), sinon celui des mails connus (hors messageries personnelles),
  sinon celui du site web (colonne Domaine) ;
- format : imposé avec sa source, sinon déduit des mails connus, sinon le plus courant (prenom.nom).
Les adresses produites sont des pistes : elles vont dans une colonne à part, avec leur fiabilité,
et ne remplacent jamais un mail connu.
"""
import re
from collections import Counter

from .texte import cle, sans_accents

# Du plus courant au plus rare dans les entreprises françaises : sert de format par défaut et à départager.
FORMATS = {
    "prenom.nom": lambda p, n: f"{p}.{n}",
    "pnom": lambda p, n: f"{p[0]}{n}",
    "p.nom": lambda p, n: f"{p[0]}.{n}",
    "prenomnom": lambda p, n: f"{p}{n}",
    "nom.prenom": lambda p, n: f"{n}.{p}",
    "prenom_nom": lambda p, n: f"{p}_{n}",
    "prenom-nom": lambda p, n: f"{p}-{n}",
    "nom": lambda p, n: n,
    "nomp": lambda p, n: f"{n}{p[0]}",
    "nom.p": lambda p, n: f"{n}.{p[0]}",
    "pr+nom": lambda p, n: f"{p[:2]}{n}",
    "nomprenom": lambda p, n: f"{n}{p}",
    "prenom": lambda p, n: p,
}
ORDRE = list(FORMATS)
AUTRES_PISTES = 3
# Messageries personnelles : un mail perso ne dit rien du domaine de l'entreprise.
MESSAGERIES = {"gmail.com", "googlemail.com", "hotmail.com", "hotmail.fr", "outlook.com", "outlook.fr", "live.com",
               "live.fr", "msn.com", "yahoo.com", "yahoo.fr", "icloud.com", "me.com", "aol.com", "orange.fr",
               "wanadoo.fr", "free.fr", "sfr.fr", "neuf.fr", "laposte.net", "bbox.fr", "proton.me", "protonmail.com",
               "gmx.fr", "gmx.com"}


def _variantes(texte: str) -> list[str]:
    """Forme d'adresse d'un prénom ou d'un nom : la première garde les tirets, la seconde les retire."""
    t = re.sub(r"[\s'’.]+", "", sans_accents(texte or "").lower())
    t = re.sub(r"[^a-z0-9-]", "", t)
    return list(dict.fromkeys([t, t.replace("-", "")])) if len(t.replace("-", "")) >= 2 else []


def domaine_propre(valeur: str) -> str:
    """« https://www.exemple.fr/contact » ou « contact@exemple.fr » → « exemple.fr »."""
    d = (valeur or "").strip().lower().split("@")[-1]
    d = re.sub(r"^[a-z]+://", "", d).split("/")[0].split("?")[0]
    d = re.sub(r"^www\d?\.", "", d)
    return d if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", d) else ""


def formats_correspondants(prenom: str, nom: str, partie_locale: str) -> set[str]:
    return {nom_f for nom_f, f in FORMATS.items()
            for p in _variantes(prenom) for n in _variantes(nom) if f(p, n) == partie_locale}


def _lire_paires(valeurs: list[str], quoi: str) -> list[tuple[str, str]]:
    paires = []
    for v in valeurs or []:
        entreprise, _, valeur = v.rpartition("=")
        if not entreprise.strip() or not valeur.strip():
            raise ValueError(f"{quoi} illisible : « {v} ». Attendu : Entreprise=valeur.")
        paires.append((entreprise.strip(), valeur.strip()))
    return paires


def lire_imposes(valeurs: list[str], source: str) -> dict[str, dict]:
    """« Entreprise=prenom.nom@domaine.fr » → format imposé, qui l'emporte sur la déduction."""
    imposes = {}
    for entreprise, regle in _lire_paires(valeurs, "Format de mail"):
        fmt, _, domaine = regle.partition("@")
        if fmt not in FORMATS or not domaine_propre(domaine):
            raise ValueError(f"Format de mail illisible : « {entreprise}={regle} ». Attendu : Entreprise=format@domaine, "
                             f"avec un format parmi {', '.join(FORMATS)}.")
        imposes[cle(entreprise)] = {"format": fmt, "domaine": domaine_propre(domaine), "source": source}
    return imposes


def lire_domaines(valeurs: list[str]) -> dict[str, str]:
    """« Entreprise=exemple.fr » → domaine des adresses de l'entreprise."""
    domaines = {}
    for entreprise, domaine in _lire_paires(valeurs, "Domaine"):
        if not domaine_propre(domaine):
            raise ValueError(f"Domaine illisible : « {entreprise}={domaine} ».")
        domaines[cle(entreprise)] = domaine_propre(domaine)
    return domaines


def deduire(contacts: list[dict], imposes: dict | None = None, domaines: dict | None = None) -> dict[str, dict]:
    """Par entreprise : format, domaine, fiabilité et origine de la règle."""
    imposes = {cle(k): v for k, v in (imposes or {}).items()}
    domaines = {cle(k): v for k, v in (domaines or {}).items()}
    par_entreprise: dict[str, list[dict]] = {}
    for c in contacts:
        if c.get("entreprise"):
            par_entreprise.setdefault(c["entreprise"], []).append(c)
    regles = {}
    for entreprise, membres in par_entreprise.items():
        k = cle(entreprise)
        if k in imposes:
            regles[entreprise] = {**imposes[k], "fiabilite": "indiquée", "autres": []}
            continue
        connus = [c for c in membres if c.get("email") and not c.get("mail_invalide")
                  and c["email"].split("@")[1] not in MESSAGERIES]
        if k in domaines:
            domaine, origine_domaine = domaines[k], "domaine indiqué"
        elif connus:
            domaine = Counter(c["email"].split("@")[1] for c in connus).most_common(1)[0][0]
            origine_domaine = "domaine des mails connus"
        else:
            sites = Counter(d for d in (domaine_propre(c.get("domaine", "")) for c in membres) if d and d not in MESSAGERIES)
            if not sites:
                continue
            domaine, origine_domaine = sites.most_common(1)[0][0], "domaine du site, peut différer de celui des mails"
        sur_domaine = [c for c in connus if c["email"].endswith("@" + domaine)]
        votes = Counter(f for c in sur_domaine
                        for f in formats_correspondants(c.get("prenom", ""), c.get("nom", ""), c["email"].split("@")[0]))
        if votes:
            maxi = max(votes.values())
            ex_aequo = sorted((f for f, n in votes.items() if n == maxi), key=ORDRE.index)
            fmt = ex_aequo[0]
            if len(ex_aequo) == 1:
                fiabilite, autres = "déduite", []
                origine = f"déduit de {maxi}/{len(sur_domaine)} mails connus"
            else:
                fiabilite, autres = "ambiguë", ex_aequo[1:]
                origine = f"{len(ex_aequo)} formats expliquent les mails connus"
        else:
            fmt, fiabilite = ORDRE[0], "par défaut"
            autres = ORDRE[1:1 + AUTRES_PISTES]
            origine = "format le plus courant, aucun mail connu pour le confirmer"
        regles[entreprise] = {"format": fmt, "domaine": domaine, "fiabilite": fiabilite, "autres": autres,
                              "source": f"{origine} ; {origine_domaine}"}
    return regles


def appliquer(contacts: list[dict], regles: dict[str, dict]) -> Counter:
    """Remplit mail probable, fiabilité, format et autres pistes. Renvoie le nombre d'adresses par fiabilité."""
    compte = Counter()
    for c in contacts:
        c["mail_probable"] = c["format_mail"] = c["autres_pistes"] = ""
        c["fiabilite_mail"] = "connu" if c.get("email") and not c.get("mail_invalide") else ""
        regle = regles.get(c.get("entreprise", ""))
        if c["fiabilite_mail"] or not regle:
            continue
        prenoms, noms = _variantes(c.get("prenom", "")), _variantes(c.get("nom", ""))
        if not prenoms or not noms:
            continue
        p, n, d = prenoms[0], noms[0], regle["domaine"]
        c["mail_probable"] = f"{FORMATS[regle['format']](p, n)}@{d}"
        c["fiabilite_mail"] = regle["fiabilite"]
        compose = re.search(r"[\s'’-]", f"{c.get('prenom', '')}|{c.get('nom', '')}")
        c["format_mail"] = f"{regle['format']}@{d} ({regle['source']}{' ; nom composé, à vérifier' if compose else ''})"
        pistes = [f"{FORMATS[f](p, n)}@{d}" for f in regle["autres"]]
        c["autres_pistes"] = " ; ".join(x for x in dict.fromkeys(pistes) if x != c["mail_probable"])
        compte[regle["fiabilite"]] += 1
    return compte


def resume(regles: dict[str, dict]) -> str:
    return ", ".join(f"{e} : {r['format']}@{r['domaine']} ({r['fiabilite']})" for e, r in sorted(regles.items())) or "aucun"
