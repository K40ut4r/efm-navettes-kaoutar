"""Extrait les positions reelles des arrets et les traces des lignes de l'horaire officiel MBTA d'avril 2024 (GTFS).

Une position absente du fichier officiel reste absente : rien n'est estime.
"""
import json
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

os.environ["EFM_PREPARATION"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coeur.chemins import F_ARRETS, F_RESEAU, GTFS, GTFS_URL

if not GTFS.exists():
    GTFS.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(GTFS_URL, GTFS)
z = zipfile.ZipFile(GTFS)
lire = lambda n, c: pd.read_csv(z.open(n), dtype=str, usecols=c)
arrets = pd.read_parquet(F_ARRETS)


def simplifier(p, tol=6e-5):
    """Douglas-Peucker : garde la forme du trace avec moins de points (tolerance d'environ 6 m)."""
    garde = np.zeros(len(p), bool); garde[[0, -1]] = True; pile = [(0, len(p) - 1)]
    q = p * [1, .74]
    while pile:
        a, b = pile.pop()
        if b - a < 2: continue
        d = q[b] - q[a]; n = np.hypot(*d); v = q[a + 1:b] - q[a]
        e = np.abs(d[0] * v[:, 1] - d[1] * v[:, 0]) / n if n else np.hypot(*v.T)
        i = int(e.argmax())
        if e[i] > tol: garde[a + 1 + i] = True; pile += [(a, a + 1 + i), (a + 1 + i, b)]
    return p[garde]


s = lire("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "municipality"]).dropna(subset=["stop_lat", "stop_lon"]).set_index("stop_id")
stops = {i: {"nom": s.at[i, "stop_name"], "lat": float(s.at[i, "stop_lat"]), "lon": float(s.at[i, "stop_lon"]), "ville": s.at[i, "municipality"] if isinstance(s.at[i, "municipality"], str) else ""}
         for i in arrets["stop_id"].unique() if i in s.index}
r = lire("routes.txt", ["route_id", "route_short_name", "route_long_name", "route_type"]); r = r[r["route_type"].eq("3")]
par_nom = {**dict(zip(r["route_id"], r["route_id"])), **{k: v for k, v in zip(r["route_short_name"], r["route_id"]) if isinstance(k, str)}}
noms = r.set_index("route_id")["route_long_name"].to_dict()
rp = lire("route_patterns.txt", ["route_id", "direction_id", "route_pattern_typicality", "route_pattern_sort_order", "representative_trip_id"])
rp = rp.assign(t=rp["route_pattern_typicality"].astype(int).replace(0, 9), o=rp["route_pattern_sort_order"].astype(int)).sort_values(["t", "o"]).drop_duplicates(["route_id", "direction_id"])
formes = lire("trips.txt", ["trip_id", "shape_id"]).set_index("trip_id")["shape_id"]
rp["shape_id"] = rp["representative_trip_id"].map(formes)
lignes = {l: par_nom.get(l.lstrip("0")) for l in arrets["ligne_id"].unique()}
rp = rp[rp["route_id"].isin(set(lignes.values()))].dropna(subset=["shape_id"])
sh = lire("shapes.txt", ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]); sh = sh[sh["shape_id"].isin(rp["shape_id"])]
sh = sh.astype({"shape_pt_lat": float, "shape_pt_lon": float, "shape_pt_sequence": int}).sort_values(["shape_id", "shape_pt_sequence"])
traces = {k: simplifier(g[["shape_pt_lat", "shape_pt_lon"]].to_numpy()).round(5) for k, g in sh.groupby("shape_id")}

SENS = {"0": "Outbound", "1": "Inbound"}
sortie, bons, total = {}, 0, 0
for l, rid in sorted(lignes.items()):
    x = {"nom": noms.get(rid) if rid else None, "traces": {}, "terminus": {}}
    for d in ("Outbound", "Inbound"):
        a = arrets[(arrets["ligne_id"] == l) & (arrets["direction"] == d)].groupby("stop_id")[["departs", "arrivees"]].sum()
        if len(a): x["terminus"][d] = [a["departs"].idxmax(), a["arrivees"].idxmax()]
    for f in rp[rp["route_id"].eq(rid)].itertuples():
        d, p = SENS[f.direction_id], traces[f.shape_id]; x["traces"][d] = p.tolist()
        t = [stops.get(i) for i in x["terminus"].get(d, [])]
        if len(t) == 2 and all(t):  # controle du sens : le depart observe doit etre plus proche du debut du trace
            e = lambda u, v: np.hypot(u["lat"] - v[0], (u["lon"] - v[1]) * .74); total += 1
            bons += e(t[0], p[0]) + e(t[1], p[-1]) < e(t[0], p[-1]) + e(t[1], p[0])
    sortie[l] = x
sans = sorted(l for l, x in sortie.items() if not x["traces"]); abs_ = sorted(set(arrets["stop_id"]) - set(stops))
couv = arrets.loc[arrets["stop_id"].isin(stops), "n"].sum() / arrets["n"].sum()
F_RESEAU.write_text(json.dumps({"source": GTFS_URL, "version": "MBTA GTFS, printemps 2024 (16-17 avril 2024)", "arrets": stops, "lignes": sortie, "lignes_sans_trace": sans,
                                "arrets_sans_position": abs_, "part_passages_localises": round(float(couv), 4)}, ensure_ascii=False), encoding="utf-8")
print(f"{len(stops)} arrets places, {len(abs_)} sans position ; {len(sortie) - len(sans)} lignes tracees, sans trace : {sans} ; passages places {couv:.2%}")
print(f"sens du trace coherent avec les donnees : {bons}/{total} ; {F_RESEAU.stat().st_size / 1e6:.2f} Mo")
