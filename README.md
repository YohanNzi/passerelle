# Passerelle

Outils d'organisation pour le recrutement et la prospection : contacts, vivier, missions, rapprochement, dossiers de compétences.

**Clé en main pour un utilisateur non technique** : [INSTALLATION.md](INSTALLATION.md) (plugin Claude, 15 minutes, sans terminal).
Essai complet sans donnée réelle : `uv run passerelle exemple --complet essai/` (contacts, candidats et missions fictifs).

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

### Brouillons de messages et relances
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
3. **Suivi** : après l'envoi, passer le Statut à « Contacté » et saisir la Date de contact. À la relance suivante, la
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
`./construire-skill.sh` produit `dist/passerelle-plugin.zip` (plugin : skill + commandes) et `dist/passerelle.zip`
(skill seule). Dans Claude : Personnaliser → Plugins → Importer un plugin (l'exécution de code doit être activée). Avec le connecteur **FullEnrich** branché,
la skill cherche les décideurs de l'entreprise visée et complète le classeur (`passerelle croiser`).
Toute action qui consomme des crédits FullEnrich est soumise à confirmation.

## Vivier, dossiers de compétences et missions

Le circuit : un CV arrive (PDF, Word, photo) → Claude en tire une fiche JSON → `dossier` produit le dossier de
compétences Word au format de la société, et `candidats` ajoute la personne au vivier → `rapprocher` propose, pour
chaque mission ouverte, les profils les plus proches.

| Commande | Rôle |
|---|---|
| `passerelle dossier fiches.json -o dossiers/ [-g gabarit.docx]` | un dossier de compétences anonyme (initiales) par fiche |
| `passerelle candidats fiches.json [-a vivier.xlsx]` | ajoute ou complète le vivier ; statut et notes saisis à la main sont gardés |
| `passerelle missions fiches.json [-a missions.xlsx]` | idem pour les missions, contraintes comprises (habilitation, sur site, 2x9) |
| `passerelle rapprocher vivier.xlsx missions.xlsx` | score sur 100 expliqué critère par critère, matrice, vue par candidat, méthode |

**Gabarit** : un .docx dont le corps contient un paragraphe modèle par bloc, repéré par un marqueur
(`{{initiales}}`, `{{titre}}`, `{{section}}`, `{{puce}}`, tableau `{{categorie}}`/`{{valeurs}}`, `{{formation}}`,
`{{diplome}}`, `{{texte}}`, `{{poste}}`/`{{periode}}`, `{{sous_titre}}`, `{{paragraphe}}`, `{{realisation}}`,
`{{environnement}}`). En-tête, pied de page, styles et logo restent ceux du gabarit. Le gabarit de la société n'est
pas dans ce dépôt : `construire-skill.sh` l'ajoute au paquet de la skill (variable `GABARIT`).

**Rapprochement** : une aide au choix. Aucun profil n'est écarté, les contraintes de mission ne sont jamais notées
mais toujours affichées « À vérifier », et âge, genre, nationalité, photo ou adresse ne sont ni lus ni conservés.
