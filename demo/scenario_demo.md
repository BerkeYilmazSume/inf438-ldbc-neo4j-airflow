# Scénario de la démonstration (≈ 5 minutes)

Démonstration en direct pour la soutenance (25 minutes au total). Elle suit exactement l'enregistrement
de secours `demo_secours.mp4` (2 min sans les commentaires) : si quelque chose ne marche pas, on lance la
vidéo à l'étape où l'on est et on continue à commenter. La vidéo n'est pas dans le dépôt ni dans le zip de
rendu : la copier à part sur l'ordinateur de la soutenance.

Toute la démonstration se fait sur SF 0.1 (comme la vidéo et les diapositives 9, 11 et 12).

Testé de bout en bout le 11 décembre 2026 (SF 0.1, méthode `load_csv`) : exécution du DAG en 11 à 20 s.

## Préparation (la veille et 15 minutes avant)

| Quand | Action | Vérification |
|---|---|---|
| La veille | `docker compose up -d` puis lancer une fois le DAG avec `{"sf": "0.1", "methode_chargement": "load_csv"}` | Le run est vert ; l'archive SF 0.1 est dans `data/raw/` (plus de téléchargement pendant la démo) |
| 15 min avant | `docker compose ps` | Tous les services `healthy` |
| 15 min avant | Ouvrir 3 onglets : http://localhost:8080 (connecté), http://localhost:7474 (connecté), http://localhost:5005 | Pas d'écran de connexion pendant la démo |
| 15 min avant | Dans NeoDash : *New Dashboard*, protocole **bolt**, `localhost:7687`, identifiants du `.env`, puis *Import* de `neodash/tableau_de_bord.json` | Le tableau s'affiche |
| 15 min avant | Copier dans un fichier texte les requêtes de l'étape 3 ci-dessous | Copier-coller plutôt que taper |
| 15 min avant | Ouvrir `demo_secours.mp4` dans un lecteur, en pause | Plan B prêt |
| 15 min avant | Zoom du navigateur à 125 % | Lisible au projecteur |

Paramètres de la démo (fichier `data/transforme/sf0.1/params.json`) : personne X = `15393162790472`,
personne Y = `94`, pays A = `61` (Argentina).

## Déroulé

### 1. Le pipeline dans Airflow (≈ 1 min 30)

| Écran | Action | À dire |
|---|---|---|
| Airflow, DAG `ldbc_vers_neo4j`, vue *Graph* | Montrer le graphe | « Notre pipeline a huit tâches : extract télécharge et décompresse l'archive LDBC, validate contrôle les colonnes, les valeurs nulles, les doublons et les références orphelines, transform calcule l'âge et la relation VISITED, load charge Neo4j, load_relationnel charge PostgreSQL pour la comparaison, check vérifie les effectifs, algorithmes_gds lance PageRank et Louvain, et report écrit le rapport. » |
| Bouton *Trigger* | Choisir `sf = 0.1`, `methode_chargement = load_csv`, laisser le reste, cliquer *Trigger* | « On choisit le facteur d'échelle et la méthode de chargement : bulk avec neo4j-admin, LOAD CSV, ou UNWIND depuis Python. Pour la démo, LOAD CSV sur SF 0.1. » |
| Page du run (Airflow y va tout seul) | Attendre que les tâches passent au vert (10 à 20 s) | « Chaque exécution est idempotente : on peut relancer, la tâche check vérifie qu'aucun doublon n'apparaît. » |
| Vue *Graph* du run | Montrer les tâches en vert | « Tout est vert. Le rapport donne la durée de chaque tâche ; ici, à SF 0,1, le chargement LOAD CSV prend environ 2,4 s ; à SF 1, environ 8 s. » |

Plan B en ligne de commande si l'interface ne répond pas :

```bash
docker compose exec airflow-scheduler airflow dags trigger ldbc_vers_neo4j -c '{"sf": "0.1", "methode_chargement": "load_csv"}'
```

### 2. Les requêtes dans Neo4j Browser (≈ 2 min)

