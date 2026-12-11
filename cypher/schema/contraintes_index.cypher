// Modèle de graphe : contraintes d'unicité (qui créent aussi un index RANGE) et index secondaires.
// Exécuté par la tâche load ; réexécutable sans erreur (IF NOT EXISTS).
CREATE CONSTRAINT person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE;
CREATE CONSTRAINT city_id IF NOT EXISTS FOR (c:City) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT country_id IF NOT EXISTS FOR (c:Country) REQUIRE c.id IS UNIQUE;
// Index secondaires utilisés par les requêtes (IC1 filtre sur le prénom, R2 / tableau de bord sur le nom du pays)
CREATE INDEX person_firstName IF NOT EXISTS FOR (p:Person) ON (p.firstName);
CREATE INDEX person_trancheAge IF NOT EXISTS FOR (p:Person) ON (p.trancheAge);
CREATE INDEX country_name IF NOT EXISTS FOR (c:Country) ON (c.name);
CALL db.awaitIndexes(600);
