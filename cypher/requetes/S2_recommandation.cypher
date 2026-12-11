// Supplémentaire. Recommandation d'amis : amis des amis de X qui ne sont pas déjà ses amis,
// classés par nombre d'amis communs.
// Paramètres : $personX
MATCH (x:Person {id: $personX})-[:KNOWS]-(ami:Person)-[:KNOWS]-(suggestion:Person)
WHERE suggestion <> x AND NOT (x)-[:KNOWS]-(suggestion)
RETURN suggestion.id AS id, suggestion.firstName AS prenom, suggestion.lastName AS nom,
       count(DISTINCT ami) AS amisCommuns
ORDER BY amisCommuns DESC, id ASC
LIMIT 10
