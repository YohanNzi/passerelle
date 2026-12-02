"""Lecture d'un fichier de contacts Excel ou CSV."""
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

from .colonnes import associer
from .texte import propre


@dataclass
class Fichier:
    lignes: list[dict]
    association: dict[str, str]  # champ -> en-tête d'origine
    ignorees: list[str] = field(default_factory=list)


def _tableau(chemin: Path, feuille_nom: str | None = None) -> list[list]:
    if chemin.suffix.lower() == ".json":
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if isinstance(donnees, dict):  # {"contacts": [...]} ou {"results": [...]}
            donnees = next((v for v in donnees.values() if isinstance(v, list)), [])
        entetes = list(dict.fromkeys(k for d in donnees for k in _aplatir(d)))
        return [entetes] + [[_aplatir(d).get(k) for k in entetes] for d in donnees]
    if chemin.suffix.lower() in {".xlsx", ".xlsm"}:
        classeur = load_workbook(chemin, read_only=True, data_only=True)
        if feuille_nom is not None:
            if feuille_nom not in classeur.sheetnames:
                return []
            feuille = classeur[feuille_nom]
        else:
            feuille = classeur.worksheets[0]
        return [list(r) for r in feuille.iter_rows(values_only=True)]
    if chemin.suffix.lower() in {".csv", ".txt"}:
        for encodage in ("utf-8-sig", "cp1252"):
            try:
                texte = chemin.read_text(encoding=encodage)
                break
            except UnicodeDecodeError:
                continue
        dialecte = csv.Sniffer().sniff(texte[:4096], delimiters=";,\t")
        return [r for r in csv.reader(texte.splitlines(), dialecte)]
    raise ValueError(f"Format non pris en charge : {chemin.suffix} (attendu .xlsx ou .csv)")


FEUILLE_DOUBLONS = "Doublons à valider"


def lire_decisions(chemin: str | Path) -> dict[str, dict]:
    """Lignes de l'onglet des doublons d'un classeur Passerelle, indexées par clé."""
    chemin = Path(chemin)
    if chemin.suffix.lower() not in {".xlsx", ".xlsm"}:
        return {}
    classeur = load_workbook(chemin, read_only=True, data_only=True)
    if FEUILLE_DOUBLONS not in classeur.sheetnames:
        return {}
    lignes = list(classeur[FEUILLE_DOUBLONS].iter_rows(values_only=True))
    if not lignes:
        return {}
    entetes = [propre(e) for e in lignes[0]]
    sortie = {}
    for brute in lignes[1:]:
        ligne = dict(zip(entetes, (propre(v) for v in brute)))
        if ligne.get("Clé"):
            sortie[ligne["Clé"]] = ligne
    return sortie


def _aplatir(d: dict, prefixe: str = "") -> dict:
    """{"company": {"name": "X"}} → {"company name": "X"} ; les listes deviennent du texte."""
    sortie = {}
    for k, v in d.items():
        nom = f"{prefixe} {k}".strip()
        if isinstance(v, dict):
            sortie.update(_aplatir(v, nom))
        elif isinstance(v, list):
            sortie[nom] = ", ".join(str(x) for x in v if not isinstance(x, (dict, list)))
        else:
            sortie[nom] = v
    return sortie


def lire(chemin: str | Path, feuille: str | None = None) -> Fichier:
    tableau = _tableau(Path(chemin), feuille)
    if feuille is not None and not tableau:
        return Fichier([], {}, [])
    # La ligne d'en-têtes est la première, parmi les dix premières, qui reconnaît au moins deux champs.
    for n, ligne in enumerate(tableau[:10]):
        association, ignorees = associer(ligne)
        if len([c for c in association.values() if c != "_calcule"]) >= 2:
            break
    else:
        raise ValueError("Aucune ligne d'en-têtes reconnue (nom, prénom, entreprise, poste…) dans les 10 premières lignes.")
    entetes = tableau[n]
    lignes = []
    for brute in tableau[n + 1:]:
        if not any(propre(v) for v in brute):
            continue
        ligne = {champ: propre(brute[i]) if i < len(brute) else ""
                 for i, champ in association.items() if champ != "_calcule"}
        ligne["_autres"] = {
            propre(entetes[i]): propre(v)
            for i, v in enumerate(brute)
            if i not in association and i < len(entetes) and propre(entetes[i])
        }
        lignes.append(ligne)
    return Fichier(lignes, {c: propre(entetes[i]) for i, c in association.items() if c != "_calcule"}, ignorees)
