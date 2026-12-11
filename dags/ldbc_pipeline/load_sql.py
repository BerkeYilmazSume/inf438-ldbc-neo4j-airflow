"""Tâche load_relationnel : mêmes données Person, KNOWS, VISITED et Country dans PostgreSQL.
Un schéma par facteur d'échelle (sf0_1, sf1, ...), recréé à chaque exécution (idempotence)."""
from __future__ import annotations

import logging

from . import config as cfg

log = logging.getLogger(__name__)

TABLES = [  # (table, fichier csv, colonnes dans l'ordre du fichier)
    ("country", "pays.csv", ["id", "name"]),
    ("person", "personnes.csv", ["id", "first_name", "last_name", "gender", "birthday", "creation_date",
                                 "location_ip", "browser_used", "languages", "emails", "age", "tranche_age",
                                 "tranche_age_adaptee", "city_id"]),
    ("knows", "knows.csv", ["person1_id", "person2_id", "creation_date"]),
    ("visited", "visited.csv", ["person_id", "country_id", "nb_messages"]),
]


def executer(sf: str) -> dict:
    d = cfg.dossiers(sf)
    schema = cfg.schema_sql(sf)
    res: dict = {"sf": sf, "schema": schema, "lignes": {}}
    cfg.attendre_postgres()
    with cfg.chrono(res, "total_ms"), cfg.pg_connexion() as conn:
        with conn.transaction(), conn.cursor() as cur:
            with cfg.chrono(res, "schema_ms"):
                cur.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
                cur.execute(f'CREATE SCHEMA "{schema}"')
                cur.execute(f'SET LOCAL search_path TO "{schema}"')
                cur.execute(cfg.lire_fichier_projet("sql", "schema.sql"))
            for table, fichier, colonnes in TABLES:
                with cfg.chrono(res, f"copy_{table}_ms"):
                    sql = f"COPY {table} ({', '.join(colonnes)}) FROM STDIN WITH (FORMAT csv, HEADER true)"
                    with cur.copy(sql) as copie, open(d["csv"] / fichier, "rb") as f:
                        while bloc := f.read(1 << 20):
                            copie.write(bloc)
                res["lignes"][table] = cur.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            with cfg.chrono(res, "index_ms"):
                cur.execute(cfg.lire_fichier_projet("sql", "index.sql"))
        with cfg.chrono(res, "analyze_ms"):
            conn.execute(f'ANALYZE "{schema}".person, "{schema}".knows, "{schema}".visited, "{schema}".country')
    log.info("Chargement PostgreSQL : %s", res)
    return res
