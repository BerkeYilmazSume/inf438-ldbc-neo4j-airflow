// Nettoyage : suppression de l'utilisateur ajouté par M1 (remet le graphe dans son état d'origine).
// Paramètres : $nouvellePersonne
MATCH (p:Person {id: $nouvellePersonne})
DETACH DELETE p
RETURN count(*) AS nbSupprimees
