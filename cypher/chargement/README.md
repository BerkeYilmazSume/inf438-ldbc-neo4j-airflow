# Corps des requêtes de chargement

Chaque fichier contient le corps Cypher appliqué à une ligne `row` d'un CSV produit par `transform`.
La tâche `load` l'enveloppe de deux façons (voir `dags/ldbc_pipeline/load_neo4j.py`) :

* **LOAD CSV** : `LOAD CSV WITH HEADERS FROM 'file:///transforme/sfX/csv/<fichier>' AS row CALL (row) { <corps> } IN TRANSACTIONS OF 10000 ROWS`
* **Pilote Python (UNWIND)** : `UNWIND $rows AS row <corps>`, par lots de 10 000 lignes.

Toutes les écritures utilisent `MERGE` sur l'identifiant (couvert par une contrainte d'unicité) :
relancer le chargement ne crée aucun doublon (règle d'idempotence du sujet).
