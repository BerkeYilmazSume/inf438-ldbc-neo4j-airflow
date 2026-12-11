// fichier : knows.csv (person1Id,person2Id,creationDate) ; une ligne par amitié, person1Id < person2Id.
// La relation est créée dans un seul sens et interrogée sans direction : (a)-[:KNOWS]-(b).
MATCH (a:Person {id: toInteger(row.person1Id)})
MATCH (b:Person {id: toInteger(row.person2Id)})
MERGE (a)-[k:KNOWS]->(b)
SET k.creationDate = datetime(row.creationDate)
