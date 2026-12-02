"""Rapprochement candidats ↔ missions : un score lisible, critère par critère, et sa justification.

C'est une aide au choix, pas une sélection : tous les candidats restent dans la matrice, aucun n'est écarté
automatiquement, et la décision appartient à la personne qui lit le classeur. Les critères ne portent que sur
le métier (compétences, expérience, disponibilité, tarif, lieu).
"""
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import fiches as f_
from .competences import couvre
from .normalisation import region
from .texte import cle, contient

POIDS = {"requises": 55, "souhaitees": 15, "experience": 10, "disponibilite": 10, "tjm": 5, "lieu": 5}
INCONNU = 0.5  # critère non renseigné : ni bonus ni pénalité complète
TOLERANCE_DISPO = timedelta(days=7)
MEILLEURS = 5
INACTIFS = {"place", "inactif"}  # formes `cle` : « placé » saisi à la main compte aussi
FERMEES = {"pourvue", "perdue", "abandonnee"}
# Mobilité nationale : expressions entières, pour qu'« Île-de-France » ne passe pas pour « France ».
MOBILE = ("toute la france", "france entiere", "nationale", "national", "partout", "full remote")

METHODE = [
    ("À quoi sert ce classeur", "Proposer, pour chaque mission ouverte, les profils du vivier les plus proches, avec "
                                "les raisons. C'est une aide : la décision reste humaine, et aucun profil n'est écarté."),
    ("Compétences requises", f"{POIDS['requises']} points × part des compétences requises couvertes. Une famille "
                             "(Cloud, SQL, BI, CI/CD, DevOps, Data) est couverte par l'un de ses membres (AWS pour Cloud)."),
    ("Compétences souhaitées", f"{POIDS['souhaitees']} points × part couverte."),
    ("Expérience", f"{POIDS['experience']} points si l'expérience atteint le minimum, au prorata sinon."),
    ("Disponibilité", f"{POIDS['disponibilite']} points si disponible au plus tard 7 jours après le début."),
    ("TJM", f"{POIDS['tjm']} points si le TJM souhaité tient dans le TJM max."),
    ("Lieu", f"{POIDS['lieu']} points si même région, mobilité nationale ou télétravail complet."),
    ("Critère non renseigné", "Moitié des points : une donnée manquante ne vaut ni un oui ni un non. "
                              "La colonne « À vérifier » la signale."),
    ("Contraintes de la mission", "Habilitation, présence sur site, horaires… : recopiées dans « À vérifier » pour "
                                  "chaque profil, à confirmer avec le candidat. Elles ne changent jamais le score."),
    ("Ce qui n'est jamais utilisé", "Âge, genre, nationalité, photo, situation familiale, santé : non lus, non conservés."),
    ("Avant d'utiliser le résultat", "Relire la justification, vérifier les points « À vérifier » avec le candidat, "
                                     "et noter la décision dans la colonne Décision."),
]


def _part(n: int, total: int) -> float:
    return n / total if total else INCONNU


