"""Tableau de mesures (.xlsx + .csv au format du sujet) et graphiques PNG pour le rapport.

  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/exporter.py
Lit resultats/mesures_requetes.csv et resultats/temps_chargement.csv ; écrit
resultats/tableau_mesures.xlsx, resultats/tableau_mesures.csv et resultats/graphiques/*.png.
Pour une même (système, SF, requête, index), seule la mesure la plus récente est gardée."""
from __future__ import annotations

import csv
from collections import defaultdict

from commun import cfg

# Valeurs publiées par l'article pour Neo4j (Tableau 2 : temps moyen de chargement des nœuds, ms)
ARTICLE_CHARGEMENT_NEO4J = {"0.1": 4168, "0.3": 4552, "1": 15029, "3": 16136, "10": 429412}
# Valeurs Neo4j de l'article lues à l'œil sur les figures 7 (SF 0.1) et 9 (SF 1) : approximatives.
# Seules les requêtes LDBC reproduites ont un équivalent ; les autres ne sont pas comparables.
ARTICLE_REQUETES_NEO4J = {
    "LDBC_IS1": ("≈ 10 500 (lecture approximative, fig. 7)", "≈ 12 500 (lecture approximative, fig. 9)"),
    "LDBC_IS3": ("≈ 9 800 (lecture approximative, fig. 7)", "≈ 12 500 (lecture approximative, fig. 9)"),
    "LDBC_IC1": ("≈ 300 (lecture approximative, fig. 7)", "illisible (< 2 500, fig. 9)"),
    "LDBC_IC13": ("≈ 11 000 (lecture approximative, fig. 7)", "≈ 15 500 (lecture approximative, fig. 9)"),
}

# Palette catégorielle de référence (ordre fixe) et encres de texte
BLEU, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXTE, TEXTE2, GRILLE = "#191919", "#666666", "#e5e5e5"


def lire_csv(chemin):
    if not chemin.exists():
        return []
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def derniere_par_cle(lignes, cle):
    d = {}
    for l in lignes:  # le fichier est en ordre chronologique : la dernière écrase
        d[cle(l)] = l
    return list(d.values())


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def tableau_requetes():
    lignes = lire_csv(cfg.RESULTATS_DIR / "mesures_requetes.csv")
    return derniere_par_cle(lignes, lambda l: (l["systeme"], l["sf"], l["requete"], l["index"]))


def tableau_chargement():
    """Durée de la tâche load par (SF, méthode) : dernière exécution du DAG."""
    lignes = [l for l in lire_csv(cfg.RESULTATS_DIR / "temps_chargement.csv")
              if l["tache"] in ("load", "load_relationnel")]
    return derniere_par_cle(lignes, lambda l: (l["sf"], l["methode"], l["tache"]))


