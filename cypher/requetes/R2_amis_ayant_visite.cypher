// R2. Parmi les amis de X, lesquels ont visité le pays A ?
// Paramètres : $personX, $paysA (id du pays)
MATCH (x:Person {id: $personX})-[:KNOWS]-(ami:Person)-[v:VISITED]->(:Country {id: $paysA})
RETURN ami.id AS id, ami.firstName AS prenom, ami.lastName AS nom, v.nbMessages AS nbMessages
ORDER BY id
