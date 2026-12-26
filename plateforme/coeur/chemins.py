"""Relie la plateforme au code des etapes, sans le modifier.

Donnees : le dossier `ressources` du depot par defaut (application en ligne), ou celui donne par EFM_DONNEES.
"""
import os
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parents[1]
RACINE = ICI.parent
AYA = next(d for d in (RACINE, ICI / "aya") if (d / "09_redis" / "cache.py").is_file())  # projet assemble, sinon copie du depot
for dossier in (RACINE, AYA / "09_redis", AYA / "10_dashboard"):
    if str(dossier) not in sys.path:
        sys.path.append(str(dossier))

RESSOURCES = ICI / "ressources"
if not os.environ.get("EFM_PREPARATION"):  # la preparation part des donnees completes, pas des fichiers publies
    os.environ.setdefault("EFM_DONNEES", str(RESSOURCES))

from commun import config  # noqa: E402

DOSSIER = config.DONNEES / "plateforme"
DOSSIER.mkdir(exist_ok=True)
F_TRAJETS, F_ARRETS, F_RESEAU = DOSSIER / "trajets.parquet", DOSSIER / "arrets.parquet", DOSSIER / "reseau.json"
F_TEST, F_IA, F_MODELES = DOSSIER / "test_ia.parquet", DOSSIER / "ia.json", DOSSIER / "modeles.joblib"
GTFS = config.BRUT / "gtfs" / "MBTA_GTFS_avril_2024.zip"
GTFS_URL = "https://cdn.mbtace.com/archive/20240416.zip"
