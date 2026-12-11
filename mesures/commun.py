"""Outils communs aux scripts de mesure : accès au code du pipeline, catalogue des requêtes,
relevé des ressources avec l'API Docker (équivalent de `docker stats`)."""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
for candidat in (os.environ.get("DAGS_DIR"), "/opt/airflow/dags", str(ICI.parent / "dags")):
    if candidat and Path(candidat, "ldbc_pipeline").is_dir():
        sys.path.insert(0, candidat)
        break

from ldbc_pipeline import config as cfg  # noqa: E402

# Requêtes mesurées (étape F) : identifiant -> fichier sous cypher/
REQUETES_NEO4J = {
    "R1": "requetes/R1_amis.cypher",
    "R2": "requetes/R2_amis_ayant_visite.cypher",
    "R3": "requetes/R3_plus_court_chemin.cypher",
    "R4": "requetes/R4_plus_d_amis.cypher",
    "R5": "requetes/R5_plus_de_lieux.cypher",
    "S1_amis_communs": "requetes/S1_amis_communs.cypher",
    "S2_recommandation": "requetes/S2_recommandation.cypher",
    "S3_amities_par_tranche": "requetes/S3_amities_par_tranche.cypher",
    "LDBC_IS1": "ldbc/IS1_profil.cypher",
    "LDBC_IS3": "ldbc/IS3_amis.cypher",
    "LDBC_IC1": "ldbc/IC1_amis_transitifs.cypher",
    "LDBC_IC13": "ldbc/IC13_plus_court_chemin.cypher",
}
# Étape G : seules R1, R3, R4 et les amis communs sont écrites en SQL
REQUETES_SQL = {
    "R1": "requetes/R1_amis.sql",
    "R3": "requetes/R3_plus_court_chemin.sql",
    "R4": "requetes/R4_plus_d_amis.sql",
    "S1_amis_communs": "requetes/S1_amis_communs.sql",
}
MISES_A_JOUR = {
    "M1_ajout_utilisateur": "mises_a_jour/M1_ajout_utilisateur.cypher",
    "M2_ajout_amitie": "mises_a_jour/M2_ajout_amitie.cypher",
    "M3_suppression_amitie": "mises_a_jour/M3_suppression_amitie.cypher",
    "M4_suppression_utilisateur": "mises_a_jour/M4_suppression_utilisateur.cypher",
}


def texte_cypher(chemin: str) -> str:
    return cfg.lire_fichier_projet("cypher", *chemin.split("/"))


def texte_sql(chemin: str) -> str:
    return cfg.lire_fichier_projet("sql", *chemin.split("/"))


def parametres(sf: str) -> dict:
    p = cfg.lire_json(cfg.dossiers(sf)["transforme"] / "params.json")
    return {"personX": p["personX"], "personY": p["personY"], "personZ": p["personZ"], "paysA": p["paysA"],
            "firstName": p["prenom"], "villeX": p["villeX"], "nouvellePersonne": p["nouvellePersonne"]}


def client_docker():
    import docker

    return docker.from_env()


def redemarrer(nom_conteneur: str) -> float:
    """Redémarre un conteneur (cache froid) et attend que la base réponde. Renvoie la durée en ms."""
    t0 = time.perf_counter()
    client_docker().containers.get(nom_conteneur).restart(timeout=120)
    if nom_conteneur == cfg.NEO4J_CONTAINER:
        cfg.attendre_neo4j()
    else:
        cfg.attendre_postgres()
    return round((time.perf_counter() - t0) * 1000, 1)


def _calcul_stats(s: dict) -> tuple[float | None, float | None]:
    """Même calcul que la commande `docker stats` : CPU en % d'un cœur, mémoire sans le cache de pages."""
    try:
        cpu = s["cpu_stats"]
        pre = s["precpu_stats"]
        d_cpu = cpu["cpu_usage"]["total_usage"] - pre["cpu_usage"]["total_usage"]
        d_sys = cpu.get("system_cpu_usage", 0) - pre.get("system_cpu_usage", 0)
        ncpu = cpu.get("online_cpus") or len(cpu["cpu_usage"].get("percpu_usage") or [1])
        cpu_pct = (d_cpu / d_sys) * ncpu * 100.0 if d_sys > 0 else 0.0
    except (KeyError, TypeError):
        cpu_pct = None
    try:
        m = s["memory_stats"]
        cache = m.get("stats", {}).get("inactive_file", m.get("stats", {}).get("total_inactive_file", 0))
        mem = (m["usage"] - cache) / (1024 * 1024)
    except (KeyError, TypeError):
        mem = None
    return cpu_pct, mem


class Releveur:
    """Relève CPU et mémoire d'un conteneur en tâche de fond pendant un bloc `with`."""

    def __init__(self, nom_conteneur: str, intervalle_s: float = 0.5):
        self.nom = nom_conteneur
        self.intervalle = intervalle_s
        self.echantillons: list[tuple[float, float | None, float | None]] = []
        self._stop = threading.Event()

    def _boucle(self):
        try:
            conteneur = client_docker().containers.get(self.nom)
        except Exception:
            return
        while not self._stop.is_set():
            try:
                cpu, mem = _calcul_stats(conteneur.stats(stream=False))
                self.echantillons.append((time.time(), cpu, mem))
            except Exception:
                pass
            self._stop.wait(self.intervalle)

    def __enter__(self):
        self._t = threading.Thread(target=self._boucle, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(timeout=10)
        if not self.echantillons:  # bloc trop court : au moins une mesure à la fin
            try:
                cpu, mem = _calcul_stats(client_docker().containers.get(self.nom).stats(stream=False))
                self.echantillons.append((time.time(), cpu, mem))
            except Exception:
                pass

    def resume(self) -> dict:
        cpus = [c for _, c, _ in self.echantillons if c is not None]
        mems = [m for _, _, m in self.echantillons if m is not None]
        return {
            "cpu_moyen_pct": round(sum(cpus) / len(cpus), 1) if cpus else None,
            "cpu_max_pct": round(max(cpus), 1) if cpus else None,
            "memoire_max_mio": round(max(mems), 1) if mems else None,
            "nb_echantillons": len(self.echantillons),
        }
