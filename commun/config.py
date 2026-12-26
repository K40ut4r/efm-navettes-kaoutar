"""Chemins et constantes partages par les deux depots (fichier identique chez Kaoutar et Aya)."""
import os
from pathlib import Path

# Par defaut, le dossier "donnees" est place a cote des depots. EFM_DONNEES permet de le deplacer.
DONNEES = Path(os.environ.get("EFM_DONNEES", Path(__file__).resolve().parents[2] / "donnees"))
BRUT, NETTOYE, RESULTATS, FIGURES = (DONNEES / d for d in ("brut", "nettoye", "resultats", "figures"))
for dossier in (BRUT, NETTOYE, RESULTATS, FIGURES):
    dossier.mkdir(parents=True, exist_ok=True)

MOIS = "2024-04"
PERIODE = "avril 2024"
SEUIL_RETARD_MIN = 10      # un trajet est en retard a partir de 10 minutes a l'arrivee
MIN_TRAJETS = 30           # en dessous, un creneau n'est pas classe
HEURES_CLASSEES = (5, 23)  # 0 h a 4 h : arrivees souvent non mesurees, voir le rapport de nettoyage

ARCHIVE = BRUT / "MBTA_Bus_Arrival_Departure_Times_2024.zip"
CSV_BRUT = BRUT / f"MBTA-Bus-Arrival-Departure-Times_{MOIS}.csv"
PASSAGES = NETTOYE / "passages_clean.csv"
TRAJETS = NETTOYE / "trajets_clean.csv"
FEATURES = NETTOYE / "trajets_features.csv"

MONGO_URI = os.environ.get("EFM_MONGO", "mongodb://127.0.0.1:27017")
MONGO_BASE = "efm_navettes"
REDIS_HOTE = os.environ.get("EFM_REDIS_HOTE", "127.0.0.1")
REDIS_PORT = int(os.environ.get("EFM_REDIS_PORT", "6379"))

BLEU, ORANGE, GRIS = "#1f4e79", "#d9822b", "#9aa5b1"