def evaluer(c: dict, m: dict) -> dict:
    possedees = set(c.get("competences") or [])
    detail, a_verifier, points = [], [], {}

    requises = m.get("requises") or []
    couvertes = {r: couvre(possedees, r) for r in requises}
    ok = [r if v == r else f"{r} (via {v})" for r, v in couvertes.items() if v]
    manquantes = [r for r, v in couvertes.items() if not v]
    points["requises"] = _part(len(ok), len(requises))
    if requises:
        detail.append(f"{len(ok)}/{len(requises)} compétences requises")
    else:
        a_verifier.append("mission sans compétence requise")

    souhaitees = m.get("souhaitees") or []
    ok_s = [s for s in souhaitees if couvre(possedees, s)]
    points["souhaitees"] = _part(len(ok_s), len(souhaitees)) if souhaitees else 1.0
    if souhaitees:
        detail.append(f"{len(ok_s)}/{len(souhaitees)} souhaitées")

    exp, mini = c.get("experience"), m.get("experience_min")
    if exp is None or mini is None:
        points["experience"] = INCONNU if mini else 1.0
        if mini and exp is None:
            a_verifier.append("expérience")
    else:
        points["experience"] = min(1.0, exp / mini) if mini else 1.0
        detail.append(f"{exp:g} ans pour {mini:g} demandés")

    dispo, debut = c.get("disponibilite"), m.get("debut")
    if isinstance(dispo, date) and isinstance(debut, date):
        points["disponibilite"] = 1.0 if dispo <= debut + TOLERANCE_DISPO else 0.0
        detail.append(f"dispo le {dispo:%d/%m} pour un début le {debut:%d/%m}")
    elif cle(dispo) in ("immediate", "immediatement", "asap", "des maintenant", "disponible"):
        points["disponibilite"] = 1.0
        detail.append("dispo immédiate")
    else:
        points["disponibilite"] = INCONNU
        a_verifier.append("disponibilité")

    tjm, maxi = c.get("tjm"), m.get("tjm_max")
    if tjm is None or maxi is None:
        points["tjm"] = INCONNU
        if maxi is not None:
            a_verifier.append("TJM")
    else:
        points["tjm"] = 1.0 if tjm <= maxi else 0.0
        detail.append(f"TJM {tjm:g} € pour {maxi:g} € max" + ("" if tjm <= maxi else f" (+{tjm - maxi:g} €)"))

    remote = "complet" in cle(m.get("teletravail")) or "full" in cle(m.get("teletravail"))
    r_c, r_m = region(c.get("localisation", "")), region(m.get("lieu", ""))
    mobilite = cle(c.get("mobilite"))
    if remote or mobilite == "france" or any(contient(mobilite, x) for x in MOBILE):
        points["lieu"] = 1.0
    elif r_c and r_m:
        points["lieu"] = 1.0 if r_c == r_m else 0.0
        if r_c != r_m:
            detail.append(f"{c.get('localisation')} / {m.get('lieu')}")
    else:
        points["lieu"] = INCONNU
        if m.get("lieu"):
            a_verifier.append("mobilité")

    if m.get("contraintes"):  # habilitation, présence sur site, horaires : jamais notées, toujours à confirmer
        a_verifier.append("contraintes : " + m["contraintes"])

    score = round(sum(POIDS[k] * v for k, v in points.items()))
    return {"score": score, "couvertes": ", ".join(ok), "manquantes": ", ".join(manquantes),
            "justification": " ; ".join(detail), "a_verifier": ", ".join(a_verifier)}


def _references(fiches: list[dict], prefixe: str) -> None:
    """Une référence unique par fiche : les résultats sont indexés dessus (vide ou en double → renumérotée)."""
    prises = {str(f["ref"]) for f in fiches if f.get("ref")}  # une réf saisie n'est jamais donnée à une autre fiche
    vues, n = set(), 0
    for f in fiches:
        ref = str(f.get("ref") or "")
        while not ref or ref in vues or (ref in prises and not f.get("ref")):
            n += 1
            ref = f"{prefixe}{n:03d}"
        f["ref"] = ref
        vues.add(ref)


def _style(feuille, titres, largeurs):
    from .export import _entete
    _entete(feuille, titres, largeurs)


