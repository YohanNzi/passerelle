from openpyxl import load_workbook

from passerelle import main
from passerelle.colonnes import associer
from passerelle.fonctions import niveau, qualifier, service
from passerelle.normalisation import dedoublonner, nom_propre, normaliser, region, separer_nom_complet


def test_entetes_variees():
    association, ignorees = associer(["Prénom", "NOM", "Company", "Job Title", "Ville", "E-mail", "Divers"])
    assert set(association.values()) == {"prenom", "nom", "entreprise", "poste", "localisation", "email"}
    assert ignorees == ["Divers"]


def test_noms():
    assert nom_propre("JEAN-PIERRE") == "Jean-Pierre"
    assert nom_propre("de la FONTAINE") == "De la Fontaine"
    assert separer_nom_complet("Jean DUPONT") == ("Jean", "DUPONT")
    assert separer_nom_complet("Marie Claire") == ("Marie", "Claire")


def test_regions():
    assert region("Toulouse, Occitanie, France") == "Occitanie"
    assert region("Blagnac") == "Occitanie"
    assert region("Paris Area") == "Île-de-France"
    assert region("Berlin") == ""


def test_niveaux_et_services():
    assert niveau("Directrice Générale")[0] == 1
    assert niveau("DSI")[0] == 2
    assert niveau("Responsable Data & BI")[0] == 3
    assert niveau("Data Engineer Senior")[0] == 4
    assert niveau("Assistante de direction")[0] == 5
    assert service("Data Engineer") == "Data"
    assert service("Head of Procurement IT") == "Achats"
    assert service("Responsable Infrastructure Cloud") == "SI / IT"
    assert service("Chargée de recrutement") == "RH"
    assert service("Comptable fournisseurs") == "Finance"


def test_priorite_expliquee():
    c = qualifier({"poste": "DSI"})
    assert c["priorite"] == 6 and "SI / IT" in c["raison"]
    assert qualifier({"poste": ""})["raison"] == "poste inconnu"


def test_direction_generale_si_comptee_comme_direction():
    dsi = qualifier({"poste": "Directeur Général Adjoint Produits (DSI | CIO)"})
    assert dsi["rang"] == 1 and dsi["priorite"] == 6 and "direction SI / Data" in dsi["raison"]
    pdg = qualifier({"poste": "Directeur Général"})
    assert pdg["priorite"] == 1
    assert qualifier({"poste": "Responsable Service Approvisionnements"})["famille_service"] == ""


def test_doublon_par_mail_et_fusion():
    a = normaliser({"prenom": "thomas", "nom": "durand", "email": "T.D@x.example", "linkedin": ""})
    b = normaliser({"prenom": "Thomas", "nom": "Durand", "email": "t.d@x.example", "linkedin": "https://l/in/td"})
    uniques, groupes = dedoublonner([a, b])
    assert len(uniques) == 1 and groupes[0]["motif"] == "même mail" and uniques[0]["linkedin"] == "https://l/in/td"


def test_chaine_complete(tmp_path):
    entree, sortie = tmp_path / "fictif.xlsx", tmp_path / "sortie.xlsx"
    assert main(["exemple", str(entree)]) == 0
    assert main(["contacts", str(entree), "-o", str(sortie)]) == 0
    classeur = load_workbook(sortie)
    assert classeur.sheetnames == ["Contacts", "Organigramme", "Doublons à valider", "Contrôle"]
    lignes = list(classeur["Contacts"].iter_rows(values_only=True))
    entetes, donnees = lignes[0], lignes[1:]
    assert len(donnees) == 8  # 9 lignes, un doublon
    par_nom = {(l[entetes.index("Prénom")], l[entetes.index("Nom")]): dict(zip(entetes, l)) for l in donnees}
    assert par_nom[("Thomas", "Durand")]["Rattachement probable"] == "Claire Martin"
    assert par_nom[("Hugo", "Petit")]["Rattachement probable"] == "Inès Bernard"
    assert par_nom[("Inès", "Bernard")]["Rattachement probable"] == "Thomas Durand"
    assert par_nom[("Inès", "Bernard")]["Confiance rattachement"].startswith("faible")
    assert "Commentaire" in entetes
    assert donnees[0][entetes.index("Priorité")] >= donnees[-1][entetes.index("Priorité")]
    controle = dict(classeur["Contrôle"].iter_rows(min_row=2, values_only=True))
    assert controle["Doublons fusionnés"] == "1"
    assert controle["Mails invalides (surlignés)"] == "1"


