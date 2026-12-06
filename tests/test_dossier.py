import json
import re
import zipfile

import pytest

from passerelle import main
from passerelle.dossier import generer, initiales, traiter

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' \
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'


def _p(marqueur, extra=""):
    return f'<w:p><w:r><w:t xml:space="preserve">{{{{{marqueur}}}}}</w:t>{extra}</w:r></w:p>'


def gabarit(chemin, sans=()):
    """Gabarit minimal : un paragraphe par marqueur, un tableau, et une forme dessinée sous le titre de section."""
    blocs = [_p("initiales"), _p("titre"),
             _p("section", '<w:drawing><wp:anchor><wp:docPr id="7" name="filet"/></wp:anchor></w:drawing>'),
             _p("puce"),
             '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>{{categorie}}</w:t></w:r></w:p></w:tc>'
             '<w:tc><w:p><w:r><w:t>{{valeurs}}</w:t></w:r></w:p></w:tc></w:tr></w:tbl>',
             _p("formation"), _p("diplome"), _p("texte"),
             '<w:p><w:r><w:t>{{poste}}</w:t><w:br/><w:t>{{periode}}</w:t></w:r></w:p>',
             _p("sous_titre"), _p("paragraphe"), _p("realisation"), _p("environnement")]
    blocs = [b for b in blocs if not any("{{" + s + "}}" in b for s in sans)]
    document = f'<?xml version="1.0"?><w:document {W}><w:body>{"".join(blocs)}<w:sectPr/></w:body></w:document>'
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("word/document.xml", document)
        z.writestr("word/footer1.xml", "<pied>Contact manager</pied>")
    return chemin


FICHE = {"prenom": "Éloïse", "nom": "d'Arc", "titre": "Ingénieure QA", "email": "eloise@exemple.fr",
         "date de naissance": "01/01/1990",
         "savoir_faire": ["Définir une stratégie de test", "Automatiser les tests <Selenium> & Cypress"],
         "competences_techniques": {"Test": ["Selenium", "Cypress"], "Langages": "Python, SQL"},
         "formations": [{"periode": "2018", "ecole": "Université X", "diplome": "Master 2"},
                        {"periode": "2016", "diplome": "Licence"}],
         "langues": ["Français courant", "Anglais avancé"],
         "experiences": [{"poste": "QA", "societe": "Exemple SA", "periode": "2022 – aujourd'hui", "lieu": "Paris",
                          "contexte": "Refonte d'une plateforme", "realisations": ["Rédiger les cas", "Automatiser"],
                          "environnement": ["Jira", "Xray"]},
                         {"poste": "Testeur", "societe": "Autre", "periode": "2018 – 2022"}]}


def texte(chemin):
    xml = zipfile.ZipFile(chemin).read("word/document.xml").decode()
    return xml, re.sub(r"<[^>]+>", "|", xml)


def test_initiales():
    assert initiales("Yohan", "Nzi") == "YNZ" and initiales("Éloïse", "d'Arc") == "EDA" and initiales("", "") == ""


def test_dossier_complet_et_anonyme(tmp_path):
    sortie = tmp_path / "dc.docx"
    manques = generer(FICHE, sortie, gabarit(tmp_path / "g.docx"))
    assert manques == []
    xml, t = texte(sortie)
    assert "{{" not in t and "|EDA|" in t and "|Ingénieure QA|" in t
    assert "eloise@exemple.fr" not in xml and "1990" not in xml and "Éloïse" not in xml  # anonyme
    assert t.count("|Savoir-faire clés|") == 1 and "Automatiser les tests &lt;Selenium&gt; &amp; Cypress" in xml
    assert "|Test|" in t and "|Selenium, Cypress|" in t and "|Python, SQL|" in t
    assert "|2018 — Université X|" in t and "|Master 2|" in t and "|2016 — Licence|" in t
    assert "|Français courant, Anglais avancé|" in t
    assert "|QA — EXEMPLE SA|" in t and "|2022 – aujourd'hui | Paris|" in t and "|Jira, Xray|" in t
    assert t.count("|Réalisations|") == 1 and t.count("|Contexte|") == 1  # 2e expérience : en-tête seul
    assert len(set(re.findall(r'docPr id="(\d+)"', xml))) == xml.count("<wp:docPr") == 4  # 4 sections, ids uniques
    assert zipfile.ZipFile(sortie).read("word/footer1.xml") == b"<pied>Contact manager</pied>"


