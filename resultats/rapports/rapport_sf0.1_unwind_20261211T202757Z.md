# Rapport du DAG ldbc_vers_neo4j — sf0.1, chargement `unwind`

Exécution `manual__2026-12-11T20:27:46.710297+00:00`, 20261211T202757Z

## Durée de chaque tâche

| Tâche | Durée (ms) |
|---|---:|
| extract | 42.4 |
| validate | 1145.0 |
| transform | 445.7 |
| load | 1325.0 |
| load_relationnel | 197.2 |
| check | 317.5 |
| algorithmes_gds | 1953.7 |

## Détail du chargement Neo4j

| Étape | Durée (ms) |
|---|---:|
| City_ms | 62.4 |
| KNOWS_ms | 326.1 |
| total_ms | 1324.7 |
| Person_ms | 161.9 |
| vidage_ms | 189.7 |
| Country_ms | 29.7 |
| VISITED_ms | 243.3 |
| chargement_ms | 890.9 |
| duree_tache_ms | 1325.0 |
| IS_LOCATED_IN_ms | 66.6 |
| contraintes_index_ms | 12.2 |

## Effectifs

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 1528 | 1528 | 1528 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 14073 | 14073 | 14073 |
| IS_LOCATED_IN | 1528 | 1528 | — |
| VISITED | 11118 | 11118 | 11118 |

## Découverte des données (étape B)

- nb_posts : 135701
- amities_fin : 2012-09-13T09:12:14.920000+00:00
- nb_comments : 151043
- nb_messages : 286744
- activite_fin : 2012-09-13T09:24:41.121000+00:00
- format_dates : millisecondes depuis 1970-01-01 UTC (LongDateFormatter)
- nb_personnes : 1528
- amities_debut : 2010-01-15T16:10:14.348000+00:00
- naissance_max : 1990-01-28
- naissance_min : 1980-02-06
- activite_debut : 2010-01-06T20:10:38.903000+00:00
- types_de_lieux : {'city': 1343, 'country': 111, 'continent': 6}
- nb_amities_knows : 14073

## Âges

- Date de référence : 2012-09-13
- Tranches du sujet : {'18-24': 366, '25-34': 1162, '35-44': 0, '45-54': 0, '55+': 0}
- Tranches vides : ['35-44', '45-54', '55+']
- Tranches utilisées : {'22-25': 498, '28-30': 467, '26-27': 311, '31-32': 252}

## Vérifications

- Résultat : OK
- Neo4j knows_boucle : 0
- Neo4j knows_en_double : 0
- Neo4j visited_en_double : 0
- Neo4j visited_sans_message : 0
- Neo4j personnes_id_en_double : 0
- PostgreSQL visited_sans_message : 0
- PostgreSQL knows_en_double_sens_inverse : 0
