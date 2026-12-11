// LDBC SNB Interactive v1, requête courte IS3 « Friends of a person ».
// Source : ldbc/ldbc_snb_interactive_v1_impls, cypher/queries/interactive-short-3.cypher (Apache 2.0).
// Modification : paramètre $personId renommé $personX.
MATCH (n:Person {id: $personX})-[r:KNOWS]-(friend)
RETURN
    friend.id AS personId,
    friend.firstName AS firstName,
    friend.lastName AS lastName,
    r.creationDate AS friendshipCreationDate
ORDER BY
    friendshipCreationDate DESC,
    toInteger(personId) ASC
