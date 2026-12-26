"""Acces aux donnees reelles du projet : MongoDB, Redis, trajets nettoyes, modeles, positions officielles."""
import json
import socket
import threading
import time
from urllib.parse import urlsplit

import joblib
import pandas as pd
import streamlit as st
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from coeur.chemins import F_ARRETS, F_IA, F_MODELES, F_RESEAU, F_TEST, F_TRAJETS, config
from commun import acces

MODELES = {"foret_aleatoire": "Forêt aléatoire", "gradient_boosting": "Gradient boosting", "reference": "Référence"}
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
H0, H1 = config.HEURES_CLASSEES
MIN, PERIODE, SEUIL = config.MIN_TRAJETS, config.PERIODE, config.SEUIL_RETARD_MIN


# Les tables sont partagees entre les sessions (cache_resource) : les pages les filtrent sans jamais les modifier.


class DonneesAbsentes(Exception):
    """Un fichier prepare manque : il faut lancer les scripts de preparation."""


def _lire(chemin, lecteur):
    if not chemin.exists():
        raise DonneesAbsentes(chemin.name)
    return lecteur(chemin)


@st.cache_resource(show_spinner="Chargement des trajets…")
def trajets():
    return _lire(F_TRAJETS, pd.read_parquet)


@st.cache_resource(show_spinner="Chargement des arrêts…")
def arrets():
    return _lire(F_ARRETS, pd.read_parquet)


@st.cache_resource(show_spinner="Chargement du réseau…")
def reseau():
    return _lire(F_RESEAU, lambda f: json.loads(f.read_text(encoding="utf-8")))


@st.cache_resource(show_spinner="Chargement des résultats des modèles…")
def ia():
    return _lire(F_IA, lambda f: json.loads(f.read_text(encoding="utf-8"))), _lire(F_TEST, pd.read_parquet)


@st.cache_resource(show_spinner="Chargement des deux modèles…")
def modeles():
    return _lire(F_MODELES, joblib.load)


EXPORT = "export MongoDB"


@st.cache_data(show_spinner=False)
def _jsonl(nom):
    return [json.loads(l) for l in _lire(config.RESULTATS / nom, lambda f: f.read_text(encoding="utf-8")).splitlines() if l.strip()]


@st.cache_data(ttl=60, show_spinner="Lecture de MongoDB…")
def _mongo(collection):
    return list(acces.base()[collection].find())


def _ouvert(hote, port):
    try:
        socket.create_connection((hote, port), timeout=1).close(); return True
    except OSError:
        return False


@st.cache_data(ttl=20, show_spinner=False)
def mongo_joignable():
    """Essai rapide : sans base en ligne, l'application ne doit pas attendre le delai de pymongo."""
    u = urlsplit(config.MONGO_URI)
    if u.scheme == "mongodb" and "," not in u.netloc and not _ouvert(u.hostname, u.port or 27017): return False
    try: acces.base().command("ping"); return True
    except PyMongoError: return False


def documents(collection):
    """Documents MongoDB ; si la base est arretee, l'export du projet qui a servi a la remplir."""
    try:
        if mongo_joignable(): return _mongo(collection), "MongoDB"
    except PyMongoError: pass
    return _jsonl(f"{collection}.jsonl"), EXPORT


def creneaux():
    docs, source = documents("creneaux")
    return pd.DataFrame(docs), source


def mesures():
    docs, source = documents("modeles")
    return {m.get("_id", m.get("modele")): m for m in docs}, source


@st.cache_data(ttl=20, show_spinner=False)
def redis_joignable():
    """Essai d'une seconde au plus : sans lui, le client Redis insiste une quinzaine de secondes."""
    return _ouvert(config.REDIS_HOTE, config.REDIS_PORT)


def _par_cache(ligne):
    if acces.cache is None: return acces.lire_mongodb(ligne), "MongoDB"
    if redis_joignable():
        try: return acces.creneaux_ligne(ligne)
        except RedisError: pass
    return acces.lire_mongodb(ligne), "MongoDB (Redis indisponible)"


