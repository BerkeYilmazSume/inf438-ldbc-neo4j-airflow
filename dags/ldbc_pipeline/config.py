"""Chemins, paramètres et connexions partagés par le DAG et les scripts de mesure."""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "/opt/airflow/data"))
RESULTATS_DIR = Path(os.environ.get("RESULTATS_DIR", "/opt/airflow/resultats"))
PROJET_DIR = Path(os.environ.get("PROJET_DIR", "/opt/airflow/projet"))

NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")
NEO4J_CONTAINER = os.environ.get("NEO4J_CONTAINER", "inf438-neo4j")

PG_CONTAINER = os.environ.get("PG_CONTAINER", "inf438-postgres-ldbc")

# Dépôt SURF (InvenioRDM depuis 2026) : <base>/<nom de l'archive>/content
LDBC_BASE_URL = os.environ.get(
    "LDBC_BASE_URL",
    "https://repository.surf.nl/api/records/emrpz-a2x43/files",
)

FACTEURS = ["test", "0.1", "1", "3"]

# Tranches d'âge imposées par le sujet (bornes incluses)
TRANCHES_SUJET = [("18-24", 18, 24), ("25-34", 25, 34), ("35-44", 35, 44), ("45-54", 45, 54), ("55+", 55, 200)]

# Fichiers LDBC utilisés (CsvComposite) : nom logique -> (dossier, préfixe du fichier)
FICHIERS_LDBC = {
    "person": ("dynamic", "person"),
    "person_knows_person": ("dynamic", "person_knows_person"),
    "person_isLocatedIn_place": ("dynamic", "person_isLocatedIn_place"),
    "post": ("dynamic", "post"),
    "comment": ("dynamic", "comment"),
    "post_hasCreator_person": ("dynamic", "post_hasCreator_person"),
    "comment_hasCreator_person": ("dynamic", "comment_hasCreator_person"),
    "post_isLocatedIn_place": ("dynamic", "post_isLocatedIn_place"),
    "comment_isLocatedIn_place": ("dynamic", "comment_isLocatedIn_place"),
    "place": ("static", "place"),
    "place_isPartOf_place": ("static", "place_isPartOf_place"),
}


def etiquette(sf: str) -> str:
    """'0.1' -> 'sf0.1' (noms de dossiers)."""
    return f"sf{sf}"


def schema_sql(sf: str) -> str:
    """'0.1' -> 'sf0_1' : un schéma PostgreSQL par facteur d'échelle."""
    return "sf" + sf.replace(".", "_")


def nom_archive(sf: str) -> str:
    return f"social_network-sf{sf}-CsvComposite-LongDateFormatter.tar.zst"


def dossiers(sf: str) -> dict[str, Path]:
    e = etiquette(sf)
    d = {
        "raw": DATA_DIR / "raw",
        "extrait": DATA_DIR / "extrait" / e,
        "valide": DATA_DIR / "valide" / e,
        "rejets": DATA_DIR / "rejets" / e,
        "transforme": DATA_DIR / "transforme" / e,
        "csv": DATA_DIR / "transforme" / e / "csv",
        "admin": DATA_DIR / "transforme" / e / "neo4j_admin",
        "rapports": RESULTATS_DIR / "rapports",
    }
    return d


def chemin_import_neo4j(sf: str, fichier: str, sous_dossier: str = "csv") -> str:
    """Chemin vu par Neo4j : ./data de l'hôte est monté sur /import dans le conteneur Neo4j."""
    return f"/import/transforme/{etiquette(sf)}/{sous_dossier}/{fichier}"


def url_load_csv(sf: str, fichier: str) -> str:
    """URL pour LOAD CSV (relative au dossier d'import /import)."""
    return f"file:///transforme/{etiquette(sf)}/csv/{fichier}"


def ecrire_json(chemin: Path, donnees) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_suffix(chemin.suffix + ".tmp")
    tmp.write_text(json.dumps(donnees, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(chemin)


def lire_json(chemin: Path):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


@contextmanager
def chrono(resultat: dict, cle: str):
    """Mesure la durée d'un bloc en millisecondes et la range dans resultat[cle]."""
    t0 = time.perf_counter()
    try:
        yield
    finally:
        resultat[cle] = round((time.perf_counter() - t0) * 1000, 1)


def neo4j_driver():
    from neo4j import GraphDatabase

    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def attendre_neo4j(timeout_s: int = 300) -> float:
    """Attend que Neo4j réponde en Bolt ; renvoie le temps d'attente en ms."""
    t0 = time.perf_counter()
    derniere = None
    while time.perf_counter() - t0 < timeout_s:
        try:
            with neo4j_driver() as drv:
                drv.verify_connectivity()
                with drv.session() as s:
                    s.run("RETURN 1").consume()
            return round((time.perf_counter() - t0) * 1000, 1)
        except Exception as exc:  # pas encore prêt
            derniere = exc
            time.sleep(2)
    raise TimeoutError(f"Neo4j ne répond pas après {timeout_s} s : {derniere}")


def pg_connexion():
    import psycopg

    return psycopg.connect(
        host=os.environ.get("PG_HOST", "localhost"),
        port=int(os.environ.get("PG_PORT", "5433")),
        user=os.environ.get("PG_USER", "ldbc"),
        password=os.environ.get("PG_PASSWORD", ""),
        dbname=os.environ.get("PG_DB", "ldbc"),
    )


def attendre_postgres(timeout_s: int = 120) -> None:
    t0 = time.perf_counter()
    while True:
        try:
            with pg_connexion() as c:
                c.execute("SELECT 1")
            return
        except Exception:
            if time.perf_counter() - t0 > timeout_s:
                raise
            time.sleep(2)


def lire_fichier_projet(*parties: str) -> str:
    return (PROJET_DIR.joinpath(*parties)).read_text(encoding="utf-8")


def instructions(texte: str) -> list[str]:
    """Découpe un script (Cypher ou SQL) en instructions séparées par ';' en fin de ligne.
    Les lignes de commentaire (// ou --) sont ignorées."""
    lignes = []
    for ligne in texte.splitlines():
        l = ligne.strip()
        if l.startswith("//") or l.startswith("--"):
            continue
        lignes.append(ligne)
    blocs, courant = [], []
    for ligne in lignes:
        courant.append(ligne)
        if ligne.rstrip().endswith(";"):
            bloc = "\n".join(courant).strip().rstrip(";").strip()
            if bloc:
                blocs.append(bloc)
            courant = []
    reste = "\n".join(courant).strip()
    if reste:
        blocs.append(reste)
    return blocs
