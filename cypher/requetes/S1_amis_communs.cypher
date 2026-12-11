// Supplémentaire. Amis communs de X et Z.
// Paramètres : $personX, $personZ
MATCH (x:Person {id: $personX})-[:KNOWS]-(commun:Person)-[:KNOWS]-(z:Person {id: $personZ})
RETURN DISTINCT commun.id AS id, commun.firstName AS prenom, commun.lastName AS nom
ORDER BY id
