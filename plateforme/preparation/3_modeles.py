"""Reconstruit les deux modeles du projet avec les reglages deja choisis, puis verifie les mesures enregistrees.

Les scripts foret.py et boosting.py ne gardent que les mesures : la plateforme a besoin des modeles pour predire.
Si une seule mesure differe de celle du projet, le script s'arrete et n'ecrit rien.
"""
import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import precision_recall_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

os.environ["EFM_PREPARATION"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coeur.chemins import F_IA, F_MODELES, F_TEST, config

from commun.protocole import VARIABLES, charger, mesurer, reference

projet = {n: json.loads((config.RESULTATS / f"modele_{n}.json").read_text(encoding="utf-8")) for n in ("foret_aleatoire", "gradient_boosting", "reference")}
appr, valid, test = charger()
passe = pd.concat([appr, valid])
o, c = projet["foret_aleatoire"]["details"]["options"], projet["gradient_boosting"]["details"]["choix"]
codage = ColumnTransformer([("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), ["ligne_id", "direction"])], remainder="passthrough", verbose_feature_names_out=False)
modeles = {"foret_aleatoire": make_pipeline(codage, RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42, **o)),
           "gradient_boosting": HistGradientBoostingClassifier(learning_rate=c["taux_apprentissage"], max_iter=c["arbres"], categorical_features="from_dtype", early_stopping=False, min_samples_leaf=50, l2_regularization=1.0, random_state=42)}
y = test["en_retard"].to_numpy()
p = {n: m.fit(passe[VARIABLES], passe["en_retard"]).predict_proba(test[VARIABLES])[:, 1] for n, m in modeles.items()}
p["reference"] = reference(passe, test)
for n, v in p.items():
    # Le JSON garde le seuil a 4 decimales : precision et rappel sont donc compares a 0,002 pres, la PR-AUC exactement.
    obtenu, attendu = mesurer(y, v, projet[n]["mesures"]["seuil"]), projet[n]["mesures"]
    ecarts = {k: abs(obtenu[k] - attendu[k]) for k in ("precision", "rappel", "f1", "pr_auc")}
    assert round(obtenu["pr_auc"], 4) == attendu["pr_auc"] and max(ecarts.values()) < .002, (n, obtenu, attendu)
    print(n, "identique au projet :", {k: round(obtenu[k], 4) for k in ecarts})

ech = test.sample(8000, random_state=42)
imp = permutation_importance(modeles["gradient_boosting"], ech[VARIABLES], ech["en_retard"], scoring="average_precision", n_repeats=5, random_state=42).importances_mean
courbes = {}
for n, v in p.items():
    pr, ra, _ = precision_recall_curve(y, v); i = np.unique(np.linspace(0, len(pr) - 1, 400).astype(int)); courbes[n] = {"precision": pr[i].round(4).tolist(), "rappel": ra[i].round(4).tolist()}
F_IA.write_text(json.dumps({"courbes": courbes, "importance": {"foret_aleatoire": projet["foret_aleatoire"]["details"]["importance"], "gradient_boosting": dict(zip(VARIABLES, imp.round(4).tolist()))},
                            "taux_test": float(y.mean())}), encoding="utf-8")
pd.DataFrame({"date": pd.to_datetime(test["service_date"]), "ligne_id": test["ligne_id"].astype(str), "direction": test["direction"].astype(str), "heure": test["heure_depart"], "depart_prevu": test["depart_prevu"],
              "retard_min": test["retard_s"] / 60, "en_retard": y, **{n: v.astype("float32") for n, v in p.items()}}).to_parquet(F_TEST, index=False)
joblib.dump({"modeles": modeles, "categories": {k: list(appr[k].cat.categories) for k in ("ligne_id", "direction")}, "variables": VARIABLES}, F_MODELES, compress=3)
print("modeles", round(F_MODELES.stat().st_size / 1e6, 1), "Mo ;", len(test), "trajets de test")
