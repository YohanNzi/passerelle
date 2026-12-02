---
name: passerelle
description: Organise le travail d'un business manager d'ESN dans des classeurs Excel - prospection (liste de contacts d'une entreprise à nettoyer, prioriser, compléter avec FullEnrich, brouillons de messages, relances), vivier de candidats (CV en PDF, Word ou image), missions (fiches de mission, appels d'offres, mails) et rapprochement candidats ↔ missions avec justification. À utiliser dès que l'utilisateur dépose des contacts, des CV ou des fiches de mission, ou parle de prospecter, de qualifier un profil, de positionner un consultant ou de trouver qui proposer sur une mission.
---

# Passerelle

Outil Python dans `scripts/` (seule dépendance : `openpyxl`, sinon `pip install openpyxl`).
Toujours lancer depuis ce dossier : `cd scripts && python -m passerelle <commande> ...`.

## Choisir la référence à lire
| L'utilisateur… | Lire |
|---|---|
| découvre Passerelle, ou c'est la première conversation | `references/demarrage.md` |
| dépose une liste de contacts, veut prospecter une entreprise | `references/prospection.md` |
| dépose des CV, des fiches de mission ou des mails de mission, veut savoir qui proposer | `references/vivier-missions.md` |

## Règles communes
- **Les classeurs ne restent pas d'une conversation à l'autre** : demander au début le dernier classeur
  (vivier.xlsx, missions.xlsx, classeur de prospection), et rendre à la fin le classeur mis à jour en
  rappelant de le garder. Sans classeur, repartir de zéro et le dire.
- **Ne rien inventer** : une information absente d'un document reste vide. Une hypothèse (service déduit,
  mail probable, rattachement) est toujours présentée comme telle.
- **Rien n'est envoyé** : ni mail, ni message, ni demande de connexion. Pas de collecte automatisée sur LinkedIn.
- **Crédits FullEnrich** : recherches et aperçus d'abord ; toute action qui consomme des crédits demande
  l'accord explicite de l'utilisateur, coût annoncé avant.
- **Résumer l'onglet Contrôle** après chaque commande, en 3 à 5 lignes, puis proposer la suite.
- **Affiner le contexte** : quand l'utilisateur précise une préférence durable (offre de sa société, ton des
  messages, clients visés, critères d'une bonne mission), proposer en fin de conversation de l'ajouter au
  contexte du projet (voir `references/demarrage.md`).
