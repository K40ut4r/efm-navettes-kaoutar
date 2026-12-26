# Plateforme de pilotage des navettes

Application Streamlit qui réunit les résultats du projet : retards, carte du réseau, deux modèles et créneau à renforcer.
Elle **utilise** le code des étapes (accès MongoDB, cache Redis, règle de décision) sans le modifier. Les fichiers d'Aya viennent de son dépôt ; dans celui de Kaoutar, `aya/` en contient une copie.

Ce dossier est identique dans les deux dépôts, sauf `aya/`. Une correction se fait dans les deux.

## Lancer

Depuis la racine du dépôt :

```
pip install -r plateforme/requirements.txt
streamlit run plateforme/app.py
```

L'application lit les fichiers de `ressources/`. Si MongoDB et Redis répondent, elle les utilise ; sinon elle lit l'export de MongoDB et l'indique.

## Refaire les fichiers de `ressources`

Ces scripts partent des données complètes du projet (dossier `donnees`, à côté du dépôt), une fois les étapes 1 à 11 terminées.

```
python plateforme/preparation/1_donnees.py
python plateforme/preparation/2_reseau.py
python plateforme/preparation/3_modeles.py
python plateforme/preparation/4_publier.py
```

## Pages

| Page | Contenu |
|---|---|
| Vue d'ensemble | KPI, évolution quotidienne, écarts à l'arrivée, niveaux de retard |
| Carte du réseau | Tracés et arrêts réels, départs et arrivées, filtres par ligne, heure et sens |
| Créneaux horaires | Cartes de chaleur, profils horaires, créneaux les plus touchés, fiche lue par Redis |
| Centre de prédiction | Comparaison des modèles, simulateur, importance des variables, seuil d'alerte |
| Aide à la décision | Recommandation, preuves, classement |
| Données et services | État réel de HDFS, YARN, MongoDB et Redis ; en ligne, leurs sorties enregistrées. Répartition du travail |

## Organisation

- `coeur/` : lecture des données, état des services, chemins
- `composants/` : thèmes clair et sombre, cartes, tableaux, carte géographique
- `vues/` : une page par fichier
- `preparation/` : fichiers rapides à lire, positions officielles, modèles, publication
- `ressources/` : fichiers lus par l'application
- `aya/` (dépôt de Kaoutar seulement) : fichiers d'Aya, copiés sans modification

## Règles suivies

- **Positions** : horaire officiel MBTA (GTFS) des 16 et 17 avril 2024. Sur 1 129 arrêts, 1 113 ont une position officielle. Les 16 autres ne sont pas affichés, et cinq lignes sans tracé officiel (191, 192, 193, 194, 746_) ne sont pas dessinées.
- **Modèles** : mêmes réglages et mêmes données que `11_modeles`. Le script s'arrête si une mesure diffère de celle du projet.
- **Niveaux** : Faible sous la moyenne du réseau (14,4 %), Modéré de 1 à 2 fois, Élevé de 2 à 3 fois, Critique à partir de 3 fois.
- **Pannes** : sans Redis, MongoDB répond seul. Sans MongoDB, l'application lit l'export du projet et applique la même règle de décision aux mêmes documents.

## Adresses des services

Par défaut `127.0.0.1`. Pour les changer : `EFM_MONGO`, `EFM_REDIS_HOTE`, `EFM_REDIS_PORT`, `EFM_HDFS`, `EFM_YARN`, `EFM_HDFS_DOSSIER`.

Fond de carte : OpenStreetMap et CARTO (connexion Internet nécessaire). Police : Manrope, licence OFL.
