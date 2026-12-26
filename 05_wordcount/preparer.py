"""Etape 5a - Ecrire un texte de deux mots par trajet (ligne et heure) pour WordCount."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import NETTOYE, TRAJETS

with open(TRAJETS, encoding="utf-8", newline="") as src, open(NETTOYE / "mots.txt", "w", encoding="utf-8", newline="\n") as dst:
    n = 0
    for t in csv.DictReader(src):
        dst.write(f"ligne_{t['ligne_id']} heure_{int(t['heure_depart']):02d}\n")
        n += 1
print(f"{n:,} lignes, {2 * n:,} mots")
