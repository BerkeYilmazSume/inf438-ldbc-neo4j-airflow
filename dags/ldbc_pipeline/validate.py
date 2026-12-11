"""Étape validate : colonnes attendues, valeurs nulles, identifiants en double, dates invalides,
références orphelines. Les lignes rejetées vont dans data/rejets/sfX/<fichier>.csv avec leur motif.

Sortie : data/valide/sfX/<nom_logique>.csv (séparateur '|', mêmes en-têtes que LDBC ; pour post et
comment on ne garde que id|creationDate, seules colonnes utiles à la suite)."""
from __future__ import annotations

import csv
import logging
from collections import Counter
from datetime import datetime, timezone

from . import config as cfg
from .extract import fichiers_de, trouver_racine

log = logging.getLogger(__name__)

COLONNES = {
    "person": ["id", "firstName", "lastName", "gender", "birthday", "creationDate",
               "locationIP", "browserUsed", "language", "email"],
    "person_knows_person": ["Person.id", "Person.id", "creationDate"],
    "person_isLocatedIn_place": ["Person.id", "Place.id"],
    "place": ["id", "name", "url", "type"],
    "place_isPartOf_place": ["Place.id", "Place.id"],
    "post": None,       # on vérifie seulement la présence de id et creationDate
    "comment": None,
    "post_hasCreator_person": ["Post.id", "Person.id"],
    "comment_hasCreator_person": ["Comment.id", "Person.id"],
    "post_isLocatedIn_place": ["Post.id", "Place.id"],
    "comment_isLocatedIn_place": ["Comment.id", "Place.id"],
}

DATE_MIN = datetime(1900, 1, 1, tzinfo=timezone.utc)
DATE_MAX = datetime(2030, 1, 1, tzinfo=timezone.utc)


def lire_date(valeur: str) -> datetime | None:
    """LDBC LongDateFormatter = millisecondes depuis 1970 ; on accepte aussi le format texte ISO
    (StringDateFormatter) au cas où une autre variante de l'archive serait utilisée."""
    if valeur is None or valeur == "":
        return None
    try:
        if valeur.lstrip("-").isdigit():
            d = datetime.fromtimestamp(int(valeur) / 1000, tz=timezone.utc)
        else:
            v = valeur.replace("Z", "+00:00")
            d = datetime.fromisoformat(v)
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None
    return d if DATE_MIN <= d <= DATE_MAX else None


class Rejets:
    def __init__(self, dossier, nom, entete):
        self.chemin = dossier / f"{nom}.csv"
        self.f = None
        self.entete = entete
        self.motifs = Counter()

    def ajouter(self, ligne, motif):
        if self.f is None:
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            self.f = open(self.chemin, "w", newline="", encoding="utf-8")
            self.w = csv.writer(self.f, delimiter="|")
            self.w.writerow(list(self.entete) + ["motif_rejet"])
        self.w.writerow(list(ligne) + [motif])
        self.motifs[motif] += 1

    def fermer(self):
        if self.f:
            self.f.close()


