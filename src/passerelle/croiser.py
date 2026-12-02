"""Croise un classeur Passerelle avec des résultats d'enrichissement (FullEnrich ou autre).

Règle : on ne remplace jamais une donnée déjà présente. Les champs ajoutés portent leur source,
et les personnes trouvées mais absentes du fichier sont ajoutées avec l'origine de la donnée.
"""
from .contacts import traiter
from .lecture import lire
from .normalisation import nom_propre, separer_nom_complet
from .texte import cle

CHAMPS = ("poste", "service", "localisation", "linkedin", "email", "telephone", "seniorite", "domaine")


def _cle_personne(d: dict) -> str:
    prenom, nom = d.get("prenom", ""), d.get("nom", "")
    if not (prenom or nom) and d.get("nom_complet"):
        prenom, nom = separer_nom_complet(d["nom_complet"])
    return f"{cle(prenom)}|{cle(nom)}"


def croiser(classeur, resultats, sortie, source: str, entreprise: str = "", ajouter_absents: bool = True, formats_imposes=None,
            domaines=None, modeles=None):
    contacts = lire(classeur)
    trouves = lire(resultats).lignes
    index: dict[str, list[dict]] = {}
    for c in contacts.lignes:
        index.setdefault(_cle_personne(c), []).append(c)

    completes, ambigus, ajoutes = 0, 0, []
    for r in trouves:
        k = _cle_personne(r)
        if k == "|":
            continue
        cibles = index.get(k, [])
        if len(cibles) > 1:  # homonymes dans le fichier : on n'attribue pas au hasard
            ambigus += 1
            for c in cibles:
                c["notes"] = " ; ".join(filter(None, [c.get("notes"), f"{source} : homonymes, poste à attribuer à la main"]))
            continue
        if cibles:
            c = cibles[0]
            ajout = False
            for champ in CHAMPS:
                if r.get(champ) and not c.get(champ):
                    c[champ] = r[champ]
                    ajout = True
            if ajout:
                c["source_poste"] = source if r.get("poste") and c.get("poste") == r["poste"] else c.get("source_poste", "")
                completes += 1
        elif ajouter_absents:
            nouveau = {champ: r.get(champ, "") for champ in CHAMPS + ("prenom", "nom", "nom_complet", "entreprise")}
            nouveau["entreprise"] = nouveau["entreprise"] or entreprise
            nouveau["prenom"], nouveau["nom"] = nom_propre(nouveau["prenom"]), nom_propre(nouveau["nom"])
            nouveau["origine"] = source
            nouveau["source_poste"] = source if nouveau.get("poste") else ""
            nouveau["_autres"] = {}
            ajoutes.append(nouveau)

    notes = [
        (f"Croisement {source} : résultats lus", len(trouves)),
        (f"Croisement {source} : contacts complétés", completes),
        (f"Croisement {source} : homonymes non attribués", ambigus),
        (f"Croisement {source} : contacts ajoutés", len(ajoutes)),
    ]
    # On repasse par la chaîne complète : service, niveau, priorité et rattachement se recalculent.
    return traiter(classeur, sortie, entreprise, lignes_en_plus=ajoutes, notes=notes, contacts_modifies=contacts,
                   formats_imposes=formats_imposes, domaines=domaines, modeles=modeles)
