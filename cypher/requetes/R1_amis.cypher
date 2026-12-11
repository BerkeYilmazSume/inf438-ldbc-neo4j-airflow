// R1. Qui sont les amis de X ?
// Paramètres : $personX
MATCH (x:Person {id: $personX})-[:KNOWS]-(ami:Person)
RETURN ami.id AS id, ami.firstName AS prenom, ami.lastName AS nom
ORDER BY id
