-- R4. Quel utilisateur a le plus d'amis ?  (à égalité : plus petit id, comme dans Neo4j)
SELECT p.id, p.first_name AS prenom, p.last_name AS nom, c.nb AS nb_amis
FROM (SELECT id, count(*) AS nb FROM amis GROUP BY id) c
JOIN person p ON p.id = c.id
ORDER BY c.nb DESC, p.id ASC
LIMIT 1
