// Les 10 utilisateurs les plus influents (PageRank), après la tâche algorithmes_gds.
MATCH (p:Person) WHERE p.pagerank IS NOT NULL
RETURN p.id AS id, p.firstName + ' ' + p.lastName AS nom, round(p.pagerank, 3) AS pagerank, p.degre AS degre
ORDER BY pagerank DESC, id ASC
LIMIT 10
