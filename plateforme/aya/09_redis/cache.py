"""Etape 9 - Cache Redis devant MongoDB : lire le cache, sinon lire la source puis remettre en cache."""
import json
import sys
from pathlib import Path

import redis

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import REDIS_HOTE, REDIS_PORT

DUREE_S = 60
client = redis.Redis(host=REDIS_HOTE, port=REDIS_PORT, decode_responses=True, socket_connect_timeout=1)


def cle(ligne):
    return f"navettes:cache:creneaux:{ligne}"


def lire_creneaux(ligne, lire_mongodb):
    """Renvoie (creneaux, source). Si Redis est arrete, MongoDB repond seul."""
    try:
        copie = client.get(cle(ligne))
        if copie is not None:
            return json.loads(copie), "Redis"
        creneaux = lire_mongodb(ligne)
        client.set(cle(ligne), json.dumps(creneaux, ensure_ascii=False), ex=DUREE_S)
        return creneaux, "MongoDB"
    except redis.exceptions.ConnectionError:
        return lire_mongodb(ligne), "MongoDB (Redis indisponible)"
