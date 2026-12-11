// fichier : personnes.csv
MERGE (p:Person {id: toInteger(row.id)})
SET p.firstName = row.firstName,
    p.lastName = row.lastName,
    p.gender = row.gender,
    p.birthday = date(row.birthday),
    p.creationDate = datetime(row.creationDate),
    p.locationIP = row.locationIP,
    p.browserUsed = row.browserUsed,
    p.languages = CASE WHEN coalesce(row.languages, '') = '' THEN [] ELSE split(row.languages, ';') END,
    p.emails = CASE WHEN coalesce(row.emails, '') = '' THEN [] ELSE split(row.emails, ';') END,
    p.age = toInteger(row.age),
    p.trancheAge = row.trancheAge,
    p.trancheAgeAdaptee = row.trancheAgeAdaptee
