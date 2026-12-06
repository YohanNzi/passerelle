import json
from datetime import date

from openpyxl import load_workbook

from passerelle import main
from passerelle.competences import couvre, liste, normaliser
from passerelle.fiches import fusionner, lire, normaliser as normaliser_fiche
from passerelle.rapprochement import POIDS, evaluer

CANDIDATS = [
    {"prenom": "anne", "nom": "DUPONT", "titre": "Data Engineer", "competences": "Python, GCP, BigQuery, dbt, k8s",
     "experience": "6 ans", "disponibilite": "2027-01-04", "tjm": "550 €", "localisation": "Toulouse",
     "age": 34, "nationalite": "française"},
    {"prenom": "Paul", "nom": "Martin", "titre": "Développeur Java", "competences": ["Java 17", "Spring Boot", "AWS"],
     "experience": 3, "disponibilite": "immédiate", "tjm": 450, "localisation": "Lyon", "mobilite": "France"},
    {"prenom": "Léa", "nom": "Petit", "titre": "Data Analyst", "competences": "SQL, Power BI",
     "statut": "Placé"},
]
MISSIONS = [
    {"titre": "Data Engineer GCP", "client": "Client A", "lieu": "Blagnac", "debut": "04/01/2027",
     "tjm_max": 600, "requises": "Python, BigQuery, Airflow", "souhaitees": "dbt, Terraform", "experience_min": 4},
    {"ref": "AO-12", "titre": "Développeur back", "client": "Client B", "lieu": "Paris", "teletravail": "complet",
     "requises": "Java, Spring, Cloud", "experience_min": 5, "tjm_max": 500},
]


def test_referentiel_de_competences():
    assert normaliser("k8s") == "Kubernetes" and normaliser("C#") == "C#" and normaliser("c") == "c"
    assert normaliser("Angular 15") == "Angular" and normaliser("Rust") == "Rust"
    assert liste("Java 17, Spring Boot ; PL/SQL\nCI/CD") == ["Java", "Spring", "SQL", "CI/CD"]
    assert couvre({"AWS"}, "Cloud") == "AWS" and couvre({"Java"}, "Cloud") == ""


def test_fiche_normalisee_sans_donnee_sensible():
    fiche, ecartees = normaliser_fiche(CANDIDATS[0], "candidat")
    assert sorted(ecartees) == ["age", "nationalite"] and "age" not in fiche
    assert fiche["prenom"] == "Anne" and fiche["nom"] == "Dupont"
    assert fiche["competences"] == ["Python", "GCP", "BigQuery", "dbt", "Kubernetes"]
    assert fiche["experience"] == 6 and fiche["tjm"] == 550 and fiche["disponibilite"] == date(2027, 1, 4)


def test_fusion_garde_le_suivi_et_complete():
    existante = {"ref": "C007", "prenom": "Anne", "nom": "Dupont", "competences": ["Python"], "statut": "En mission",
                 "notes": "appelée le 01/12"}
    nouvelle, _ = normaliser_fiche(CANDIDATS[0], "candidat")
    autre, _ = normaliser_fiche(CANDIDATS[1], "candidat")
    fiches, ajoutees, completees = fusionner([existante], [nouvelle, autre], "candidat", date(2026, 12, 2))
    assert (ajoutees, completees) == (1, 1)
    anne = next(f for f in fiches if f["nom"] == "Dupont")
    assert anne["statut"] == "En mission" and anne["notes"] == "appelée le 01/12"
    assert anne["competences"][0] == "Python" and "BigQuery" in anne["competences"] and anne["tjm"] == 550
    paul = next(f for f in fiches if f["nom"] == "Martin")
    assert paul["ref"] == "C008" and paul["statut"] == "Disponible"


def test_score_explique():
    anne, _ = normaliser_fiche(CANDIDATS[0], "candidat")
    paul, _ = normaliser_fiche(CANDIDATS[1], "candidat")
    data, _ = normaliser_fiche(MISSIONS[0], "mission")
    back, _ = normaliser_fiche(MISSIONS[1], "mission")
    r = evaluer(anne, data)
    assert r["manquantes"] == "Airflow" and "2/3 compétences requises" in r["justification"]
    attendu = POIDS["requises"] * 2 / 3 + POIDS["souhaitees"] / 2 + 10 + 10 + 5 + 5
    assert r["score"] == round(attendu)
    r = evaluer(paul, back)
    assert "Cloud (via AWS)" in r["couvertes"] and not r["manquantes"]
    assert "3 ans pour 5 demandés" in r["justification"] and "dispo immédiate" in r["justification"]
    assert "disponibilité" not in r["a_verifier"]


