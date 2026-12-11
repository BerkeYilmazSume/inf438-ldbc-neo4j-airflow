"""DAG ldbc_vers_neo4j — INF 438.

LDBC SNB (CSV pré-générés) -> Neo4j 5 Community (+ PostgreSQL pour la comparaison ciblée).
Tâches : extract -> validate -> transform -> load -> load_relationnel -> check -> algorithmes_gds -> report

Paramètres (formulaire « Trigger DAG » ou `airflow dags trigger ldbc_vers_neo4j -c '{...}'`) :
  sf                 : "test", "0.1", "1" ou "3"
  methode_chargement : "bulk" (neo4j-admin import), "load_csv" ou "unwind" (pilote Python par lots)
  reinitialiser      : pour load_csv / unwind, vider le graphe avant de charger (mesure d'un chargement
                       complet). Mettre false pour montrer qu'une relance ne crée aucun doublon (MERGE).
  taille_lot         : taille des lots (IN TRANSACTIONS OF n ROWS / UNWIND)
  load_relationnel   : charger aussi PostgreSQL
  algorithmes_gds    : lancer PageRank / Louvain / degré / WCC
"""
from __future__ import annotations

import time
from datetime import datetime

from airflow.sdk import Param, dag, get_current_context, task


def _avec_duree(fonction, *args, **kwargs) -> dict:
    t0 = time.perf_counter()
    res = fonction(*args, **kwargs) or {}
    res["duree_tache_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return res


def _p(nom):
    return get_current_context()["params"][nom]


@dag(
    dag_id="ldbc_vers_neo4j",
    description="LDBC SNB -> Neo4j 5 (+ PostgreSQL) : pipeline ETL et mesures, INF 438",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["inf438", "ldbc", "neo4j"],
    params={
        "sf": Param("test", enum=["test", "0.1", "1", "3"], description="Facteur d'échelle LDBC SNB"),
        "methode_chargement": Param("bulk", enum=["bulk", "load_csv", "unwind"],
                                    description="bulk = neo4j-admin import ; load_csv ; unwind = pilote Python"),
        "reinitialiser": Param(True, type="boolean",
                               description="load_csv / unwind : vider le graphe avant le chargement"),
        "taille_lot": Param(10000, type="integer", minimum=100),
        "load_relationnel": Param(True, type="boolean", description="Charger aussi PostgreSQL"),
        "algorithmes_gds": Param(True, type="boolean", description="PageRank, Louvain, degré, WCC"),
    },
    doc_md=__doc__,
)
def ldbc_vers_neo4j():
    @task
    def extract() -> dict:
        from ldbc_pipeline import extract as m
        return _avec_duree(m.executer, _p("sf"))

    @task
    def validate(_: dict) -> dict:
        from ldbc_pipeline import validate as m
        return _avec_duree(m.executer, _p("sf"))

    @task
    def transform(_: dict) -> dict:
        from ldbc_pipeline import transform as m
        res = _avec_duree(m.executer, _p("sf"))
        return {"comptes": res["comptes"], "params": res["params"], "duree_tache_ms": res["duree_tache_ms"],
                "tranches_sujet_vides": res["statistiques"]["tranches_sujet_vides"]}

    @task
    def load(_: dict) -> dict:
        from ldbc_pipeline import load_neo4j as m
        return _avec_duree(m.executer, _p("sf"), _p("methode_chargement"),
                           reinitialiser=_p("reinitialiser"), taille_lot=_p("taille_lot"))

    @task
    def load_relationnel(_: dict) -> dict:
        if not _p("load_relationnel"):
            return {"ignore": True, "duree_tache_ms": 0}
        from ldbc_pipeline import load_sql as m
        return _avec_duree(m.executer, _p("sf"))

    @task
    def check(_: dict) -> dict:
        from ldbc_pipeline import check as m
        return _avec_duree(m.executer, _p("sf"), avec_relationnel=_p("load_relationnel"))

    @task
    def algorithmes_gds(_: dict) -> dict:
        if not _p("algorithmes_gds"):
            return {"ignore": True, "duree_tache_ms": 0}
        from ldbc_pipeline import gds as m
        res = _avec_duree(m.executer, _p("sf"))
        return {k: v for k, v in res.items() if k in ("version_gds", "total_ms", "duree_tache_ms", "ignore")}

    @task
    def report(e, v, t, l, lr, c, g) -> dict:
        from ldbc_pipeline import report as m
        ctx = get_current_context()
        sorties = {"extract": e, "validate": v, "transform": t, "load": l, "load_relationnel": lr,
                   "check": c, "algorithmes_gds": g}
        return m.executer(_p("sf"), _p("methode_chargement"), ctx["run_id"], sorties)

    e = extract()
    v = validate(e)
    t = transform(v)
    l = load(t)
    lr = load_relationnel(l)
    c = check(lr)
    g = algorithmes_gds(c)
    report(e, v, t, l, lr, c, g)


ldbc_vers_neo4j()