def _parcourir(racine, nom, d, entete_attendu, verifier, colonnes_sortie=None):
    """Lit toutes les partitions du fichier, applique verifier(ligne, idx) -> motif|None,
    écrit les lignes valides et les rejets. Renvoie les statistiques."""
    chemins = fichiers_de(racine, nom)
    if not chemins:
        raise FileNotFoundError(f"Fichier LDBC manquant : {nom}")
    stats = {"lignes_lues": 0, "valides": 0, "rejetees": 0}
    sortie = d["valide"] / f"{nom}.csv"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    rejets = None
    with open(sortie, "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo, delimiter="|", quoting=csv.QUOTE_MINIMAL)
        entete_ecrit = False
        for chemin in chemins:
            with open(chemin, newline="", encoding="utf-8") as fi:
                r = csv.reader(fi, delimiter="|", quoting=csv.QUOTE_NONE)
                entete = next(r)
                if entete_attendu is not None and entete != entete_attendu:
                    raise ValueError(f"{chemin.name} : colonnes {entete} au lieu de {entete_attendu}")
                idx = {c: i for i, c in enumerate(entete)}  # dernier gagne pour les doublons de nom
                if colonnes_sortie:
                    manquantes = [c for c in colonnes_sortie if c not in idx]
                    if manquantes:
                        raise ValueError(f"{chemin.name} : colonnes manquantes {manquantes}")
                if rejets is None:
                    rejets = Rejets(d["rejets"], nom, entete)
                if not entete_ecrit:
                    w.writerow(colonnes_sortie or entete)
                    entete_ecrit = True
                for ligne in r:
                    stats["lignes_lues"] += 1
                    if len(ligne) != len(entete):
                        motif = f"nombre_de_colonnes_{len(ligne)}"
                    else:
                        motif = verifier(ligne, idx)
                    if motif:
                        rejets.ajouter(ligne, motif)
                        stats["rejetees"] += 1
                    else:
                        w.writerow([ligne[idx[c]] for c in colonnes_sortie] if colonnes_sortie else ligne)
                        stats["valides"] += 1
    if rejets:
        rejets.fermer()
        stats["motifs"] = dict(rejets.motifs)
    stats["fichier_valide"] = str(sortie)
    return stats


def executer(sf: str) -> dict:
    d = cfg.dossiers(sf)
    for k in ("valide", "rejets"):
        if d[k].exists():
            for p in d[k].glob("*.csv"):
                p.unlink()  # idempotence : on repart de zéro à chaque exécution
    racine = trouver_racine(d["extrait"])
    stats: dict = {}
    decouverte: dict = {}

    # --- place (lieux) ---
    places: dict[str, str] = {}

    def v_place(l, i):
        if not l[i["id"]] or not l[i["name"]] or not l[i["type"]]:
            return "valeur_nulle"
        if l[i["id"]] in places:
            return "id_en_double"
        places[l[i["id"]]] = l[i["type"]]
        return None

    stats["place"] = _parcourir(racine, "place", d, COLONNES["place"], v_place)

    partof: dict[str, str] = {}

    def v_partof(l, i):
        a, b = l[0], l[1]
        if not a or not b:
            return "valeur_nulle"
        if a not in places or b not in places:
            return "lieu_inconnu"
        if a in partof:
            return "lieu_parent_en_double"
        partof[a] = b
        return None

    stats["place_isPartOf_place"] = _parcourir(racine, "place_isPartOf_place", d, COLONNES["place_isPartOf_place"], v_partof)

    # --- person ---
    personnes: set[str] = set()
    naissances = []

    def v_person(l, i):
        for c in ("id", "firstName", "lastName", "birthday", "creationDate"):
            if l[i[c]] == "":
                return f"valeur_nulle_{c}"
        if l[i["id"]] in personnes:
            return "id_en_double"
        nais, crea = lire_date(l[i["birthday"]]), lire_date(l[i["creationDate"]])
        if nais is None:
            return "date_naissance_invalide"
        if crea is None:
            return "date_creation_invalide"
        if nais > crea:
            return "naissance_apres_inscription"
        personnes.add(l[i["id"]])
        naissances.append(nais)
        return None

    stats["person"] = _parcourir(racine, "person", d, COLONNES["person"], v_person)

    # --- person_isLocatedIn_place ---
    localisees: set[str] = set()

    def v_loc(l, i):
        p, v = l[0], l[1]
        if not p or not v:
            return "valeur_nulle"
        if p not in personnes:
            return "personne_inconnue"
        if places.get(v) != "city":
            return "lieu_pas_une_ville"
        if p in localisees:
            return "personne_deja_localisee"
        localisees.add(p)
        return None

    stats["person_isLocatedIn_place"] = _parcourir(racine, "person_isLocatedIn_place", d, COLONNES["person_isLocatedIn_place"], v_loc)

    # --- person_knows_person ---
    paires: set[tuple[str, str]] = set()
    dates_knows = []

    def v_knows(l, i):
        a, b, c = l[0], l[1], l[2]
        if not a or not b or not c:
            return "valeur_nulle"
        if a not in personnes or b not in personnes:
            return "personne_inconnue"
        if a == b:
            return "boucle_sur_soi"
        cle = (a, b) if int(a) < int(b) else (b, a)
        if cle in paires:
            return "amitie_en_double"
        dt = lire_date(c)
        if dt is None:
            return "date_invalide"
        paires.add(cle)
        dates_knows.append(dt)
        return None

    stats["person_knows_person"] = _parcourir(racine, "person_knows_person", d, COLONNES["person_knows_person"], v_knows)

    # --- messages : post / comment (id + date seulement) ---
    messages: dict[str, set[str]] = {"post": set(), "comment": set()}
    bornes = {"min": None, "max": None}

    def fabrique_v_message(genre):
        ids = messages[genre]

        def v(l, i):
            mid, c = l[i["id"]], l[i["creationDate"]]
            if not mid:
                return "valeur_nulle_id"
            if mid in ids:
                return "id_en_double"
            dt = lire_date(c)
            if dt is None:
                return "date_invalide"
            ids.add(mid)
            if bornes["min"] is None or dt < bornes["min"]:
                bornes["min"] = dt
            if bornes["max"] is None or dt > bornes["max"]:
                bornes["max"] = dt
            return None
        return v

    for genre in ("post", "comment"):
        stats[genre] = _parcourir(racine, genre, d, None, fabrique_v_message(genre), colonnes_sortie=["id", "creationDate"])

    # --- créateurs et lieux des messages ---
    for genre in ("post", "comment"):
        ids = messages[genre]
        vus_createur: set[str] = set()

        def v_createur(l, i, ids=ids, vus=vus_createur):
            m, p = l[0], l[1]
            if not m or not p:
                return "valeur_nulle"
            if m not in ids:
                return "message_inconnu"
            if p not in personnes:
                return "personne_inconnue"
            if m in vus:
                return "createur_en_double"
            vus.add(m)
            return None

        stats[f"{genre}_hasCreator_person"] = _parcourir(
            racine, f"{genre}_hasCreator_person", d, COLONNES[f"{genre}_hasCreator_person"], v_createur)

        vus_lieu: set[str] = set()

        def v_lieu(l, i, ids=ids, vus=vus_lieu):
            m, pl = l[0], l[1]
            if not m or not pl:
                return "valeur_nulle"
            if m not in ids:
                return "message_inconnu"
            if pl not in places:
                return "lieu_inconnu"
            if m in vus:
                return "lieu_en_double"
            vus.add(m)
            return None

        stats[f"{genre}_isLocatedIn_place"] = _parcourir(
            racine, f"{genre}_isLocatedIn_place", d, COLONNES[f"{genre}_isLocatedIn_place"], v_lieu)

    # --- découverte des données (étape B) ---
    decouverte["nb_personnes"] = len(personnes)
    decouverte["nb_amities_knows"] = len(paires)
    decouverte["naissance_min"] = min(naissances).date().isoformat() if naissances else None
    decouverte["naissance_max"] = max(naissances).date().isoformat() if naissances else None
    decouverte["activite_debut"] = bornes["min"].isoformat() if bornes["min"] else None
    decouverte["activite_fin"] = bornes["max"].isoformat() if bornes["max"] else None
    decouverte["amities_debut"] = min(dates_knows).isoformat() if dates_knows else None
    decouverte["amities_fin"] = max(dates_knows).isoformat() if dates_knows else None
    decouverte["nb_posts"] = len(messages["post"])
    decouverte["nb_comments"] = len(messages["comment"])
    decouverte["nb_messages"] = len(messages["post"]) + len(messages["comment"])
    decouverte["types_de_lieux"] = dict(Counter(places.values()))
    decouverte["format_dates"] = "millisecondes depuis 1970-01-01 UTC (LongDateFormatter)"

    total_rejets = sum(s["rejetees"] for s in stats.values())
    resultat = {"sf": sf, "fichiers": stats, "decouverte": decouverte, "total_rejets": total_rejets}
    cfg.ecrire_json(d["valide"] / "validation.json", resultat)
    log.info("Validation : %d lignes rejetées au total", total_rejets)
    return {"sf": sf, "decouverte": decouverte, "total_rejets": total_rejets,
            "rejets_par_fichier": {k: v["rejetees"] for k, v in stats.items()}}
