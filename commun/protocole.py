"""Protocole commun aux deux modeles : memes variables, meme decoupage, memes mesures.

Fichier identique chez Kaoutar et Aya, pour que la comparaison soit equitable.
"""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, precision_score, recall_score

from commun.config import FEATURES, HEURES_CLASSEES, RESULTATS

FIN_APPRENTISSAGE, FIN_VALIDATION = "2024-04-16", "2024-04-22"  # test : du 23 au 30 avril
# "mois" est constant (un seul mois) : il n'apporte rien et n'est pas donne aux modeles.
VARIABLES = ["ligne_id", "direction", "heure_depart", "jour", "duree_prevue_min", "nb_arrets"]


def charger():
    t = pd.read_csv(FEATURES, dtype={"ligne_id": str})
    t["ligne_id"], t["direction"] = (pd.Categorical(t[c]) for c in ("ligne_id", "direction"))
    d = t["service_date"]
    return t[d <= FIN_APPRENTISSAGE], t[(d > FIN_APPRENTISSAGE) & (d <= FIN_VALIDATION)], t[d > FIN_VALIDATION]


def reference(passe, futur, k=20):
    """Taux de retard passe du creneau, rapproche de la moyenne quand le creneau a peu de trajets."""
    moyenne = passe["en_retard"].mean()
    g = passe.groupby(["ligne_id", "heure_depart"], observed=True)["en_retard"].agg(["sum", "size"])
    taux = (g["sum"] + k * moyenne) / (g["size"] + k)
    cles = pd.MultiIndex.from_frame(futur[["ligne_id", "heure_depart"]].astype({"ligne_id": str}))
    taux.index = taux.index.set_levels(taux.index.levels[0].astype(str), level=0)
    return taux.reindex(cles).fillna(moyenne).to_numpy()


def meilleur_seuil(y, p):
    """Seuil qui maximise F1, choisi sur la validation et jamais sur le test."""
    prec, rap, seuils = precision_recall_curve(y, p)
    f1 = 2 * prec * rap / np.maximum(prec + rap, 1e-9)
    return float(seuils[np.argmax(f1[:-1])])


def mesurer(y, p, seuil):
    z = p >= seuil
    return {"precision": precision_score(y, z), "rappel": recall_score(y, z), "f1": f1_score(y, z),
            "pr_auc": average_precision_score(y, p), "seuil": seuil}


def enregistrer(nom, mesures, test, p, details):
    """Ecrit les mesures et le risque moyen predit par creneau sur la periode de test."""
    r = pd.DataFrame({"ligne_id": test["ligne_id"].astype(str), "heure": test["heure_depart"], "risque": p})
    risque = r.groupby(["ligne_id", "heure"])["risque"].mean().round(4)
    sortie = {"modele": nom, "mesures": {k: round(float(v), 4) for k, v in mesures.items()}, "details": details,
              "risque_par_creneau": {f"{l}_{h:02d}": float(v) for (l, h), v in risque.items()}}
    (RESULTATS / f"modele_{nom}.json").write_text(json.dumps(sortie, indent=1, ensure_ascii=False), encoding="utf-8")
    print(nom, sortie["mesures"])
