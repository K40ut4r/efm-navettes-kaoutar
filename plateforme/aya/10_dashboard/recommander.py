"""Regle de decision : ou essayer un depart supplementaire ?"""
from commun.acces import base, indicateurs
from commun.config import HEURES_CLASSEES, MIN_TRAJETS

FACTEUR = 2  # taux et risque predit au moins deux fois superieurs a la moyenne


def candidats(limite=10):
    """Creneaux fiables, au taux eleve, au risque confirme par les deux modeles, tries par nombre de retards."""
    global_ = indicateurs()["taux"]
    modeles = {m["_id"]: m for m in base().modeles.find({"_id": {"$ne": "reference"}})}
    risques = {nom: m["risque_par_creneau"] for nom, m in modeles.items()}
    seuils = {nom: FACTEUR * sum(r.values()) / len(r) for nom, r in risques.items()}
    retenus = []
    for c in base().creneaux.find({
        "nb_trajets": {"$gte": MIN_TRAJETS}, "heure": {"$gte": HEURES_CLASSEES[0], "$lte": HEURES_CLASSEES[1]},
        "taux_retard": {"$gte": FACTEUR * global_}}).sort([("nb_retards", -1), ("taux_retard", -1)]):
        r = {nom: risques[nom].get(c["_id"], 0) for nom in risques}
        if all(r[nom] >= seuils[nom] for nom in r):
            retenus.append({**c, "risques": r})
        if len(retenus) == limite:
            break
    return retenus, global_
