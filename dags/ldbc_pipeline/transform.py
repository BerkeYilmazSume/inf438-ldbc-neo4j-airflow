"""Étape transform : âge et tranche d'âge, dérivation et dédoublonnage de VISITED, fichiers CSV
pour Neo4j (LOAD CSV / UNWIND / neo4j-admin import) et pour PostgreSQL, paramètres des requêtes."""
from __future__ import annotations

import csv
import logging
import statistics
from collections import Counter, deque
from datetime import date

from . import config as cfg
from .validate import lire_date

log = logging.getLogger(__name__)


def _lire(d, nom):
    with open(d["valide"] / f"{nom}.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="|", quoting=csv.QUOTE_NONE)
        entete = next(r)
        for ligne in r:
            yield dict(zip(entete, ligne)) if len(set(entete)) == len(entete) else ligne


def age_a(naissance: date, reference: date) -> int:
    return reference.year - naissance.year - ((reference.month, reference.day) < (naissance.month, naissance.day))


def tranche_sujet(age: int) -> str:
    for nom, lo, hi in cfg.TRANCHES_SUJET:
        if lo <= age <= hi:
            return nom
    return "<18"


def tranches_adaptees(ages: list[int]) -> list[tuple[str, int, int]]:
    """Quatre tranches de même effectif (quartiles) : utilisées seulement si des tranches du sujet sont vides.
    CHOIX À JUSTIFIER DANS LE RAPPORT (le sujet demande d'adapter les tranches si nécessaire)."""
    q1, q2, q3 = statistics.quantiles(ages, n=4, method="inclusive")
    q1, q2, q3 = int(q1), int(q2), int(q3)
    lo, hi = min(ages), max(ages)
    bornes = [(lo, q1), (q1 + 1, q2), (q2 + 1, q3), (q3 + 1, hi)]
    return [(f"{a}-{b}", a, b) for a, b in bornes if a <= b]


def _ecrire(chemin, entete, lignes, delim=","):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=delim, quoting=csv.QUOTE_MINIMAL)
        w.writerow(entete)
        for l in lignes:
            w.writerow(l)
            n += 1
    return n


def _iso_dt(v: str) -> str:
    return lire_date(v).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _bfs(voisins: dict[int, list[int]], depart: int, max_prof: int = 6) -> dict[int, int]:
    dist = {depart: 0}
    file = deque([depart])
    while file:
        u = file.popleft()
        if dist[u] >= max_prof:
            continue
        for v in voisins.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                file.append(v)
    return dist


