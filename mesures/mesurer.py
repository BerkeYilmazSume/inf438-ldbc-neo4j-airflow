"""Protocole de mesure des requêtes (étapes F et G).

Pour chaque système, chaque mode d'index et chaque requête :
  1. (cache froid) redémarrage du conteneur de la base, puis 1re exécution notée à part ;
  2. 5 exécutions de mesure -> moyenne (comme l'article), médiane, écart-type, min, max ;
  3. CPU et mémoire du conteneur relevés pendant les 5 exécutions (API Docker = docker stats).
Le temps est mesuré côté client (envoi de la requête -> dernière ligne reçue). Pour Neo4j on note aussi
le temps rapporté par le serveur (result_available_after + result_consumed_after).

Exemples (depuis le dossier du projet) :
  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/mesurer.py --sf 0.1
  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/mesurer.py --sf 1 --systemes neo4j --index avec
Les lignes sont AJOUTÉES à resultats/mesures_requetes.csv (supprimez le fichier pour repartir de zéro).
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
from datetime import date, datetime, timezone

from commun import (MISES_A_JOUR, REQUETES_NEO4J, REQUETES_SQL, Releveur, cfg, parametres, redemarrer,
                    texte_cypher, texte_sql)

COLONNES = ["horodatage", "systeme", "sf", "requete", "index", "cache_froid", "premiere_ms",
            "moyenne_ms", "mediane_ms", "ecart_type_ms", "cv_pct", "min_ms", "max_ms", "executions_ms",
            "serveur_mediane_ms", "nb_lignes", "cpu_moyen_pct", "cpu_max_pct", "memoire_max_mio"]


def _serialisable(v):
    if isinstance(v, (list, tuple)):
        return [_serialisable(x) for x in v]
    if isinstance(v, dict):
        return {k: _serialisable(x) for k, x in v.items()}
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    if hasattr(v, "iso_format"):
        return v.iso_format()
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return str(v)


# ------------------------------------------------------------------ exécution d'une requête
def executer_neo4j(session, requete: str, params: dict):
    t0 = time.perf_counter()
    resultat = session.run(requete, params)
    lignes = [r.data() for r in resultat]
    resume = resultat.consume()
    ms = (time.perf_counter() - t0) * 1000
    serveur = (resume.result_available_after or 0) + (resume.result_consumed_after or 0)
    return ms, serveur, lignes


def executer_sql(conn, requete: str, params: dict):
    t0 = time.perf_counter()
    with conn.cursor() as cur:
        cur.execute(requete, params)
        noms = [c.name for c in cur.description]
        lignes = [dict(zip(noms, r)) for r in cur.fetchall()]
    ms = (time.perf_counter() - t0) * 1000
    return ms, None, lignes


def stats(valeurs: list[float]) -> dict:
    moy = statistics.mean(valeurs)
    et = statistics.stdev(valeurs) if len(valeurs) > 1 else 0.0
    return {"moyenne_ms": round(moy, 2), "mediane_ms": round(statistics.median(valeurs), 2),
            "ecart_type_ms": round(et, 2), "cv_pct": round(100 * et / moy, 1) if moy else None,
            "min_ms": round(min(valeurs), 2), "max_ms": round(max(valeurs), 2),
            "executions_ms": ";".join(f"{v:.2f}" for v in valeurs)}


# ------------------------------------------------------------------ schéma avec / sans index
def neo4j_index(actif: bool) -> None:
    from ldbc_pipeline.load_neo4j import creer_schema, supprimer_schema

    with cfg.neo4j_driver() as drv, drv.session() as s:
        if actif:
            creer_schema(s)
        else:
            print("  Neo4j : suppression des contraintes et index :", supprimer_schema(s))


def postgres_index(sf: str, actif: bool) -> None:
    with cfg.pg_connexion() as conn:
        conn.execute(f'SET search_path TO "{cfg.schema_sql(sf)}"')
        conn.execute(texte_sql("index.sql" if actif else "sans_index.sql"))
        conn.execute("ANALYZE knows")


# ------------------------------------------------------------------ boucle de mesure
def mesurer(systeme: str, sf: str, nom: str, requete: str, params: dict, runs: int, froid: bool,
            index: str, ecrivain, dossier_resultats) -> None:
    conteneur = cfg.NEO4J_CONTAINER if systeme == "neo4j" else cfg.PG_CONTAINER
    if froid:
        redemarrer(conteneur)
    if systeme == "neo4j":
        drv = cfg.neo4j_driver()
        session = drv.session()
        run = lambda: executer_neo4j(session, requete, params)
    else:
        conn = cfg.pg_connexion()
        conn.autocommit = True
        conn.execute(f'SET search_path TO "{cfg.schema_sql(sf)}"')
        run = lambda: executer_sql(conn, requete, params)
    try:
        premiere, _, lignes = run()
        with Releveur(conteneur) as rel:
            mesures = [run() for _ in range(runs)]
        temps = [m[0] for m in mesures]
        serveur = [m[1] for m in mesures if m[1] is not None]
    finally:
        if systeme == "neo4j":
            session.close()
            drv.close()
        else:
            conn.close()

    ligne = {"horodatage": datetime.now(timezone.utc).isoformat(timespec="seconds"), "systeme": systeme,
             "sf": sf, "requete": nom, "index": index, "cache_froid": froid, "premiere_ms": round(premiere, 2),
             **stats(temps), "serveur_mediane_ms": statistics.median(serveur) if serveur else None,
             "nb_lignes": len(lignes), **{k: v for k, v in rel.resume().items() if k in COLONNES}}
    ecrivain.writerow(ligne)
    print(f"  {systeme:8} {nom:24} index={index:5} 1re={ligne['premiere_ms']:>9.1f} ms  "
          f"moy={ligne['moyenne_ms']:>9.1f}  méd={ligne['mediane_ms']:>9.1f}  lignes={len(lignes)}")
    chemin = dossier_resultats / f"{systeme}_{nom}_{index}.json"
    chemin.write_text(json.dumps(_serialisable(lignes), indent=1, ensure_ascii=False), encoding="utf-8")


def mesurer_mises_a_jour(sf: str, params: dict, runs: int, ecrivain) -> None:
    """Cycle M1 -> M2 -> M3 -> M4 répété (1 + runs) fois ; le graphe revient à son état initial."""
    temps = {n: [] for n in MISES_A_JOUR}
    with cfg.neo4j_driver() as drv, drv.session() as s:
        for _ in range(runs + 1):
            for nom, f in MISES_A_JOUR.items():
                ms, _, _ = executer_neo4j(s, texte_cypher(f), params)
                temps[nom].append(ms)
    for nom, valeurs in temps.items():
        ecrivain.writerow({"horodatage": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           "systeme": "neo4j", "sf": sf, "requete": nom, "index": "avec", "cache_froid": False,
                           "premiere_ms": round(valeurs[0], 2), **stats(valeurs[1:]), "nb_lignes": 1})
        print(f"  neo4j    {nom:24} 1re={valeurs[0]:.1f} ms  méd={statistics.median(valeurs[1:]):.1f} ms")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sf", required=True, choices=cfg.FACTEURS)
    ap.add_argument("--systemes", default="neo4j,postgres")
    ap.add_argument("--index", default="avec,sans", help="avec, sans ou avec,sans")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--sans-cache-froid", action="store_true",
                    help="ne pas redémarrer la base avant chaque requête (plus rapide, pour les essais)")
    ap.add_argument("--requetes", default="", help="liste d'identifiants séparés par des virgules (défaut : toutes)")
    ap.add_argument("--mises-a-jour", action="store_true", help="mesurer aussi les requêtes de mise à jour")
    ap.add_argument("--sortie", default=str(cfg.RESULTATS_DIR / "mesures_requetes.csv"))
    a = ap.parse_args()

    params = parametres(a.sf)
    filtre = set(filter(None, a.requetes.split(",")))
    systemes = a.systemes.split(",")
    modes = a.index.split(",")
    froid = not a.sans_cache_froid
    dossier = cfg.RESULTATS_DIR / "resultats_requetes" / cfg.etiquette(a.sf)
    dossier.mkdir(parents=True, exist_ok=True)
    print(f"SF {a.sf} — paramètres : {params}")

    nouveau = not __import__("os").path.exists(a.sortie)
    with open(a.sortie, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, extrasaction="ignore")
        if nouveau:
            w.writeheader()
        try:
            for mode in modes:
                print(f"== index : {mode}")
                if "neo4j" in systemes:
                    neo4j_index(mode == "avec")
                if "postgres" in systemes:
                    postgres_index(a.sf, mode == "avec")
                for systeme in systemes:
                    catalogue = REQUETES_NEO4J if systeme == "neo4j" else REQUETES_SQL
                    lire = texte_cypher if systeme == "neo4j" else texte_sql
                    for nom, fichier in catalogue.items():
                        if filtre and nom not in filtre:
                            continue
                        mesurer(systeme, a.sf, nom, lire(fichier), params, a.runs, froid, mode, w, dossier)
                        f.flush()
        finally:
            # On remet toujours les index, même si une mesure a échoué
            if "neo4j" in systemes:
                neo4j_index(True)
            if "postgres" in systemes:
                postgres_index(a.sf, True)
        if a.mises_a_jour and "neo4j" in systemes:
            print("== mises à jour")
            mesurer_mises_a_jour(a.sf, params, a.runs, w)
    print(f"Résultats ajoutés à {a.sortie}")


if __name__ == "__main__":
    main()
