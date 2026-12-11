// fichier : is_located_in.csv (personId,cityId)
MATCH (p:Person {id: toInteger(row.personId)})
MATCH (v:City {id: toInteger(row.cityId)})
MERGE (p)-[:IS_LOCATED_IN]->(v)
