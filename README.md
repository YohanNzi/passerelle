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

### Mails probables : économiser les crédits d'enrichissement
Dès qu'une entreprise a quelques mails connus (dans le fichier ou ajoutés par `passerelle croiser`), Passerelle
cherche la règle qui les explique (`prenom.nom`, `pnom`, `pr+nom` pour deux lettres du prénom, `nom.prenom`…) et
propose une adresse pour les autres contacts de l'entreprise, dans la colonne **Mail probable**. La colonne
**Format de mail** indique la règle et le nombre de mails qui l'appuient. Si deux règles expliquent aussi bien les
exemples, rien n'est proposé. Ces adresses ne sont pas vérifiées : la colonne Email n'est jamais remplie par déduction.
Quand le format vient d'ailleurs (un outil comme Hunter, une signature de mail), l'imposer avec sa source :
`passerelle contacts fichier.xlsx -f "Exemple SA=prenom.nom@exemple.fr" --source-format "Hunter 2026-12-02, non vérifié"`
(option répétable, aussi disponible sur `croiser`). Le format imposé l'emporte sur la déduction et sa source est
reprise dans la colonne Format de mail. Les noms composés ou à particule sont signalés « à vérifier ».
En pratique : enrichir deux ou trois contacts par entreprise suffit, en choisissant des noms simples (sans
particule ni tiret) pour que la règle soit sans ambiguïté.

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
