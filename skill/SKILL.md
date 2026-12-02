---
name: passerelle-prospection
description: Prépare un fichier de prospection à partir d'une liste de contacts (Excel ou CSV) - nettoyage, doublons, priorités, organigramme probable - et le complète avec FullEnrich si le connecteur est branché. À utiliser quand l'utilisateur dépose une liste de contacts ou de salariés d'une entreprise et veut savoir qui contacter en priorité, ou demande de « préparer », « enrichir » ou « prioriser » une prospection.
---

# Passerelle — prospection

Outil Python fourni dans `scripts/` (seule dépendance : `openpyxl`). Les commandes se lancent depuis
le dossier `scripts/` : `cd scripts && python -m passerelle ...`. Si `openpyxl` manque : `pip install openpyxl`.

## Déroulé
1. **Préparer le classeur** à partir du fichier déposé :
   `python -m passerelle contacts <fichier> -e "<entreprise>" -o <sortie>.xlsx`
   Demander le nom de l'entreprise si le fichier n'a pas de colonne entreprise. Résumer l'onglet Contrôle
   (personnes, doublons à valider, rôles repérés, priorités).
2. **Si le connecteur FullEnrich est disponible**, chercher les décideurs de l'entreprise visée :
   - Utiliser `list_seniorities` et `list_functions_subfunctions` pour choisir les filtres, puis
     `search_people` (entreprise visée ; fonctions SI, IT, Data, Achats ; séniorités direction, head, manager).
   - Montrer d'abord le nombre de résultats et un aperçu. **Toute action qui consomme des crédits
     (révéler un mail ou un téléphone, enrichissement en masse) exige l'accord explicite de l'utilisateur**,
     avec le coût annoncé avant.
   - Enregistrer les résultats en JSON ou CSV (prénom, nom, poste, fonction, localisation, LinkedIn),
     puis : `python -m passerelle croiser <sortie>.xlsx <resultats>.json -s "FullEnrich <AAAA-MM-JJ>" -e "<entreprise>" -o <final>.xlsx`
   - **Mails probables, sans crédits** : Passerelle propose une adresse à chaque contact dès qu'il connaît le domaine
     de son entreprise. Récupérer ce domaine avec `search_companies` (gratuit) et le passer avec
     `-D "<entreprise>=<domaine>"`. Le format est alors `prenom.nom` « par défaut », avec d'autres pistes.
   - **Fiabiliser à moindre coût** : avec l'accord de l'utilisateur, ne révéler le mail que de deux ou trois contacts
     par entreprise (prioritaires, nom simple), puis `croiser` : le format devient « déduite » pour toute l'entreprise.
     Un format connu d'ailleurs (Hunter, signature de mail) s'impose avec `-f` et `--source-format`.
   - Toujours présenter ces adresses comme des pistes non vérifiées, avec leur fiabilité.
   - **Organigramme d'une entreprise** : si la skill `full-org` du plugin FullEnrich est disponible et que
     l'utilisateur veut voir la structure d'une équipe ou savoir à qui parler, l'utiliser (aperçus gratuits) pour
     produire le diagramme et les recommandations, puis enregistrer les personnes retenues en JSON et les ajouter
     au classeur avec `croiser`. Ne rien exporter ni enrichir sans accord, coût annoncé avant.
   - **Messages** : chaque contact a un brouillon (mail et note LinkedIn) selon son profil. Si l'expéditeur n'est pas
     renseigné (onglet Contrôle), proposer `python -m passerelle modeles mes-modeles.toml`, le remplir avec
     l'utilisateur (nom, fonction, société, téléphone), puis relancer avec `--modeles mes-modeles.toml`.
3. **Rendre le classeur** et dire ce qui a changé : contacts complétés, ajoutés, homonymes non attribués,
   nouveaux contacts en tête de priorité.

## Règles
- Ne jamais envoyer de message ni de demande de connexion : l'outil prépare, l'utilisateur contacte.
- Pas de collecte automatisée sur LinkedIn. Les colonnes « Recherche LinkedIn » et « Recherche web » sont
  des liens que l'utilisateur ouvre lui-même.
- Une donnée existante n'est jamais remplacée ; tout champ ajouté porte sa source et sa date.
- Service, niveau, région et rattachement « déduits » sont des hypothèses : le dire en présentant le résultat.
- Doublons : la fusion par nom peut réunir des homonymes. Renvoyer vers l'onglet « Doublons à valider » ;
  après validation : `python -m passerelle contacts <fichier d'origine> -d <classeur validé> -o <sortie>.xlsx`.

## Envoyer et suivre
- L'onglet Publipostage sert au publipostage Word → Outlook, que l'utilisateur lance lui-même : un envoi par
  modèle et par lot de 50, en commençant par les adresses les plus fiables, un lot par jour au plus.
- Après l'envoi, il passe le Statut à « Contacté » avec la date. Relancer Passerelle : la relance est fixée à J+7
  et l'onglet « À relancer » liste celles qui sont dues. Proposer chaque semaine de regarder cet onglet.

## Relancer après une saisie à la main
Si l'utilisateur a complété des postes, statuts ou notes dans le classeur : `python -m passerelle contacts <classeur> -o <nouveau>.xlsx`.
Le suivi est conservé, le reste se recalcule.

## Ajuster les règles
Mots-clés des services et niveaux, points de priorité : `scripts/passerelle/fonctions.py`.
