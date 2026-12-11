// R4. Quel utilisateur a le plus d'amis ?  (à égalité : plus petit id, pour comparer avec SQL)
MATCH (p:Person)
RETURN p.id AS id, p.firstName AS prenom, p.lastName AS nom, COUNT { (p)-[:KNOWS]-() } AS nbAmis
ORDER BY nbAmis DESC, id ASC
LIMIT 1
