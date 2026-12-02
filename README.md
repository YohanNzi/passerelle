# Passerelle

Outils d'organisation pour le recrutement et la prospection. Premier module : **contacts**.

## Contacts : nettoyer, qualifier, organiser un fichier de prospection

```bash
uv sync
uv run passerelle contacts mon-fichier.xlsx            # produit mon-fichier-passerelle.xlsx
uv run passerelle exemple                               # fichier fictif pour essayer
```

Entrée : un Excel (`.xlsx`) ou un CSV. Les en-têtes sont reconnus en français ou en anglais
(Prénom, Nom, Société, Poste, Localisation, E-mail, LinkedIn…), où qu'ils soient dans les 10 premières lignes.
Les colonnes non reconnues sont recopiées telles quelles.

Sortie, un classeur de trois onglets :
- **Contacts** : un contact par ligne, trié par priorité, avec la raison de la priorité, le service, le niveau,
  la région, le rattachement probable et des colonnes de suivi (statut en liste déroulante, dates, notes).
  Les mails invalides sont surlignés.
- **Organigramme** : l'arbre probable, entreprise par entreprise.
- **Contrôle** : lignes lues, doublons fusionnés, colonnes reconnues, répartition par service.

### Compléter à la main, puis relancer
Chaque contact a deux liens, « Recherche LinkedIn » et « Recherche web », à ouvrir soi-même.
Renseigner la colonne **Poste** (et au besoin Service ou Équipe), tenir **Statut**, dates et **Notes**,
puis relancer `passerelle contacts` sur le classeur produit : le suivi est conservé, et service, niveau,
priorité et rattachement sont recalculés. Option `-e NOM` : entreprise à appliquer si le fichier n'a pas
de colonne entreprise.

### Messages, publipostage et relances
Chaque contact reçoit un brouillon : **Objet**, **Message mail** et **Note LinkedIn** (300 caractères au plus),
choisis selon son profil (colonne **Modèle**) :

| Modèle | Pour qui |
|---|---|
| `si_data` | service SI / IT ou Data |
| `achats` | service Achats |
| `role_client` | rôle commandes, signature ou consultations indiqué dans le fichier |
| `defaut` | tous les autres |

1. `passerelle modeles mes-modeles.toml` écrit les modèles par défaut. Renseigner `[expediteur]` (nom, fonction,
   société, téléphone) et ajuster les textes : variables `{prenom}`, `{entreprise}`, `{poste}`…
2. Relancer avec `--modeles mes-modeles.toml`. L'onglet Contrôle signale un expéditeur non renseigné et les notes
   LinkedIn trop longues. Chaque mail se termine par une mention permettant de s'opposer (« STOP »).
3. **Publipostage** : un onglet avec les contacts « À contacter » qui ont une adresse (mail connu, sinon mail
   probable), par modèle et par priorité, découpés en **lots de 50**. Dans Word : Publipostage → Messages
   électroniques → Utiliser une liste existante (ce classeur, onglet Publipostage) → filtrer sur un **Modèle** et un
   **Lot**, insérer le champ Message, puis Terminer et fusionner → Envoyer des messages électroniques (champ Adresse,
   objet repris du modèle). Word n'accepte qu'un objet par envoi, d'où un envoi par modèle. Commencer par les adresses
   les plus fiables, et un lot par jour au plus.
4. **Suivi** : après l'envoi, passer le Statut à « Contacté » et saisir la Date de contact. À la relance suivante, la
   **Relance prévue** est fixée à J+7, et l'onglet **À relancer** liste les relances dues.

Les messages se recalculent à chaque relance : modifier le modèle, pas la cellule. Rien n'est jamais envoyé par
Passerelle.

### Valider les doublons
L'onglet **Doublons à valider** liste chaque groupe fusionné (même mail, ou à défaut même prénom, nom et
entreprise), avec ses libellés d'origine, rôles et localisations. Choisir « Même personne » ou « Personnes
différentes » dans la colonne Décision, puis relancer sur le fichier d'origine avec les décisions :
`passerelle contacts origine.xlsx -d classeur-valide.xlsx`. Les homonymes sont alors séparés (colonne Homonyme)
et les décisions sont reprises à chaque relance.

### Ce qui est déduit, et comment le lire
Chaque valeur déduite porte sa source (« fichier », « déduit du poste », « déduit de la localisation ») ou
son niveau de confiance. Le rattachement est une **hypothèse** tirée du service et du niveau hiérarchique
lus dans l'intitulé du poste : à confirmer avant de s'en servir dans un message.

### Mails probables : une piste pour chaque contact, sans dépenser de crédits
Passerelle propose une adresse à chaque contact sans mail, dans la colonne **Mail probable**, à partir du domaine
et du format de son entreprise, pris du plus fiable au moins fiable :

| | Source | Fiabilité affichée |
|---|---|---|
| Format | imposé avec `-f "Entreprise=prenom.nom@exemple.fr" --source-format "…"` | indiquée |
| | déduit des mails connus de l'entreprise (fichier ou `croiser`) | déduite, ou ambiguë si plusieurs règles collent |
| | à défaut, `prenom.nom`, le plus courant | par défaut |
| Domaine | `-D "Entreprise=exemple.fr"`, sinon celui des mails connus (hors Gmail, Orange…), sinon la colonne Domaine / Site web | précisé dans Format de mail |

- **Autres pistes** : quand le format est « par défaut » ou « ambiguë », les variantes suivantes (`pnom`, `p.nom`…).
- **Format de mail** : la règle appliquée et son origine. Les noms composés ou à particule sont signalés « à vérifier ».
- L'onglet Contrôle liste les entreprises sans domaine connu, qui n'ont donc pas de mail probable.
- Ces adresses ne sont jamais vérifiées et la colonne Email n'est jamais remplie par déduction. Le domaine du site web
  peut différer de celui des mails (un groupe et ses filiales, par exemple).
- Pour fiabiliser à moindre coût : enrichir deux ou trois contacts par entreprise, de préférence avec un nom simple,
  puis `croiser` : le format passe de « par défaut » à « déduite ».

### Règles à ajuster
Dans `src/passerelle/fonctions.py` : mots-clés des services et des niveaux, points de priorité
(`POINTS_SERVICE`, `POINTS_NIVEAU`). Dans `organigramme.py` : `SERVICE_PARENT`.

## Ce que l'outil ne fait pas
Aucun envoi de message et aucune collecte automatisée sur LinkedIn. Les fichiers de données (`.xlsx`, `.csv`)
sont exclus du dépôt.

## Skill Claude (pour l'utiliser sans terminal)
`./construire-skill.sh` produit `dist/passerelle-prospection.zip`. Dans Claude : Réglages → Capacités →
Skills → importer le zip (l'exécution de code doit être activée). Avec le connecteur **FullEnrich** branché,
la skill cherche les décideurs de l'entreprise visée et complète le classeur (`passerelle croiser`).
Toute action qui consomme des crédits FullEnrich est soumise à confirmation.