def creneaux_ligne(ligne):
    """Lecture par le cache Redis existant (cache-aside), avec la duree mesuree."""
    debut = time.perf_counter()
    try:
        if not mongo_joignable(): raise PyMongoError("MongoDB injoignable")
        docs, source = _par_cache(ligne)
    except PyMongoError:
        docs, source = sorted((d for d in _jsonl("creneaux.jsonl") if d["ligne_id"] == ligne), key=lambda d: d["heure"]), EXPORT
    return pd.DataFrame(docs), source, (time.perf_counter() - debut) * 1000


_verrou = threading.Lock()


@st.cache_resource(show_spinner=False)
def _decision_export():
    """Applique la regle d'Aya, inchangee, aux documents exportes de MongoDB, charges dans une base en memoire."""
    import mongomock
    import recommander
    base = mongomock.MongoClient()[config.MONGO_BASE]
    for collection in ("creneaux", "modeles"): base[collection].insert_many(_jsonl(f"{collection}.jsonl"))
    with _verrou:
        avant = acces.base, recommander.base
        acces.base = recommander.base = lambda: base
        try: return recommander.candidats()
        finally: acces.base, recommander.base = avant


def decision():
    """Regle de decision du projet, sur MongoDB si la base repond, sinon sur son export."""
    from recommander import candidats
    if mongo_joignable():
        try: return candidats()
        except PyMongoError: pass
    return _decision_export()


def cle_ligne(x):
    n = "".join(c for c in x if c.isdigit())
    return (not x[:1].isdigit(), int(n) if n else 0, x)


def lignes():
    return sorted(trajets()["ligne_id"].unique().tolist(), key=cle_ligne)


def nom_ligne(x):
    nom = reseau()["lignes"].get(x, {}).get("nom")
    return f"{x} · {nom}" if nom else x


def filtrer(t, lignes_=(), jours="Tous", dates=None, heures=None, sens="Tous"):
    if lignes_: t = t[t["ligne_id"].isin(lignes_)]
    if jours != "Tous": t = t[(t["jour"] >= 6) == (jours == "Week-end")]
    if dates and len(dates) == 2: t = t[t["date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))]
    if heures: t = t[t["heure_depart"].between(*heures)]
    if sens != "Tous": t = t[t["direction"] == sens]
    return t


def taux(t, par):
    g = t.groupby(par, observed=True).agg(trajets=("en_retard", "size"), retards=("en_retard", "sum"), retard_moyen=("retard_s", lambda s: s.mean() / 60)).reset_index()
    return g.assign(taux=g["retards"] / g["trajets"])


@st.cache_resource(show_spinner=False)
def taux_global():
    return float(trajets()["en_retard"].mean())


NIVEAUX = ["Faible", "Modéré", "Élevé", "Critique"]
REGLE_NIVEAUX = "Faible : sous la moyenne du réseau. Modéré : 1 à 2 fois la moyenne. Élevé : 2 à 3 fois. Critique : 3 fois ou plus."


def niveau(x):
    """Niveau d'un taux observe ou d'un risque predit, par rapport au taux moyen du reseau."""
    return NIVEAUX[min(3, int(x / taux_global()))]


def predire(ligne, sens, heure, jour):
    """Risque selon les deux modeles. Duree et nombre d'arrets : medianes des vrais trajets comparables."""
    t = trajets(); t = t[(t["ligne_id"] == ligne) & (t["direction"] == sens)]
    proche = t[t["heure_depart"] == heure]
    if proche.empty: return None
    m = modeles()
    x = pd.DataFrame({"ligne_id": pd.Categorical([ligne], categories=m["categories"]["ligne_id"]), "direction": pd.Categorical([sens], categories=m["categories"]["direction"]),
                      "heure_depart": [heure], "jour": [jour], "duree_prevue_min": [int(proche["duree_prevue_min"].median())], "nb_arrets": [int(proche["nb_arrets"].median())]})[m["variables"]]
    vus = proche[proche["jour"] == jour]
    return {**{n: float(mod.predict_proba(x)[0, 1]) for n, mod in m["modeles"].items()}, "duree": x["duree_prevue_min"][0], "points": x["nb_arrets"][0],
            "vus": len(vus), "retards": int(vus["en_retard"].sum()), "vus_tous": len(proche), "retards_tous": int(proche["en_retard"].sum())}
