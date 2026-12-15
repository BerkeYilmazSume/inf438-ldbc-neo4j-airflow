# Résultats (livrable 3)

Tous les fichiers de ce dossier sont produits par le DAG `ldbc_vers_neo4j` et par les scripts de `mesures/`
(voir le README principal pour les commandes). Campagne du 11 décembre 2026, SF 0.1, SF 1 et SF 3 (bonus),
sur un AMD Ryzen 7 7800X3D, 32 Go de RAM, SSD NVMe ; Neo4j 5.26.35 Community + GDS 2.13.16,
PostgreSQL 17.12, Airflow 3.4.1.

## Où trouver quoi

| Demandé | Fichier(s) |
|---|---|
| Échantillon des données transformées | `echantillon/sfX/` : 50 lignes de chaque fichier issu de `transform` (personnes avec âge et tranche, villes, pays, KNOWS dédoublonné, IS_LOCATED_IN, VISITED avec `nbMessages`) |
| Requêtes | Cypher : `../cypher/requetes/` (R1 à R5, S1 à S3), `../cypher/ldbc/` (IS1, IS3, IC1, IC13), `../cypher/mises_a_jour/` (M1 à M4). SQL : `../sql/requetes/` (R1, R3, R4, S1) |
| Résultats des requêtes | `resultats_requetes/sfX/neo4j_<requête>_<avec|sans>.json` et `postgres_<requête>_<avec|sans>.json` (avec ou sans index) ; `resultats_requetes/sfX/gds.json` (PageRank, Louvain, WCC) |
| Même résultat Neo4j / SQL (étape G) et vérifications (étape H) | `verifications_sf0.1.md`, `verifications_sf1.md`, `verifications_sf3.md` |
| Tableau de mesures (format du sujet) | `tableau_mesures.xlsx` (feuilles : Tableau de mesures, Détail requêtes, Chargement, Comparaison article) et `tableau_mesures.csv` |
| Mesures brutes des requêtes | `mesures_requetes.csv` : 1re exécution, 5 exécutions (moyenne, médiane, écart-type, CV, min, max, valeurs brutes), CPU et mémoire |
| Temps de chargement | `temps_chargement.csv` (chaque tâche de chaque exécution du DAG, détail du chargement) et `rapports/rapport_sfX_<méthode>_<horodatage>.md` |
| Ressources pendant les chargements | `stats_docker_sfX_<méthode>.csv` (un relevé par seconde) et le résumé `stats_docker_resume.md` |
| Rejets de l'étape validate | Données LDBC : aucune ligne rejetée (voir `rapports/`). Démonstration avec des lignes volontairement fausses : `demo_rejets.md` et `demo_rejets/*.csv` |
| Graphiques | `graphiques/` : chargement Neo4j par méthode et SF (avec l'article), requêtes Neo4j par SF, Neo4j contre PostgreSQL, 1re exécution / moyenne / médiane |
| Captures d'écran | `captures/` : tableau de bord NeoDash, Neo4j Browser (R2 : amis ayant visité un pays ; R3 : plus court chemin) |

## Chiffres clés

| | SF 0.1 | SF 1 | SF 3 |
|---|---:|---:|---:|
| Personnes / KNOWS / VISITED | 1 528 / 14 073 / 11 118 | 9 892 / 180 623 / 106 180 | 24 328 / 565 247 / 299 671 |
| Chargement Neo4j bulk / LOAD CSV / UNWIND (ms) | 28 408 / 2 423 / 1 369 | 31 975 / 8 023 / 9 517 | 34 817 / 22 285 / 28 775 |
| Article, chargement Neo4j (ms) | 4 168 | 15 029 | 16 136 |
| R3 plus court chemin, médiane Neo4j avec index (ms) | 3,0 | 2,9 | 2,7 |
| R3, médiane PostgreSQL avec / sans index (ms) | 18 / 346 | 152 / 27 006 | 398 / 178 145 |
| S3 (parcourt tout le graphe), médiane Neo4j (ms) | 25 | 288 | 834 |

Le chargement `bulk` est dominé par l'arrêt et le redémarrage de Neo4j (≈ 25 à 30 s) ; l'import lui-même
dure 3,2 s (SF 0.1) à 4,1 s (SF 3).
