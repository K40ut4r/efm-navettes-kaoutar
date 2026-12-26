"""Copie dans `ressources` les seuls fichiers dont l'application en ligne a besoin."""
import os
import shutil
import sys
from pathlib import Path

os.environ["EFM_PREPARATION"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coeur.chemins import F_ARRETS, F_IA, F_MODELES, F_RESEAU, F_TEST, F_TRAJETS, RESSOURCES, config

RESULTATS = ("creneaux.jsonl", "modeles.jsonl", "hdfs_blocs.txt", "mongodb.txt", "redis.txt")
total = 0
for source in [F_TRAJETS, F_ARRETS, F_RESEAU, F_TEST, F_IA, F_MODELES, *(config.RESULTATS / n for n in RESULTATS)]:
    cible = RESSOURCES / source.parent.name / source.name
    cible.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, cible)
    total += cible.stat().st_size
    if cible.stat().st_size > 95e6: raise SystemExit(f"{cible.name} depasse la limite de GitHub (100 Mo)")
print(f"Ressources publiees : {total / 1e6:.0f} Mo")
