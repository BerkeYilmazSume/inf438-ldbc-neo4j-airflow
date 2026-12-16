"""Tâche report : fichier de rapport avec la durée de chaque tâche et les effectifs.
Écrit resultats/rapports/rapport_<sf>_<methode>_<horodatage>.{json,md} et ajoute une ligne par tâche
à resultats/temps_chargement.csv (alimente le tableau de mesures)."""
from __future__ import annotations

import csv
from datetime import datetime, timezone

from . import config as cfg


def executer(sf: str, methode: str, run_id: str, sorties: dict) -> dict:
    d = cfg.dossiers(sf)
    horodatage = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifeste = cfg.lire_json(d["transforme"] / "manifeste.json")
    durees = {t: (s or {}).get("duree_tache_ms") for t, s in sorties.items()}
    rapport = {
        "sf": sf, "methode_chargement": methode, "run_id": run_id, "horodatage": horodatage,
        "durees_taches_ms": durees, "effectifs_transform": manifeste["comptes"],
        "statistiques_transform": manifeste["statistiques"], "params_requetes": manifeste["params"],
        "details": sorties,
    }
    base = d["rapports"] / f"rapport_{cfg.etiquette(sf)}_{methode}_{horodatage}"
    cfg.ecrire_json(base.with_name(base.name + ".json"), rapport)

    dec = (sorties.get("validate") or {}).get("decouverte", {})
    chk = sorties.get("check") or {}
    lignes = [
        f"# Rapport du DAG ldbc_vers_neo4j — {cfg.etiquette(sf)}, chargement `{methode}`",
        "", f"Exécution `{run_id}`, {horodatage}", "",
        "## Durée de chaque tâche", "", "| Tâche | Durée (ms) |", "|---|---:|",
        *[f"| {t} | {v if v is not None else '—'} |" for t, v in durees.items()],
        "", "## Détail du chargement Neo4j", "",
        "| Étape | Durée (ms) |", "|---|---:|",
        *[f"| {k} | {v} |" for k, v in (sorties.get("load") or {}).items() if k.endswith("_ms")],
        "", "## Effectifs", "", "| Élément | transform | Neo4j | PostgreSQL |", "|---|---:|---:|---:|",
        *[f"| {k} | {v} | {chk.get('neo4j', {}).get(k, '—')} | {chk.get('postgres', {}).get(k, '—')} |"
          for k, v in manifeste["comptes"].items()],
        "", "## Découverte des données (étape B)", "",
        *[f"- {k} : {v}" for k, v in dec.items()],
        "", "## Âges", "",
        f"- Date de référence : {manifeste['statistiques']['date_reference_age']}",
        f"- Tranches du sujet : {manifeste['statistiques']['repartition_tranches_sujet']}",
        f"- Tranches vides : {manifeste['statistiques']['tranches_sujet_vides'] or 'aucune'}",
        f"- Tranches utilisées : {manifeste['statistiques']['repartition_tranches_adaptees']}",
        "", "## Vérifications", "",
        f"- Résultat : {'OK' if chk.get('ok') else 'ÉCHEC'}",
        *[f"- Neo4j {k} : {v}" for k, v in chk.get("controles_neo4j", {}).items()],
        *[f"- PostgreSQL {k} : {v}" for k, v in chk.get("controles_postgres", {}).items()],
    ]
    base.with_name(base.name + ".md").write_text("\n".join(lignes) + "\n", encoding="utf-8")

    # Une ligne par tâche dans le fichier cumulatif des temps de chargement. Un rechargement sans
    # réinitialisation (démonstration d'idempotence) n'est pas un chargement complet : il est noté à part
    # pour ne pas remplacer la mesure du chargement complet dans le tableau et la comparaison avec l'article.
    if methode != "bulk" and not (sorties.get("load") or {}).get("reinitialiser", True):
        methode = f"{methode}_sans_reinit"
    cumul = cfg.RESULTATS_DIR / "temps_chargement.csv"
    nouveau = not cumul.exists()
    with open(cumul, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nouveau:
            w.writerow(["horodatage", "run_id", "sf", "methode", "tache", "duree_ms"])
        for t, v in durees.items():
            w.writerow([horodatage, run_id, sf, methode, t, v])
        for k, v in (sorties.get("load") or {}).items():
            if k.endswith("_ms"):
                w.writerow([horodatage, run_id, sf, methode, f"load.{k[:-3]}", v])
    return {"rapport": str(base.with_name(base.name + ".md"))}
