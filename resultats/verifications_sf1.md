# Vérifications — sf1

## Effectifs et contrôles (vérifications 1 à 4)

Toutes les vérifications passent.

| Élément | transform | Neo4j | PostgreSQL |
|---|---:|---:|---:|
| Person | 9892 | 9892 | 9892 |
| City | 1343 | 1343 | — |
| Country | 111 | 111 | 111 |
| KNOWS | 180623 | 180623 | 180623 |
| IS_LOCATED_IN | 9892 | 9892 | — |
| VISITED | 106180 | 106180 | 106180 |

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
| R1 | [2199023260114, 2199023260264, 2199023262543, 2199023262801, 4398046513367, … (21 lignes)] | [2199023260114, 2199023260264, 2199023262543, 2199023262801, 4398046513367, … (21 lignes)] | oui |
| R3 | [(True, 3)] | [(True, 3)] | oui |
| R4 | [(2199023262543, 920)] | [(2199023262543, 920)] | oui |
| S1_amis_communs | [2199023260264, 2199023262543, 2199023262801, 8796093030364, 8796093031986, … (9 lignes)] | [2199023260264, 2199023262543, 2199023262801, 8796093030364, 8796093031986, … (9 lignes)] | oui |
