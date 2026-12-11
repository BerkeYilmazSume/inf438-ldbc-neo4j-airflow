// Mise à jour 3. Suppression d'une amitié.
// Paramètres : $nouvellePersonne, $personX
MATCH (:Person {id: $personX})-[k:KNOWS]-(:Person {id: $nouvellePersonne})
DELETE k
RETURN count(*) AS nbSupprimees
