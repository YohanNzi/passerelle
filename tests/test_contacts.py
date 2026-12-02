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
    assert classeur.sheetnames == ["Contacts", "Publipostage", "À relancer", "Organigramme", "Doublons à valider", "Contrôle"]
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
    regles = deduire(contacts)
    assert set(regles) == {"Exemple"}  # « Autre » : ni mail connu ni domaine
    assert regles["Exemple"]["format"] == "prenom.nom" and regles["Exemple"]["fiabilite"] == "déduite"
    assert appliquer(contacts, regles) == {"déduite": 1}
    assert contacts[2]["mail_probable"] == "elodie.ferre@exemple.fr" and "2/2" in contacts[2]["format_mail"]
    assert contacts[0]["fiabilite_mail"] == "connu" and not contacts[0]["mail_probable"]
    assert not contacts[3]["mail_probable"]


def test_format_mail_ambigu_garde_les_deux_pistes():
    from passerelle.formats_mail import appliquer, deduire
    # « Jo » : « prénom + nom » et « 2 lettres du prénom + nom » donnent la même adresse.
    contacts = [{"prenom": "Jo", "nom": "Blanc", "entreprise": "E", "email": "joblanc@e.fr"},
                {"prenom": "Anne", "nom": "Dupont", "entreprise": "E", "email": ""}]
    regles = deduire(contacts)
    assert regles["E"]["fiabilite"] == "ambiguë"
    appliquer(contacts, regles)
    assert contacts[1]["mail_probable"] == "annedupont@e.fr" and contacts[1]["autres_pistes"] == "andupont@e.fr"


def test_format_par_defaut_avec_le_domaine_du_site_ou_indique():
    from passerelle.formats_mail import appliquer, deduire, domaine_propre
    assert domaine_propre("https://www.exemple.fr/contact?x=1") == "exemple.fr"
    assert domaine_propre("pas un domaine") == ""
    contacts = [{"prenom": "Anne", "nom": "Dupont", "entreprise": "A", "domaine": "https://www.a-site.fr"},
                {"prenom": "Paul", "nom": "Martin", "entreprise": "B"}]
    regles = deduire(contacts, domaines={"B": "b-groupe.com"})
    appliquer(contacts, regles)
    assert contacts[0]["mail_probable"] == "anne.dupont@a-site.fr" and contacts[0]["fiabilite_mail"] == "par défaut"
    assert contacts[0]["autres_pistes"] == "adupont@a-site.fr ; a.dupont@a-site.fr ; annedupont@a-site.fr"
    assert "domaine du site" in contacts[0]["format_mail"]
    assert contacts[1]["mail_probable"] == "paul.martin@b-groupe.com" and "domaine indiqué" in contacts[1]["format_mail"]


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


def test_colonne_domaine_et_option_D_dans_le_classeur(tmp_path):
    source, sortie, relance = tmp_path / "s.csv", tmp_path / "o.xlsx", tmp_path / "r.xlsx"
    source.write_text("Prénom,Nom,Société,Site web\nAnne,Dupont,Alpha,https://alpha.example\n"
                      "Paul,Martin,Beta,\nLuc,Durand,Gamma,\n", encoding="utf-8")
    assert main(["contacts", str(source), "-o", str(sortie), "-D", "Beta=beta.example"]) == 0
    main(["contacts", str(sortie), "-o", str(relance), "-D", "Beta=beta.example"])
    for chemin in (sortie, relance):
        wb = load_workbook(chemin)
        lignes = list(wb["Contacts"].iter_rows(values_only=True))
        par = {r[lignes[0].index("Nom")]: dict(zip(lignes[0], r)) for r in lignes[1:]}
        assert par["Dupont"]["Mail probable"] == "anne.dupont@alpha.example"
        assert par["Martin"]["Mail probable"] == "paul.martin@beta.example"
        assert not par["Durand"]["Mail probable"]
        controle = dict(wb["Contrôle"].iter_rows(min_row=2, values_only=True))
        assert controle["Entreprises sans domaine connu (pas de mail probable)"] == "Gamma"


def test_mail_perso_ignore_et_entreprise_sans_casse():
    from passerelle.formats_mail import appliquer, deduire, lire_domaines
    contacts = [{"prenom": "Anne", "nom": "Dupont", "entreprise": "Alpha", "email": "anne.dupont@gmail.com"},
                {"prenom": "Paul", "nom": "Martin", "entreprise": "Alpha", "email": ""},
                {"prenom": "Luc", "nom": "Durand", "entreprise": "Beta", "email": "luc@orange.fr"},
                {"prenom": "Léa", "nom": "Petit", "entreprise": "Beta", "email": ""}]
    regles = deduire(contacts, domaines=lire_domaines(["alpha=alpha.fr"]))
    appliquer(contacts, regles)
    assert contacts[1]["mail_probable"] == "paul.martin@alpha.fr" and contacts[1]["fiabilite_mail"] == "par défaut"
    assert "Beta" not in regles and not contacts[3]["mail_probable"]  # seul indice : une messagerie perso


