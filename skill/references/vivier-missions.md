# Vivier, missions et rapprochement

Trois commandes, à lancer depuis `scripts/` :
- `python -m passerelle candidats fiches.json -a vivier.xlsx` : ajoute ou complète des candidats ;
- `python -m passerelle missions fiches.json -a missions.xlsx` : ajoute ou complète des missions ;
- `python -m passerelle rapprocher vivier.xlsx missions.xlsx -o rapprochement.xlsx`.
Sans `-a` (premier passage), ajouter `-o vivier.xlsx` ou `-o missions.xlsx`.

## 1. Lire les documents et écrire les fiches
Lire chaque document déposé (CV en PDF, Word ou image ; fiche de mission ; mail collé ou enregistré ; Excel),
puis écrire **un seul fichier JSON** (liste de fiches) avec les champs ci-dessous. Un champ inconnu reste absent :
ne jamais deviner une disponibilité, un TJM ou un nombre d'années.

Candidat :
```json
{"prenom": "Anne", "nom": "Dupont", "titre": "Data Engineer", "competences": ["Python", "BigQuery", "dbt"],
 "experience": 6, "disponibilite": "2027-01-04", "tjm": 550, "localisation": "Toulouse", "mobilite": "Occitanie",
 "langues": "anglais courant", "certifications": "GCP Professional Data Engineer", "secteurs": "aéronautique",
 "email": "anne.dupont@exemple.fr", "telephone": "06 …", "source": "CV-Anne-Dupont.pdf"}
```
Mission :
```json
{"ref": "AO-2026-12", "titre": "Data Engineer GCP", "client": "…", "lieu": "Blagnac", "teletravail": "2 j/semaine",
 "debut": "2027-01-04", "duree": "6 mois", "tjm_max": 600, "requises": ["Python", "BigQuery", "Airflow"],
 "souhaitees": ["dbt", "Terraform"], "experience_min": 4, "langues": "anglais", "source": "mail du 02/12"}
```
- **competences / requises / souhaitees** : technologies et méthodes, une par élément, telles qu'écrites
  (Passerelle unifie « k8s » et « Kubernetes »). Séparer ce qui est exigé (requises) de ce qui est apprécié
  (souhaitees) ; en cas de doute, requises.
- **experience** : années d'expérience professionnelle totales, calculées depuis les dates du CV si besoin.
- **disponibilite** : date `AAAA-MM-JJ`, ou « immédiate » si le CV ou l'utilisateur le dit.
- **Ne jamais extraire** âge, date de naissance, photo, genre, nationalité, situation familiale, santé, adresse
  postale. Passerelle les écarte de toute façon et le signale dans l'onglet Contrôle.
- Un document illisible ou ambigu : le dire, et demander plutôt que d'inventer.

## 2. Mettre à jour les classeurs
Lancer `candidats` ou `missions` avec le dernier classeur de l'utilisateur en `-a`. Une fiche déjà présente
(même mail, ou même prénom et nom ; même référence de mission, ou même titre et client) est complétée sans
écraser ; les compétences s'ajoutent ; statut et notes de l'utilisateur sont gardés. Résumer l'onglet Contrôle,
et signaler les « compétences hors référentiel » (elles sont comparées telles quelles).

## 3. Rapprocher
Lancer `rapprocher` sur le vivier et les missions. Présenter, pour chaque mission, les 3 premiers profils avec
leur score, les compétences manquantes et les points « À vérifier ». Le classeur contient aussi la matrice
complète, la vue par candidat et la méthode de calcul (onglet Méthode).

**C'est une aide au choix, pas une sélection.** Le dire en présentant le résultat :
- un score n'exclut personne : tous les candidats restent dans la matrice ;
- les points « À vérifier » (disponibilité, TJM, mobilité inconnus) se confirment avec le candidat ;
- la décision appartient à l'utilisateur, qui la note dans la colonne Décision.
Ne jamais ajouter de critère qui ne tient pas au métier (âge, école prestigieuse, nom, photo, trou dans le CV).

## Statuts
Candidat : Disponible, En mission, Placé, Inactif (placés et inactifs sont hors rapprochement).
Mission : Ouverte, Pourvue, Perdue, Abandonnée (seules les ouvertes sont rapprochées).
