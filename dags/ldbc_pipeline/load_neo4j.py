"""Étape load : chargement dans Neo4j par trois méthodes à comparer.

* bulk     : import en masse avec `neo4j-admin database import full` (chargement initial).
             Neo4j doit être arrêté : on arrête le conteneur, on lance un conteneur ponctuel de la même
             image qui partage ses volumes, puis on redémarre Neo4j et on crée contraintes et index.
* load_csv : Cypher LOAD CSV ... CALL { } IN TRANSACTIONS (données arrivant ensuite).
* unwind   : pilote Python officiel, écriture par lots avec UNWIND $rows.

Idempotence : bulk remplace la base (--overwrite-destination) ; load_csv et unwind utilisent MERGE
sur des identifiants couverts par des contraintes d'unicité."""
from __future__ import annotations

import csv
import logging
import time

from . import config as cfg

log = logging.getLogger(__name__)

NOM_IMPORT = "inf438-neo4j-import"  # nom fixe : visible dans docker stats pendant l'import

ENTITES = [  # (fichier csv, corps cypher, nom logique)
    ("pays.csv", "01_pays.cypher", "Country"),
    ("villes.csv", "02_villes.cypher", "City"),
    ("personnes.csv", "03_personnes.cypher", "Person"),
    ("is_located_in.csv", "04_is_located_in.cypher", "IS_LOCATED_IN"),
    ("knows.csv", "05_knows.cypher", "KNOWS"),
    ("visited.csv", "06_visited.cypher", "VISITED"),
]


def corps(fichier_cypher: str) -> str:
    return "\n".join(l for l in cfg.lire_fichier_projet("cypher", "chargement", fichier_cypher).splitlines()
                     if not l.strip().startswith("//")).strip()


def creer_schema(session) -> None:
    for q in cfg.instructions(cfg.lire_fichier_projet("cypher", "schema", "contraintes_index.cypher")):
        session.run(q).consume()


def supprimer_schema(session) -> list[str]:
    """Supprime contraintes et index (sauf les index LOOKUP internes). Utilisé pour les mesures « sans index »."""
    supprimes = []
    for r in session.run("SHOW CONSTRAINTS YIELD name RETURN name").data():
        session.run(f"DROP CONSTRAINT `{r['name']}` IF EXISTS").consume()
        supprimes.append(r["name"])
    for r in session.run("SHOW INDEXES YIELD name, type WHERE type <> 'LOOKUP' RETURN name").data():
        session.run(f"DROP INDEX `{r['name']}` IF EXISTS").consume()
        supprimes.append(r["name"])
    return supprimes


def vider_graphe(session) -> None:
    session.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS").consume()


# ------------------------------------------------------------------------- bulk (neo4j-admin)
def _bulk(sf: str, res: dict) -> None:
    import docker

    client = docker.from_env()
    neo = client.containers.get(cfg.NEO4J_CONTAINER)
    image = neo.image.tags[0] if neo.image.tags else neo.image.id
    p = lambda f: cfg.chemin_import_neo4j(sf, f, "neo4j_admin")
    commande = [
        # le nom de la base vient en premier : placé à la fin, il serait lu comme un fichier de --relationships
        "neo4j-admin", "database", "import", "full", "neo4j",
        "--overwrite-destination=true",
        "--id-type=integer",
        "--array-delimiter=;",
        "--report-file=/tmp/import.report",
        f"--nodes={p('pays.csv')}",
        f"--nodes={p('villes.csv')}",
        f"--nodes={p('personnes.csv')}",
        f"--relationships={p('is_located_in.csv')}",
        f"--relationships={p('knows.csv')}",
        f"--relationships={p('visited.csv')}",
    ]
    with cfg.chrono(res, "arret_neo4j_ms"):
        neo.stop(timeout=120)
    log.info("neo4j-admin : %s", " ".join(commande))
    with cfg.chrono(res, "import_neo4j_admin_ms"):
        try:  # conteneur d'une exécution précédente interrompue
            client.containers.get(NOM_IMPORT).remove(force=True)
        except docker.errors.NotFound:
            pass
        c = client.containers.run(image, commande, name=NOM_IMPORT, volumes_from=[neo.id], detach=True,
                                  environment={"NEO4J_ACCEPT_LICENSE_AGREEMENT": "yes"})
        statut = c.wait()
    journal = c.logs().decode("utf-8", "replace")
    c.remove()
    chemin_log = cfg.dossiers(sf)["rapports"] / f"neo4j_admin_import_{cfg.etiquette(sf)}.log"
    chemin_log.parent.mkdir(parents=True, exist_ok=True)
    chemin_log.write_text(journal, encoding="utf-8")
    log.info(journal[-3000:])
    with cfg.chrono(res, "redemarrage_neo4j_ms"):
        neo.start()
        cfg.attendre_neo4j()
    if statut.get("StatusCode", 1) != 0:
        raise RuntimeError(f"neo4j-admin import a échoué (code {statut}). Journal : {chemin_log}")
    with cfg.neo4j_driver() as drv, drv.session() as s:
        with cfg.chrono(res, "contraintes_index_ms"):
            creer_schema(s)


# ------------------------------------------------------------------------- LOAD CSV / UNWIND
def _load_csv(sf: str, res: dict, lot: int) -> None:
    with cfg.neo4j_driver() as drv, drv.session() as s:
        for fichier, fcypher, nom in ENTITES:
            q = (f"LOAD CSV WITH HEADERS FROM $url AS row\n"
                 f"CALL (row) {{\n{corps(fcypher)}\n}} IN TRANSACTIONS OF {int(lot)} ROWS")
            with cfg.chrono(res, f"{nom}_ms"):
                s.run(q, url=cfg.url_load_csv(sf, fichier)).consume()


def _lots(chemin, taille):
    with open(chemin, newline="", encoding="utf-8") as f:
        lot = []
        for ligne in csv.DictReader(f):
            lot.append(ligne)
            if len(lot) >= taille:
                yield lot
                lot = []
        if lot:
            yield lot


def _unwind(sf: str, res: dict, lot: int) -> None:
    d = cfg.dossiers(sf)
    with cfg.neo4j_driver() as drv, drv.session() as s:
        for fichier, fcypher, nom in ENTITES:
            q = f"UNWIND $rows AS row\n{corps(fcypher)}"
            with cfg.chrono(res, f"{nom}_ms"):
                for rows in _lots(d["csv"] / fichier, lot):
                    s.execute_write(lambda tx, rows=rows: tx.run(q, rows=rows).consume())


def executer(sf: str, methode: str, reinitialiser: bool = True, taille_lot: int = 10000) -> dict:
    if methode not in ("bulk", "load_csv", "unwind"):
        raise ValueError(f"Méthode inconnue : {methode}")
    res: dict = {"sf": sf, "methode": methode, "reinitialiser": reinitialiser, "taille_lot": taille_lot}
    t0 = time.perf_counter()
    if methode == "bulk":
        _bulk(sf, res)
    else:
        cfg.attendre_neo4j()
        with cfg.neo4j_driver() as drv, drv.session() as s:
            if reinitialiser:
                with cfg.chrono(res, "vidage_ms"):
                    vider_graphe(s)
            with cfg.chrono(res, "contraintes_index_ms"):
                creer_schema(s)
        with cfg.chrono(res, "chargement_ms"):
            (_load_csv if methode == "load_csv" else _unwind)(sf, res, taille_lot)
    res["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    log.info("Chargement Neo4j (%s) : %s", methode, res)
    return res
