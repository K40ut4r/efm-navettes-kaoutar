"""Carte du reseau : traces et arrets places aux coordonnees officielles MBTA."""
import numpy as np
import plotly.graph_objects as go
from coeur import donnees as d

from composants.theme import J, alpha

# Ordres verifies pour les principales formes de daltonisme ; la legende nomme chaque ligne.
CATEGORIES = {"sombre": ["#4f8dff", "#e76624", "#14a08d", "#d28e05", "#e24d8b", "#9887ef"], "clair": ["#2563eb", "#f47230", "#0d9488", "#f2a600", "#c2337a", "#6a4ce2"]}


def construire(par_ligne, par_arret, choix, par_couleur, fond, theme):
    """par_ligne : taux par (ligne, sens) ; par_arret : passages agreges par arret."""
    j, r, f = J(), d.reseau(), go.Figure()
    couleurs = dict(zip(choix, CATEGORIES[theme]))
    groupes = {}
    for l in par_ligne.itertuples():
        for p in [r["lignes"][l.ligne_id]["traces"].get(l.direction)]:
            if p: groupes.setdefault(l.ligne_id if par_couleur else d.niveau(l.taux), []).append((l, np.array(p)))
    ordre = choix if par_couleur else d.NIVEAUX
    for g in (x for x in ordre if x in groupes):
        lat, lon, info, ids = [], [], [], []
        for l, p in groupes[g]:
            txt = f"<b>Ligne {l.ligne_id}</b> ({'aller' if l.direction == 'Outbound' else 'retour'})<br>{l.retards} retards sur {l.trajets} trajets<br>Taux : {100 * l.taux:.1f} %, niveau {d.niveau(l.taux).lower()}".replace(".", ",")
            lat += [*p[:, 0], None]; lon += [*p[:, 1], None]; info += [txt] * (len(p) + 1); ids += [["ligne", l.ligne_id]] * (len(p) + 1)
        c = couleurs[g] if par_couleur else j[g]
        f.add_trace(go.Scattermap(lat=lat, lon=lon, mode="lines+markers", marker=dict(size=9, opacity=0, color=c), unselected=dict(marker=dict(opacity=0)), selected=dict(marker=dict(opacity=0)), name=f"Ligne {g}" if par_couleur else g, legendrank=ordre.index(g), line=dict(width=4 if choix else 2 + .6 * d.NIVEAUX.index(g), color=c), opacity=.9 if choix else .72, text=info, customdata=ids, hovertemplate="%{text}<br>Cliquez pour le détail<extra></extra>"))
    for n in (x for x in d.NIVEAUX if not par_couleur and x not in groupes):  # legende complete : un arret peut avoir ce niveau
        f.add_trace(go.Scattermap(lat=[None], lon=[None], mode="lines", name=n, legendrank=d.NIVEAUX.index(n), line=dict(color=j[n], width=3)))
    a = par_arret
    if len(a):
        taille = 6 + 13 * np.sqrt(a["n"] / a["n"].max()) if choix else np.full(len(a), 5.5)
        f.add_trace(go.Scattermap(lat=a["lat"], lon=a["lon"], mode="markers", name="Arrêts", showlegend=False, marker=dict(size=taille + 3, color=j["surface"]), hoverinfo="skip"))
        f.add_trace(go.Scattermap(lat=a["lat"], lon=a["lon"], mode="markers", name="Arrêts mesurés", showlegend=False, marker=dict(size=taille, color=[j[d.niveau(x)] for x in a["taux"]]), customdata=a[["stop_id", "nom", "ville", "n", "tard", "taux"]],
                                  hovertemplate="<b>%{customdata[1]}</b><br>%{customdata[2]}<br>%{customdata[4]:,} passages en retard sur %{customdata[3]:,} (%{customdata[5]:.1%})<br>Cliquez pour le détail<extra></extra>"))
    sens = set(par_ligne["direction"]); bouts = [{r["lignes"][l]["terminus"][x][i] for l in choix for x in r["lignes"][l]["terminus"] if x in sens} for i in (0, 1)]
    for nom, ids, c in (("Départ", bouts[0] - bouts[1], j["s1"]), ("Arrivée", bouts[1] - bouts[0], j["s2"]), ("Départ et arrivée", bouts[0] & bouts[1], j["s3"])):
        pts = [r["arrets"][x] for x in ids if x in r["arrets"]]
        if pts: f.add_trace(go.Scattermap(lat=[p["lat"] for p in pts], lon=[p["lon"] for p in pts], mode="markers", name=nom, legendrank=10, marker=dict(size=32, color=c, opacity=.42), hoverinfo="skip"))
    if choix and len(a):
        la, lo = a["lat"], a["lon"]; etendue = max(la.max() - la.min(), (lo.max() - lo.min()) * .6, .01)
        vue = dict(center=dict(lat=(la.max() + la.min()) / 2, lon=(lo.max() + lo.min()) / 2), zoom=float(np.clip(np.log2(290 / etendue), 9, 14)))
    else: vue = dict(center=dict(lat=42.345, lon=-71.075), zoom=10.6)
    style = j["carte"] if fond else {"version": 8, "sources": {}, "layers": [{"id": "fond", "type": "background", "paint": {"background-color": j["surface2"]}}]}
    f.update_layout(map=dict(style=style, **vue), margin=dict(l=0, r=0, t=0, b=0), legend=dict(orientation="v", x=.012, y=.985, yanchor="top", bgcolor=alpha(j["surface"], .92), bordercolor=j["bord"], borderwidth=1, font=dict(color=j["texte"])))
    return f
