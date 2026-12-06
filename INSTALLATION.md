# Installer Passerelle dans Claude (forfait Pro, en partant de zéro)

Durée : 15 minutes. Les intitulés des menus peuvent légèrement varier selon la version de Claude.

## 1. Activer l'exécution de code
Réglages → Capacités → **Exécution de code et création de fichiers** : activé.
Sans cela, Claude ne peut produire ni classeur Excel ni dossier Word.

## 2. Importer le plugin
Personnaliser → **Plugins** → Ajouter → **Importer un plugin** → choisir `passerelle-plugin.zip`.
Le plugin est rattaché au compte : il est disponible sur le web comme dans l'application de bureau.
Il apporte la skill Passerelle et quatre commandes à taper dans une conversation :

| Commande | Pour |
|---|---|
| `/passerelle:nouveaux-cv` | CV reçus → dossiers de compétences Word + vivier |
| `/passerelle:missions` | nouvelles missions (fichiers ou mails) → missions.xlsx |
| `/passerelle:rapprocher` | qui proposer sur chaque mission, avec les raisons |
| `/passerelle:prospecter <entreprise>` | liste de contacts → classeur de prospection priorisé |

Sans commande, il suffit aussi de déposer un fichier et de dire ce qu'on veut : la skill se déclenche seule.

## 3. Connecter Outlook (recommandé)
Personnaliser → **Connecteurs** → Microsoft 365 → **Compte professionnel**, puis se connecter.
Le connecteur est en lecture seule et ne voit que ce que l'on voit déjà dans sa boîte.
Il permet de dire « relève les missions reçues cette semaine » au lieu d'enregistrer chaque pièce jointe.

## 4. Connecter FullEnrich (facultatif, pour la prospection)
Personnaliser → **Connecteurs** → FullEnrich, puis connexion au compte FullEnrich de l'entreprise.
Recherches et aperçus sont gratuits ; Claude demande toujours l'accord avant de dépenser des crédits.

## 5. Créer un projet « Passerelle »
Projets → Nouveau projet « Passerelle ». Y faire toutes les conversations Passerelle.
À la première conversation, Claude propose de remplir le **contexte** (offre de la société, clients visés,
profils placés, critères d'une bonne mission, ton des messages) : le coller dans les instructions du projet.
Il s'affine ensuite au fil des échanges.

## 6. Premier essai
Dans le projet : « Fais-moi un essai de Passerelle avec des données fictives. » Claude crée des contacts, candidats et
missions inventés, produit les classeurs et les explique : rien de réel n'est touché.
Puis un vrai CV : déposer le fichier et taper `/passerelle:nouveaux-cv`.

## Au quotidien
- **Garder ses classeurs** : `vivier.xlsx`, `missions.xlsx` et les classeurs de prospection ne restent pas dans
  Claude d'une conversation à l'autre. Les enregistrer, puis les redéposer quand on en a besoin.
  Les statuts, notes et décisions saisis à la main sont toujours conservés.
- **Relire avant d'envoyer** : dossiers de compétences, rapprochements et brouillons de messages sont des
  propositions. Rien n'est jamais envoyé par Claude.
- **Le rapprochement est une aide au choix** : aucun profil n'est écarté automatiquement, et les contraintes de
  mission (habilitation, présence sur site, horaires) sont à vérifier avec chaque candidat.
