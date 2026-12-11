// fichier : pays.csv (id,name)
MERGE (c:Country {id: toInteger(row.id)})
SET c.name = row.name