def test_format_annuaire(tmp_path):
    from openpyxl import Workbook
    entree, sortie = tmp_path / "annuaire.xlsx", tmp_path / "sortie.xlsx"
    w = Workbook()
    for l in [["Libellé d'origine", "Type", "NOM", "Prénom", "Rôle / précision", "Localisation (indiquée dans le libellé)", "À vérifier"],
              ["BRUNEL (COMMANDES) Juliette", "Personne", "BRUNEL", "Juliette", "COMMANDES", None, None],
              ["(Cdes Sign) GARNIER Chloé", "Personne", "GARNIER", "Chloé", "Cdes Sign", "Lyon, Annecy", None],
              ["GARNIER Chloé", "Personne", "GARNIER", "Chloé", "AO et consultations", None, None],
              ["Dupuis Paul", "Personne", "DUPUIS", "Paul", None, None, None],
              ["_ Commandes", "Boîte générique", None, None, "Commandes", None, None]]:
        w.active.append(l)
    w.save(entree)
    assert main(["contacts", str(entree), "-o", str(sortie), "-e", "Client X"]) == 0
    classeur = load_workbook(sortie)
    assert "Boîtes génériques" in classeur.sheetnames
    lignes = list(classeur["Contacts"].iter_rows(values_only=True))
    e, donnees = lignes[0], lignes[1:]
    assert len(donnees) == 3
    premier = dict(zip(e, donnees[0]))
    assert (premier["Prénom"], premier["Nom"], premier["Entreprise"]) == ("Chloé", "Garnier", "Client X")
    assert "Signataire" in premier["Famille de rôle"] and "Appels d'offres" in premier["Famille de rôle"]
    assert premier["Région"] == "Auvergne-Rhône-Alpes"
    assert dict(zip(e, donnees[-1]))["Raison"] == "poste inconnu"


def test_relecture_garde_le_suivi(tmp_path):
    entree, premiere, seconde = tmp_path / "f.xlsx", tmp_path / "p.xlsx", tmp_path / "s.xlsx"
    main(["exemple", str(entree)])
    main(["contacts", str(entree), "-o", str(premiere)])
    classeur = load_workbook(premiere)
    f = classeur["Contacts"]
    e = [c.value for c in f[1]]
    ligne = next(r for r in f.iter_rows(min_row=2) if r[e.index("Prénom")].value == "Nadia")
    assert ligne[e.index("Recherche LinkedIn")].hyperlink.target.startswith("https://www.linkedin.com/search/")
    ligne[e.index("Poste")].value = "Directrice des Systèmes d'Information"
    ligne[e.index("Statut")].value = "Contacté"
    ligne[e.index("Notes")].value = "rappeler en janvier"
    classeur.save(premiere)
    main(["contacts", str(premiere), "-o", str(seconde)])
    s = list(load_workbook(seconde)["Contacts"].iter_rows(values_only=True))
    e2 = s[0]
    nadia = dict(zip(e2, next(r for r in s[1:] if r[e2.index("Prénom")] == "Nadia")))
    assert nadia["Statut"] == "Contacté" and nadia["Notes"] == "rappeler en janvier"
    assert nadia["Service"] == "SI / IT" and nadia["Niveau"] == "Direction" and nadia["Priorité"] == 6
    assert len(e2) == len(set(e2))  # aucune colonne dupliquée


def test_fichier_sans_entetes(tmp_path):
    f = tmp_path / "vide.csv"
    f.write_text("a;b\n1;2\n", encoding="utf-8")
    assert main(["contacts", str(f)]) == 1


