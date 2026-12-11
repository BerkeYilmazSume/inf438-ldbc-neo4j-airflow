// LDBC SNB Interactive v1, requête complexe IC1 « Transitive friends with certain name ».
// Source : ldbc/ldbc_snb_interactive_v1_impls, cypher/queries/interactive-complex-1.cypher (Apache 2.0).
// Modifications (notre graphe ne contient ni universités ni entreprises) :
//   - suppression des OPTIONAL MATCH sur STUDY_AT / WORK_AT ;
//   - friend.email -> friend.emails, friend.speaks -> friend.languages ;
//   - paramètre $personId renommé $personX.
MATCH (p:Person {id: $personX}), (friend:Person {firstName: $firstName})
       WHERE NOT p=friend
       WITH p, friend
       MATCH path = shortestPath((p)-[:KNOWS*1..3]-(friend))
       WITH min(length(path)) AS distance, friend
ORDER BY
    distance ASC,
    friend.lastName ASC,
    toInteger(friend.id) ASC
LIMIT 20

MATCH (friend)-[:IS_LOCATED_IN]->(friendCity:City)
RETURN
    friend.id AS friendId,
    friend.lastName AS friendLastName,
    distance AS distanceFromPerson,
    friend.birthday AS friendBirthday,
    friend.creationDate AS friendCreationDate,
    friend.gender AS friendGender,
    friend.browserUsed AS friendBrowserUsed,
    friend.locationIP AS friendLocationIp,
    friend.emails AS friendEmails,
    friend.languages AS friendLanguages,
    friendCity.name AS friendCityName
ORDER BY
    distanceFromPerson ASC,
    friendLastName ASC,
    toInteger(friendId) ASC
LIMIT 20