def test_sections_vides_signalees(tmp_path):
    manques = generer({"prenom": "A", "nom": "B", "competences": ["Java"]}, tmp_path / "d.docx",
                      gabarit(tmp_path / "g.docx"))
    assert manques == ["savoir-faire clés", "formations", "expériences"]
    assert "|Java|" in texte(tmp_path / "d.docx")[1]


def test_gabarit_incomplet(tmp_path):
    with pytest.raises(ValueError, match="poste"):
        generer(FICHE, tmp_path / "d.docx", gabarit(tmp_path / "g.docx", sans=("poste",)))


def test_commande_dossier_et_vivier(tmp_path):
    fiches = tmp_path / "f.json"
    fiches.write_text(json.dumps(FICHE), encoding="utf-8")  # une fiche seule, avec des listes
    g = gabarit(tmp_path / "g.docx")
    assert main(["dossier", str(fiches), "-g", str(g), "-o", str(tmp_path / "dc")]) == 0
    assert [p.name for p in (tmp_path / "dc").iterdir()] == ["DC_EDA_Ingenieure_QA.docx"]
    produits = traiter(fiches, tmp_path / "dc", g)
    assert produits[0][1] == "complet"
    vivier = tmp_path / "vivier.xlsx"
    assert main(["candidats", str(fiches), "-o", str(vivier)]) == 0
    from passerelle.fiches import lire
    fiche = lire(vivier, "candidat")[0][0]
    assert fiche["competences"] == ["Selenium", "Cypress", "Python", "SQL"]  # déduites du tableau du dossier
    assert "Licence" not in str(fiche.get("notes"))  # le contenu du dossier ne déborde pas dans les notes


def test_constats_de_revue_dossier(tmp_path):
    from passerelle.fiches import normaliser
    from passerelle.texte import fiches_json
    fiche, _ = normaliser({"nom": "A", "competences_techniques": {"X": "Go"}, "Compétences": "Java"}, "candidat")
    assert fiche["competences"] == ["Java"]
    assert fiches_json({"competences": ["Java"]}) == [{"competences": ["Java"]}]
    assert fiches_json({"candidats": [{"nom": "A"}]}) == [{"nom": "A"}]
    produits = traiter_titre(tmp_path, "Ingénieur QA / Analyste de test")
    assert produits.endswith("DC_AB_Ingenieur_QA_Analyste_de_test.docx")


def traiter_titre(tmp_path, titre):
    f = tmp_path / "t.json"
    f.write_text(json.dumps({"prenom": "A", "nom": "B", "titre": titre}), encoding="utf-8")
    return traiter(f, tmp_path, gabarit(tmp_path / "g.docx"))[0][0]


def test_decor_vide_suit_son_bloc_et_formation_a_deux_colonnes(tmp_path):
    """Filet et espace sous un titre de section sont recopiés avec lui ; {{periode}} dans le bloc formation est rempli à part."""
    chemin = gabarit(tmp_path / "g.docx")
    with zipfile.ZipFile(chemin) as z:
        doc = z.read("word/document.xml").decode()
        pied = z.read("word/footer1.xml")
    doc = doc.replace(_p("section", '<w:drawing><wp:anchor><wp:docPr id="7" name="filet"/></wp:anchor></w:drawing>'),
                      _p("section") + "<w:p><w:r><w:t></w:t></w:r></w:p>")
    doc = doc.replace(_p("formation"), _p("formation").replace("{{formation}}", "{{formation}}|{{periode}}"))
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/footer1.xml", pied)
    sortie = tmp_path / "dc.docx"
    generer(FICHE, sortie, chemin)
    xml, _ = texte(sortie)
    assert xml.count("<w:p><w:r><w:t></w:t></w:r></w:p>") >= 2  # le décor suit chaque titre de section
    assert "Université X|2018" in re.sub(r"<[^>]+>", "", xml)
