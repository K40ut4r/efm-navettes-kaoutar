"""Regle de decision d'Aya, executee telle quelle sur une base en memoire."""
import mongomock
import pytest
import recommander
from coeur import donnees as d

from commun import acces


def test_recommandation_du_projet():
    retenus, moyenne = d.decision()
    p = retenus[0]
    assert (p["ligne_id"], p["heure"], p["nb_retards"], p["nb_trajets"]) == ("28", 17, 175, 293)
    assert moyenne == pytest.approx(40589 / 282301)
    assert len(retenus) == 10 and [c["nb_retards"] for c in retenus] == sorted((c["nb_retards"] for c in retenus), reverse=True)


def test_la_base_en_memoire_ne_remplace_pas_mongodb():
    avant = acces.base, recommander.base
    d._decision_export.clear(); d.decision()
    assert (acces.base, recommander.base) == avant


@pytest.fixture
def candidats(monkeypatch):
    def lancer(**changement):
        """Un creneau qui remplit tous les criteres, modifie par le test, au milieu de creneaux ordinaires."""
        cible = {"_id": "A_17", "ligne_id": "A", "heure": 17, "nb_trajets": 100, "nb_retards": 60, "taux_retard": .6, "somme_retard_s": 0, **{k: v for k, v in changement.items() if k != "risque"}}
        autres = [{"_id": f"B_{h:02d}", "ligne_id": "B", "heure": h, "nb_trajets": 1000, "nb_retards": 50, "taux_retard": .05, "somme_retard_s": 0} for h in range(5, 23)]
        base = mongomock.MongoClient()["test"]
        base.creneaux.insert_many([cible, *autres])
        faible = {c["_id"]: .05 for c in autres}
        base.modeles.insert_many([{"_id": "foret_aleatoire", "risque_par_creneau": {**faible, "A_17": .5}}, {"_id": "gradient_boosting", "risque_par_creneau": {**faible, "A_17": changement.get("risque", .5)}},
                                  {"_id": "reference", "risque_par_creneau": {}}])
        monkeypatch.setattr(acces, "base", lambda: base); monkeypatch.setattr(recommander, "base", lambda: base)
        return [c["_id"] for c in recommander.candidats()[0]]
    return lancer


def test_creneau_retenu(candidats):
    assert candidats() == ["A_17"]


@pytest.mark.parametrize("changement", [{"nb_trajets": 29}, {"heure": 4}, {"taux_retard": .1}, {"risque": .06}], ids=["trop peu de trajets", "nuit", "taux trop faible", "un seul modele d'accord"])
def test_creneau_ecarte(candidats, changement):
    assert candidats(**changement) == []
