// LDBC SNB Interactive v1, requête courte IS1 « Profile of a person ».
// Source : ldbc/ldbc_snb_interactive_v1_impls, cypher/queries/interactive-short-1.cypher (Apache 2.0).
// Modification : paramètre $personId renommé $personX.
MATCH (n:Person {id: $personX})-[:IS_LOCATED_IN]->(p:City)
RETURN
    n.firstName AS firstName,
    n.lastName AS lastName,
    n.birthday AS birthday,
    n.locationIP AS locationIP,
    n.browserUsed AS browserUsed,
    p.id AS cityId,
    n.gender AS gender,
    n.creationDate AS creationDate
