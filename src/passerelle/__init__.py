"""Passerelle : outils d'organisation pour le recrutement et la prospection."""
import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="passerelle", description=__doc__)
    sous = parser.add_subparsers(dest="commande", required=True)
    p = sous.add_parser("contacts", help="Nettoie, qualifie et organise un fichier de contacts (Excel ou CSV).")
    p.add_argument("entree", type=Path)
    p.add_argument("-o", "--sortie", type=Path, help="Classeur produit (défaut : <entree>-passerelle.xlsx)")
    p.add_argument("-d", "--decisions", type=Path,
                   help="Classeur Passerelle dont l'onglet « Doublons à valider » contient les décisions à appliquer")
    p.add_argument("-e", "--entreprise", default="", help="Entreprise à appliquer quand le fichier n'a pas de colonne entreprise")
    x = sous.add_parser("croiser", help="Complète un classeur Passerelle avec des résultats d'enrichissement (CSV, JSON, Excel).")
    x.add_argument("classeur", type=Path)
    x.add_argument("resultats", type=Path)
    x.add_argument("-s", "--source", required=True, help="Nom et date de la source, ex. « FullEnrich 2026-12-02 »")
    x.add_argument("-o", "--sortie", type=Path)
    x.add_argument("-e", "--entreprise", default="")
    x.add_argument("--sans-ajout", action="store_true", help="Ne pas ajouter les personnes absentes du classeur")
    for commande in (p, x):
        commande.add_argument("-f", "--format-mail", action="append", default=[], metavar="ENTREPRISE=FORMAT@DOMAINE",
                              help="Format de mail à appliquer, ex. « Exemple SA=prenom.nom@exemple.fr » (répétable)")
        commande.add_argument("-D", "--domaine", action="append", default=[], metavar="ENTREPRISE=DOMAINE",
                              help="Domaine des adresses d'une entreprise, ex. « Exemple SA=exemple.fr » (répétable)")
        commande.add_argument("-m", "--modeles", type=Path,
                              help="Fichier de modèles de messages (créer le sien avec « passerelle modeles »)")
        commande.add_argument("--source-format", default="format indiqué à la main, non vérifié",
                              help="Origine du format imposé, reprise dans la colonne « Format de mail »")
    for genre, aide in (("candidats", "Ajoute des fiches candidats (JSON, Excel, CSV) au vivier."),
                        ("missions", "Ajoute des fiches missions (JSON, Excel, CSV) à la liste des missions.")):
        g = sous.add_parser(genre, help=aide)
        g.add_argument("fiches", type=Path, nargs="+")
        g.add_argument("-a", "--existant", type=Path, help="Classeur à compléter (vivier.xlsx ou missions.xlsx)")
        g.add_argument("-o", "--sortie", type=Path, help="Classeur produit (défaut : le classeur existant, ou "
                                                         f"{genre if genre == 'missions' else 'vivier'}.xlsx)")
    r = sous.add_parser("rapprocher", help="Propose, pour chaque mission ouverte, les profils les plus proches.")
    r.add_argument("vivier", type=Path)
    r.add_argument("missions", type=Path)
    r.add_argument("-o", "--sortie", type=Path, default=Path("rapprochement.xlsx"))
    d = sous.add_parser("dossier", help="Produit le dossier de compétences Word de chaque fiche candidat (JSON).")
    d.add_argument("fiches", type=Path)
    d.add_argument("-o", "--sortie", type=Path, default=Path("."), help="Dossier où écrire les .docx")
    d.add_argument("-g", "--gabarit", type=Path, help="Gabarit Word à marqueurs (défaut : celui fourni)")
    m = sous.add_parser("modeles", help="Écrit le fichier de modèles de messages par défaut, à adapter.")
    m.add_argument("sortie", type=Path, nargs="?", default=Path("modeles-messages.toml"))
    e = sous.add_parser("exemple", help="Crée un fichier de contacts fictif pour essayer l'outil.")
    e.add_argument("sortie", type=Path, nargs="?", default=None,
                   help="Fichier (ou, avec --complet, dossier) à écrire")
    e.add_argument("--complet", action="store_true",
                   help="Écrit dans le dossier donné contacts, candidats et missions fictifs (tout le circuit)")
    args = parser.parse_args(argv)

    if args.commande == "exemple":
        from .exemple import creer, creer_complet
        if args.complet:
            for fichier in creer_complet(args.sortie or Path("essai-passerelle")):
                print(f"Fichier fictif créé : {fichier}")
            return 0
        sortie = args.sortie or Path("contacts-fictifs.xlsx")
        creer(sortie)
        print(f"Fichier fictif créé : {sortie}")
        return 0

    if args.commande == "dossier":
        from .dossier import traiter as traiter_dossiers
        try:
            produits = traiter_dossiers(args.fiches, args.sortie, args.gabarit)
        except (ValueError, FileNotFoundError, KeyError) as erreur:
            print(f"Erreur : {erreur}", file=sys.stderr)
            return 1
        for fichier, etat in produits:
            print(f"{fichier} : {etat}")
        return 0

    if args.commande in ("candidats", "missions", "rapprocher"):
        try:
            if args.commande == "rapprocher":
                from .rapprochement import rapprocher
                controle, sortie = rapprocher(args.vivier, args.missions, args.sortie), args.sortie
            else:
                from .fiches import traiter as traiter_fiches
                genre = "candidat" if args.commande == "candidats" else "mission"
                defaut = Path("vivier.xlsx" if genre == "candidat" else "missions.xlsx")
                sortie = args.sortie or args.existant or defaut
                # Sans -a, un classeur déjà présent à la sortie est complété, jamais écrasé (statuts et notes à la main).
                existant = args.existant or (sortie if sortie.exists() else None)
                controle = traiter_fiches(args.fiches, genre, existant, sortie)
        except (ValueError, FileNotFoundError) as erreur:
            print(f"Erreur : {erreur}", file=sys.stderr)
            return 1
        for point, valeur in controle:
            print(f"{point} : {valeur}")
        print(f"\nClasseur produit : {sortie}")
        return 0

    if args.commande == "modeles":
        from .messages import copier_modeles
        if args.sortie.exists():
            print(f"Erreur : {args.sortie} existe déjà, il n'est pas écrasé.", file=sys.stderr)
            return 1
        copier_modeles(args.sortie)
        print(f"Modèles écrits : {args.sortie}. Renseigner [expediteur], puis relancer avec --modeles {args.sortie}")
        return 0

    from .formats_mail import lire_domaines, lire_imposes
    try:
        imposes = lire_imposes(args.format_mail, args.source_format)
        domaines = lire_domaines(args.domaine)
        if args.modeles and not args.modeles.exists():
            raise ValueError(f"fichier de modèles introuvable : {args.modeles}")
    except ValueError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 2

    if args.commande == "croiser":
        from .croiser import croiser
        sortie = args.sortie or args.classeur.with_name(f"{args.classeur.stem}-croise.xlsx")
        try:
            controle = croiser(args.classeur, args.resultats, sortie, args.source, args.entreprise, not args.sans_ajout,
                              imposes, domaines, args.modeles)
        except (ValueError, FileNotFoundError) as erreur:
            print(f"Erreur : {erreur}", file=sys.stderr)
            return 1
        for point, valeur in controle:
            print(f"{point} : {valeur}")
        print(f"\nClasseur produit : {sortie}")
        return 0

    from .contacts import traiter
    sortie = args.sortie or args.entree.with_name(f"{args.entree.stem}-passerelle.xlsx")
    try:
        controle = traiter(args.entree, sortie, args.entreprise, args.decisions, formats_imposes=imposes, domaines=domaines,
                           modeles=args.modeles)
    except (ValueError, FileNotFoundError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    for point, valeur in controle:
        print(f"{point} : {valeur}")
    print(f"\nClasseur produit : {sortie}")
    return 0