def ecrire_xlsx(req, charg):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    gras = Font(bold=True)
    fond = PatternFill("solid", fgColor="EEEEEE")

    def feuille(ws, entete, lignes):
        ws.append(entete)
        for c in ws[1]:
            c.font, c.fill = gras, fond
        for l in lignes:
            ws.append(l)
        for i, _ in enumerate(entete, 1):
            ws.column_dimensions[get_column_letter(i)].width = 22
        ws.freeze_panes = "A2"

    ordre = lambda l: (l["systeme"], float(l["sf"]) if l["sf"] != "test" else -1, l["requete"], l["index"])
    req = sorted(req, key=ordre)
    ws = wb.active
    ws.title = "Tableau de mesures"
    lignes_sujet = [[("Neo4j" if l["systeme"] == "neo4j" else "PostgreSQL"), l["sf"],
                     f"{l['requete']}, {'avec' if l['index'] == 'avec' else 'sans'} index",
                     f(l["premiere_ms"]), f(l["moyenne_ms"]), f(l["mediane_ms"])] for l in req]
    for l in charg:
        sys_ = "Neo4j" if l["tache"] == "load" else "PostgreSQL"
        lignes_sujet.append([sys_, l["sf"], f"Chargement ({l['tache']}, {l['methode']})", f(l["duree_ms"]), None, None])
    feuille(ws, ["Système", "SF", "Requête ou tâche", "1re exécution (ms)", "Moyenne de 5 (ms)", "Médiane de 5 (ms)"],
            lignes_sujet)

    colonnes = ["systeme", "sf", "requete", "index", "cache_froid", "premiere_ms", "moyenne_ms", "mediane_ms",
                "ecart_type_ms", "cv_pct", "min_ms", "max_ms", "serveur_mediane_ms", "nb_lignes",
                "cpu_moyen_pct", "cpu_max_pct", "memoire_max_mio", "executions_ms", "horodatage"]
    feuille(wb.create_sheet("Détail requêtes"), colonnes,
            [[f(l.get(c)) if c.endswith(("_ms", "_pct", "_mio", "lignes")) and c != "executions_ms" else l.get(c)
              for c in colonnes] for l in req])

    tous = lire_csv(cfg.RESULTATS_DIR / "temps_chargement.csv")
    feuille(wb.create_sheet("Chargement (toutes tâches)"), ["horodatage", "run_id", "sf", "methode", "tache", "duree_ms"],
            [[l["horodatage"], l["run_id"], l["sf"], l["methode"], l["tache"], f(l["duree_ms"])] for l in tous])

    # Comparaison avec l'article (affirmation 1). SF 3 est le bonus : colonnes remplies s'il a été mesuré.
    A = ARTICLE_CHARGEMENT_NEO4J
    rapport = lambda a, b: round(b / a, 2) if a and b else None
    nos = {(l["sf"], l["methode"]): f(l["duree_ms"]) for l in charg if l["tache"] == "load"}
    lignes_art = []
    for methode in ("bulk", "load_csv", "unwind"):
        a01, a1, a3 = (nos.get((s_, methode)) for s_ in ("0.1", "1", "3"))
        lignes_art.append([f"Chargement Neo4j ({methode})", A["0.1"], A["1"], A["3"], rapport(A["0.1"], A["1"]),
                           rapport(A["0.1"], A["3"]), a01, a1, a3, rapport(a01, a1), rapport(a01, a3)])
    med = {(l["sf"], l["requete"]): f(l["mediane_ms"]) for l in req if l["systeme"] == "neo4j" and l["index"] == "avec"}
    for q in sorted({k[1] for k in med}):
        a01, a1, a3 = (med.get((s_, q)) for s_ in ("0.1", "1", "3"))
        art01, art1 = ARTICLE_REQUETES_NEO4J.get(q, ("non comparable", "non comparable"))
        lignes_art.append([f"Requête {q} (médiane, avec index)", art01, art1, None,
                           None, None, a01, a1, a3, rapport(a01, a1), rapport(a01, a3)])
    feuille(wb.create_sheet("Comparaison article"),
            ["Mesure", "Article SF 0.1 (ms)", "Article SF 1 (ms)", "Article SF 3 (ms)", "Article ratio SF1/SF0.1",
             "Article ratio SF3/SF0.1", "Nous SF 0.1 (ms)", "Nous SF 1 (ms)", "Nous SF 3 (ms)",
             "Nous ratio SF1/SF0.1", "Nous ratio SF3/SF0.1"], lignes_art)

    sortie = cfg.RESULTATS_DIR / "tableau_mesures.xlsx"
    wb.save(sortie)
    with open(cfg.RESULTATS_DIR / "tableau_mesures.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["Système", "SF", "Requête ou tâche", "1re exécution (ms)", "Moyenne de 5 (ms)", "Médiane de 5 (ms)"])
        w.writerows(lignes_sujet)
    return sortie


def _style(ax, titre, xlabel):
    ax.set_title(titre, loc="left", fontsize=11, color=TEXTE, pad=10)
    ax.set_xlabel(xlabel, color=TEXTE2, fontsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRILLE)
    ax.tick_params(colors=TEXTE2, labelsize=8, length=0)
    ax.grid(axis="x", color=GRILLE, linewidth=0.8)
    ax.set_axisbelow(True)


def _barres_groupees(ax, categories, series, couleurs, log=True):
    """Barres horizontales groupées, fines, avec 2 px d'écart entre barres voisines."""
    import numpy as np

    n = len(series)
    h = 0.8 / n
    y = np.arange(len(categories))
    for i, ((nom, valeurs), c) in enumerate(zip(series.items(), couleurs)):
        v = [x if x is not None else float("nan") for x in valeurs]
        ax.barh(y + (i - (n - 1) / 2) * h, v, height=h * 0.9, color=c, label=nom, edgecolor="white", linewidth=1)
    ax.set_yticks(y, categories)
    ax.invert_yaxis()
    if log:
        ax.set_xscale("log")
    ax.legend(frameon=False, fontsize=8, loc="lower right")


def _facteurs(ens):
    """Facteurs d'échelle triés ; le jeu « test » n'apparaît que s'il n'y a rien d'autre (essais)."""
    vrais = sorted((s for s in ens if s != "test"), key=float)
    return vrais or sorted(ens)


def graphiques(req, charg):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dossier = cfg.RESULTATS_DIR / "graphiques"
    dossier.mkdir(parents=True, exist_ok=True)
    produits = []
    sfs = _facteurs({l["sf"] for l in req})
    # mises à jour (M1-M4) exclues : elles ne suivent pas le protocole cache froid / 5 exécutions
    neo = [l for l in req if l["systeme"] == "neo4j" and l["index"] == "avec" and not l["requete"].startswith("M")]

    # 1. Neo4j : médiane par requête et par facteur d'échelle (affirmation 1)
    if neo and sfs:
        qs = sorted({l["requete"] for l in neo})
        idx = {(l["sf"], l["requete"]): f(l["mediane_ms"]) for l in neo}
        fig, ax = plt.subplots(figsize=(8, 0.45 * len(qs) + 1.5), dpi=150)
        _barres_groupees(ax, qs, {f"SF {s}": [idx.get((s, q)) for q in qs] for s in sfs[:3]}, [BLEU, ORANGE, AQUA])
        _style(ax, "Neo4j — temps médian de 5 exécutions, avec index", "ms (échelle logarithmique)")
        fig.tight_layout()
        fig.savefig(dossier / "neo4j_requetes_par_sf.png")
        produits.append("neo4j_requetes_par_sf.png")
        plt.close(fig)

    # 2. Neo4j vs PostgreSQL sur les requêtes communes (affirmation 3)
    communes = ["R1", "R3", "R4", "S1_amis_communs"]
    for s in sfs:
        idx = {(l["systeme"], l["requete"]): f(l["mediane_ms"]) for l in req if l["sf"] == s and l["index"] == "avec"}
        if not any(("postgres", q) in idx for q in communes):
            continue
        fig, ax = plt.subplots(figsize=(8, 3.2), dpi=150)
        _barres_groupees(ax, communes, {"Neo4j": [idx.get(("neo4j", q)) for q in communes],
                                        "PostgreSQL": [idx.get(("postgres", q)) for q in communes]}, [BLEU, ORANGE])
        _style(ax, f"SF {s} — Neo4j et PostgreSQL, temps médian de 5 exécutions", "ms (échelle logarithmique)")
        fig.tight_layout()
        nom = f"neo4j_vs_postgres_sf{s}.png"
        fig.savefig(dossier / nom)
        produits.append(nom)
        plt.close(fig)

    # 3. 1re exécution, moyenne et médiane (affirmation 2), par SF
    for s in sfs:
        sel = sorted([l for l in neo if l["sf"] == s], key=lambda l: l["requete"])
        if not sel:
            continue
        qs = [l["requete"] for l in sel]
        fig, ax = plt.subplots(figsize=(8, 0.5 * len(qs) + 1.5), dpi=150)
        _barres_groupees(ax, qs, {"1re exécution (cache froid)": [f(l["premiere_ms"]) for l in sel],
                                  "Moyenne de 5": [f(l["moyenne_ms"]) for l in sel],
                                  "Médiane de 5": [f(l["mediane_ms"]) for l in sel]}, [BLEU, ORANGE, AQUA])
        _style(ax, f"Neo4j SF {s} — 1re exécution, moyenne et médiane", "ms (échelle logarithmique)")
        fig.tight_layout()
        nom = f"neo4j_froid_moyenne_mediane_sf{s}.png"
        fig.savefig(dossier / nom)
        produits.append(nom)
        plt.close(fig)

    # 4. Temps de chargement Neo4j par méthode et par SF, avec l'article
    ch = {(l["sf"], l["methode"]): f(l["duree_ms"]) for l in charg if l["tache"] == "load"}
    if ch:
        sfs_c = _facteurs({k[0] for k in ch})
        series = {"Article (Neo4j, nœuds)": [ARTICLE_CHARGEMENT_NEO4J.get(s) for s in sfs_c]}
        for m in ("bulk", "load_csv", "unwind"):
            if any((s, m) in ch for s in sfs_c):
                series[f"Nous — {m}"] = [ch.get((s, m)) for s in sfs_c]
        couleurs = ["#999999", BLEU, ORANGE, AQUA]
        fig, ax = plt.subplots(figsize=(8, 0.9 * len(sfs_c) * len(series) / 2 + 1.5), dpi=150)
        _barres_groupees(ax, [f"SF {s}" for s in sfs_c], series, couleurs[:len(series)])
        _style(ax, "Temps de chargement Neo4j (durée de la tâche load)", "ms (échelle logarithmique)")
        fig.tight_layout()
        fig.savefig(dossier / "chargement_neo4j.png")
        produits.append("chargement_neo4j.png")
        plt.close(fig)
    return produits


def main():
    req, charg = tableau_requetes(), tableau_chargement()
    print("Écrit :", ecrire_xlsx(req, charg))
    print("Graphiques :", graphiques(req, charg))


if __name__ == "__main__":
    main()
