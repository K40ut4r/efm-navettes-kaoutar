"""Donnees publiees avec l'application."""
import pytest
from coeur import donnees as d


def test_totaux_du_projet():
    t, (c, source) = d.trajets(), d.creneaux()
    assert (len(t), int(t["en_retard"].sum())) == (282301, 40589) == (int(c["nb_trajets"].sum()), int(c["nb_retards"].sum()))
    assert len(c) == 2601 and source == d.EXPORT


def test_mois_et_seuil():
    t = d.trajets()
    assert (str(t["date"].min().date()), str(t["date"].max().date())) == ("2024-04-01", "2024-04-30")
    assert ((t["retard_s"] >= 600) == t["en_retard"].eq(1)).all()


def test_positions_officielles_jamais_estimees():
    r = d.reseau(); connus = set(d.arrets()["stop_id"])
    assert set(r["arrets"]) | set(r["arrets_sans_position"]) == connus and not set(r["arrets"]) & set(r["arrets_sans_position"])
    assert (len(r["arrets"]), len(r["arrets_sans_position"])) == (1113, 16)
    assert all(41.9 < a["lat"] < 42.9 and -71.7 < a["lon"] < -70.6 for a in r["arrets"].values())


@pytest.mark.parametrize("facteur, attendu", [(0, "Faible"), (.99, "Faible"), (1.01, "Modéré"), (2.01, "Élevé"), (3.01, "Critique"), (6, "Critique")])
def test_niveaux(facteur, attendu):
    assert d.niveau(facteur * d.taux_global()) == attendu


def test_filtres():
    t = d.trajets()
    semaine, week_end = d.filtrer(t, jours="Semaine"), d.filtrer(t, jours="Week-end")
    assert len(semaine) + len(week_end) == len(t)
    f = d.filtrer(t, ["28"], heures=(17, 17))
    assert (len(f), int(f["en_retard"].sum())) == (293, 175)


def test_fiche_d_une_ligne_sans_mongodb():
    c, source, _ = d.creneaux_ligne("28")
    assert source == d.EXPORT and c["heure"].is_monotonic_increasing and len(c) == 23
