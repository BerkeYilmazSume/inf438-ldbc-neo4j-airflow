// fichier : visited.csv (personId,countryId,nbMessages) ; dérivé des Post/Comment localisés.
MATCH (p:Person {id: toInteger(row.personId)})
MATCH (c:Country {id: toInteger(row.countryId)})
MERGE (p)-[v:VISITED]->(c)
SET v.nbMessages = toInteger(row.nbMessages)
