// fichier : villes.csv (id,name,countryId)
MERGE (v:City {id: toInteger(row.id)})
SET v.name = row.name, v.countryId = toInteger(row.countryId)
