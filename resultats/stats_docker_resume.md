# Ressources pendant les chargements (docker stats)

CPU en % d'un cœur (100 % = un cœur), mémoire en Mio. Un relevé par seconde environ.

| Relevé | Conteneur | Durée (s) | CPU moyen (%) | CPU max (%) | Mémoire max (Mio) |
|---|---|---:|---:|---:|---:|
| sf0_1_bulk | inf438-neo4j | 54 | 95.1 | 475.6 | 5531.0 |
| sf0_1_bulk | inf438-neo4j-import | 54 | 310.7 | 310.7 | 380.9 |
| sf0_1_bulk | inf438-postgres-ldbc | 54 | 1.8 | 20.8 | 172.9 |
| sf0_1_load_csv | inf438-neo4j | 18 | 90.6 | 411.3 | 5293.1 |
| sf0_1_load_csv | inf438-postgres-ldbc | 18 | 0.3 | 1.3 | 172.9 |
| sf0_1_unwind | inf438-neo4j | 18 | 3.5 | 13.2 | 5289.9 |
| sf0_1_unwind | inf438-postgres-ldbc | 18 | 0.1 | 0.3 | 172.7 |
| sf1_bulk | inf438-neo4j | 73 | 28.8 | 208.5 | 5293.1 |
| sf1_bulk | inf438-postgres-ldbc | 73 | 0.4 | 3.7 | 179.0 |
| sf1_load_csv | inf438-neo4j | 46 | 55.8 | 519.4 | 5278.5 |
| sf1_load_csv | inf438-postgres-ldbc | 46 | 0.6 | 6.4 | 178.6 |
| sf1_unwind | inf438-neo4j | 47 | 27.2 | 212.4 | 5318.7 |
| sf1_unwind | inf438-postgres-ldbc | 47 | 8.4 | 100.3 | 178.6 |
| sf3_bulk | inf438-neo4j | 126 | 44.1 | 492.2 | 5325.2 |
| sf3_bulk | inf438-neo4j-import | 126 | 309.4 | 309.4 | 571.8 |
| sf3_bulk | inf438-postgres-ldbc | 126 | 5.7 | 102.5 | 238.4 |
| sf3_load_csv | inf438-neo4j | 106 | 54.3 | 655.9 | 5339.7 |
| sf3_load_csv | inf438-postgres-ldbc | 106 | 4.6 | 100.7 | 270.6 |
| sf3_unwind | inf438-neo4j | 119 | 25.8 | 280.8 | 5419.8 |
| sf3_unwind | inf438-postgres-ldbc | 119 | 7.5 | 104.8 | 303.1 |
