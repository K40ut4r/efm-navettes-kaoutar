"""Etape 11 (Kaoutar) - Foret aleatoire : reglage, evaluation et importance des variables."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import BLEU, FIGURES
from commun.protocole import VARIABLES, charger, enregistrer, meilleur_seuil, mesurer, reference

appr, valid, test = charger()
print("Trajets :", len(appr), "apprentissage,", len(valid), "validation,", len(test), "test")
print("Taux de retard :", *(round(x["en_retard"].mean(), 4) for x in (appr, valid, test)))


def foret(**options):
    codage = ColumnTransformer([("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                                 ["ligne_id", "direction"])], remainder="passthrough", verbose_feature_names_out=False)
    return make_pipeline(codage, RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42, **options))


essais = []
for feuille in (5, 20, 50):
    for poids in (None, "balanced_subsample"):
        m = foret(min_samples_leaf=feuille, class_weight=poids).fit(appr[VARIABLES], appr["en_retard"])
        s = average_precision_score(valid["en_retard"], m.predict_proba(valid[VARIABLES])[:, 1])
        essais.append({"min_samples_leaf": feuille, "class_weight": poids, "pr_auc_validation": round(s, 4)})
        print(essais[-1])
choix = max(essais, key=lambda e: e["pr_auc_validation"])
options = {k: choix[k] for k in ("min_samples_leaf", "class_weight")}

m = foret(**options).fit(appr[VARIABLES], appr["en_retard"])
seuil = meilleur_seuil(valid["en_retard"], m.predict_proba(valid[VARIABLES])[:, 1])
passe = pd.concat([appr, valid])
final = foret(**options).fit(passe[VARIABLES], passe["en_retard"])
p = final.predict_proba(test[VARIABLES])[:, 1]

ech = test.sample(8000, random_state=42)
imp = permutation_importance(final, ech[VARIABLES], ech["en_retard"], scoring="average_precision", n_repeats=5, random_state=42)
imp = pd.Series(imp.importances_mean, VARIABLES).sort_values()
enregistrer("foret_aleatoire", mesurer(test["en_retard"], p, seuil), test, p,
            {"options": options, "essais": essais, "importance": imp.round(4).to_dict()})

# Reference : le taux de retard passe du creneau, avec un seuil choisi de la meme facon
seuil_ref = meilleur_seuil(valid["en_retard"], reference(appr, valid))
p_ref = reference(passe, test)
enregistrer("reference", mesurer(test["en_retard"], p_ref, seuil_ref), test, p_ref, {"taux_test": round(test["en_retard"].mean(), 4)})

fig, a = plt.subplots(figsize=(8, 4))
a.barh(imp.index, imp, color=BLEU); a.spines[["top", "right"]].set_visible(False)
a.set_xlabel("Baisse de PR-AUC quand la variable est mélangée (test)"); a.set_title("Forêt aléatoire : importance des variables")
fig.tight_layout(); fig.savefig(FIGURES / "11_foret_importance.png", dpi=150)
