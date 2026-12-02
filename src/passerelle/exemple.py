"""Fichier de contacts fictif, pour tester sans données réelles."""
from openpyxl import Workbook

LIGNES = [
    ["Prénom", "Nom", "Société", "Intitulé de poste", "Localisation", "E-mail", "URL LinkedIn", "Commentaire"],
    ["Claire", "MARTIN", "Aérolis", "Directrice Générale", "Toulouse, Occitanie, France", "claire.martin@aerolis.example", "", ""],
    ["thomas", "durand", "Aérolis", "DSI - Directeur des Systèmes d'Information", "Blagnac", "thomas.durand@aerolis.example", "", "Vu au salon"],
    ["Inès", "Bernard", "Aérolis", "Responsable Data & BI", "Toulouse", "ines.bernard@aerolis.example", "", ""],
    ["Hugo", "Petit", "Aérolis", "Data Engineer Senior", "Toulouse", "hugo.petit@aerolis.example", "", ""],
    ["Léa", "Robert", "Aérolis", "Head of Procurement IT", "Paris Area", "lea.robert@aerolis", "", "mail douteux"],
    ["Marc", "de la Fontaine", "Aérolis", "Responsable Infrastructure Cloud", "Toulouse", "", "", ""],
    ["Sophie", "Leroy", "Aérolis", "Responsable Applications Métier", "Toulouse", "", "", ""],
    ["Nadia", "Moreau", "Aérolis", "Chargée de recrutement", "Lyon", "", "", ""],
    ["Thomas", "Durand", "Aérolis", "DSI", "Blagnac", "THOMAS.DURAND@AEROLIS.EXAMPLE", "https://www.linkedin.com/in/exemple", "doublon"],
]


def creer(chemin) -> None:
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Export"
    feuille.append(["Export fictif — données inventées"])
    for ligne in LIGNES:
        feuille.append(ligne)
    classeur.save(chemin)
