"""Résumé des relevés docker stats (resultats/stats_docker_*.csv) : pour chaque relevé et chaque conteneur,
durée, CPU moyen et maximal, mémoire maximale. Les relevés où le conteneur était arrêté (valeurs vides,
par exemple Neo4j pendant neo4j-admin import) sont ignorés.

  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/resume_stats.py
Écrit resultats/stats_docker_resume.csv et resultats/stats_docker_resume.md."""
from __future__ import annotations

import csv
from datetime import datetime

from commun import cfg


def main():
    lignes_sortie = []
    for f in sorted(cfg.RESULTATS_DIR.glob("stats_docker_*.csv")):
        if f.name == "stats_docker_resume.csv":
            continue
        etiquette = f.stem.removeprefix("stats_docker_")
        rows = list(csv.DictReader(open(f, encoding="utf-8")))
        if not rows:
            continue
        t0 = datetime.fromisoformat(rows[0]["horodatage"])
        t1 = datetime.fromisoformat(rows[-1]["horodatage"])
        for nom in sorted({r["conteneur"] for r in rows}):
            v = [r for r in rows if r["conteneur"] == nom and r["cpu_pct"] not in ("", None)
                 and r["memoire_mio"] not in ("", None)]
            if not v:
                continue
            cpu = [float(r["cpu_pct"]) for r in v]
            mem = [float(r["memoire_mio"]) for r in v]
            lignes_sortie.append({
                "releve": etiquette, "conteneur": nom, "duree_s": int((t1 - t0).total_seconds()),
                "nb_mesures": len(v), "cpu_moyen_pct": round(sum(cpu) / len(cpu), 1),
                "cpu_max_pct": round(max(cpu), 1), "memoire_max_mio": round(max(mem), 1),
            })
    champs = ["releve", "conteneur", "duree_s", "nb_mesures", "cpu_moyen_pct", "cpu_max_pct", "memoire_max_mio"]
    with open(cfg.RESULTATS_DIR / "stats_docker_resume.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=champs)
        w.writeheader()
        w.writerows(lignes_sortie)
    md = ["# Ressources pendant les chargements (docker stats)", "",
          "CPU en % d'un cœur (100 % = un cœur), mémoire en Mio. Un relevé par seconde environ.", "",
          "| Relevé | Conteneur | Durée (s) | CPU moyen (%) | CPU max (%) | Mémoire max (Mio) |",
          "|---|---|---:|---:|---:|---:|"]
    md += [f"| {l['releve']} | {l['conteneur']} | {l['duree_s']} | {l['cpu_moyen_pct']} | {l['cpu_max_pct']} | "
           f"{l['memoire_max_mio']} |" for l in lignes_sortie]
    (cfg.RESULTATS_DIR / "stats_docker_resume.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
