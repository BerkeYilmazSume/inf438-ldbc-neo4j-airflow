"""Vérifications de l'étape H et contrôle « même résultat » de l'étape G.

  1. effectifs Neo4j et PostgreSQL = sortie de transform ;
  2. pas de doublon (à lancer après une 2e exécution du DAG avec le même SF) ;
  3. chaque VISITED s'appuie sur au moins un message ;
  4. chaque amitié KNOWS n'est enregistrée qu'une seule fois ;
  5. R1, R3, R4 et amis communs donnent exactement le même résultat dans Neo4j et PostgreSQL.

  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/verifier.py --sf 0.1
Écrit resultats/verifications_sfX.md ; code de sortie 1 si une vérification échoue."""
from __future__ import annotations

import argparse
import sys

from commun import REQUETES_NEO4J, REQUETES_SQL, cfg, parametres, texte_cypher, texte_sql
from ldbc_pipeline import check

# Forme comparable du résultat de chaque requête (mêmes champs des deux côtés)
NORMALISER = {
    "R1": lambda lignes: [int(l["id"]) for l in lignes],
    "R3": lambda lignes: [(bool(l["lien"]), None if l["etapes"] is None else int(l["etapes"])) for l in lignes],
    "R4": lambda lignes: [(int(l["id"]), int(l.get("nbAmis", l.get("nb_amis")))) for l in lignes],
    "S1_amis_communs": lambda lignes: [int(l["id"]) for l in lignes],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sf", required=True, choices=cfg.FACTEURS)
    a = ap.parse_args()
    params = parametres(a.sf)
    lignes_md = [f"# Vérifications — {cfg.etiquette(a.sf)}", ""]
    ok = True

    try:
        res = check.executer(a.sf, avec_relationnel=True)
        lignes_md += ["## Effectifs et contrôles (vérifications 1 à 4)", "", "Toutes les vérifications passent.", ""]
    except ValueError as exc:
        ok = False
        res = cfg.lire_json(cfg.dossiers(a.sf)["transforme"] / "check.json")
        lignes_md += ["## Effectifs et contrôles (vérifications 1 à 4)", "", f"**ÉCHEC** : {exc}", ""]
    lignes_md += ["| Élément | transform | Neo4j | PostgreSQL |", "|---|---:|---:|---:|"]
    for k, v in res["attendu"].items():
        lignes_md.append(f"| {k} | {v} | {res['neo4j'].get(k, '—')} | {res['postgres'].get(k, '—')} |")
    lignes_md += ["", *[f"- Neo4j {k} : {v}" for k, v in res["controles_neo4j"].items()],
                  *[f"- PostgreSQL {k} : {v}" for k, v in res["controles_postgres"].items()], ""]

    lignes_md += ["## Même résultat dans les deux systèmes (étape G)", "",
                  "| Requête | Neo4j | PostgreSQL | Identique |", "|---|---|---|---|"]
    with cfg.neo4j_driver() as drv, drv.session() as s, cfg.pg_connexion() as conn:
        conn.execute(f'SET search_path TO "{cfg.schema_sql(a.sf)}"')
        for nom, norm in NORMALISER.items():
            r_neo = norm(s.run(texte_cypher(REQUETES_NEO4J[nom]), params).data())
            with conn.cursor() as cur:
                cur.execute(texte_sql(REQUETES_SQL[nom]), params)
                noms = [c.name for c in cur.description]
                r_sql = norm([dict(zip(noms, r)) for r in cur.fetchall()])
            identique = r_neo == r_sql
            ok &= identique
            court = lambda r: (str(r[:5])[:-1] + f", … ({len(r)} lignes)]") if len(r) > 5 else str(r)
            lignes_md.append(f"| {nom} | {court(r_neo)} | {court(r_sql)} | {'oui' if identique else '**NON**'} |")

    sortie = cfg.RESULTATS_DIR / f"verifications_{cfg.etiquette(a.sf)}.md"
    sortie.write_text("\n".join(lignes_md) + "\n", encoding="utf-8")
    print("\n".join(lignes_md))
    print(f"\n{'OK' if ok else 'ÉCHEC'} — écrit dans {sortie}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
