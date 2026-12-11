"""Tâche algorithmes_gds : degré, PageRank, Louvain et composantes connexes (Graph Data Science).
Les résultats sont écrits comme propriétés des nœuds Person et utilisés par le tableau de bord NeoDash."""
from __future__ import annotations

import logging

from . import config as cfg

log = logging.getLogger(__name__)


def executer(sf: str) -> dict:
    res: dict = {"sf": sf, "etapes": []}
    with cfg.neo4j_driver() as drv, drv.session() as s:
        try:
            res["version_gds"] = s.run("RETURN gds.version() AS v").single()["v"]
        except Exception as exc:
            log.warning("Plugin Graph Data Science absent : algorithmes ignorés (%s)", exc)
            res["ignore"] = str(exc)
            return res
        with cfg.chrono(res, "total_ms"):
            for q in cfg.instructions(cfg.lire_fichier_projet("cypher", "gds", "algorithmes.cypher")):
                res["etapes"].append(s.run(q).data())
        res["top_influents"] = s.run(cfg.lire_fichier_projet("cypher", "gds", "resultats_top_influents.cypher")).data()
        res["communautes"] = s.run(cfg.lire_fichier_projet("cypher", "gds", "resultats_communautes.cypher")).data()
    sortie = cfg.RESULTATS_DIR / "resultats_requetes" / cfg.etiquette(sf) / "gds.json"
    cfg.ecrire_json(sortie, res)
    return res