def test_doublons_a_valider_puis_separes(tmp_path):
    from openpyxl import Workbook
    source, premiere, seconde, troisieme = (tmp_path / n for n in ("src.xlsx", "1.xlsx", "2.xlsx", "3.xlsx"))
    w = Workbook()
    for l in [["Libellé d'origine", "Type", "NOM", "Prénom", "Rôle / précision"],
              ["MARTIN Paul", "Personne", "MARTIN", "Paul", "Commandes"],
              ["(adm) MARTIN Paul", "Personne", "MARTIN", "Paul", "adm"],
              ["DURAND Léa", "Personne", "DURAND", "Léa", None],
              ["Durand Léa", "Personne", "DURAND", "Léa", None]]:
        w.active.append(l)
    w.save(source)
    main(["contacts", str(source), "-o", str(premiere)])
    classeur = load_workbook(premiere)
    f = classeur["Doublons à valider"]
    lignes = list(f.iter_rows(min_row=2))
    assert len(lignes) == 2 and all(r[0].value == "À valider" for r in lignes)
    martin = next(r for r in lignes if r[2].value == "Martin")
    assert "(adm) MARTIN Paul" in martin[6].value and martin[5].value == 2
    martin[0].value = "Personnes différentes"
    classeur.save(premiere)

    main(["contacts", str(source), "-o", str(seconde), "-d", str(premiere)])
    contacts = list(load_workbook(seconde)["Contacts"].iter_rows(values_only=True))
    noms = [r[contacts[0].index("Nom")] for r in contacts[1:]]
    assert noms.count("Martin") == 2 and noms.count("Durand") == 1
    decisions = {r[2]: r[0] for r in load_workbook(seconde)["Doublons à valider"].iter_rows(min_row=2, values_only=True)}
    assert decisions == {"Martin": "Personnes différentes", "Durand": "À valider"}

    # Relancer sur le classeur produit garde les décisions, même sans doublon restant.
    main(["contacts", str(seconde), "-o", str(troisieme)])
    decisions = {r[2]: r[0] for r in load_workbook(troisieme)["Doublons à valider"].iter_rows(min_row=2, values_only=True)}
    assert decisions["Martin"] == "Personnes différentes"


def test_croiser_resultats_enrichissement(tmp_path):
    import json
    source, classeur, resultats, sortie = (tmp_path / n for n in ("src.xlsx", "c.xlsx", "r.json", "s.xlsx"))
    from openpyxl import Workbook
    w = Workbook()
    for l in [["Libellé d'origine", "Type", "NOM", "Prénom", "Rôle / précision"],
              ["DUPONT Anne", "Personne", "DUPONT", "Anne", None],
              ["MARTIN Paul", "Personne", "MARTIN", "Paul", "Commandes"],
              ["_ Commandes", "Boîte générique", None, None, "Commandes"]]:
        w.active.append(l)
    w.save(source)
    main(["contacts", str(source), "-o", str(classeur), "-e", "Exemple SA"])
    resultats.write_text(json.dumps({"contacts": [
        {"first_name": "Anne", "last_name": "Dupont", "job_title": "Directrice des Systèmes d'Information",
         "location": "Guyancourt, Île-de-France", "linkedin_url": "https://www.linkedin.com/in/x"},
        {"first_name": "Marc", "last_name": "Leroy", "job_title": "Head of Data", "company": {"name": "Exemple SA"}},
    ]}), encoding="utf-8")
    assert main(["croiser", str(classeur), str(resultats), "-s", "FullEnrich 2026-12-02", "-o", str(sortie),
                 "-e", "Exemple SA"]) == 0
    wb = load_workbook(sortie)
    lignes = list(wb["Contacts"].iter_rows(values_only=True))
    e = lignes[0]
    par = {r[e.index("Nom")]: dict(zip(e, r)) for r in lignes[1:]}
    anne = par["Dupont"]
    assert anne["Poste"].startswith("Directrice") and anne["Source poste"] == "FullEnrich 2026-12-02"
    assert anne["Service"] == "SI / IT" and anne["Priorité"] == 6 and anne["Origine du contact"] == "fichier"
    assert par["Leroy"]["Origine du contact"] == "FullEnrich 2026-12-02" and par["Leroy"]["Service"] == "Data"
    assert par["Martin"]["Rôle (fichier)"] == "Commandes" and not par["Martin"]["Poste"]
    assert "Boîtes génériques" in wb.sheetnames  # conservées à la relecture


def test_format_mail_deduit_des_exemples():
    from passerelle.formats_mail import appliquer, deduire, formats_correspondants
    assert formats_correspondants("Mathilde", "Delorme", "madelorme") == {"pr+nom"}
    assert formats_correspondants("Jean-Paul", "Le Gall", "jean-paul.legall") == {"prenom.nom"}
    contacts = [
        {"prenom": "Anne", "nom": "Dupont", "entreprise": "Exemple", "email": "anne.dupont@exemple.fr"},
        {"prenom": "Paul", "nom": "Martin", "entreprise": "Exemple", "email": "paul.martin@exemple.fr"},
        {"prenom": "Élodie", "nom": "Ferré", "entreprise": "Exemple", "email": ""},
        {"prenom": "Luc", "nom": "Durand", "entreprise": "Autre", "email": ""},
    ]
    formats = deduire(contacts)
    assert formats == {"Exemple": {"format": "prenom.nom", "domaine": "exemple.fr", "appuis": 2, "total": 2}}
    assert appliquer(contacts, formats) == 1
    assert contacts[2]["mail_probable"] == "elodie.ferre@exemple.fr" and "2/2" in contacts[2]["format_mail"]
    assert contacts[0]["mail_probable"] == "" and contacts[3]["mail_probable"] == ""  # mail connu / pas d'exemple


