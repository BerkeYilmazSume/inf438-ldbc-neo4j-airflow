# Rapport du DAG ldbc_vers_neo4j — sf0.1, chargement `load_csv`

Exécution `manual__2026-12-11T22:13:22.166711+00:00`, 20261211T221334Z

## Durée de chaque tâche

| Tâche | Durée (ms) |
|---|---:|
| extract | 44.5 |
| validate | 1207.9 |
| transform | 451.1 |
| load | 2422.5 |
| load_relationnel | 205.9 |
| check | 306.2 |
| algorithmes_gds | 1611.1 |

## Détail du chargement Neo4j

| Étape | Durée (ms) |
|---|---:|
| City_ms | 145.7 |
| KNOWS_ms | 504.9 |
| total_ms | 2422.3 |
| Person_ms | 288.8 |
| vidage_ms | 563.4 |
| Country_ms | 166.3 |
| VISITED_ms | 247.0 |
| chargement_ms | 1521.8 |
| duree_tache_ms | 2422.5 |
| IS_LOCATED_IN_ms | 168.1 |
| contraintes_index_ms | 83.3 |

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
