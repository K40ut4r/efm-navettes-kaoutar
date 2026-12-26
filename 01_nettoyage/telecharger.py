"""Etape 1a - Telecharger l'archive MBTA 2024 (licence CC0) et en extraire un mois."""
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import ARCHIVE, CSV_BRUT, MOIS

URL = "https://www.arcgis.com/sharing/rest/content/items/96c77138c3144906bce93d0257531b6a/data"

if not ARCHIVE.exists():
    print("Telechargement (315 Mo)...")
    partiel = ARCHIVE.with_suffix(".part")
    urllib.request.urlretrieve(URL, partiel)
    partiel.rename(ARCHIVE)

if not CSV_BRUT.exists():
    with zipfile.ZipFile(ARCHIVE) as z:
        nom = next(n for n in z.namelist() if n.endswith(f"{MOIS}.csv"))
        with z.open(nom) as src, open(CSV_BRUT, "wb") as dst:
            while bloc := src.read(1 << 20):
                dst.write(bloc)
print(f"{CSV_BRUT} : {CSV_BRUT.stat().st_size:,} octets")
