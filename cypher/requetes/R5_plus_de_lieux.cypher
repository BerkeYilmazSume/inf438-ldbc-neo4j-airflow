// R5. Quel utilisateur a visité le plus de lieux (pays distincts) ?  (à égalité : plus petit id)
MATCH (p:Person)-[v:VISITED]->(:Country)
RETURN p.id AS id, p.firstName AS prenom, p.lastName AS nom,
       count(v) AS nbPays, sum(v.nbMessages) AS nbMessages
ORDER BY nbPays DESC, nbMessages DESC, id ASC
LIMIT 1
