# Vérifications — sf0.1

## Effectifs et contrôles (vérifications 1 à 4)

Toutes les vérifications passent.

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 1528 | 1528 | 1528 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 14073 | 14073 | 14073 |
| IS_LOCATED_IN | 1528 | 1528 | — |
| VISITED | 11118 | 11118 | 11118 |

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
| R1 | [150, 2199023256233, 2199023256816, 6597069767851, 6597069768129, … (12 lignes)] | [150, 2199023256233, 2199023256816, 6597069767851, 6597069768129, … (12 lignes)] | oui |
| R3 | [(True, 3)] | [(True, 3)] | oui |
| R4 | [(26388279067534, 340)] | [(26388279067534, 340)] | oui |
| S1_amis_communs | [2199023256816, 6597069768129, 15393162789655, 19791209300796, 24189255811566, … (6 lignes)] | [2199023256816, 6597069768129, 15393162789655, 19791209300796, 24189255811566, … (6 lignes)] | oui |
