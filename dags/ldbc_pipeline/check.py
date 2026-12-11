"""Tâche check (vérifications de l'étape H) :
  1. effectifs Neo4j et PostgreSQL = effectifs de la sortie de transform ;
  2. pas de doublon (identifiants uniques) — à relancer après une 2e exécution du DAG ;
  3. chaque VISITED s'appuie sur au moins un message ;
  4. chaque amitié KNOWS n'est enregistrée qu'une seule fois.
Lève une exception si une vérification échoue (la tâche passe alors en échec dans Airflow)."""
from __future__ import annotations

import logging

from . import config as cfg

log = logging.getLogger(__name__)

CYPHER_COMPTES = {
    "Person": "MATCH (n:Person) RETURN count(n) AS n",
    "City": "MATCH (n:City) RETURN count(n) AS n",
    "Country": "MATCH (n:Country) RETURN count(n) AS n",
    "KNOWS": "MATCH ()-[r:KNOWS]->() RETURN count(r) AS n",
    "IS_LOCATED_IN": "MATCH ()-[r:IS_LOCATED_IN]->() RETURN count(r) AS n",
    "VISITED": "MATCH ()-[r:VISITED]->() RETURN count(r) AS n",
}

CYPHER_CONTROLES = {
    "personnes_id_en_double": "MATCH (p:Person) WITH p.id AS id, count(*) AS c WHERE c > 1 RETURN count(*) AS n",
    "visited_sans_message": "MATCH ()-[v:VISITED]->() WHERE v.nbMessages IS NULL OR v.nbMessages < 1 RETURN count(v) AS n",
    "knows_en_double": ("MATCH (a:Person)-[r:KNOWS]-(b:Person) WHERE a.id < b.id "
                        "WITH a, b, count(r) AS c WHERE c > 1 RETURN count(*) AS n"),
    "knows_boucle": "MATCH (a:Person)-[r:KNOWS]-(a) RETURN count(r) AS n",
    "visited_en_double": ("MATCH (p:Person)-[v:VISITED]->(c:Country) WITH p, c, count(v) AS k WHERE k > 1 "
                          "RETURN count(*) AS n"),
}

SQL_COMPTES = {"Person": "person", "Country": "country", "KNOWS": "knows", "VISITED": "visited"}

SQL_CONTROLES = {
    "visited_sans_message": "SELECT count(*) FROM visited WHERE nb_messages < 1",
    "knows_en_double_sens_inverse": ("SELECT count(*) FROM knows k1 JOIN knows k2 "
                                     "ON k1.person1_id = k2.person2_id AND k1.person2_id = k2.person1_id"),
}


def executer(sf: str, avec_relationnel: bool = True) -> dict:
    d = cfg.dossiers(sf)
    attendu = cfg.lire_json(d["transforme"] / "manifeste.json")["comptes"]
    res: dict = {"sf": sf, "attendu": attendu, "neo4j": {}, "controles_neo4j": {}, "postgres": {},
                 "controles_postgres": {}, "echecs": []}

    with cfg.neo4j_driver() as drv, drv.session() as s:
        for nom, q in CYPHER_COMPTES.items():
            res["neo4j"][nom] = s.run(q).single()["n"]
            if res["neo4j"][nom] != attendu[nom]:
                res["echecs"].append(f"Neo4j {nom} : {res['neo4j'][nom]} au lieu de {attendu[nom]}")
        for nom, q in CYPHER_CONTROLES.items():
            n = s.run(q).single()["n"]
            res["controles_neo4j"][nom] = n
            if n:
                res["echecs"].append(f"Neo4j {nom} : {n}")

    if avec_relationnel:
        with cfg.pg_connexion() as conn:
            conn.execute(f'SET search_path TO "{cfg.schema_sql(sf)}"')
            for nom, table in SQL_COMPTES.items():
                n = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                res["postgres"][nom] = n
                if n != attendu[nom]:
                    res["echecs"].append(f"PostgreSQL {table} : {n} au lieu de {attendu[nom]}")
            for nom, q in SQL_CONTROLES.items():
                n = conn.execute(q).fetchone()[0]
                res["controles_postgres"][nom] = n
                if n:
                    res["echecs"].append(f"PostgreSQL {nom} : {n}")

    res["ok"] = not res["echecs"]
    cfg.ecrire_json(d["transforme"] / "check.json", res)
    if res["echecs"]:
        raise ValueError("Vérifications en échec : " + " ; ".join(res["echecs"]))
    log.info("Toutes les vérifications sont passées : %s", res["neo4j"])
    return res
