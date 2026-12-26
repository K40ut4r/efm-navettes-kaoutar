"""Etape 1c - Figures Matplotlib avant / apres nettoyage."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import BLEU, CSV_BRUT, FIGURES, GRIS, ORANGE, PASSAGES, PERIODE, RESULTATS

r = json.loads((RESULTATS / "rapport_nettoyage.json").read_text(encoding="utf-8"))
sp = lambda n: f"{n:,}".replace(",", " ")

# 1. Lignes retenues et valeurs manquantes, sur le meme critere
fig, (g, d) = plt.subplots(1, 2, figsize=(12, 4.2))
barres = g.bar(["Brut", "Nettoyé"], [r["lignes_avant"], r["lignes_apres"]], color=[GRIS, BLEU], width=.55)
g.bar_label(barres, [sp(r["lignes_avant"]), sp(r["lignes_apres"])], padding=3)
g.set_title("Nombre de lignes"); g.set_yticks([]); g.margins(y=.12)
col = ["half_trip_id", "actual"]
x = range(len(col))
for dec, cle, coul, nom in ((-.2, "avant", GRIS, "Brut"), (.2, "apres", BLEU, "Nettoyé")):
    pct = [100 * r[f"manquants_{cle}"][c] / r[f"lignes_{cle}"] for c in col]
    b = d.bar([i + dec for i in x], pct, .38, color=coul, label=nom)
    d.bar_label(b, [f"{p:.3f} %" for p in pct], padding=3, fontsize=9)
d.set_xticks(list(x), ["Identifiant du trajet", "Heure réelle"]); d.set_ylabel("% de lignes"); d.margins(y=.15)
d.set_title("Valeurs manquantes par colonne\n(aucune dans les autres colonnes utiles)"); d.legend(frameon=False)
for a in (g, d): a.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"Avant / après nettoyage - {PERIODE}"); fig.tight_layout()
fig.savefig(FIGURES / "01_avant_apres.png", dpi=150); plt.close(fig)

# 2. Distribution du retard a l'arrivee
def retards(chemin):
    t = pd.read_csv(chemin, dtype=str, usecols=["half_trip_id", "point_type", "scheduled", "actual"],
                    engine="pyarrow")
    t = t[t["point_type"].eq("Endpoint")].dropna()
    f = lambda c: pd.to_datetime(t[c], format="ISO8601", utc=True)
    return (f("actual") - f("scheduled")).dt.total_seconds() / 60

fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
for a, chemin, nom, coul in ((axes[0], CSV_BRUT, "Brut", GRIS), (axes[1], PASSAGES, "Nettoyé", BLEU)):
    s = retards(chemin)
    a.hist(s, bins=range(-340, 420, 10), color=coul)
    a.set_yscale("log"); a.set_xlabel("Retard à l’arrivée (min)")
    a.set_title(f"{nom} : de {s.min():.0f} à {s.max():.0f} min"); a.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Trajets (échelle log)")
fig.suptitle(f"Distribution du retard avant / après nettoyage - {PERIODE}"); fig.tight_layout()
fig.savefig(FIGURES / "01_distribution_retard.png", dpi=150); plt.close(fig)

# 3. Arrivees non mesurees par heure
h = {int(k): v * 100 for k, v in r["part_arrivees_manquantes_par_heure"].items()}
fig, a = plt.subplots(figsize=(10, 3.8))
a.bar(h.keys(), h.values(), color=[ORANGE if k < 5 else BLEU for k in h]); a.set_xticks(range(24))
a.set_xlabel("Heure de départ prévue"); a.set_ylabel("% de trajets"); a.spines[["top", "right"]].set_visible(False)
a.set_title(f"Trajets sans heure réelle d’arrivée ({PERIODE}) ; en orange, heures non classées")
fig.tight_layout(); fig.savefig(FIGURES / "01_couverture_heure.png", dpi=150)
print("3 figures enregistrees dans", FIGURES)
