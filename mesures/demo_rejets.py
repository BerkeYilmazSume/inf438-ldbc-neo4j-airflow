"""Démonstration de l'étape validate sur des lignes volontairement erronées.

Les archives LDBC sont générées de façon cohérente : sur SF 0.1 et SF 1, validate ne rejette aucune ligne.
Pour montrer que les contrôles fonctionnent, ce script copie le mini jeu de test (data_test/ldbc_test)
dans un dossier temporaire, y ajoute une ligne fautive par règle, lance validate dessus et compare le
motif obtenu au motif attendu. Rien n'est écrit dans data/ (le DAG et les mesures ne sont pas touchés).

  docker compose run --rm airflow-cli python /opt/airflow/projet/mesures/demo_rejets.py
Écrit resultats/demo_rejets.md et copie les fichiers de rejets dans resultats/demo_rejets/."""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

from commun import cfg
from ldbc_pipeline import validate

SOURCE = cfg.PROJET_DIR / "data_test" / "ldbc_test"

# (fichier, ligne ajoutée, motif attendu, explication)
P1, P2 = "8796093022220", "4398046511192"          # personnes existantes du jeu de test
VILLE, PAYS = "111", "0"                            # une ville et un pays existants
MS = "1284620040602"                                # une date valide (ms depuis 1970)
ERREURS = [
    ("dynamic/person_0_0.csv", f"|Ada|Nulle|female|558921600000|{MS}|1.1.1.1|Chrome|en|a@b.c",
     "valeur_nulle_id", "personne sans identifiant"),
    ("dynamic/person_0_0.csv", f"{P1}|Jose|Bis|female|558921600000|{MS}|1.1.1.1|Chrome|en|a@b.c",
     "id_en_double", "identifiant de personne déjà présent"),
    ("dynamic/person_0_0.csv", f"900000000001|Date|Fausse|male|pas-une-date|{MS}|1.1.1.1|Chrome|en|a@b.c",
     "date_naissance_invalide", "date de naissance illisible"),
    ("dynamic/person_0_0.csv", f"900000000002|Futur|Ne|male|1735689600000|{MS}|1.1.1.1|Chrome|en|a@b.c",
     "naissance_apres_inscription", "naissance (2025) après l'inscription (2010)"),
    ("dynamic/person_0_0.csv", "900000000003|Trop|Court|male",
     "nombre_de_colonnes_4", "ligne tronquée (4 colonnes au lieu de 10)"),
    ("dynamic/person_isLocatedIn_place_0_0.csv", f"{P1}|{PAYS}",
     "lieu_pas_une_ville", "personne située dans un pays au lieu d'une ville"),
    ("dynamic/person_knows_person_0_0.csv", f"{P1}|999999999999|{MS}",
     "personne_inconnue", "amitié vers une personne inexistante (référence orpheline)"),
    ("dynamic/person_knows_person_0_0.csv", f"{P1}|{P1}|{MS}",
     "boucle_sur_soi", "amitié d'une personne avec elle-même"),
    ("dynamic/person_knows_person_0_0.csv", f"{P2}|{P1}|{MS}",
     "amitie_en_double", "même amitié dans l'autre sens (A-B puis B-A)"),
    ("dynamic/person_knows_person_0_0.csv", f"{P2}|8796093022357|",
     "valeur_nulle", "amitié sans date"),
    ("dynamic/post_0_0.csv", f"900000000010|||1.1.1.1|Chrome|en|texte|5",
     "date_invalide", "message sans date de création"),
    ("dynamic/post_hasCreator_person_0_0.csv", f"123456789|{P1}",
     "message_inconnu", "créateur d'un message inexistant"),
    ("dynamic/post_isLocatedIn_place_0_0.csv", "343597383680|99999",
     "lieu_inconnu", "message situé dans un lieu inexistant"),
]


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="demo_rejets_"))
    try:
        cfg.DATA_DIR = tmp  # cfg.dossiers() lit DATA_DIR à chaque appel : tout reste dans tmp
        d = cfg.dossiers("test")
        racine = d["extrait"] / "ldbc_test"
        shutil.copytree(SOURCE, racine)

        # amitié valide supplémentaire pour que « en double, autre sens » ait un original à doubler
        ajouts: dict[str, list[str]] = {}
        knows = (racine / "dynamic/person_knows_person_0_0.csv").read_text(encoding="utf-8")
        if f"\n{P1}|{P2}|" not in knows and f"\n{P2}|{P1}|" not in knows:
            ajouts.setdefault("dynamic/person_knows_person_0_0.csv", []).append(f"{P1}|{P2}|{MS}")
        for fichier, ligne, _, _ in ERREURS:
            ajouts.setdefault(fichier, []).append(ligne)
        for fichier, lignes in ajouts.items():
            p = racine / fichier
            texte = p.read_text(encoding="utf-8")
            if not texte.endswith("\n"):
                texte += "\n"
            p.write_text(texte + "\n".join(lignes) + "\n", encoding="utf-8")

        res = validate.executer("test")

        # motifs obtenus, lus dans les fichiers de rejets
        obtenus: dict[tuple[str, str], str] = {}
        for f in sorted(d["rejets"].glob("*.csv")):
            lignes = f.read_text(encoding="utf-8").splitlines()[1:]
            for l in lignes:
                contenu, motif = l.rsplit("|", 1)
                obtenus[(f.stem, contenu)] = motif

        sortie = cfg.RESULTATS_DIR / "demo_rejets"
        if sortie.exists():
            shutil.rmtree(sortie)
        shutil.copytree(d["rejets"], sortie)

        md = ["# Démonstration de l'étape validate (lignes volontairement erronées)", "",
              "Jeu de test LDBC (`data_test/ldbc_test`) copié dans un dossier temporaire, plus une ligne fautive "
              "par règle. Fichiers de rejets produits : `resultats/demo_rejets/`.", "",
              "| Fichier | Erreur introduite | Motif attendu | Motif obtenu | OK |", "|---|---|---|---|---|"]
        ok_total = True
        for fichier, ligne, attendu, explication in ERREURS:
            nom = Path(fichier).name.rsplit("_0_0", 1)[0]
            obtenu = obtenus.get((nom, ligne), "— (non rejetée)")
            ok = obtenu == attendu
            ok_total &= ok
            md.append(f"| {nom} | {explication} | `{attendu}` | `{obtenu}` | {'oui' if ok else 'NON'} |")
        inattendus = len(obtenus) - sum(1 for f, l, _, _ in ERREURS
                                        if (Path(f).name.rsplit('_0_0', 1)[0], l) in obtenus)
        md += ["", f"Total rejeté par validate : {res['total_rejets']} ligne(s) "
               f"({len(ERREURS)} erreurs introduites, {inattendus} rejet(s) inattendu(s)).",
               "", "Rejets par fichier : " + ", ".join(f"{k} = {v}" for k, v in res["rejets_par_fichier"].items() if v)]
        ok_total &= inattendus == 0 and res["total_rejets"] == len(ERREURS)
        md += ["", "Résultat : " + ("toutes les erreurs sont détectées avec le bon motif, et rien d'autre."
                                    if ok_total else "ÉCART entre attendu et obtenu, voir le tableau.")]
        (cfg.RESULTATS_DIR / "demo_rejets.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("\n".join(md))
        return 0 if ok_total else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
