# Navettes du campus : où ajouter un départ ? (partie de Kaoutar)

[![CI](https://github.com/K40ut4r/efm-navettes-kaoutar/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/K40ut4r/efm-navettes-kaoutar/actions/workflows/ci.yml)
[![CD](https://github.com/K40ut4r/efm-navettes-kaoutar/actions/workflows/cd.yml/badge.svg)](https://github.com/K40ut4r/efm-navettes-kaoutar/actions/workflows/cd.yml)
[![Application Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://navettes-du-campus.streamlit.app)

Projet de fin de module, Big Data et bases de données NoSQL, ISMAGI 2026-2027.
Binôme : Kaoutar Mezouahi et Aya Laajoul. Encadrant : Pr AISSA Mohamed Khalil.

**Question.** Sur quelle ligne et à quelle heure ajouter un départ, là où les retards d'au moins 10 minutes sont les plus nombreux ?

**Données.** [MBTA Bus Arrival Departure Times 2024](https://gis.data.mass.gov/datasets/96c77138c3144906bce93d0257531b6a/about), licence CC0, mois d'avril 2024. Une ligne brute est le passage d'un bus à un point d'arrêt.

## Ce que contient ce dépôt

| Dossier | Étape | Résultat |
|---|---|---|
| `01_nettoyage` | Télécharger, nettoyer, comparer avant et après | `passages_clean.csv`, 3 figures |
| `02_transformation` | Une ligne par trajet, avec son retard | `trajets_clean.csv` |
| `05_wordcount` | WordCount sur les lignes et les heures (TP01) | sorties triée et non triée, graphique |
| `07_hdfs` | Blocs de 4 Mio, réplication, `fsck` (TP03) | `hdfs_blocs.txt` |
| `08_mongodb` | Import, index, requêtes, contrôles (TP04) | collection `creneaux` |
| `10_dashboard` | Page Créneaux, avec les 5 KPI | tableau de bord Streamlit |
| `11_modeles` | Forêt aléatoire et référence | mesures et importance des variables |
| `commun` | Fichiers identiques dans les deux dépôts | chemins, protocole des modèles |
| `plateforme` | Application en ligne : les résultats du binôme, sur six pages | [navettes-du-campus.streamlit.app](https://navettes-du-campus.streamlit.app) |
| `tests` | Tests automatiques, sans Hadoop, MongoDB ni Redis | lancés par la CI |

Aya réalise les étapes 3, 4, 6, 9, la page Décision et le gradient boosting dans son propre dépôt. Deux de ses fichiers, dont l'application en ligne a besoin, sont copiés sans modification dans [`plateforme/aya`](plateforme/aya).

## Organisation des dossiers

Les deux dépôts se placent côte à côte. Le dossier `donnees` se crée tout seul et n'est pas publié, car il est trop volumineux.

```
projet/
  efm-kaoutar/
  efm-aya/
  donnees/   brut/  nettoye/  resultats/  figures/
```

La variable `EFM_DONNEES` permet de placer `donnees` ailleurs.

## Lancer les étapes

Python 3.10 ou plus récent : `pip install -r requirements.txt`. Les étapes « VM » demandent Hadoop, MongoDB et Redis, installés pendant les TP.

| Ordre | Commande | Où | Dépôt |
|---|---|---|---|
| 1 | `python 01_nettoyage/telecharger.py` (315 Mo) | PC | Kaoutar |
| 2 | `python 01_nettoyage/nettoyer.py` puis `comparer.py` | PC | Kaoutar |
| 3 | `python 02_transformation/transformer.py` | PC | Kaoutar |
| 4 | `python 03_features/features.py` | PC | Aya |
| 5 | `python 11_modeles/foret.py` | PC | Kaoutar |
| 6 | `python 11_modeles/boosting.py` | PC | Aya |
| 7 | `bash 07_hdfs/blocs.sh` | VM | Kaoutar |
| 8 | `bash 05_wordcount/lancer.sh`, puis `python 05_wordcount/graphique.py` | VM, puis PC | Kaoutar |
| 9 | `bash 06_streaming/lancer.sh` | VM | Aya |
| 10 | `bash 08_mongodb/importer.sh` | VM | Kaoutar |
| 11 | `streamlit run 10_dashboard/app.py` | PC ou VM | Kaoutar |

Si le tableau de bord tourne sur le PC et MongoDB dans la VM, indiquez l'adresse avec `EFM_MONGO`, par exemple `mongodb://127.0.0.1:27017`.

## Règles de nettoyage

Chaque ligne supprimée est comptée sous un seul motif ; les nombres sont dans `resultats/rapport_nettoyage.json`.

- Un trajet sans heure réelle d'arrivée est écarté : son retard est inconnu.
- Un départ sans heure réelle est conservé : son heure prévue suffit pour connaître le créneau.
- Un retard inférieur à -30 min ou supérieur à 120 min est jugé aberrant : le plus long trajet prévu dure 98 min.
- 94 étiquettes de type de point sont corrigées : l'arrivée est toujours le dernier point du trajet.

**Attention au mois choisi.** De juin à décembre 2024, les heures du fichier sont décalées de 5 heures (UTC). Le mois d'avril est en heure locale. Pour un autre mois, il faut d'abord corriger ce décalage.

## Refaire la démonstration

Les résultats sont déjà enregistrés dans la VM : il n'est pas nécessaire de relancer les jobs.

1. Dans la VM, démarrer MongoDB sur la base du projet (Redis démarre tout seul) :
   `mongod --dbpath ~/efm_mongo --bind_ip 127.0.0.1 --fork --logpath ~/efm_mongo/mongod.log`
2. Sur le PC, ouvrir le passage vers la VM et laisser cette fenêtre ouverte :
   `ssh -p 2222 -L 27017:127.0.0.1:27017 -L 6379:127.0.0.1:6379 ubuhadoop@127.0.0.1`
3. Sur le PC, dans une autre fenêtre : `streamlit run 10_dashboard/app.py`

Pour voir les deux pages ensemble, lancer la commande depuis le dossier `code` de l'archive finale. Pour montrer HDFS et YARN, lancer `start-dfs.sh` et `start-yarn.sh` dans la VM, puis ouvrir `http://localhost:9870` et `http://localhost:8088` dans son navigateur.

## Application en ligne

La même application est publiée deux fois sur Streamlit Community Cloud, une fois par compte : [celle de Kaoutar](https://navettes-du-campus.streamlit.app) et [celle d'Aya](https://navettes-du-campus-aya.streamlit.app), depuis [efm-navettes-aya](https://github.com/Aya04LA/efm-navettes-aya). Elle ne dépend ni du PC ni de la machine virtuelle : elle lit les fichiers de `plateforme/ressources` (45 Mo), produits par les étapes du projet.

```
pip install -r plateforme/requirements.txt
streamlit run plateforme/app.py
```

Lancez la commande depuis la racine du dépôt, comme sur Community Cloud. Utilisez Python 3.14.

| Réglage sur Community Cloud | Valeur |
|---|---|
| Dépôt | `K40ut4r/efm-navettes-kaoutar` |
| Branche | `production` |
| Fichier principal | `plateforme/app.py` |
| Version de Python | 3.14 |
| Secrets | aucun |

Une application sans visite pendant 12 heures se met en veille. Le bouton « Yes, get this app back up! » la relance en une minute environ.

**Secrets.** Aucun n'est nécessaire. Pour brancher une base accessible depuis Internet, suivez `.streamlit/secrets.toml.example`. Le vrai fichier `secrets.toml` est ignoré par Git.

**Mettre à jour les données.** Relancez les scripts de `plateforme/preparation`, dans l'ordre, puis publiez les fichiers modifiés. Si la version de scikit-learn change, relancez aussi `3_modeles.py` : le modèle enregistré exige la même version.

## CI/CD

```
push ou pull request  ->  CI : Ruff et tests
push sur main         ->  CI réussie  ->  CD : la branche production avance  ->  Community Cloud se met à jour  ->  vérification en ligne
```

| Workflow | Déclenchement | Travail |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | chaque push et pull request | Ruff, puis tests du nettoyage, des modèles, de la règle de décision, des imports, du démarrage de Streamlit et des six pages |
| [`cd.yml`](.github/workflows/cd.yml) | CI réussie après un push sur `main` | avance `production` jusqu'au commit testé, puis ouvre le site public et vérifie sa version et ses six pages |

La branche `production` est le seul mécanisme de déploiement. Ne la modifiez pas à la main : travaillez sur une branche, puis fusionnez dans `main`. Pour annuler une version, faites un `git revert` sur `main`.

Lancer les mêmes contrôles sur son PC :

```
pip install -r tests/requirements.txt
ruff check .
python -m pytest
```
