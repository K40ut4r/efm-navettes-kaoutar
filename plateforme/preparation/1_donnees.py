"""Prepare les trajets et les arrets dans un format rapide a lire (Parquet)."""
import os
import sys
from pathlib import Path

import pandas as pd

os.environ["EFM_PREPARATION"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coeur.chemins import F_ARRETS, F_TRAJETS, config

t = pd.read_csv(config.TRAJETS, dtype={"ligne_id": str, "half_trip_id": str})
t["date"] = pd.to_datetime(t["service_date"])
t["jour"] = t["date"].dt.isocalendar().day.astype("int8")
for c in ("ligne_id", "direction", "type_suivi"):
    t[c] = t[c].astype("category")
t.drop(columns="service_date").to_parquet(F_TRAJETS, index=False)

p = pd.read_csv(config.PASSAGES, dtype=str, usecols=["service_date", "route_id", "direction_id", "half_trip_id", "stop_id", "time_point_order", "point_type", "scheduled", "actual"])
prevu, reel = (pd.to_datetime(p[c], format="ISO8601", utc=True) for c in ("scheduled", "actual"))
p["retard"] = (reel - prevu).dt.total_seconds() / 60
cle = t.assign(service_date=t["date"].dt.strftime("%Y-%m-%d"))[["service_date", "half_trip_id", "heure_depart"]]
p = p.merge(cle, on=["service_date", "half_trip_id"], validate="many_to_one").dropna(subset=["retard"])
p["ordre"] = p["time_point_order"].astype(int)
p["tard"] = p["retard"] >= config.SEUIL_RETARD_MIN
g = p.groupby(["route_id", "direction_id", "stop_id", "heure_depart"]).agg(
    n=("retard", "size"), tard=("tard", "sum"), somme=("retard", "sum"), ordre=("ordre", "median"),
    departs=("point_type", lambda x: (x == "Startpoint").sum()), arrivees=("point_type", lambda x: (x == "Endpoint").sum())).reset_index()
g.rename(columns={"route_id": "ligne_id", "direction_id": "direction", "heure_depart": "heure"}).to_parquet(F_ARRETS, index=False)
# Les arrivees doivent redonner exactement les retards des trajets.
fin = p[p["point_type"].eq("Endpoint")]
assert (len(fin), int(fin["tard"].sum())) == (len(t), int(t["en_retard"].sum())), "arrivees et trajets different"
print(f"{len(t):,} trajets ; {len(g):,} couples arret-heure ; arrivees = trajets : OK")
