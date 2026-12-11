// R3. Existe-t-il un lien entre X et Y ? Combien d'étapes compte le plus court chemin ?
// Limité à 4 étapes, comme la version SQL (CTE récursive) de l'étape G.
// La version sans limite est la requête officielle LDBC IC13 (cypher/ldbc/IC13_plus_court_chemin.cypher).
// Paramètres : $personX, $personY
MATCH (x:Person {id: $personX}), (y:Person {id: $personY})
OPTIONAL MATCH chemin = shortestPath((x)-[:KNOWS*..4]-(y))
RETURN chemin IS NOT NULL AS lien, length(chemin) AS etapes
