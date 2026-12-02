"""Rattachement probable de chaque contact, déduit des niveaux au sein d'un même service.

C'est une hypothèse de lecture, jamais un fait : la colonne de confiance le dit.
"""
from collections import defaultdict

from .texte import cle

# Si un service n'a pas de responsable dans le fichier, service sous lequel il est le plus souvent placé.
SERVICE_PARENT = {"Data": "SI / IT"}


def nom_affiche(c: dict) -> str:
    return " ".join(p for p in (c.get("prenom"), c.get("nom")) if p) or c.get("nom_complet", "?")


def rattacher(contacts: list[dict]) -> list[dict]:
    par_entreprise = defaultdict(list)
    for c in contacts:
        par_entreprise[cle(c.get("entreprise", ""))].append(c)
    for groupe in par_entreprise.values():
        dirigeants = [d for d in groupe if d.get("rang") == 1]
        for c in groupe:
            c["rattachement"], c["confiance_rattachement"] = "", ""
            if not c.get("rang") or c["rang"] == 1:
                continue
            meme_service = [
                d for d in groupe
                if d is not c and d.get("rang") and d["rang"] < c["rang"]
                and d.get("famille_service") and d.get("famille_service") == c.get("famille_service")
            ]
            if c.get("equipe"):
                meme_equipe = [d for d in meme_service if cle(d.get("equipe", "")) == cle(c["equipe"])]
                meme_service = meme_equipe or meme_service
            if meme_service:
                plus_proche = max(d["rang"] for d in meme_service)
                candidats = [d for d in meme_service if d["rang"] == plus_proche]
                if len(candidats) == 1:
                    c["rattachement"] = nom_affiche(candidats[0])
                    c["confiance_rattachement"] = "moyenne (déduit du service et du niveau)"
                else:
                    c["rattachement"] = " ou ".join(nom_affiche(d) for d in candidats)
                    c["confiance_rattachement"] = "à vérifier (plusieurs candidats)"
            elif (parent := SERVICE_PARENT.get(c.get("famille_service"))) and (candidats := [
                d for d in groupe if d.get("rang") and d["rang"] < c["rang"] and d.get("famille_service") == parent
            ]):
                plus_proche = min(d["rang"] for d in candidats)
                candidats = [d for d in candidats if d["rang"] == plus_proche]
                c["rattachement"] = " ou ".join(nom_affiche(d) for d in candidats)
                c["confiance_rattachement"] = (f"faible ({c['famille_service']} placé sous {parent} par défaut)"
                                               if len(candidats) == 1 else "à vérifier (plusieurs candidats)")
            elif len(dirigeants) == 1 and c["rang"] == 2:
                c["rattachement"] = nom_affiche(dirigeants[0])
                c["confiance_rattachement"] = "faible (direction générale par défaut)"
    return contacts


def arbre(contacts: list[dict]) -> list[tuple[int, dict]]:
    """Liste (profondeur, contact) pour l'onglet Organigramme, entreprise par entreprise."""
    sortie: list[tuple[int, dict]] = []
    par_nom = {}
    for c in contacts:
        par_nom.setdefault((cle(c.get("entreprise", "")), nom_affiche(c)), c)
    enfants = defaultdict(list)
    racines = []
    for c in contacts:
        parent = par_nom.get((cle(c.get("entreprise", "")), c.get("rattachement", "")))
        (enfants[id(parent)] if parent else racines).append(c)

    def tri(liste):
        return sorted(liste, key=lambda d: (cle(d.get("entreprise", "")), d.get("rang") or 9,
                                            d.get("famille_service", ""), nom_affiche(d)))

    def parcourir(c, profondeur):
        sortie.append((profondeur, c))
        for e in tri(enfants[id(c)]):
            parcourir(e, profondeur + 1)

    for r in tri(racines):
        parcourir(r, 0)
    return sortie
