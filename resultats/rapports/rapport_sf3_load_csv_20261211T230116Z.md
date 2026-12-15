# Rapport du DAG ldbc_vers_neo4j — sf3, chargement `load_csv`

Exécution `manual__2026-12-11T22:59:50.827052+00:00`, 20261211T230116Z

## Durée de chaque tâche

| Tâche | Durée (ms) |
|---|---:|
| extract | 1338.2 |
| validate | 42763.2 |
| transform | 17371.9 |
| load | 8760.5 |
| load_relationnel | 5774.3 |
| check | 1438.4 |
| algorithmes_gds | 2845.2 |

## Détail du chargement Neo4j

| Étape | Durée (ms) |
|---|---:|
| City_ms | 27.2 |
| KNOWS_ms | 6042.4 |
| total_ms | 8760.3 |
| Person_ms | 311.8 |
| Country_ms | 19.4 |
| VISITED_ms | 1906.4 |
| chargement_ms | 8492.2 |
| duree_tache_ms | 8760.5 |
| IS_LOCATED_IN_ms | 184.2 |
| contraintes_index_ms | 16.0 |

## Effectifs

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 24328 | 24328 | 24328 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 565247 | 565247 | 565247 |
| IS_LOCATED_IN | 24328 | 24328 | — |
| VISITED | 299671 | 299671 | 299671 |

## Découverte des données (étape B)

- nb_posts : 2597141
- amities_fin : 2012-09-13T09:35:33.891000+00:00
- nb_comments : 6413095
- nb_messages : 9010236
- activite_fin : 2012-09-13T09:35:43.688000+00:00
- format_dates : millisecondes depuis 1970-01-01 UTC (LongDateFormatter)
- nb_personnes : 24328
- amities_debut : 2010-01-07T06:20:18.145000+00:00
- naissance_max : 1990-01-31
- naissance_min : 1980-02-01
- activite_debut : 2010-01-01T03:06:46.594000+00:00
- types_de_lieux : {'city': 1343, 'country': 111, 'continent': 6}
- nb_amities_knows : 565247

## Âges

- Date de référence : 2012-09-13
- Tranches du sujet : {'18-24': 5745, '25-34': 18583, '35-44': 0, '45-54': 0, '55+': 0}
- Tranches vides : ['35-44', '45-54', '55+']
- Tranches utilisées : {'22-25': 8135, '28-30': 7295, '31-32': 4062, '26-27': 4836}

## Vérifications

- Résultat : OK
- Neo4j knows_boucle : 0
- Neo4j knows_en_double : 0
- Neo4j visited_en_double : 0
- Neo4j visited_sans_message : 0
- Neo4j personnes_id_en_double : 0
- PostgreSQL visited_sans_message : 0
- PostgreSQL knows_en_double_sens_inverse : 0
