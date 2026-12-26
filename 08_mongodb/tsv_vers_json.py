"""Etape 8a - Convertir les deux sorties Hadoop en un document JSON par creneau (ligne + heure)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import MIN_TRAJETS, PERIODE, RESULTATS

NOMS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
lire = lambda nom: (l.split("\t") for l in (RESULTATS / nom).read_text(encoding="utf-8").splitlines())

docs = {}
for cle, trajets, retards in lire("resultat_retards.tsv"):
    ligne, heure = cle.split("|")
    n, r = int(trajets), int(retards)
    if f"{ligne}_{heure}" in docs or r > n:
        raise SystemExit(f"Creneau repete ou incoherent : {cle}")
    docs[f"{ligne}_{heure}"] = {
        "_id": f"{ligne}_{heure}", "ligne_id": ligne, "heure": int(heure), "periode": PERIODE,
        "nb_trajets": n, "nb_retards": r, "taux_retard": round(r / n, 4),
        "fiable": n >= MIN_TRAJETS, "somme_retard_s": 0, "nb_departs_tardifs": 0, "par_jour": [],
    }

for cle, trajets, retards, secondes, tardifs in lire("resultat_jours.tsv"):
    ligne, heure, jour = cle.split("|")
    d = docs[f"{ligne}_{heure}"]
    d["par_jour"].append({"jour": int(jour), "nom": NOMS[int(jour) - 1], "nb_trajets": int(trajets), "nb_retards": int(retards)})
    d["somme_retard_s"] += int(secondes)
    d["nb_departs_tardifs"] += int(tardifs)

for d in docs.values():
    # Les deux jobs lisent le meme fichier : leurs totaux doivent etre egaux pour chaque creneau.
    if (sum(j["nb_trajets"] for j in d["par_jour"]), sum(j["nb_retards"] for j in d["par_jour"])) != (d["nb_trajets"], d["nb_retards"]):
        raise SystemExit(f"Les deux jobs ne donnent pas le meme total pour {d['_id']}")
    d["retard_moyen_min"] = round(d["somme_retard_s"] / d["nb_trajets"] / 60, 2)

sortie = RESULTATS / "creneaux.jsonl"
sortie.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in docs.values()), encoding="utf-8", newline="\n")
print(f"{len(docs)} documents ; {sum(d['nb_trajets'] for d in docs.values())} trajets ; {sum(d['nb_retards'] for d in docs.values())} retards")

# Mesures et risques predits par les modeles, s'ils ont deja ete entraines
modeles = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(RESULTATS.glob("modele_*.json"))]
(RESULTATS / "modeles.jsonl").write_text(
    "".join(json.dumps({"_id": m.pop("modele"), **m}, ensure_ascii=False) + "\n" for m in modeles), encoding="utf-8", newline="\n")
print(f"{len(modeles)} modeles")
