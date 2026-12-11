// Les 10 plus grandes communautés (Louvain).
MATCH (p:Person) WHERE p.communaute IS NOT NULL
RETURN p.communaute AS communaute, count(*) AS taille
ORDER BY taille DESC, communaute ASC
LIMIT 10
