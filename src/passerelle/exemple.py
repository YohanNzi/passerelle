"""Fichier de contacts fictif, pour tester sans données réelles."""
import json
from pathlib import Path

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


CANDIDATS = [
    {"prenom": "Camille", "nom": "Exemple", "titre": "Data Engineer", "competences": ["Python", "SQL", "BigQuery", "dbt", "Airflow"],
     "experience": 6, "disponibilite": "2027-01-04", "tjm": 550, "localisation": "Toulouse", "mobilite": "Occitanie",
     "langues": "anglais courant", "secteurs": "aéronautique", "email": "camille.exemple@exemple.example",
     "source": "CV fictif",
     "savoir_faire": ["Concevoir des pipelines de données fiables", "Modéliser un entrepôt de données"],
     "competences_techniques": {"Langages": "Python, SQL", "Données": "BigQuery, dbt, Airflow"},
     "formations": [{"periode": "2018", "ecole": "École fictive", "diplome": "Master informatique"}],
     "experiences": [{"poste": "Data Engineer", "societe": "Société fictive", "periode": "2021 – aujourd'hui", "lieu": "Toulouse",
                      "contexte": "Plateforme de données d'un industriel fictif",
                      "realisations": ["Industrialiser les chargements quotidiens", "Mettre en place des contrôles de qualité"],
                      "environnement": "Python, BigQuery, dbt, Airflow"}]},
    {"prenom": "Samir", "nom": "Fictif", "titre": "Développeur .NET", "competences": ["C#", ".NET", "SQL Server", "Azure DevOps"],
     "experience": 8, "disponibilite": "immédiate", "localisation": "Blagnac", "mobilite": "Toulouse et région",
     "source": "CV fictif"},
    {"prenom": "Léa", "nom": "Modèle", "titre": "Ingénieure QA", "competences": ["Selenium", "Jira", "Xray", "Python"],
     "experience": 4, "disponibilite": "2027-02-01", "tjm": 480, "localisation": "Toulouse", "source": "CV fictif"},
]

MISSIONS = [
    {"ref": "AO-FICTIF-01", "titre": "Data Engineer GCP", "client": "Client fictif", "lieu": "Blagnac", "teletravail": "2 j/semaine",
     "debut": "2027-01-04", "duree": "6 mois", "tjm_max": 600, "requises": ["Python", "BigQuery", "Airflow"],
     "souhaitees": ["dbt", "Terraform"], "experience_min": 4, "source": "fiche fictive"},
    {"ref": "AO-FICTIF-02", "titre": "Développeur .NET", "client": "Autre client fictif", "lieu": "Toulouse",
     "debut": "2027-01-11", "duree": "12 mois", "tjm_max": 520, "requises": ["C#", ".NET"], "souhaitees": ["Azure DevOps"],
     "experience_min": 5, "contraintes": "Présence sur site 3 jours par semaine", "source": "fiche fictive"},
]


def creer_complet(dossier) -> list[Path]:
    """Contacts, candidats et missions fictifs, pour parcourir tout le circuit sans donnée réelle."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    contacts = dossier / "contacts-fictifs.xlsx"
    creer(contacts)
    fichiers = [contacts]
    for nom, donnees in (("candidats-fictifs.json", CANDIDATS), ("missions-fictives.json", MISSIONS)):
        chemin = dossier / nom
        chemin.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
        fichiers.append(chemin)
    return fichiers