def rapprocher(vivier, missions, sortie) -> list[tuple[str, object]]:
    candidats = [c for c in f_.lire(vivier, "candidat")[0] if cle(c.get("statut")) not in INACTIFS]
    ouvertes = [m for m in f_.lire(missions, "mission")[0] if cle(m.get("statut")) not in FERMEES]
    _references(candidats, "C")
    _references(ouvertes, "M")
    resultats = {(c["ref"], m["ref"]): evaluer(c, m) for c in candidats for m in ouvertes}

    classeur = Workbook()
    par_mission = classeur.active
    par_mission.title = "Par mission"
    titres = ["Mission", "Rang", "Candidat", "Titre du candidat", "Score /100", "Compétences couvertes",
              "Compétences manquantes", "Justification", "À vérifier", "Décision", "Notes"]
    _style(par_mission, titres, [34, 6, 22, 28, 9, 40, 30, 50, 22, 16, 30])
    gras, fond = Font(bold=True), PatternFill("solid", fgColor="DDEBF7")
    for m in ouvertes:
        entete = f"{m['ref']} · {m.get('titre', '')} · {m.get('client', '')}".strip(" ·")
        par_mission.append([entete])
        for col in range(1, len(titres) + 1):
            par_mission.cell(row=par_mission.max_row, column=col).fill = fond
        par_mission.cell(row=par_mission.max_row, column=1).font = gras
        classes = sorted(candidats, key=lambda c: -resultats[(c["ref"], m["ref"])]["score"])[:MEILLEURS]
        for rang, c in enumerate(classes, 1):
            r = resultats[(c["ref"], m["ref"])]
            par_mission.append(["", rang, f"{c['ref']} · {c.get('prenom', '')} {c.get('nom', '')}".strip(),
                                c.get("titre", ""), r["score"], r["couvertes"], r["manquantes"],
                                r["justification"], r["a_verifier"], "À étudier", ""])
    for ligne in par_mission.iter_rows(min_row=2):
        for cellule in ligne:
            cellule.alignment = Alignment(vertical="top", wrap_text=True)

    matrice = classeur.create_sheet("Matrice")
    _style(matrice, ["Candidat"] + [f"{m['ref']} {m.get('titre', '')}"[:40] for m in ouvertes],
           [28] + [14] * len(ouvertes))
    for c in candidats:
        matrice.append([f"{c['ref']} · {c.get('prenom', '')} {c.get('nom', '')}".strip()]
                       + [resultats[(c["ref"], m["ref"])]["score"] for m in ouvertes])
    if ouvertes and candidats:
        from openpyxl.formatting.rule import ColorScaleRule
        plage = f"B2:{get_column_letter(len(ouvertes) + 1)}{len(candidats) + 1}"
        matrice.conditional_formatting.add(plage, ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                                 end_type="num", end_value=100, end_color="63BE7B"))

    par_candidat = classeur.create_sheet("Par candidat")
    _style(par_candidat, ["Candidat", "Mission la plus proche", "Score /100", "Manquantes", "2e mission", "Score"],
           [28, 40, 9, 30, 40, 9])
    for c in candidats:
        tri = sorted(ouvertes, key=lambda m: -resultats[(c["ref"], m["ref"])]["score"])
        ligne = [f"{c['ref']} · {c.get('prenom', '')} {c.get('nom', '')}".strip()]
        for k, m in enumerate(tri[:2]):
            r = resultats[(c["ref"], m["ref"])]
            ligne += [f"{m['ref']} · {m.get('titre', '')}", r["score"]] + ([r["manquantes"]] if k == 0 else [])
        par_candidat.append(ligne)

    methode = classeur.create_sheet("Méthode")
    _style(methode, ["Point", "Explication"], [30, 100])
    for point, texte in METHODE:
        methode.append([point, texte])
        methode.cell(row=methode.max_row, column=2).alignment = Alignment(wrap_text=True, vertical="top")

    controle = [("Candidats pris en compte (hors placés et inactifs)", len(candidats)),
                ("Missions ouvertes", len(ouvertes)),
                ("Paires évaluées", len(resultats)),
                ("Profils proposés par mission", min(MEILLEURS, len(candidats)))]
    ctrl = classeur.create_sheet("Contrôle")
    _style(ctrl, ["Point", "Valeur"], [40, 40])
    for point, valeur in controle:
        ctrl.append([point, str(valeur)])
    from .export import _neutraliser_formules
    _neutraliser_formules(classeur)
    classeur.save(sortie)
    return controle
