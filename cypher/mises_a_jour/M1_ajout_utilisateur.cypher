// Mise à jour 1. Ajout d'un utilisateur (inspirée de LDBC IU1), idempotente grâce à MERGE.
// Paramètres : $nouvellePersonne (id), $villeX (id de la ville)
MATCH (v:City {id: $villeX})
MERGE (p:Person {id: $nouvellePersonne})
  ON CREATE SET p.firstName = 'Nouvel', p.lastName = 'Utilisateur', p.gender = 'female',
                p.birthday = date('1995-06-15'), p.creationDate = datetime(),
                p.languages = ['fr'], p.emails = []
MERGE (p)-[:IS_LOCATED_IN]->(v)
RETURN p.id AS id
