// Algorithmes Graph Data Science sur le graphe d'amitié (KNOWS non orienté).
// Exécuté par la tâche algorithmes_gds du DAG ; écrit les propriétés pagerank, communaute, degre, composante.
CALL gds.graph.drop('amis', false) YIELD graphName RETURN graphName;
CALL gds.graph.project('amis', 'Person', {KNOWS: {orientation: 'UNDIRECTED'}})
YIELD graphName, nodeCount, relationshipCount RETURN graphName, nodeCount, relationshipCount;
CALL gds.degree.write('amis', {writeProperty: 'degre'})
YIELD nodePropertiesWritten RETURN 'degre' AS algorithme, nodePropertiesWritten;
CALL gds.pageRank.write('amis', {writeProperty: 'pagerank', maxIterations: 20, dampingFactor: 0.85})
YIELD nodePropertiesWritten, ranIterations, didConverge RETURN 'pagerank' AS algorithme, nodePropertiesWritten, ranIterations, didConverge;
CALL gds.louvain.write('amis', {writeProperty: 'communaute'})
YIELD communityCount, modularity RETURN 'louvain' AS algorithme, communityCount, modularity;
CALL gds.wcc.write('amis', {writeProperty: 'composante'})
YIELD componentCount RETURN 'wcc' AS algorithme, componentCount;
CALL gds.graph.drop('amis', false) YIELD graphName RETURN graphName;
