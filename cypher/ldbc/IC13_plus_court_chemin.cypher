// LDBC SNB Interactive v1, requête complexe IC13 « Single shortest path » (sans limite de longueur).
// Source : ldbc/ldbc_snb_interactive_v1_impls, cypher/queries/interactive-complex-13.cypher (Apache 2.0).
// Modification : paramètres $person1Id / $person2Id renommés $personX / $personY.
MATCH
    (person1:Person {id: $personX}),
    (person2:Person {id: $personY}),
    path = shortestPath((person1)-[:KNOWS*]-(person2))
RETURN
    CASE path IS NULL
        WHEN true THEN -1
        ELSE length(path)
    END AS shortestPathLength
