# Vérifications — sf3

## Effectifs et contrôles (vérifications 1 à 4)

Toutes les vérifications passent.

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 24328 | 24328 | 24328 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 565247 | 565247 | 565247 |
| IS_LOCATED_IN | 24328 | 24328 | — |
| VISITED | 299671 | 299671 | 299671 |

- Neo4j personnes_id_en_double : 0
- Neo4j visited_sans_message : 0
- Neo4j knows_en_double : 0
- Neo4j knows_boucle : 0
- Neo4j visited_en_double : 0
- PostgreSQL visited_sans_message : 0
- PostgreSQL knows_en_double_sens_inverse : 0

## Même résultat dans les deux systèmes (étape G)

| Requête | Neo4j | PostgreSQL | Identique |
|---|---|---|---|
| R1 | [1050, 23641, 2199023256277, 2199023257128, 2199023258028, … (26 lignes)] | [1050, 23641, 2199023256277, 2199023257128, 2199023258028, … (26 lignes)] | oui |
| R3 | [(True, 3)] | [(True, 3)] | oui |
| R4 | [(15393162799074, 1190)] | [(15393162799074, 1190)] | oui |
| S1_amis_communs | [23641, 2199023257128, 4398046536775, 15393162795754, 28587302342722, … (8 lignes)] | [23641, 2199023257128, 4398046536775, 15393162795754, 28587302342722, … (8 lignes)] | oui |
