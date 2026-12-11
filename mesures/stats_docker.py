"""Relevé continu de docker stats (CPU, mémoire) des conteneurs du projet, par exemple pendant que
le DAG charge les données. S'arrête après --duree secondes ou avec Ctrl+C.

  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/stats_docker.py --duree 600 --etiquette sf1_bulk
Écrit resultats/stats_docker_<etiquette>.csv (une ligne par conteneur et par relevé)."""
from __future__ import annotations

import argparse
import csv
import time
from datetime import datetime, timezone

from commun import _calcul_stats, cfg, client_docker


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duree", type=int, default=600)
    ap.add_argument("--intervalle", type=float, default=1.0)
    ap.add_argument("--etiquette", default="releve")
    ap.add_argument("--conteneurs", default=f"{cfg.NEO4J_CONTAINER},inf438-neo4j-import,{cfg.PG_CONTAINER}")
    a = ap.parse_args()
    client = client_docker()
    sortie = cfg.RESULTATS_DIR / f"stats_docker_{a.etiquette}.csv"
    fin = time.time() + a.duree
    with open(sortie, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["horodatage", "conteneur", "cpu_pct", "memoire_mio"])
        try:
            while time.time() < fin:
                for nom in a.conteneurs.split(","):
                    try:
                        cpu, mem = _calcul_stats(client.containers.get(nom).stats(stream=False))
                    except Exception:
                        cpu, mem = None, None  # conteneur arrêté (ex. pendant neo4j-admin import)
                    w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), nom,
                                None if cpu is None else round(cpu, 1), None if mem is None else round(mem, 1)])
                f.flush()
                time.sleep(a.intervalle)
        except KeyboardInterrupt:
            pass
    print(f"Écrit {sortie}")


if __name__ == "__main__":
    main()
