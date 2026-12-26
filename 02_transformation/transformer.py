"""Etape 2 - Passer d'une ligne par passage a une ligne par trajet (service_date + half_trip_id)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import PASSAGES, SEUIL_RETARD_MIN, TRAJETS

CLE = ["service_date", "half_trip_id"]


def transformer(p):
    p = p.copy()
    p["time_point_order"] = p["time_point_order"].astype(int)
    p["t_prevu"] = pd.to_datetime(p["scheduled"], format="ISO8601", utc=True)
    p["t_reel"] = pd.to_datetime(p["actual"], format="ISO8601", utc=True)
    d = p[p["point_type"].eq("Startpoint")].set_index(CLE)
    f = p[p["point_type"].eq("Endpoint")].set_index(CLE).reindex(d.index)

    secondes = (f["t_reel"] - f["t_prevu"]).dt.total_seconds()
    t = pd.DataFrame({
        "ligne_id": d["route_id"],
        "direction": d["direction_id"],
        "type_suivi": d["standard_type"],
        "heure_depart": d["t_prevu"].dt.hour,
        "depart_prevu": d["t_prevu"].dt.strftime("%H:%M"),
        "duree_prevue_min": ((f["t_prevu"] - d["t_prevu"]).dt.total_seconds() / 60).astype(int),
        "nb_arrets": f["time_point_order"],
        "retard_depart_s": (d["t_reel"] - d["t_prevu"]).dt.total_seconds().astype("Int64"),
        "retard_s": secondes.astype("Int64"),
        "en_retard": (secondes >= SEUIL_RETARD_MIN * 60).astype(int),
    })
    return t.sort_index().reset_index()


if __name__ == "__main__":
    t = transformer(pd.read_csv(PASSAGES, dtype=str))
    assert not t.duplicated(CLE).any(), "un trajet apparait deux fois"
    assert t["retard_s"].notna().all()
    t.to_csv(TRAJETS, index=False, lineterminator="\n")
    print(f"{len(t):,} trajets, {t['en_retard'].sum():,} en retard ({t['en_retard'].mean():.2%})")
    print(f"{t.groupby(['ligne_id', 'heure_depart']).ngroups:,} creneaux ; {TRAJETS.stat().st_size:,} octets")
