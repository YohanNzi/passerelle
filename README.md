# Passerelle

**Les outils du quotidien d'un business manager d'ESN, pilotés depuis Claude** : prospection commerciale,
vivier de candidats, rapprochement avec les missions et dossiers de compétences au format de la société.
Un moteur Python déterministe fait les calculs, et Claude lit, harmonise et explique.

**Clé en main pour un utilisateur non technique** : [INSTALLATION.md](INSTALLATION.md) (plugin Claude, 15 minutes, sans terminal).

`Python 3.12` · `openpyxl` (seule dépendance) · `pytest` (39 tests) · plugin Claude (skill + 4 commandes)

## Le problème
Un business manager d'ESN passe une bonne partie de sa semaine sur de la manutention :
- des exports de contacts hétérogènes (en-têtes variables, doublons, postes en vrac) à transformer en plan de prospection ;
- des CV reçus par mail en PDF, Word ou photo, et des fiches de mission en PDF, Word ou capture d'appel d'offres ;
- un dossier de compétences à la charte de la société, refait à la main pour chaque candidat ;
- le rapprochement entre le vivier et les missions ouvertes, fait de mémoire.

## Ce que fait Passerelle

| Volet | Commandes | Résultat |
|---|---|---|
| Prospection | `contacts`, `croiser` | Classeur trié par priorité (avec la raison), organigramme probable, mails probables par format d'entreprise, brouillons de messages selon le profil, relances à J+7 |
| Vivier et missions | `candidats`, `missions` | Classeurs tenus à jour depuis des fiches JSON, en gardant le suivi saisi à la main |
| Rapprochement | `rapprocher` | Score sur 100 expliqué critère par critère, matrice candidats × missions, méthode jointe |
| Dossier de compétences | `dossier` | Document Word anonyme (initiales) produit depuis un gabarit à marqueurs : en-tête, styles et logo restent ceux de la société |

## Architecture : qui fait quoi

```mermaid
flowchart LR
    A["CV, fiches de mission<br/>(PDF, Word, image, Outlook)"] --> B["Claude<br/>lecture, harmonisation<br/>des libellés, jugement"]
    B --> C["Fiches JSON"]
    D["Exports de contacts<br/>(Excel, CSV)"] --> E
    C --> E["passerelle (CLI Python)<br/>scores, déduplication,<br/>traçabilité"]
    E --> F["Classeurs Excel"]
    E --> G["Dossiers Word"]
```

Le partage est volontaire. **Python tient la comptabilité** : un même fichier donne toujours le même score, et chaque
valeur déduite porte sa source (« fichier », « déduit du poste ») ou son niveau de confiance. **Claude porte le jugement
sémantique** : lire un CV en image, reconnaître que deux libellés désignent la même compétence, relire les
compétences manquantes. Un score qui varie d'une exécution à l'autre ne se justifierait pas devant un candidat.

## Choix de conception
- **Aide au choix, jamais sélection** (le recrutement est un usage à haut risque au sens de l'AI Act) : aucun profil
  n'est écarté, les contraintes de mission (habilitation, sur site) sont affichées « À vérifier » sans être notées,
  et l'âge, le genre, la nationalité, la photo et l'adresse ne sont ni lus ni conservés.
- **Pondération lisible** : compétences requises 55, souhaitées 15, expérience 10, disponibilité 10, TJM 5, lieu 5.
  Un critère non renseigné vaut la moitié des points : ni bonus ni pénalité complète.
- **Rien n'est envoyé** : l'outil prépare les messages et le suivi, et c'est une personne qui envoie.
  Les actions qui consomment des crédits d'enrichissement (FullEnrich) demandent une confirmation.
- **Mails probables gratuits** : le format de chaque entreprise est déduit des adresses déjà connues, avec sa
  fiabilité affichée. Ces adresses ne sont jamais présentées comme vérifiées.
- **Données hors dépôt** : `.xlsx`, `.csv`, CV et gabarit de la société sont exclus. Les exemples sont fictifs.

## Essayer en deux minutes (données fictives)

```bash
uv sync
uv run passerelle exemple --complet essai/     # contacts, candidats et missions inventés
cd essai
uv run passerelle contacts contacts-fictifs.xlsx
uv run passerelle candidats candidats-fictifs.json      # → vivier.xlsx
uv run passerelle missions missions-fictives.json       # → missions.xlsx
uv run passerelle rapprocher vivier.xlsx missions.xlsx  # → rapprochement.xlsx
```

Extrait de l'onglet **Contacts** (priorité expliquée, service déduit du poste) :

| Priorité | Raison | Poste | Service |
|---|---|---|---|
| 6 | service SI / IT (+3), niveau Direction (+3) | DSI - Directeur des Systèmes d'Information | SI / IT |
| 5 | service Achats (+2), niveau Direction (+3) | Head of Procurement IT | Achats |
| 5 | service Data (+3), niveau Management (+2) | Responsable Data & BI | Data |

Extrait de l'onglet **Par mission** du rapprochement, pour une mission « Data Engineer GCP » fictive :

| Rang | Candidat | Score | Justification | À vérifier |
|---|---|---|---|---|
| 1 | Data Engineer | 92 | 3/3 compétences requises ; 1/2 souhaitées ; 6 ans pour 4 demandés ; dispo le 04/01 pour un début le 04/01 ; TJM 550 € pour 600 € max | |
| 2 | Ingénieure QA | 38 | 1/3 compétences requises ; 0/2 souhaitées ; 4 ans pour 4 demandés ; dispo le 01/02 pour un début le 04/01 | |
| 3 | Développeur .NET | 28 | 0/3 compétences requises ; 0/2 souhaitées ; 8 ans pour 4 demandés ; dispo immédiate | TJM |

Les trois profils restent affichés : le classeur propose, il n'écarte personne. La matrice montre l'inverse pour
la mission .NET (98 pour le développeur .NET). Le dossier de compétences (`dossier`) demande un gabarit Word
(`--gabarit`), qui n'est pas fourni dans le dépôt.

## Qualité
- 39 tests (`uv run pytest`) : lecture des en-têtes, déduplication, formats de mail, rapprochement, dossier Word.
- Deux passes de revue de code avant publication, 9 constats corrigés. Exemples : un vivier écrasé si l'on oubliait
  l'option d'ajout `-a`, ou « 10 à 15 ans » d'expérience lu comme 1015.
- Éprouvé sur de vrais CV (PDF, Word, photo) et cinq fiches de mission, qui restent hors du dépôt.

## Structure du dépôt

```
src/passerelle/   CLI et moteur (contacts, croiser, fiches, rapprochement, dossier…)
outils/           fabrication d'un gabarit Word à partir d'un dossier modèle de la société
skill/            skill Claude : consignes et références chargées à la demande
plugin/           plugin Claude : la skill et les commandes /passerelle:…
tests/            pytest
INSTALLATION.md   mise en place côté utilisateur (Claude, connecteurs, projet)
```

---

# Guide d'utilisation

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
