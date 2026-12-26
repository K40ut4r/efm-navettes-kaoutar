"""Etapes 1, 2 et 8 : nettoyage, passage aux trajets, documents MongoDB."""
import json
import os
import subprocess
import sys

import pandas as pd
import pytest
from conftest import charger_script

nettoyer = charger_script("01_nettoyage/nettoyer.py").nettoyer
transformer = charger_script("02_transformation/transformer.py").transformer


def trajet(ident, arrivee, depart="1900-01-01T17:00:00Z", milieu="1900-01-01T17:10:00Z", types=("Startpoint", "Midpoint", "Endpoint")):
    """Un trajet de trois points : depart prevu 17:00, arrivee prevue 17:30."""
    prevus = ("1900-01-01T17:00:00Z", "1900-01-01T17:10:00Z", "1900-01-01T17:30:00Z")
    return [{"service_date": "2024-04-01", "route_id": "28", "direction_id": "Inbound", "half_trip_id": ident, "stop_id": str(i), "time_point_order": str(i + 1),
             "point_type": types[i], "standard_type": "Schedule", "scheduled": prevus[i], "actual": reel} for i, reel in enumerate((depart, milieu, arrivee))]


def test_retard_exactement_dix_minutes():
    p = pd.DataFrame(trajet("juste_avant", "1900-01-01T17:39:59Z") + trajet("dix_minutes", "1900-01-01T17:40:00Z"))
    t = transformer(p).set_index("half_trip_id")
    assert t.loc["juste_avant", ["retard_s", "en_retard"]].tolist() == [599, 0]
    assert t.loc["dix_minutes", ["retard_s", "en_retard"]].tolist() == [600, 1]
    assert (t["heure_depart"] == 17).all() and (t["duree_prevue_min"] == 30).all()


def test_nettoyage_un_motif_par_ligne():
    bon = trajet("bon", "1900-01-01T17:35:00Z")
    brut = pd.DataFrame(bon + [bon[0]] + trajet("sans_arrivee", None) + trajet("aberrant", "1900-01-01T20:00:00Z") + trajet("a_l_envers", "1900-01-01T17:05:00Z", depart="1900-01-01T17:06:00Z"))
    copie = brut.copy()
    net, motifs, _ = nettoyer(brut)
    assert net["half_trip_id"].unique().tolist() == ["bon"] and len(net) == 3
    assert motifs["Doublon exact"] == 1
    assert motifs["Trajet sans heure réelle d'arrivée"] == 3
    assert motifs["Trajet au retard aberrant (< -30 ou > 120 min)"] == 3
    assert motifs["Trajet arrivé avant d'être parti"] == 3
    assert len(brut) - sum(motifs.values()) == len(net)
    pd.testing.assert_frame_equal(brut, copie)  # le brut n'est jamais modifie


def test_nettoyage_corrige_les_etiquettes_et_garde_un_depart_non_mesure():
    net, _, corrigees = nettoyer(pd.DataFrame(trajet("x", "1900-01-01T17:35:00Z", depart=None, types=("Startpoint", "Endpoint", "Endpoint"))))
    assert corrigees == 1 and net["point_type"].tolist() == ["Startpoint", "Midpoint", "Endpoint"]


def test_chaine_sur_l_echantillon_reel(racine):
    brut = pd.read_csv(racine / "echantillon/passages_brut.csv", dtype=str)
    net, motifs, _ = nettoyer(brut)
    t = transformer(net)
    assert len(brut) - sum(motifs.values()) == len(net)
    assert len(t) == net.groupby(["service_date", "half_trip_id"]).ngroups > 100
    assert t["retard_s"].notna().all() and ((t["retard_s"] >= 600) == t["en_retard"].eq(1)).all()


def convertir(racine, dossier, retards, jours):
    (dossier / "resultats").mkdir()
    (dossier / "resultats/resultat_retards.tsv").write_text(retards, encoding="utf-8")
    (dossier / "resultats/resultat_jours.tsv").write_text(jours, encoding="utf-8")
    r = subprocess.run([sys.executable, str(racine / "08_mongodb/tsv_vers_json.py")], env={**os.environ, "EFM_DONNEES": str(dossier), "PYTHONUTF8": "1"}, capture_output=True, text=True, timeout=60)
    return r, dossier / "resultats/creneaux.jsonl"


def test_sorties_hadoop_vers_documents(racine, tmp_path):
    r, f = convertir(racine, tmp_path, "28|17\t40\t10\n", "28|17|1\t30\t9\t18000\t5\n28|17|6\t10\t1\t600\t0\n")
    assert r.returncode == 0, r.stderr
    d = json.loads(f.read_text(encoding="utf-8"))
    assert (d["_id"], d["nb_trajets"], d["nb_retards"], d["taux_retard"], d["fiable"], d["nb_departs_tardifs"]) == ("28_17", 40, 10, .25, True, 5)
    assert d["retard_moyen_min"] == pytest.approx(18600 / 40 / 60, abs=.01) and [j["nom"] for j in d["par_jour"]] == ["lundi", "samedi"]


def test_totaux_differents_entre_les_deux_jobs_refuses(racine, tmp_path):
    r, f = convertir(racine, tmp_path, "28|17\t40\t10\n", "28|17|1\t39\t10\t18000\t5\n")
    assert r.returncode != 0 and not f.exists()
