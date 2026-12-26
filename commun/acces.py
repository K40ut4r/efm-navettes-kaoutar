"""Lecture des donnees du tableau de bord (fichier identique chez Kaoutar et Aya)."""
import sys
from functools import lru_cache
from pathlib import Path

from pymongo import MongoClient

from commun.config import HEURES_CLASSEES, MIN_TRAJETS, MONGO_BASE, MONGO_URI

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "09_redis"))
try:
    import cache  # present dans le depot d'Aya et dans le projet assemble
except ImportError:
    cache = None


@lru_cache
def base():
    return MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)[MONGO_BASE]


def lire_mongodb(ligne):
    return list(base().creneaux.find({"ligne_id": ligne}).sort("heure", 1))


def creneaux_ligne(ligne):
    """Creneaux d'une ligne et source de la reponse (Redis ou MongoDB)."""
    return cache.lire_creneaux(ligne, lire_mongodb) if cache else (lire_mongodb(ligne), "MongoDB")


def lignes():
    return sorted(base().creneaux.distinct("ligne_id"))


def taux_par_heure():
    """Trajets et retards par heure de depart, toutes lignes confondues."""
    return list(base().creneaux.aggregate([
        {"$group": {"_id": "$heure", "nb_trajets": {"$sum": "$nb_trajets"}, "nb_retards": {"$sum": "$nb_retards"}}},
        {"$project": {"_id": 0, "heure": "$_id", "nb_trajets": 1, "nb_retards": 1, "taux_retard": {"$divide": ["$nb_retards", "$nb_trajets"]}}},
        {"$sort": {"heure": 1}}]))


def indicateurs(filtre=None):
    """Les cinq KPI, calcules par MongoDB sur les creneaux filtres."""
    c = base().creneaux
    total = next(c.aggregate([{"$match": filtre or {}}, {"$group": {
        "_id": None, "trajets": {"$sum": "$nb_trajets"}, "retards": {"$sum": "$nb_retards"},
        "secondes": {"$sum": "$somme_retard_s"}}}]))
    pire = c.find_one({**(filtre or {}), "nb_trajets": {"$gte": MIN_TRAJETS},
                       "heure": {"$gte": HEURES_CLASSEES[0], "$lte": HEURES_CLASSEES[1]}}, sort=[("taux_retard", -1), ("nb_retards", -1)])
    return {"trajets": total["trajets"], "retards": total["retards"], "taux": total["retards"] / total["trajets"],
            "retard_moyen_min": total["secondes"] / total["trajets"] / 60, "pire": pire}
