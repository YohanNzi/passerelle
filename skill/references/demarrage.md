# Démarrage

L'utilisateur part d'un compte Claude Pro sans autre outil. Passerelle tient dans cette skill ; le connecteur
FullEnrich est un complément facultatif.

## Première conversation : vérifier et installer (une fois)
1. **Exécution de code** : Réglages → Capacités → « Exécution de code et création de fichiers » activée. Sans
   elle, la skill ne peut pas produire de classeur : le dire et s'arrêter là.
2. **Projet « Passerelle »** (recommandé) : créer un projet Claude du même nom et y faire toutes les
   conversations Passerelle. Ses instructions servent de mémoire : y coller le bloc « Contexte » ci-dessous.
3. **FullEnrich** (facultatif, pour la prospection) : Réglages → Connecteurs → FullEnrich, puis connexion à un
   compte FullEnrich. L'essai gratuit donne quelques crédits ; les recherches et aperçus n'en consomment pas.
4. **Outlook** (recommandé, pour les missions et les CV reçus par mail) : Réglages → Connecteurs → Microsoft 365
   → « Compte professionnel ». Le connecteur est en **lecture seule** et ne voit que ce que l'utilisateur voit.
   Si la connexion échoue avec une erreur d'autorisation d'administrateur, c'est le service informatique qui doit
   approuver l'application « M365 MCP Server for Claude » une fois pour l'entreprise.
5. Proposer un premier essai sans données réelles : `python -m passerelle exemple --complet essai/` crée des contacts,
   des candidats et des missions fictifs ; enchaîner `contacts`, `candidats`, `missions`, `rapprocher` sur ces fichiers,
   puis montrer les classeurs et expliquer chaque onglet en deux phrases.

## Commandes du plugin
Si Passerelle est installé en plugin : `/passerelle:nouveaux-cv`, `/passerelle:missions`, `/passerelle:rapprocher`,
`/passerelle:prospecter <entreprise>`. Les rappeler à la première conversation.

## Bloc « Contexte » à coller dans les instructions du projet
Le remplir avec l'utilisateur, en lui posant les questions une par une ; laisser vide ce qu'il ne sait pas encore.
```
Contexte Passerelle
- Ma société et son offre : …
- Mon rôle : …
- Clients et entreprises visés : …
- Profils que je place le plus souvent : …
- Ce qui fait une bonne mission pour moi (TJM plancher, lieux, durée) : …
- Ton de mes messages (tutoiement ou vouvoiement, longueur) et signature : …
- Classeurs en cours : vivier.xlsx, missions.xlsx, prospection-<entreprise>.xlsx (je les redépose à chaque conversation)
```

## Garder ses classeurs
Rien n'est conservé entre deux conversations. L'utilisateur garde ses classeurs (sur son poste ou son espace
partagé) et redépose ceux dont il a besoin. Ses ajouts à la main (statuts, notes, décisions) sont conservés à
chaque passage.

## Mettre à jour le contexte
En fin de conversation, si une préférence durable est apparue, proposer la ligne à ajouter ou à corriger dans
le bloc « Contexte », prête à copier.