def test_format_mail_ambigu_non_deduit():
    from passerelle.formats_mail import deduire
    # « Jo » : « 2 lettres du prénom + nom » et « prénom + nom » donnent la même adresse.
    assert deduire([{"prenom": "Jo", "nom": "Blanc", "entreprise": "E", "email": "joblanc@e.fr"}]) == {}


def test_mail_probable_dans_le_classeur(tmp_path):
    import json
    source, classeur, resultats, sortie, relance = (tmp_path / n for n in ("s.xlsx", "c.xlsx", "r.json", "o.xlsx", "re.xlsx"))
    from openpyxl import Workbook
    w = Workbook()
    for l in [["NOM", "Prénom"], ["DUPONT", "Anne"], ["MARTIN", "Paul"], ["FERRÉ", "Élodie"]]:
        w.active.append(l)
    w.save(source)
    main(["contacts", str(source), "-o", str(classeur), "-e", "Exemple"])
    resultats.write_text(json.dumps([
        {"first_name": "Anne", "last_name": "Dupont", "email": "adupont@exemple.fr"},
        {"first_name": "Paul", "last_name": "Martin", "email": "pmartin@exemple.fr"},
    ]), encoding="utf-8")
    main(["croiser", str(classeur), str(resultats), "-s", "Test", "-o", str(sortie), "-e", "Exemple"])
    main(["contacts", str(sortie), "-o", str(relance)])  # la relecture ne duplique pas les colonnes calculées
    for chemin in (sortie, relance):
        lignes = list(load_workbook(chemin)["Contacts"].iter_rows(values_only=True))
        e = lignes[0]
        assert e.count("Mail probable") == 1
        par = {r[e.index("Nom")]: dict(zip(e, r)) for r in lignes[1:]}
        assert par["Ferré"]["Mail probable"] == "eferre@exemple.fr" and not par["Ferré"]["Email"]
        assert par["Dupont"]["Email"] == "adupont@exemple.fr" and not par["Dupont"]["Mail probable"]


def test_valeur_commencant_par_egal_reste_du_texte(tmp_path):
    source, sortie = tmp_path / "s.csv", tmp_path / "o.xlsx"
    source.write_text('Prénom,Nom,Poste\nAnne,Dupont,"=HYPERLINK(""http://exemple.invalid"",""x"")"\n', encoding="utf-8")
    main(["contacts", str(source), "-o", str(sortie), "-e", "Exemple SA"])
    feuille = load_workbook(sortie)["Contacts"]
    cellules = [c for ligne in feuille.iter_rows() for c in ligne if str(c.value or "").startswith("=")]
    assert cellules and all(c.data_type == "s" for c in cellules)


def test_format_mail_impose_avec_sa_source(tmp_path):
    source, sortie = tmp_path / "s.csv", tmp_path / "o.xlsx"
    source.write_text("Prénom,Nom,Email\nAnne,Dupont,\nJean-Paul,Le Gall,\nPaul,Martin,pmartin@exemple.fr\n", encoding="utf-8")
    assert main(["contacts", str(source), "-o", str(sortie), "-e", "Exemple SA",
                 "-f", "Exemple SA=prenom.nom@groupe.fr", "--source-format", "Hunter, deviné"]) == 0
    lignes = list(load_workbook(sortie)["Contacts"].iter_rows(values_only=True))
    par = {r[lignes[0].index("Nom")]: dict(zip(lignes[0], r)) for r in lignes[1:]}
    assert par["Dupont"]["Mail probable"] == "anne.dupont@groupe.fr" and "Hunter, deviné" in par["Dupont"]["Format de mail"]
    assert par["Le Gall"]["Mail probable"] == "jean-paul.legall@groupe.fr"  # le format imposé l'emporte sur la déduction
    assert "nom composé" in par["Le Gall"]["Format de mail"] and "nom composé" not in par["Dupont"]["Format de mail"]
    assert not par["Martin"]["Mail probable"]
    assert main(["contacts", str(source), "-o", str(sortie), "-f", "Exemple SA=inconnu@groupe.fr"]) == 2
