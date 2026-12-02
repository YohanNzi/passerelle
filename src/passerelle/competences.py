"""Référentiel de compétences IT : un nom canonique par compétence, ses synonymes, et sa famille.

« k8s », « Kubernetes » et « kubernetes (GKE) » doivent tomber sur la même compétence, sinon le
rapprochement compare des chaînes au lieu de compétences. Une compétence inconnue est gardée telle
quelle : le référentiel s'enrichit en ajoutant une ligne ici.
"""
import re

from .texte import cle

# Nom canonique : synonymes (formes `cle`, sans accents ni casse).
SYNONYMES = {
    "Java": ["java", "java ee", "jee", "j2ee", "java 8", "java 11", "java 17", "java 21"],
    "Spring": ["spring", "spring boot", "springboot", "spring batch", "spring cloud"],
    "Python": ["python", "python 3", "python3"],
    "JavaScript": ["javascript", "js", "ecmascript", "es6"],
    "TypeScript": ["typescript", "ts"],
    "Angular": ["angular", "angularjs", "angular js"],
    "React": ["react", "reactjs", "react js", "react native"],
    "Vue.js": ["vue", "vuejs", "vue js", "vue.js"],
    "Node.js": ["node", "nodejs", "node js", "node.js", "express"],
    ".NET": [".net", "net", "dotnet", "dot net", "asp.net", "asp net", ".net core", "net core"],
    "C#": ["c#", "c sharp", "csharp"],
    "C++": ["c++", "cpp"],
    "Go": ["go", "golang"],
    "Kotlin": ["kotlin"],
    "PHP": ["php", "symfony", "laravel"],
    "COBOL": ["cobol"],
    "SQL": ["sql", "t sql", "tsql", "pl sql", "plsql", "pl/sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Oracle": ["oracle", "oracle db"],
    "SQL Server": ["sql server", "mssql", "ms sql"],
    "MongoDB": ["mongodb", "mongo"],
    "Spark": ["spark", "apache spark", "pyspark"],
    "Kafka": ["kafka", "apache kafka"],
    "Airflow": ["airflow", "apache airflow", "cloud composer", "composer"],
    "dbt": ["dbt", "data build tool"],
    "BigQuery": ["bigquery", "big query"],
    "Snowflake": ["snowflake"],
    "Databricks": ["databricks"],
    "Hadoop": ["hadoop", "hdfs", "hive"],
    "Talend": ["talend"],
    "Informatica": ["informatica"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Qlik": ["qlik", "qlikview", "qlik sense"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud", "google cloud platform"],
    "Docker": ["docker", "conteneurs", "containers"],
    "Kubernetes": ["kubernetes", "k8s", "gke", "aks", "eks", "openshift"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Jenkins": ["jenkins"],
    "GitLab CI": ["gitlab ci", "gitlab", "gitlab ci cd"],
    "GitHub Actions": ["github actions"],
    "Linux": ["linux", "unix", "red hat", "debian", "ubuntu"],
    "Machine Learning": ["machine learning", "ml", "apprentissage automatique", "scikit learn", "sklearn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "IA générative": ["ia generative", "genai", "llm", "llms", "rag", "openai", "langchain"],
    "Scrum": ["scrum", "agile", "agilite", "kanban", "agile scrum", "methodes agiles", "methodologie agile",
              "gestion de projet agile"],
    "SAFe": ["safe"],
    "SAP": ["sap", "sap s4", "s 4hana", "s4hana"],
    "Salesforce": ["salesforce"],
    "ServiceNow": ["servicenow"],
    "API REST": ["api rest", "rest", "restful", "api", "apis"],
    "Microservices": ["microservices", "micro services"],
    # Test et qualité
    "Selenium": ["selenium", "selenium webdriver"],
    "Cypress": ["cypress"],
    "Playwright": ["playwright"],
    "Robot Framework": ["robot framework", "robotframework"],
    "Postman": ["postman", "api postman"],
    "SoapUI": ["soapui", "soap ui"],
    "Cucumber": ["cucumber", "gherkin", "bdd"],
    "JIRA": ["jira", "confluence"],
    "Xray": ["xray", "x ray"],
    "Squash": ["squash", "squash tm"],
    "HP ALM": ["hp alm", "alm", "quality center", "hp quality center"],
    "ISTQB": ["istqb", "istqb foundation"],
    "Azure DevOps": ["azure devops", "ado", "vsts"],
    # Systèmes et réseaux
    "Windows Server": ["windows server", "windows serveur"],
    "Active Directory": ["active directory", "ad"],
    "VMware": ["vmware", "vsphere", "esxi"],
    "Citrix": ["citrix", "citrix vda"],
    "Cisco": ["cisco", "cisco unified cm"],
    "VoIP": ["voip", "telephonie sur ip", "toip"],
    "Stockage SAN/NAS": ["san", "nas", "stockage"],
    "Cybersécurité": ["cybersecurite", "securite informatique", "securite si", "ssi"],
    "Réseau": ["reseau", "reseaux", "lan", "wan", "tcp ip", "routage"],
    "Vault": ["vault", "hashicorp vault"],
    "PKI": ["pki", "infrastructure a cle publique"],
    "Artifactory": ["artifactory", "jfrog", "jfrog artifactory"],
    "Bitbucket": ["bitbucket"],
    "MCO": ["mco", "maintien en condition operationnelle"],
    "CATIA": ["catia", "catia v5", "cao", "catia cao"],
    "Office 365": ["office 365", "o365", "microsoft 365", "m365"],
}

# Famille → une mission qui demande « Cloud » est couverte par AWS, Azure ou GCP.
FAMILLES = {
    "Cloud": {"AWS", "Azure", "GCP"},
    "SQL": {"PostgreSQL", "Oracle", "SQL Server", "BigQuery", "Snowflake"},
    "CI/CD": {"Jenkins", "GitLab CI", "GitHub Actions"},
    "Data": {"Spark", "Kafka", "Airflow", "dbt", "BigQuery", "Snowflake", "Databricks", "Hadoop", "Talend",
             "Informatica"},
    "BI": {"Power BI", "Tableau", "Qlik"},
    "Test": {"Selenium", "Cypress", "Playwright", "Robot Framework", "Postman", "SoapUI", "Cucumber", "Xray",
             "Squash", "HP ALM"},
    "Automatisation des tests": {"Selenium", "Cypress", "Playwright", "Robot Framework"},
    "Réseau": {"Cisco", "VoIP"},
    "Infrastructure": {"Windows Server", "Active Directory", "VMware", "Citrix", "Linux", "Cisco"},
    "DevOps": {"Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitLab CI", "GitHub Actions"},
}
ALIAS_FAMILLES = {"cloud": "Cloud", "ci cd": "CI/CD", "ci": "CI/CD", "data engineering": "Data", "big data": "Data",
                  "bi": "BI", "business intelligence": "BI", "devops": "DevOps", "qa": "Test", "test": "Test",
                  "recette": "Test", "tests automatises": "Automatisation des tests",
                  "automatisation": "Automatisation des tests", "infrastructure": "Infrastructure",
                  "systemes et reseaux": "Infrastructure", "infra": "Infrastructure"}

def _cle(texte: str) -> str:
    return cle(str(texte).replace("#", " sharp"))  # sinon « C# » devient « c », confondu avec le langage C


_INDEX = {_cle(s): nom for nom, liste in SYNONYMES.items() for s in liste + [nom]}
_INDEX.update({k: v for k, v in ALIAS_FAMILLES.items() if k not in _INDEX})


def normaliser(competence: str) -> str:
    """Nom canonique, ou la compétence nettoyée si elle n'est pas au référentiel."""
    brut = " ".join(str(competence or "").split()).strip(" .;,-")
    if not brut:
        return ""
    k = _cle(brut)
    if k in _INDEX:
        return _INDEX[k]
    sans_version = re.sub(r"\s+v?\d+(\.\d+)*$", "", k)  # « angular 15 » → « angular »
    if sans_version in _INDEX:
        return _INDEX[sans_version]
    for morceau in re.findall(r"[^()]+", brut):  # « BDD (Gherkin) » → BDD, sinon Gherkin
        if _cle(morceau) in _INDEX:
            return _INDEX[_cle(morceau)]
    return brut


def liste(valeur) -> list[str]:
    """« Java, Spring Boot ; k8s » ou une liste → compétences canoniques, sans doublon, dans l'ordre."""
    if isinstance(valeur, (list, tuple)):
        morceaux = [str(v) for v in valeur]
    else:
        morceaux = re.split(r"[,;\n|•]+", str(valeur or ""))
    return list(dict.fromkeys(c for c in (normaliser(m) for m in morceaux) if c))


def couvre(possedees: set[str], demandee: str) -> str:
    """Compétence du candidat qui couvre la compétence demandée : elle-même, ou un membre de sa famille."""
    if demandee in possedees:
        return demandee
    membres = sorted(FAMILLES.get(demandee, set()) & possedees)
    return membres[0] if membres else ""
