"""Etape 5c - Tracer la sortie triee de WordCount."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import BLEU, FIGURES, PERIODE, RESULTATS

mots = [l.split("\t") for l in (RESULTATS / "wordcount_trie.tsv").read_text(encoding="utf-8").splitlines()]
lignes = [(m[6:], int(n)) for m, n in mots if m.startswith("ligne_")][:15]
heures = sorted((int(m[6:]), int(n)) for m, n in mots if m.startswith("heure_"))

fig, (g, d) = plt.subplots(1, 2, figsize=(13, 5))
b = g.barh([l for l, _ in lignes][::-1], [n for _, n in lignes][::-1], color=BLEU)
g.bar_label(b, [f"{n:,}".replace(",", " ") for _, n in lignes][::-1], padding=3, fontsize=8)
g.set_title("Les 15 lignes les plus fréquentes"); g.set_xlabel("Trajets"); g.set_ylabel("Ligne"); g.margins(x=.12)
d.bar([h for h, _ in heures], [n for _, n in heures], color=BLEU); d.set_xticks(range(24))
d.set_title("Trajets par heure de départ"); d.set_xlabel("Heure"); d.set_ylabel("Trajets")
for a in (g, d): a.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"Sortie de WordCount - {PERIODE}"); fig.tight_layout()
fig.savefig(FIGURES / "05_wordcount.png", dpi=150)