def test_messages_selon_le_profil():
    from passerelle.messages import charger, choisir, rediger
    contacts = [{"prenom": "Anne", "nom": "Dupont", "entreprise": "Alpha", "poste": "DSI", "famille_service": "SI / IT"},
                {"prenom": "Paul", "nom": "Martin", "entreprise": "Alpha", "famille_service": "Achats"},
                {"prenom": "", "nom": "Durand", "entreprise": "Alpha", "familles_role": "Signataire"},
                {"prenom": "Léa", "nom": "Petit", "entreprise": "Alpha"}]
    assert [choisir(c) for c in contacts] == ["si_data", "achats", "role_client", "defaut"]
    bilan = rediger(contacts, charger())
    anne = contacts[0]
    assert anne["message_mail"].startswith("Bonjour Anne,") and "Votre rôle de DSI" in anne["message_mail"]
    assert "STOP" in anne["message_mail"] and "Alpha" in anne["objet"]
    assert "Votre rôle" not in contacts[3]["message_mail"]  # pas de poste, pas d'accroche
    assert contacts[2]["message_mail"].startswith("Bonjour,")
    assert all(len(c["note_linkedin"]) <= 300 for c in contacts) and "{" not in anne["message_mail"]
    assert bilan["expediteur_a_remplir"] == ["nom", "fonction", "societe", "telephone"]


def test_modeles_personnalises(tmp_path):
    from passerelle.messages import charger, rediger
    perso = tmp_path / "m.toml"
    perso.write_text('[expediteur]\nnom = "Alex Terrieur"\n[modeles.defaut]\nlinkedin = "{salutation} ' + "x" * 300 + '"\n',
                     encoding="utf-8")
    contacts = [{"prenom": "Léa", "nom": "Petit", "entreprise": "Alpha"}]
    bilan = rediger(contacts, charger(perso))
    assert "Alex Terrieur" in contacts[0]["message_mail"] and bilan["trop_longues"] == 1
    assert "nom" not in bilan["expediteur_a_remplir"]


def test_relances_a_j_plus_7():
    from datetime import date
    from passerelle.suivi import calculer_relances, lire_date
    assert lire_date("02/12/2026") == date(2026, 12, 2) == lire_date("2026-12-02 00:00:00")
    assert lire_date("31/02/2026") is None and lire_date("") is None
    contacts = [{"nom": "A", "statut": "Contacté", "date_contact": "2026-11-20"},
                {"nom": "B", "statut": "Contacté", "date_contact": "2026-11-30"},
                {"nom": "C", "statut": "Réponse", "date_contact": "2026-11-01"},
                {"nom": "D", "statut": "Relance J+7", "date_contact": "2026-11-01", "relance": "05/12/2026"}]
    dues = calculer_relances(contacts, date(2026, 12, 2))
    assert [c["nom"] for c in dues] == ["A"] and contacts[0]["relance"] == date(2026, 11, 27)
    assert contacts[1]["relance"] == date(2026, 12, 7) and contacts[2]["relance"] == ""
    assert contacts[3]["relance"] == date(2026, 12, 5)


def test_publipostage_et_relances_dans_le_classeur(tmp_path):
    from datetime import date, datetime
    from passerelle.contacts import traiter
    source, sortie = tmp_path / "s.csv", tmp_path / "o.xlsx"
    source.write_text("Prénom,Nom,Poste,Email,Statut,Date de contact\n"
                      "Anne,Dupont,DSI,anne.dupont@alpha.example,,\n"
                      "Paul,Martin,Acheteur IT,,,\n"
                      "Luc,Durand,DSI adjoint,luc.durand@alpha.example,Contacté,20/11/2026\n", encoding="utf-8")
    traiter(source, sortie, "Alpha", aujourd_hui=date(2026, 12, 2))
    wb = load_workbook(sortie)
    pub = list(wb["Publipostage"].iter_rows(values_only=True))
    adresses = {r[pub[0].index("Adresse")]: r for r in pub[1:]}
    assert set(adresses) == {"anne.dupont@alpha.example", "paul.martin@alpha.example"}  # Luc déjà contacté
    assert adresses["paul.martin@alpha.example"][pub[0].index("Fiabilité du mail")] == "déduite"
    assert {r[pub[0].index("Lot")] for r in pub[1:]} == {1}
    rel = list(wb["À relancer"].iter_rows(values_only=True))
    assert len(rel) == 2 and rel[1][rel[0].index("Nom")] == "Durand"
    assert rel[1][0] == datetime(2026, 11, 27)


def test_lots_de_publipostage_par_modele():
    from passerelle.messages import TAILLE_LOT, publipostage
    contacts = [{"nom": f"N{i}", "email": f"n{i}@a.example", "modele_message": "defaut", "priorite": i % 3}
                for i in range(TAILLE_LOT + 5)] + [{"nom": "X", "email": "x@a.example", "modele_message": "achats"}]
    lignes = publipostage(contacts)
    lots = [l["Lot"] for l in lignes if l["Modèle"] == "defaut"]
    assert lots.count(1) == TAILLE_LOT and lots.count(2) == 5
    assert [l["Lot"] for l in lignes if l["Modèle"] == "achats"] == [1]
    premiers = [l["Priorité"] for l in lignes if l["Modèle"] == "defaut"][:TAILLE_LOT]
    assert min(premiers) >= max(l["Priorité"] for l in lignes if l["Modèle"] == "defaut" and l["Lot"] == 2)


def test_statut_saisi_sans_majuscule(tmp_path):
    from datetime import date
    from passerelle.contacts import traiter
    source, sortie = tmp_path / "s.csv", tmp_path / "o.xlsx"
    source.write_text("Prénom,Nom,Statut,Date de contact\nLuc,Durand,contacte,2026-11-20\n", encoding="utf-8")
    traiter(source, sortie, "Alpha", aujourd_hui=date(2026, 12, 2))
    assert len(list(load_workbook(sortie)["À relancer"].iter_rows())) == 2
