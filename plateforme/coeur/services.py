"""Etat reel des services du projet. Chaque sonde a un delai court et ne bloque pas l'application."""
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from coeur.donnees import redis_joignable
from commun import acces

HDFS = os.environ.get("EFM_HDFS", "http://127.0.0.1:9870")
YARN = os.environ.get("EFM_YARN", "http://127.0.0.1:8088")
RACINE = os.environ.get("EFM_HDFS_DOSSIER", "/user/ubuhadoop/efm_navettes")


def _json(url):
    with urllib.request.urlopen(url, timeout=2.5) as r:
        return json.load(r)


def _hdfs():
    b = _json(f"{HDFS}/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem*")["beans"]
    x = {k: v for d in b for k, v in d.items()}
    fichiers, pile = [], [RACINE]
    while pile and len(fichiers) < 60:
        d = pile.pop()
        for f in _json(f"{HDFS}/webhdfs/v1{d}?op=LISTSTATUS")["FileStatuses"]["FileStatus"]:
            chemin = f"{d}/{f['pathSuffix']}"
            if f["type"] == "DIRECTORY": pile.append(chemin)
            else: fichiers.append({"chemin": chemin.removeprefix(RACINE + "/"), "octets": f["length"], "bloc": f["blockSize"], "replication": f["replication"]})
    return {"noeuds": x.get("NumLiveDataNodes"), "blocs": x.get("BlocksTotal"), "manquants": x.get("MissingBlocks"), "utilise": x.get("CapacityUsed"), "fichiers": sorted(fichiers, key=lambda f: f["chemin"])}


def _yarn():
    m = _json(f"{YARN}/ws/v1/cluster/metrics")["clusterMetrics"]
    a = (_json(f"{YARN}/ws/v1/cluster/apps").get("apps") or {}).get("app", [])
    return {"actifs": m["activeNodes"], "termines": m["appsCompleted"], "en_cours": m["appsRunning"],
            "jobs": [{"id": j["id"], "nom": j["name"], "etat": j["finalStatus"], "duree": j["elapsedTime"] / 1000, "debut": j["startedTime"]} for j in a]}


def _mongo():
    b = acces.base(); b.command("ping")
    return {"version": b.client.server_info()["version"], "collections": {c: b[c].count_documents({}) for c in sorted(b.list_collection_names())}, "index": sorted(b.creneaux.index_information())}


def _redis():
    if acces.cache is None: raise RuntimeError("module de cache absent")
    if not redis_joignable(): raise ConnectionError
    c = acces.cache.client; i = c.info()
    return {"version": i["redis_version"], "memoire": i["used_memory_human"], "cles": sum(1 for _ in c.scan_iter("navettes:cache:*")), "ttl": acces.cache.DUREE_S}


def _sonder(f):
    debut = time.perf_counter()
    try: return {"ok": True, **f(), "ms": (time.perf_counter() - debut) * 1000}
    except Exception as e: return {"ok": False, "erreur": type(e).__name__}


def autonome(etats):
    """Vrai si aucun service ne repond : cas normal de l'application en ligne."""
    return not any(s["ok"] for s in etats.values())


@st.cache_data(ttl=20, show_spinner=False)
def etat():
    sondes = {"HDFS": _hdfs, "YARN": _yarn, "MongoDB": _mongo, "Redis": _redis}
    with ThreadPoolExecutor(4) as ex:
        return dict(zip(sondes, ex.map(_sonder, sondes.values())))
