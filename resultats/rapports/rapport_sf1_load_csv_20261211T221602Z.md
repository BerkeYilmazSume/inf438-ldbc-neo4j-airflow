# Rapport du DAG ldbc_vers_neo4j — sf1, chargement `load_csv`

Exécution `manual__2026-12-11T22:15:25.936403+00:00`, 20261211T221602Z

## Durée de chaque tâche

| Tâche | Durée (ms) |
|---|---:|
| extract | 505.3 |
| validate | 13775.6 |
| transform | 5414.7 |
| load | 8022.9 |
| load_relationnel | 1938.8 |
| check | 662.5 |
| algorithmes_gds | 2363.9 |

## Détail du chargement Neo4j

| Étape | Durée (ms) |
|---|---:|
| City_ms | 118.7 |
| KNOWS_ms | 3110.9 |
| total_ms | 8022.6 |
| Person_ms | 604.6 |
| vidage_ms | 2235.5 |
| Country_ms | 167.9 |
| VISITED_ms | 1182.7 |
| chargement_ms | 5465.6 |
| duree_tache_ms | 8022.9 |
| IS_LOCATED_IN_ms | 279.8 |
| contraintes_index_ms | 48.6 |

## Effectifs

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 9892 | 9892 | 9892 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 180623 | 180623 | 180623 |
| IS_LOCATED_IN | 9892 | 9892 | — |
| VISITED | 106180 | 106180 | 106180 |

## Découverte des données (étape B)

- nb_posts : 1003605
- amities_fin : 2012-09-13T09:33:11.667000+00:00
- nb_comments : 2052169
- nb_messages : 3055774
- activite_fin : 2012-09-13T09:35:03.590000+00:00
- format_dates : millisecondes depuis 1970-01-01 UTC (LongDateFormatter)
- nb_personnes : 9892
- amities_debut : 2010-01-09T10:42:45.779000+00:00
- naissance_max : 1990-01-31
- naissance_min : 1980-02-01
- activite_debut : 2010-01-04T01:01:54.233000+00:00
- types_de_lieux : {'city': 1343, 'country': 111, 'continent': 6}
- nb_amities_knows : 180623

## Âges

- Date de référence : 2012-09-13
- Tranches du sujet : {'18-24': 2306, '25-34': 7586, '35-44': 0, '45-54': 0, '55+': 0}
- Tranches vides : ['35-44', '45-54', '55+']
- Tranches utilisées : {'22-25': 3300, '28-30': 3002, '31-32': 1631, '26-27': 1959}

## Vérifications

- Résultat : OK
- Neo4j knows_boucle : 0
- Neo4j knows_en_double : 0
- Neo4j visited_en_double : 0
- Neo4j visited_sans_message : 0
- Neo4j personnes_id_en_double : 0
- PostgreSQL visited_sans_message : 0
- PostgreSQL knows_en_double_sens_inverse : 0
