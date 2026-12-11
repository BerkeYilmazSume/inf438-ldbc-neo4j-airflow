"""Étape extract : récupération de l'archive LDBC SNB, décompression, inventaire et comptage des lignes."""
from __future__ import annotations

import logging
import re
import shutil
import tarfile
import urllib.request
from pathlib import Path

from . import config as cfg

log = logging.getLogger(__name__)


def _telecharger(url: str, cible: Path) -> None:
    part = cible.with_suffix(cible.suffix + ".part")
    log.info("Téléchargement de %s", url)
    with urllib.request.urlopen(url, timeout=120) as rep:
        type_contenu = rep.headers.get("Content-Type", "")
        if rep.status == 202 or "json" in type_contenu:
            # Fichier sur bande : le dépôt lance la récupération et répond 202 + JSON
            raise RuntimeError(
                f"{url} : archive en cours de récupération depuis la bande par le dépôt SURF "
                f"({rep.read(500).decode('utf-8', 'replace')}). Relancez la tâche dans quelques heures, "
                f"ou téléchargez l'archive à la main (voir README) et placez-la dans data/raw/{cible.name}."
            )
        if "html" in type_contenu:
            raise RuntimeError(
                f"{url} renvoie une page HTML et non l'archive (le dépôt SURF met parfois les fichiers "
                "en attente de « staging »). Téléchargez l'archive à la main (voir README) "
                f"et placez-la dans data/raw/{cible.name}."
            )
        with open(part, "wb") as f:
            shutil.copyfileobj(rep, f, length=8 * 1024 * 1024)
    part.replace(cible)


def _decompresser(archive: Path, dest: Path) -> None:
    import zstandard

    dest.mkdir(parents=True, exist_ok=True)
    log.info("Décompression de %s vers %s", archive, dest)
    with open(archive, "rb") as fh:
        lecteur = zstandard.ZstdDecompressor(max_window_size=2**31).stream_reader(fh)
        with tarfile.open(fileobj=lecteur, mode="r|") as tar:
            tar.extractall(dest, filter="data")


def trouver_racine(dossier: Path) -> Path:
    """Dossier qui contient dynamic/ et static/ (la profondeur dépend de l'archive)."""
    for p in sorted(dossier.rglob("person_0_0.csv")):
        if p.parent.name == "dynamic":
            return p.parent.parent
    raise FileNotFoundError(f"Aucun dynamic/person_0_0.csv sous {dossier}")


def fichiers_de(racine: Path, nom_logique: str) -> list[Path]:
    """Toutes les partitions d'un fichier logique (person_0_0.csv, person_1_0.csv, ...)."""
    sous, prefixe = cfg.FICHIERS_LDBC[nom_logique]
    motif = re.compile(rf"^{re.escape(prefixe)}_\d+_\d+\.csv$")
    return sorted(p for p in (racine / sous).iterdir() if motif.match(p.name))


def _compter_lignes(p: Path) -> int:
    n = 0
    with open(p, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 24), b""):
            n += bloc.count(b"\n")
    return n


def executer(sf: str) -> dict:
    d = cfg.dossiers(sf)
    resultat: dict = {"sf": sf, "durees_ms": {}}

    with cfg.chrono(resultat["durees_ms"], "recuperation"):
        if sf == "test":
            source = cfg.PROJET_DIR / "data_test" / "ldbc_test"
            if d["extrait"].exists():
                shutil.rmtree(d["extrait"])
            shutil.copytree(source, d["extrait"] / "ldbc_test")
            resultat["source"] = str(source)
        else:
            d["raw"].mkdir(parents=True, exist_ok=True)
            archive = d["raw"] / cfg.nom_archive(sf)
            if not archive.exists():
                _telecharger(f"{cfg.LDBC_BASE_URL.rstrip('/')}/{archive.name}/content", archive)
            else:
                log.info("Archive déjà présente : %s (pas de nouveau téléchargement)", archive)
            resultat["source"] = str(archive)
            resultat["taille_archive_octets"] = archive.stat().st_size

    with cfg.chrono(resultat["durees_ms"], "decompression"):
        if sf != "test":
            marqueur = d["extrait"] / ".extraction_ok"
            signature = str(archive.stat().st_size)
            if marqueur.exists() and marqueur.read_text() == signature:
                log.info("Archive déjà décompressée (idempotence) : %s", d["extrait"])
            else:
                if d["extrait"].exists():
                    shutil.rmtree(d["extrait"])
                _decompresser(archive, d["extrait"])
                marqueur.write_text(signature)

    racine = trouver_racine(d["extrait"])
    resultat["racine"] = str(racine)

    # Inventaire de tous les fichiers (étape B du sujet : nombre, taille, format)
    with cfg.chrono(resultat["durees_ms"], "comptage"):
        inventaire = []
        for p in sorted(list((racine / "dynamic").glob("*.csv")) + list((racine / "static").glob("*.csv"))):
            with open(p, encoding="utf-8") as f:
                entete = f.readline().rstrip("\n")
            inventaire.append({
                "fichier": f"{p.parent.name}/{p.name}",
                "taille_octets": p.stat().st_size,
                "lignes_donnees": max(_compter_lignes(p) - 1, 0),
                "separateur": "|" if "|" in entete else ",",
                "entete": entete,
            })
    resultat["inventaire"] = inventaire
    resultat["nb_fichiers"] = len(inventaire)
    resultat["taille_totale_octets"] = sum(i["taille_octets"] for i in inventaire)
    cfg.ecrire_json(d["extrait"] / "inventaire.json", resultat)
    log.info("%d fichiers, %.1f Mo", len(inventaire), resultat["taille_totale_octets"] / 1e6)
    return {k: v for k, v in resultat.items() if k != "inventaire"}
