# INF 438 — Pipeline Airflow → Neo4j sur le LDBC SNB

Reproduction des mesures Neo4j de l'article de Monteiro, Sá et Bernardino (*Experimental Evaluation of Graph
Databases*, Applied Sciences 13(9), 5770, 2023) avec un pipeline **Apache Airflow**, **Neo4j 5 Community**
(APOC + Graph Data Science) et une comparaison ciblée avec **PostgreSQL**, sur le LDBC Social Network
Benchmark (SF 0.1 et SF 1 ; SF 3 en bonus).

En suivant ce README, tout le pipeline se reconstruit sans intervention manuelle à partir d'un dépôt vide.

## Sommaire

1. [Versions](#versions)
2. [Architecture](#architecture)
3. [Démarrage rapide](#démarrage-rapide)
4. [Données LDBC SNB](#données-ldbc-snb)
5. [Le DAG `ldbc_vers_neo4j`](#le-dag-ldbc_vers_neo4j)
6. [Modèle de graphe et requêtes](#modèle-de-graphe-et-requêtes)
7. [Mesures (étapes F et G)](#mesures-étapes-f-et-g)
8. [Vérifications (étape H)](#vérifications-étape-h)
9. [Tableau de bord NeoDash](#tableau-de-bord-neodash)
10. [Organisation du dépôt](#organisation-du-dépôt)
11. [Choix et hypothèses à justifier dans le rapport](#choix-et-hypothèses-à-justifier-dans-le-rapport)
12. [Dépannage](#dépannage)

## Versions

Toutes les versions sont fixées dans `docker-compose.yml`, `airflow/Dockerfile` et `airflow/requirements.txt`, sauf APOC et GDS : l'image Neo4j choisit la version compatible au premier démarrage (`NEO4J_PLUGINS`) ; les versions relevées lors de nos mesures sont dans le tableau ci-dessous.

| Composant | Version | Image / paquet |
|---|---|---|
| Apache Airflow | 3.4.1 (Python 3.12), LocalExecutor | `apache/airflow:3.4.1-python3.12` étendue (`airflow/Dockerfile`) |
| Neo4j | 5.26.35 Community (dernière LTS de la série 5) | `neo4j:5.26.35-community` |
| APOC / Graph Data Science | APOC 5.26.35 et GDS 2.13.16 lors de nos mesures (version compatible choisie par l'image via `NEO4J_PLUGINS`, non figée) | téléchargés au premier démarrage ; vérifier avec `RETURN apoc.version(), gds.version()` |
| PostgreSQL (base de comparaison) | 17.12 | `postgres:17.12` |
| PostgreSQL (base interne d'Airflow) | 17.12 | `postgres:17.12` |
| NeoDash | 2.4.11 | `neo4jlabs/neodash:2.4.11` |
| Proxy Docker | 0.5.0 | `tecnativa/docker-socket-proxy:v0.5.0` |
| Pilote Python Neo4j | 6.4.1 | `neo4j==6.4.1` |
| psycopg | 3.3.9 (fourni par l'image Airflow) | |

Article : Neo4j « 1.4.15 » (très probablement la version de Neo4j Desktop, pas du serveur), machine 16 Go, SSD 512 Go.

## Architecture

```mermaid
flowchart LR
  subgraph Hôte
    D[(./data)]
    R[(./resultats)]
  end
  subgraph Airflow
    S[scheduler + api-server + dag-processor]
  end
  S -- extract / validate / transform --> D
  S -- "load : LOAD CSV, UNWIND (Bolt)" --> N[(Neo4j 5.26)]
  S -- "load : neo4j-admin import (conteneur ponctuel)" --> P[docker-proxy] --> N
  S -- load_relationnel (COPY) --> PG[(PostgreSQL 17)]
  D -. "monté en lecture seule sur /import" .-> N
  S -- report --> R
  ND[NeoDash] --> N
```

* `./data` est partagé : Airflow y écrit, Neo4j le lit sur `/import` (LOAD CSV et `neo4j-admin import`).
* Pour l'import en masse, Neo4j doit être arrêté. La tâche `load` passe par un proxy Docker limité pour
  arrêter le conteneur `inf438-neo4j`, lancer `neo4j-admin database import full` dans un conteneur ponctuel
  de la même image (qui partage ses volumes), puis redémarrer Neo4j.
* Les scripts de mesure tournent dans le conteneur `airflow-cli` (même image, mêmes variables) et lisent
  CPU / mémoire par l'API Docker (même calcul que `docker stats`).

## Démarrage rapide

Prérequis : Docker Desktop (Windows / macOS) ou Docker Engine + Compose v2 (Linux), 16 Go de RAM au moins
(32 Go conseillés pour SF 3), environ 15 Go de disque libre, accès Internet au premier démarrage.

```bash
git clone https://github.com/BerkeYilmazSume/inf438-ldbc-neo4j-airflow.git && cd inf438-ldbc-neo4j-airflow
cp .env.example .env          # puis remplacez TOUS les mots de passe « changez-moi » (dont AIRFLOW_DB_PASSWORD, obligatoire)
# Linux uniquement : mettez AIRFLOW_UID=$(id -u) dans .env
docker compose build          # image Airflow avec le pilote neo4j
docker compose up -d          # ~2 min au premier lancement (téléchargement d'APOC et GDS)
docker compose ps             # tous les services doivent être « healthy »
```

| Interface | Adresse | Identifiants |
|---|---|---|
| Airflow | http://localhost:8080 | `_AIRFLOW_WWW_USER_USERNAME` / `_AIRFLOW_WWW_USER_PASSWORD` du `.env` |
| Neo4j Browser | http://localhost:7474 | `NEO4J_USER` / `NEO4J_PASSWORD` |
| NeoDash | http://localhost:5005 | connexion `bolt://localhost:7687`, mêmes identifiants que Neo4j |
| PostgreSQL | `localhost:5433` | `PG_USER` / `PG_PASSWORD`, base `PG_DB` |

Premier essai en 1 minute, avec le mini jeu de test fourni (`data_test/`, ~220 personnes) :

```bash
docker compose exec airflow-scheduler airflow dags trigger ldbc_vers_neo4j -c '{"sf": "test"}'
```

ou dans l'interface Airflow : DAG `ldbc_vers_neo4j` → *Trigger* → choisir les paramètres.

## Données LDBC SNB

Les données sont les CSV pré-générés du **LDBC SNB Interactive v1** (Datagen Hadoop v1.0.0), variante
**CsvComposite + LongDateFormatter**, celle qu'utilise l'implémentation Cypher officielle du LDBC :

| SF | Fichier | Taille (article) |
|---|---|---|
| 0.1 | `social_network-sf0.1-CsvComposite-LongDateFormatter.tar.zst` | 112 Mo |
| 1 | `social_network-sf1-CsvComposite-LongDateFormatter.tar.zst` | 1,22 Go |
| 3 | `social_network-sf3-CsvComposite-LongDateFormatter.tar.zst` | 3,68 Go |

La tâche `extract` télécharge l'archive depuis `LDBC_BASE_URL` (dépôt SURF / CWI) si elle n'est pas déjà dans
`data/raw/`. **Le dépôt SURF stocke certains fichiers sur bande** : le premier appel répond alors `202` et lance la
récupération (quelques heures) ; la tâche échoue avec un message explicite, relancez-la plus tard. Sinon, téléchargez l'archive à la main depuis
[la page SURF du jeu de données](https://repository.surf.nl/records/emrpz-a2x43)
(liens directs : [page LDBC](https://ldbcouncil.org/data-sets-surf-repository/)),
puis déposez-la, sans la renommer, dans `data/raw/`. La tâche la réutilise alors (pas de nouveau téléchargement).

Format : séparateur `|`, une ligne d'en-tête, dates en millisecondes depuis 1970 (UTC), listes (langues,
e-mails) séparées par `;`. Les lieux des messages sont des pays.

## Le DAG `ldbc_vers_neo4j`

`extract → validate → transform → load → load_relationnel → check → algorithmes_gds → report`

| Tâche | Rôle | Sorties |
|---|---|---|
| `extract` | Télécharge ou réutilise l'archive, décompresse (zstd + tar), inventorie et compte les lignes de chaque fichier | `data/extrait/sfX/inventaire.json` |
| `validate` | Colonnes attendues, valeurs nulles, identifiants en double, dates invalides, références orphelines, amitiés en double ou en boucle | `data/valide/sfX/*.csv`, rejets dans `data/rejets/sfX/<fichier>.csv` (avec le motif), `validation.json` (dont les chiffres de l'étape B) |
| `transform` | Âge à la **fin de l'activité du réseau**, tranche d'âge, VISITED dérivé des Post/Comment (une relation par couple personne–pays, `nbMessages`), KNOWS dédoublonné (une ligne par paire, `person1Id < person2Id`), paramètres des requêtes | `data/transforme/sfX/csv/` (LOAD CSV, UNWIND, PostgreSQL), `neo4j_admin/` (en-têtes typés), `manifeste.json`, `params.json`, `resultats/echantillon/sfX/` |
| `load` | Chargement Neo4j selon `methode_chargement` (voir ci-dessous), contraintes et index | durées détaillées dans le rapport |
| `load_relationnel` | Schéma `sf0_1` / `sf1` / … recréé dans PostgreSQL, `COPY` des 4 tables, index, `ANALYZE` | |
| `check` | Effectifs Neo4j et PostgreSQL = sortie de `transform`, doublons, VISITED sans message, KNOWS en double. **Échoue** si un contrôle échoue | `data/transforme/sfX/check.json` |
| `algorithmes_gds` | Degré, PageRank, Louvain, WCC (propriétés `degre`, `pagerank`, `communaute`, `composante`) | `resultats/resultats_requetes/sfX/gds.json` |
| `report` | Durée de chaque tâche, détail du chargement, effectifs, chiffres de l'étape B, tranches d'âge, vérifications | `resultats/rapports/rapport_sfX_<méthode>_<date>.md` et `.json`, ligne ajoutée à `resultats/temps_chargement.csv` |

Paramètres :

| Paramètre | Valeurs | Défaut | Effet |
|---|---|---|---|
| `sf` | `test`, `0.1`, `1`, `3` | `test` | facteur d'échelle |
| `methode_chargement` | `bulk`, `load_csv`, `unwind` | `bulk` | `bulk` = `neo4j-admin database import full` (chargement initial) ; `load_csv` = `LOAD CSV … CALL { } IN TRANSACTIONS` ; `unwind` = pilote Python, `UNWIND $rows` par lots |
| `reinitialiser` | booléen | `true` | `load_csv` / `unwind` : vider le graphe avant de charger (mesure d'un chargement complet comparable à `bulk`) |
| `taille_lot` | entier | 10000 | taille des transactions / lots |
| `load_relationnel` | booléen | `true` | charger aussi PostgreSQL |
| `algorithmes_gds` | booléen | `true` | lancer les algorithmes GDS |

**Idempotence.** `bulk` remplace la base (`--overwrite-destination`). `load_csv` et `unwind` n'utilisent que
`MERGE` sur des identifiants couverts par des contraintes d'unicité. PostgreSQL : schéma supprimé et recréé
dans une transaction. Démonstration : relancer avec `{"sf": "0.1", "methode_chargement": "load_csv",
"reinitialiser": false}` ; la tâche `check` vérifie qu'aucun doublon n'apparaît.

**Temps de chargement.** La durée de la tâche `load` (rapport et interface Airflow) inclut, pour `bulk`,
l'arrêt et le redémarrage de Neo4j. Le rapport détaille `import_neo4j_admin_ms`, `arret_neo4j_ms`,
`redemarrage_neo4j_ms` et `contraintes_index_ms` pour comparer honnêtement les méthodes.

Exemples :

```bash
docker compose exec airflow-scheduler airflow dags trigger ldbc_vers_neo4j -c '{"sf": "0.1", "methode_chargement": "bulk"}'
docker compose exec airflow-scheduler airflow dags trigger ldbc_vers_neo4j -c '{"sf": "0.1", "methode_chargement": "load_csv"}'
docker compose exec airflow-scheduler airflow dags trigger ldbc_vers_neo4j -c '{"sf": "0.1", "methode_chargement": "unwind"}'
```

Une seule exécution à la fois (`max_active_runs=1`) : Neo4j Community n'a qu'une base utilisateur, donc un
seul facteur d'échelle est chargé dans Neo4j à un instant donné. PostgreSQL garde un schéma par SF.

## Modèle de graphe et requêtes

```
(:Person {id, firstName, lastName, gender, birthday: date, creationDate: datetime, locationIP, browserUsed,
          languages: [..], emails: [..], age, trancheAge, trancheAgeAdaptee [, pagerank, communaute, degre, composante]})
(:City {id, name, countryId})        (:Country {id, name})
(:Person)-[:KNOWS {creationDate}]->(:Person)      une relation par amitié, interrogée sans direction
(:Person)-[:IS_LOCATED_IN]->(:City)
(:Person)-[:VISITED {nbMessages}]->(:Country)
```

Contraintes d'unicité sur `Person.id`, `City.id`, `Country.id` ; index sur `Person.firstName`,
`Person.trancheAge`, `Country.name` (`cypher/schema/contraintes_index.cypher`).

| Fichier | Requête |
|---|---|
| `cypher/requetes/R1_amis.cypher` | R1 amis de X |
| `cypher/requetes/R2_amis_ayant_visite.cypher` | R2 amis de X ayant visité le pays A |
| `cypher/requetes/R3_plus_court_chemin.cypher` | R3 lien X–Y et longueur du plus court chemin (≤ 4 étapes, comme en SQL) |
| `cypher/requetes/R4_plus_d_amis.cypher` | R4 utilisateur ayant le plus d'amis |
| `cypher/requetes/R5_plus_de_lieux.cypher` | R5 utilisateur ayant visité le plus de pays |
| `cypher/requetes/S1_amis_communs.cypher` | amis communs de X et Z |
| `cypher/requetes/S2_recommandation.cypher` | recommandation par amis d'amis |
| `cypher/requetes/S3_amities_par_tranche.cypher` | répartition des amitiés par tranches d'âge |
| `cypher/ldbc/IS1_profil.cypher`, `IS3_amis.cypher` | 2 requêtes courtes officielles LDBC |
| `cypher/ldbc/IC1_amis_transitifs.cypher`, `IC13_plus_court_chemin.cypher` | 2 requêtes complexes officielles LDBC (IC1 adaptée : sans universités ni entreprises) |
| `cypher/mises_a_jour/M1…M4` | ajout d'un utilisateur, ajout et suppression d'une amitié, nettoyage |
| `cypher/gds/` | algorithmes GDS et requêtes de résultats |
| `sql/schema.sql`, `sql/index.sql` | 4 tables, clés primaires et étrangères, index sur chaque colonne de `knows` |
| `sql/requetes/` | R1, R3 (CTE récursive, 4 étapes max), R4, amis communs |

Paramètres des requêtes (`data/transforme/sfX/params.json`, choisis automatiquement et de façon
déterministe par `transform`) : X = personne de degré médian, Y = personne à distance 3 de X, Z = ami d'ami
de X ayant le plus d'amis communs avec lui, A = pays le plus visité par les amis de X.

## Mesures (étapes F et G)

Protocole de `mesures/mesurer.py`, pour chaque système (Neo4j, PostgreSQL), chaque mode d'index (avec,
sans) et chaque requête :

1. redémarrage du conteneur de la base (cache froid), puis **1re exécution notée à part** ;
2. **5 exécutions** : moyenne (comme l'article), **médiane**, écart-type, coefficient de variation, min, max ;
3. CPU et mémoire du conteneur relevés pendant les 5 exécutions (API Docker, même calcul que `docker stats`).

Temps mesuré côté client (envoi → dernière ligne reçue) ; pour Neo4j, le temps serveur est aussi noté.
« Sans index » : Neo4j sans aucune contrainte ni index ; PostgreSQL sans les index secondaires (les clés
primaires restent). Les index sont toujours recréés à la fin.

```bash
# 1. charger un SF avec le DAG (voir plus haut), puis :
docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/mesurer.py --sf 0.1 --mises-a-jour
docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/verifier.py --sf 0.1
# 2. même chose pour --sf 1 (après avoir chargé SF 1 dans Neo4j avec le DAG)
# 3. tableau et graphiques
docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/exporter.py
```

Relevé continu de `docker stats` pendant un chargement (dans un second terminal, avant de déclencher le DAG) :

```bash
docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/stats_docker.py --duree 900 --etiquette sf1_bulk
```

Puis `mesures/resume_stats.py` résume chaque relevé (CPU moyen et maximal, mémoire maximale par conteneur)
dans `resultats/stats_docker_resume.md` / `.csv`. Lancer un relevé par chargement et l'arrêter à la fin du DAG,
sinon les relevés se chevauchent.

Sorties dans `resultats/` :

| Fichier | Contenu |
|---|---|
| `mesures_requetes.csv` | une ligne par (système, SF, requête, index), cumulée entre les exécutions |
| `temps_chargement.csv` | durée de chaque tâche du DAG et détail du chargement, par exécution |
| `tableau_mesures.xlsx` / `.csv` | tableau au format du sujet + détail + **comparaison avec l'article** |
| `graphiques/*.png` | temps par SF, Neo4j vs PostgreSQL, 1re exécution / moyenne / médiane, chargement vs article |
| `resultats_requetes/sfX/*.json` | résultats de chaque requête |
| `verifications_sfX.md` | vérifications de l'étape H et égalité des résultats Neo4j / SQL |
| `rapports/` | rapports du DAG |
| `stats_docker_*.csv` | relevés de ressources |

Ordre conseillé pour une campagne complète (≈ 1 h pour SF 0.1 + SF 1) : pour chaque SF, DAG `bulk` →
mesures → vérifications → DAG `load_csv` → DAG `unwind` → DAG `load_csv` avec `reinitialiser=false`
(idempotence). Puis `exporter.py`.

## Vérifications (étape H)

`mesures/verifier.py --sf X` (et la tâche `check` à chaque exécution du DAG) :

1. effectifs Neo4j et PostgreSQL identiques à ceux de `transform` ;
2. aucune personne en double, aucune relation en double (à relancer après une 2e exécution du DAG) ;
3. aucune relation VISITED sans message (`nbMessages ≥ 1`) ;
4. chaque amitié KNOWS une seule fois (ni en double, ni dans les deux sens, ni en boucle) ;
5. R1, R3, R4 et amis communs : résultat identique dans Neo4j et PostgreSQL.

**Démonstration des rejets.** Les archives LDBC sont cohérentes : sur SF 0.1 et SF 1, `validate` ne rejette
aucune ligne. `mesures/demo_rejets.py` copie le jeu de test dans un dossier temporaire, ajoute une ligne
fautive par règle (identifiant nul ou en double, date illisible, naissance après l'inscription, ligne tronquée,
personne située dans un pays, amitié orpheline, en boucle, en double dans l'autre sens ou sans date, message
sans date, créateur ou lieu inconnu) et vérifie que chacune est rejetée avec le bon motif :

```bash
docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/demo_rejets.py
```

Sortie : `resultats/demo_rejets.md` et les fichiers de rejets dans `resultats/demo_rejets/`.

## Tableau de bord NeoDash

1. Lancer le DAG avec `algorithmes_gds = true` (PageRank et Louvain sont nécessaires).
2. Ouvrir http://localhost:5005, *New Dashboard*, choisir le protocole **`bolt`** (le protocole proposé par
   défaut, `neo4j://`, échoue avec « Could not perform discovery » sur un serveur seul), hôte `localhost`,
   port `7687`, identifiants Neo4j du `.env`.
3. Menu latéral (icône en bas à gauche) → *+* → *Import* → coller le contenu de `neodash/tableau_de_bord.json` → *Import*.
4. Dans « Choisir un utilisateur », taper un identifiant (par exemple `personX` de `data/transforme/sfX/params.json`).

Le tableau montre le réseau d'amis d'un utilisateur choisi, les 10 utilisateurs les plus influents
(PageRank), les communautés (Louvain) et le nombre de visites par pays.

## Organisation du dépôt

```
docker-compose.yml        services et versions
.env.example              modèle des variables (le vrai .env n'est jamais versionné)
airflow/                  image Airflow étendue
dags/ldbc_vers_neo4j.py   le DAG
dags/ldbc_pipeline/       code des tâches (extract, validate, transform, load_neo4j, load_sql, check, gds, report)
cypher/                   schéma, chargement, requêtes R1-R5 et supplémentaires, LDBC, mises à jour, GDS
sql/                      schéma relationnel et requêtes SQL
mesures/                  mesurer.py, verifier.py, exporter.py, stats_docker.py
neodash/                  tableau de bord
data_test/                mini jeu LDBC officiel pour les essais (licence Apache 2.0)
data/                     données (non versionnées)
resultats/                mesures, rapports, graphiques
```

## Choix et hypothèses à justifier dans le rapport

* **Tranches d'âge.** Les dates de naissance vont de 1980 à 1990 et l'activité s'arrête vers 2010–2012 : à
  la fin de l'activité, toutes les personnes ont entre ~20 et ~32 ans, donc les tranches 35-44, 45-54 et 55+
  du sujet sont vides. `transform` garde la tranche du sujet (`trancheAge`) et ajoute `trancheAgeAdaptee` :
  quatre tranches de même effectif (quartiles des âges). Le rapport du DAG indique les effectifs des deux.
* **Date de référence de l'âge** : dernière date d'activité (message ou amitié) du jeu de données.
* **VISITED** : lieu du message = pays dans LDBC ; si c'était une ville, on remonterait au pays par `isPartOf`.
* **KNOWS** : une ligne par amitié (`person1Id < person2Id`), interrogée sans direction.
* **Requêtes LDBC choisies** : IS1, IS3 (courtes) et IC1, IC13 (complexes), parce qu'elles n'utilisent que
  Person, KNOWS et City, seules entités de notre graphe réduit. IC1 est adaptée (sans universités ni entreprises).
* **R3** limitée à 4 étapes dans les deux systèmes pour une comparaison équitable ; IC13 donne la version sans limite.
* **Graphe réduit** : nous ne chargeons que Person, City, Country et 3 relations, alors que l'article charge
  tout le LDBC (messages, forums, tags…). Les temps de chargement absolus ne sont donc pas comparables ;
  ce sont les **rapports SF 1 / SF 0.1** qu'il faut comparer (article, Neo4j : 15 029 / 4 168 = 3,6).
* **Mémoire** : Neo4j 4 Go de heap + 4 Go de page cache, PostgreSQL 4 Go de `shared_buffers` (machine à 32 Go).
  Avec 16 Go, mettre 2G / 2G / 2GB dans `.env`.
* **Cache froid** = redémarrage du conteneur. Le cache de fichiers du système d'exploitation (ou de la VM de
  Docker Desktop) n'est pas vidé : à signaler comme limite.
* **Airflow** : LocalExecutor et pas de triggerer, au lieu du CeleryExecutor du fichier officiel, pour
  économiser la mémoire ; le reste suit le `docker-compose.yaml` officiel d'Airflow 3.4.1.

## Dépannage

* **`graph-data-science` non chargé** : au premier démarrage, Neo4j télécharge GDS depuis
  `graphdatascience.ninja`. Sans Internet, la tâche `algorithmes_gds` est ignorée (avertissement dans le journal).
  Vérifier avec `RETURN gds.version()` dans Neo4j Browser ; sinon `docker compose restart neo4j`.
* **Tâche `load` en échec avec `bulk`** : le journal complet de `neo4j-admin` est dans
  `resultats/rapports/neo4j_admin_import_sfX.log`. Si Neo4j est resté arrêté : `docker compose start neo4j`.
* **Erreur de permission sur `logs/` ou `data/` (Linux)** : vérifier `AIRFLOW_UID` dans `.env`.
* **Repartir de zéro** : `docker compose down -v` (supprime aussi les bases), puis `docker compose up -d`.
