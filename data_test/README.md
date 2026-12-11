# Mini jeu de données de test

`ldbc_test/` est le jeu de test officiel de l'implémentation Cypher du LDBC SNB Interactive v1
(dépôt `ldbc/ldbc_snb_interactive_v1_impls`, dossier `cypher/test-data/vanilla`, licence Apache 2.0,
voir `LICENSE-LDBC.txt`). Même format que les archives SF 0.1 / SF 1 (CsvComposite, séparateur `|`,
dates en millisecondes depuis 1970), mais seulement ~220 personnes.

Il sert à développer et à tester le DAG en quelques secondes : déclencher `ldbc_vers_neo4j` avec `sf = test`.
Il n'est pas utilisé pour les mesures.
