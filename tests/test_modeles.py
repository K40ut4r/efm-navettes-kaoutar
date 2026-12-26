"""Etape 11 : protocole d'evaluation et modeles publies."""
import numpy as np
import pandas as pd
import pytest
from coeur import donnees as d
from sklearn.metrics import average_precision_score

from commun import protocole

MODELES = ("foret_aleatoire", "gradient_boosting")


def test_decoupage_dans_l_ordre_du_temps(tmp_path, monkeypatch):
    f = tmp_path / "features.csv"
    pd.DataFrame({"service_date": ["2024-04-16", "2024-04-17", "2024-04-22", "2024-04-23"], "ligne_id": ["01"] * 4, "direction": ["Inbound"] * 4, "en_retard": 0}).to_csv(f, index=False)
    monkeypatch.setattr(protocole, "FEATURES", f)
    a, v, t = protocole.charger()
    assert [x["service_date"].tolist() for x in (a, v, t)] == [["2024-04-16"], ["2024-04-17", "2024-04-22"], ["2024-04-23"]]
    assert a["ligne_id"].iloc[0] == "01"  # le zero initial est conserve


def test_les_modeles_ne_recoivent_aucune_information_posterieure_au_depart():
    assert not {"retard_s", "retard_depart_s", "en_retard"} & set(protocole.VARIABLES)
    assert d.modeles()["variables"] == protocole.VARIABLES


def test_reference_rapprochee_de_la_moyenne():
    passe = pd.DataFrame({"ligne_id": ["1"] * 20 + ["2"] * 20, "heure_depart": 8, "en_retard": [1] * 20 + [0] * 20})
    p = protocole.reference(passe, pd.DataFrame({"ligne_id": ["1", "2", "9"], "heure_depart": 8}))
    assert p.tolist() == pytest.approx([.75, .25, .5])  # (20 + 20 x 0,5) / 40 ; creneau inconnu : moyenne


def test_seuil_qui_maximise_f1():
    y, p = np.array([0, 0, 1, 1]), np.array([.1, .4, .6, .9])
    s = protocole.meilleur_seuil(y, p)
    assert s == .6 and protocole.mesurer(y, p, s)["f1"] == 1


@pytest.mark.parametrize("nom", [*MODELES, "reference"])
def test_mesures_publiees_recalculees(nom):
    (_, test), (mesures, _) = d.ia(), d.mesures()
    m = mesures[nom]["mesures"]
    obtenu = protocole.mesurer(test["en_retard"], test[nom], m["seuil"])
    assert obtenu["pr_auc"] == pytest.approx(m["pr_auc"], abs=1e-4)
    for k in ("precision", "rappel", "f1"): assert obtenu[k] == pytest.approx(m[k], abs=.002)


def test_modeles_meilleurs_que_la_reference():
    _, test = d.ia()
    s = {n: average_precision_score(test["en_retard"], test[n]) for n in (*MODELES, "reference")}
    assert min(s[n] for n in MODELES) > s["reference"] > test["en_retard"].mean()


@pytest.mark.parametrize("nom", MODELES)
def test_modele_enregistre_redonne_ses_predictions(nom):
    """Detecte un fichier abime ou une version de scikit-learn incompatible."""
    _, test = d.ia()
    t = d.trajets(); t = t[t["date"] > protocole.FIN_VALIDATION].reset_index(drop=True)
    assert len(t) == len(test) and (t["en_retard"].to_numpy() == test["en_retard"].to_numpy()).all()
    i = np.random.default_rng(0).choice(len(t), 1500, replace=False); m = d.modeles(); x = t.iloc[i].copy()
    for c, valeurs in m["categories"].items(): x[c] = pd.Categorical(x[c].astype(str), categories=valeurs)
    p = m["modeles"][nom].predict_proba(x[m["variables"]])[:, 1]
    np.testing.assert_allclose(p, test[nom].to_numpy()[i], atol=1e-5)


def test_simulateur():
    r = d.predire("28", "Outbound", 17, 4)
    assert all(0 < r[n] < 1 for n in MODELES) and r["retards"] <= r["vus"] <= r["vus_tous"]
    assert r["foret_aleatoire"] > d.taux_global()
    assert d.predire("28", "Outbound", 2, 1) is None  # aucun trajet reel : aucune prediction inventee
