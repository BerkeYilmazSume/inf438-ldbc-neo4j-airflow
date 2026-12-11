// Mise à jour 2. Ajout d'une amitié (inspirée de LDBC IU8), sans doublon grâce à MERGE.
// Paramètres : $nouvellePersonne, $personX
MATCH (a:Person {id: $personX}), (b:Person {id: $nouvellePersonne})
MERGE (a)-[k:KNOWS]-(b)
  ON CREATE SET k.creationDate = datetime()
RETURN count(k) AS nbAmities