def executer(sf: str) -> dict:
    d = cfg.dossiers(sf)
    validation = cfg.lire_json(d["valide"] / "validation.json")
    dec = validation["decouverte"]
    stats: dict = {}

    # Date de référence pour l'âge : fin de l'activité du réseau (et non aujourd'hui, cf. étape B)
    fins = [lire_date(x) for x in (dec["activite_fin"], dec["amities_fin"]) if x]
    fins = [x for x in fins if x]
    reference = max(fins).date()
    stats["date_reference_age"] = reference.isoformat()

    # --- lieux ---
    places, parent = {}, {}
    for l in _lire(d, "place"):
        places[l["id"]] = (l["name"], l["type"])
    with open(d["valide"] / "place_isPartOf_place.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="|")
        next(r)
        for a, b in r:
            parent[a] = b

    def pays_de(place_id: str) -> str | None:
        """Pays d'un lieu : lui-même si c'est un pays, sinon on remonte isPartOf (ville -> pays)."""
        p = place_id
        for _ in range(3):
            if p is None or p not in places:
                return None
            if places[p][1] == "country":
                return p
            p = parent.get(p)
        return None

    # --- personnes ---
    ville_de = {}
    with open(d["valide"] / "person_isLocatedIn_place.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="|")
        next(r)
        for p, v in r:
            ville_de[p] = v

    personnes = []
    for l in _lire(d, "person"):
        nais = lire_date(l["birthday"]).date()
        age = age_a(nais, reference)
        personnes.append({
            "id": l["id"], "firstName": l["firstName"], "lastName": l["lastName"], "gender": l["gender"],
            "birthday": nais.isoformat(), "creationDate": _iso_dt(l["creationDate"]),
            "locationIP": l["locationIP"], "browserUsed": l["browserUsed"],
            "languages": l["language"], "emails": l["email"],
            "age": age, "trancheAge": tranche_sujet(age), "cityId": ville_de.get(l["id"], ""),
        })

    ages = [p["age"] for p in personnes]
    repartition = Counter(p["trancheAge"] for p in personnes)
    vides = [n for n, _, _ in cfg.TRANCHES_SUJET if repartition.get(n, 0) == 0]
    adaptees = tranches_adaptees(ages) if vides else [(n, lo, hi) for n, lo, hi in cfg.TRANCHES_SUJET]
    for p in personnes:
        p["trancheAgeAdaptee"] = next((n for n, lo, hi in adaptees if lo <= p["age"] <= hi), "<18")
    stats["ages"] = {"min": min(ages), "max": max(ages), "moyenne": round(statistics.mean(ages), 1),
                     "mediane": statistics.median(ages)}
    stats["repartition_tranches_sujet"] = {n: repartition.get(n, 0) for n, _, _ in cfg.TRANCHES_SUJET} | (
        {"<18": repartition["<18"]} if repartition.get("<18") else {})
    stats["tranches_sujet_vides"] = vides
    stats["tranches_adaptees"] = [n for n, _, _ in adaptees]
    stats["repartition_tranches_adaptees"] = dict(Counter(p["trancheAgeAdaptee"] for p in personnes))
    if vides:
        log.warning("Tranches d'âge vides avec les bornes du sujet : %s -> tranches adaptées %s",
                    vides, stats["tranches_adaptees"])

    # --- amitiés (une seule ligne par paire, person1Id < person2Id) ---
    knows = []
    voisins: dict[int, list[int]] = {}
    with open(d["valide"] / "person_knows_person.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f, delimiter="|")
        next(r)
        for a, b, c in r:
            ia, ib = int(a), int(b)
            if ia > ib:
                ia, ib = ib, ia
            knows.append((ia, ib, _iso_dt(c)))
            voisins.setdefault(ia, []).append(ib)
            voisins.setdefault(ib, []).append(ia)
    knows.sort()

    # --- VISITED : (personne, pays) dérivé des messages localisés, une fois par couple ---
    visites: Counter = Counter()
    sans_pays = 0
    for genre in ("post", "comment"):
        createur = {}
        with open(d["valide"] / f"{genre}_hasCreator_person.csv", newline="", encoding="utf-8") as f:
            r = csv.reader(f, delimiter="|")
            next(r)
            for m, p in r:
                createur[m] = p
        with open(d["valide"] / f"{genre}_isLocatedIn_place.csv", newline="", encoding="utf-8") as f:
            r = csv.reader(f, delimiter="|")
            next(r)
            for m, pl in r:
                p = createur.get(m)
                c = pays_de(pl)
                if p is None or c is None:
                    sans_pays += 1
                    continue
                visites[(int(p), int(c))] += 1
        del createur
    stats["messages_sans_createur_ou_pays"] = sans_pays
    stats["messages_utilises_pour_visited"] = sum(visites.values())

    # --- écriture des CSV (format commun : LOAD CSV, UNWIND, PostgreSQL COPY) ---
    villes = sorted((int(i), n) for i, (n, t) in places.items() if t == "city")
    pays = sorted((int(i), n) for i, (n, t) in places.items() if t == "country")
    pays_ville = {v: pays_de(str(v)) for v, _ in villes}
    personnes.sort(key=lambda p: int(p["id"]))
    colonnes_p = ["id", "firstName", "lastName", "gender", "birthday", "creationDate", "locationIP",
                  "browserUsed", "languages", "emails", "age", "trancheAge", "trancheAgeAdaptee", "cityId"]
    lignes_p = [[p[c] for c in colonnes_p] for p in personnes]
    lignes_vis = sorted((p, c, n) for (p, c), n in visites.items())
    lignes_loc = [(p["id"], p["cityId"]) for p in personnes if p["cityId"]]

    csvd, adm = d["csv"], d["admin"]
    comptes = {
        "Person": _ecrire(csvd / "personnes.csv", colonnes_p, lignes_p),
        "City": _ecrire(csvd / "villes.csv", ["id", "name", "countryId"], [(i, n, pays_ville[i] or "") for i, n in villes]),
        "Country": _ecrire(csvd / "pays.csv", ["id", "name"], pays),
        "KNOWS": _ecrire(csvd / "knows.csv", ["person1Id", "person2Id", "creationDate"], knows),
        "IS_LOCATED_IN": _ecrire(csvd / "is_located_in.csv", ["personId", "cityId"], lignes_loc),
        "VISITED": _ecrire(csvd / "visited.csv", ["personId", "countryId", "nbMessages"], lignes_vis),
    }

    # --- fichiers pour neo4j-admin database import (en-têtes typés) ---
    _ecrire(adm / "personnes.csv",
            ["id:ID(Person)", "firstName", "lastName", "gender", "birthday:date", "creationDate:datetime",
             "locationIP", "browserUsed", "languages:string[]", "emails:string[]", "age:int", "trancheAge",
             "trancheAgeAdaptee", ":LABEL"],
            ([*l[:13], "Person"] for l in lignes_p))
    _ecrire(adm / "villes.csv", ["id:ID(City)", "name", "countryId:long", ":LABEL"],
            ((i, n, pays_ville[i] or "", "City") for i, n in villes))
    _ecrire(adm / "pays.csv", ["id:ID(Country)", "name", ":LABEL"], ((i, n, "Country") for i, n in pays))
    _ecrire(adm / "knows.csv", [":START_ID(Person)", ":END_ID(Person)", "creationDate:datetime", ":TYPE"],
            ((a, b, c, "KNOWS") for a, b, c in knows))
    _ecrire(adm / "is_located_in.csv", [":START_ID(Person)", ":END_ID(City)", ":TYPE"],
            ((p, c, "IS_LOCATED_IN") for p, c in lignes_loc))
    _ecrire(adm / "visited.csv", [":START_ID(Person)", ":END_ID(Country)", "nbMessages:int", ":TYPE"],
            ((p, c, n, "VISITED") for p, c, n in lignes_vis))

    # --- paramètres des requêtes (CHOIX DU GROUPE, déterministes, voir README) ---
    params = choisir_parametres(personnes, voisins, visites, pays)
    cfg.ecrire_json(d["transforme"] / "params.json", params)

    # --- échantillon des données transformées (livrable 3) ---
    ech = cfg.RESULTATS_DIR / "echantillon" / cfg.etiquette(sf)
    ech.mkdir(parents=True, exist_ok=True)
    for f in csvd.glob("*.csv"):
        with open(f, encoding="utf-8") as fi, open(ech / f.name, "w", encoding="utf-8") as fo:
            for i, ligne in enumerate(fi):
                if i > 50:
                    break
                fo.write(ligne)

    manifeste = {"sf": sf, "comptes": comptes, "statistiques": stats, "params": params}
    cfg.ecrire_json(d["transforme"] / "manifeste.json", manifeste)
    log.info("Transform : %s", comptes)
    return manifeste


def choisir_parametres(personnes, voisins, visites, pays) -> dict:
    """X : personne de degré médian (la plus petite id à égalité) ;
    Y : personne à distance 3 de X (pour R3 / IC13, chemin de 4 étapes au plus) ;
    Z : ami d'ami de X avec le plus d'amis communs (pour la requête « amis communs ») ;
    A : pays le plus visité par les amis de X (pour R2)."""
    ids = [int(p["id"]) for p in personnes]
    deg = {i: len(voisins.get(i, ())) for i in ids}
    tries = sorted((d, i) for i, d in deg.items() if d > 0)
    x = tries[len(tries) // 2][1]
    dist = _bfs(voisins, x)
    a_dist = lambda k: sorted(i for i, dd in dist.items() if dd == k)
    y_candidats = a_dist(3) or a_dist(4) or a_dist(2)
    y = y_candidats[0] if y_candidats else None
    amis_x = set(voisins.get(x, ()))
    z, best = None, -1
    for cand in a_dist(2):
        n = len(amis_x & set(voisins.get(cand, ())))
        if n > best:
            z, best = cand, n
    compte_pays = Counter()
    for (p, c), n in visites.items():
        if p in amis_x:
            compte_pays[c] += 1
    noms_pays = dict(pays)
    pays_a = min(compte_pays.items(), key=lambda kv: (-kv[1], kv[0]))[0] if compte_pays else pays[0][0]
    prenom = next((p["firstName"] for p in personnes if int(p["id"]) == y), personnes[0]["firstName"])
    ville = next((p["cityId"] for p in personnes if int(p["id"]) == x), "")
    return {
        "personX": x, "degreX": deg[x], "personY": y, "distanceXY": dist.get(y), "personZ": z,
        "amisCommunsXZ": best, "paysA": pays_a, "nomPaysA": noms_pays.get(pays_a),
        "prenom": prenom, "villeX": int(ville) if ville else None,
        "nouvellePersonne": max(ids) + 1_000_000,
    }