| Requête (copier-coller) | Vue | À dire |
|---|---|---|
| `MATCH (p:Person) WITH count(p) AS personnes MATCH ()-[k:KNOWS]->() WITH personnes, count(k) AS amities MATCH ()-[v:VISITED]->() RETURN personnes, amities, count(v) AS visites` | Table : 1 528 / 14 073 / 11 118 | « Les effectifs sont identiques à ceux de PostgreSQL et à la sortie de transform. » |
| `MATCH (p:Person {id: 15393162790472})-[k:KNOWS]-(a:Person) OPTIONAL MATCH (a)-[v:VISITED]->(c:Country {id: 61}) RETURN p, k, a, v, c` | Graphe : 13 personnes, l'Argentine en orange | « R2 : parmi les amis de X, lesquels ont visité l'Argentine. En graphe, c'est un simple motif ; en SQL, il faudrait joindre la table d'amitié dans les deux sens puis la table des visites. » |
| `MATCH chemin = shortestPath((x:Person {id: 15393162790472})-[:KNOWS*..4]-(y:Person {id: 94})) RETURN chemin` | Graphe : chemin de 3 étapes | « R3 : le plus court chemin. Neo4j répond en environ 3 ms quel que soit le facteur d'échelle ; PostgreSQL avec une CTE récursive met 152 ms sur SF 1 avec index et 27 s sans index, 3 minutes sur SF 3. C'est le résultat le plus parlant de notre étude. » |
| `MATCH (x:Person {id: 15393162790472})-[:KNOWS]-(ami:Person)-[:KNOWS]-(s:Person) WHERE s <> x AND NOT (x)-[:KNOWS]-(s) RETURN s.firstName + " " + s.lastName AS suggestion, count(DISTINCT ami) AS amisCommuns ORDER BY amisCommuns DESC LIMIT 10` | Table : Karl Kurková en tête, 6 amis communs | « La recommandation d'amis : les amis d'amis qui ne sont pas encore amis de X, triés par nombre d'amis communs. » |
| `MATCH (p:Person) RETURN p.firstName + " " + p.lastName AS utilisateur, p.pagerank AS pagerank, p.communaute AS communaute ORDER BY pagerank DESC LIMIT 10` | Table : 10 utilisateurs, Dom Pedro II en tête | « Les propriétés pagerank et communaute ont été écrites par la tâche GDS du DAG. PageRank s'arrête à 20 itérations sans converger : les scores sont approchés. » |

Si une bulle « Graph styling has moved » ou une visite guidée s'affiche, cliquer *Got it* / *Dismiss*.
Si le graphe sort du cadre, bouton *Zoom to fit* en bas à droite du résultat.

### 3. Le tableau de bord NeoDash (≈ 1 min 30)

| Écran | Action | À dire |
|---|---|---|
| NeoDash, déjà chargé | Taper `15393162790472` dans « Choisir un utilisateur », choisir la proposition | « Le tableau de bord demandé par le sujet : on choisit un utilisateur… » |
| Haut du tableau | Montrer le réseau d'amis et les effectifs | « … et on voit son réseau d'amis, avec les amitiés entre ses amis. » |
| Milieu | PageRank et communautés Louvain | « Les 10 utilisateurs les plus influents selon PageRank, et les plus grandes communautés détectées par Louvain. » |
| Bas | Visites par pays | « Le nombre de visites par pays, calculé à partir de la relation VISITED. » |

### Questions probables pendant la démo

- *Pourquoi le chargement bulk est-il le plus lent ?* Parce que `neo4j-admin import` exige d'arrêter Neo4j :
  l'import lui-même prend 3 à 4 s, l'arrêt et le redémarrage environ 25 à 30 s.
- *Que se passe-t-il si on relance ?* `load_csv` et `unwind` utilisent `MERGE` sur des identifiants avec
  contrainte d'unicité ; la tâche `check` échoue s'il y a un doublon. Démontré avec `reinitialiser = false`.
- *Et les lignes invalides ?* Les données LDBC n'en contiennent pas ; `mesures/demo_rejets.py` injecte 13
  erreurs (une par règle) et validate les rejette toutes avec le bon motif (`resultats/demo_rejets.md`).

## Remarque

Chaque exécution du DAG ajoute une ligne à `resultats/temps_chargement.csv`. Les exécutions de répétition
et de démonstration ne sont pas des mesures : après la soutenance, ne pas relancer `exporter.py` sans retirer
ces lignes (ou revenir au fichier du dépôt avec `git checkout resultats/temps_chargement.csv`).