def test_chaine_candidats_missions_rapprochement(tmp_path):
    c_json, m_json = tmp_path / "c.json", tmp_path / "m.json"
    c_json.write_text(json.dumps({"candidats": CANDIDATS}), encoding="utf-8")
    m_json.write_text(json.dumps(MISSIONS), encoding="utf-8")
    vivier, missions, sortie = tmp_path / "vivier.xlsx", tmp_path / "missions.xlsx", tmp_path / "r.xlsx"
    assert main(["candidats", str(c_json), "-o", str(vivier)]) == 0
    assert main(["missions", str(m_json), "-o", str(missions)]) == 0
    # Relire le vivier : rien ne bouge, les refs restent.
    assert main(["candidats", str(c_json), "-a", str(vivier)]) == 0
    fiches, _ = lire(vivier, "candidat")
    assert [f["ref"] for f in fiches] == ["C001", "C002", "C003"] and fiches[0]["competences"][-1] == "Kubernetes"
    controle = dict(load_workbook(vivier)["Contrôle"].iter_rows(min_row=2, values_only=True))
    assert controle["Données sensibles écartées (jamais conservées)"] == "age, nationalite"
    assert main(["rapprocher", str(vivier), str(missions), "-o", str(sortie)]) == 0
    wb = load_workbook(sortie)
    assert wb.sheetnames == ["Par mission", "Matrice", "Par candidat", "Méthode", "Contrôle"]
    lignes = list(wb["Par mission"].iter_rows(min_row=2, values_only=True))
    debut = next(i for i, l in enumerate(lignes) if str(l[0]).startswith("M001 · Data Engineer GCP"))
    assert lignes[debut + 1][2].startswith("C001 · Anne Dupont")
    assert all("Petit" not in str(l) for l in lignes)  # placée : hors rapprochement
    assert lignes[debut + 1][9] == "À étudier"
    matrice = list(wb["Matrice"].iter_rows(values_only=True))
    assert len(matrice) == 3 and matrice[0][1].startswith("AO-12")


def test_constats_de_revue(tmp_path, monkeypatch):
    from passerelle.fiches import nombre
    from passerelle.rapprochement import _references
    assert nombre("5 à 8 ans") == 5 and nombre("1 200 €") == 1200 and nombre("550€/j") == 550
    assert nombre("3,5 ans") == 3.5 and nombre("") is None
    fiche, ecartees = normaliser_fiche({"nom": "X", "Adresse": "12 rue des Lilas"}, "candidat")
    assert ecartees == ["Adresse"] and "Lilas" not in str(fiche)
    idf = evaluer({"competences": [], "localisation": "Paris", "mobilite": "Ile-de-France"},
                  {"requises": [], "lieu": "Toulouse"})
    assert "Paris / Toulouse" in idf["justification"]
    fiches, ajoutees, _ = fusionner([{"prenom": "Anne", "nom": "Dupont", "ref": "C001"}],
                                    [{"prenom": "Anne", "nom": "Dupont", "email": "anne@x.fr"}], "candidat")
    assert len(fiches) == 1 and ajoutees == 0 and fiches[0]["email"] == "anne@x.fr"
    refs = [{"ref": "M001"}, {}, {"ref": ""}, {"ref": "M001"}]
    _references(refs, "M")
    assert len({r["ref"] for r in refs}) == 4
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.json").write_text('[{"prenom": "A", "nom": "B"}]', encoding="utf-8")
    (tmp_path / "b.json").write_text('[{"prenom": "C", "nom": "D"}]', encoding="utf-8")
    assert main(["candidats", "a.json"]) == 0 and main(["candidats", "b.json"]) == 0
    assert len(lire(tmp_path / "vivier.xlsx", "candidat")[0]) == 2  # le second passage complète, n'écrase pas


def test_exemple_complet_parcourt_tout_le_circuit(tmp_path):
    from passerelle import main
    d = tmp_path / "essai"
    assert main(["exemple", "--complet", str(d)]) == 0
    assert main(["candidats", str(d / "candidats-fictifs.json"), "-o", str(d / "vivier.xlsx")]) == 0
    assert main(["missions", str(d / "missions-fictives.json"), "-o", str(d / "missions.xlsx")]) == 0
    assert main(["rapprocher", str(d / "vivier.xlsx"), str(d / "missions.xlsx"), "-o", str(d / "r.xlsx")]) == 0
    assert (d / "r.xlsx").exists()
