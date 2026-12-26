"""Vue d'ensemble : KPI, evolution quotidienne et repartitions."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from coeur import donnees as d
from composants import ui
from composants.theme import J, alpha

j, T = J(), d.trajets()
ui.entete("Vue d'ensemble", f"Où en est le réseau ? Un trajet est en retard s'il arrive au dernier arrêt avec au moins {d.SEUIL} minutes de retard.")
with st.container(key="carte_filtres"):
    a, b, c = st.columns([3, 2, 2])
    choix = a.multiselect("Lignes", d.lignes(), key="f_ap_lignes", placeholder="Toutes les lignes", format_func=d.nom_ligne)
    dates = b.date_input("Période", (T["date"].min().date(), T["date"].max().date()), T["date"].min().date(), T["date"].max().date(), key="f_ap_dates", format="DD/MM/YYYY")
    jours = c.segmented_control("Jours", ["Tous", "Semaine", "Week-end"], default="Tous", key="f_ap_jours", width="stretch") or "Tous"
t = d.filtrer(T, choix, jours, dates)
if t.empty:
    ui.vide("Aucun trajet", "Élargissez la période ou retirez une ligne."); st.stop()

q = d.taux(t, "date"); k = len(q) // 2; x1, x2 = q.iloc[:k], q.iloc[k:]


def ecart(taux):
    """Seconde moitie de la periode choisie comparee a la premiere."""
    if len(q) < 4: return "Période trop courte pour une tendance"
    r = lambda x: x["retards"].sum() / x["trajets"].sum() if taux else x["retard_moyen"].mul(x["trajets"]).sum() / x["trajets"].sum()
    e = r(x2) - r(x1)
    txt = f"{ui.nb(abs(100 * e), 1)} point{'s' if abs(100 * e) >= 2 else ''}" if taux else f"{ui.nb(abs(e), 1)} min"
    return f'<b class="{"pire" if e > 0 else "mieux"}">{"▲" if e > 0 else "▼"} {txt}</b> entre les deux moitiés de la période'


ui.kpis([
    {"nom": "Trajets mesurés", "valeur": ui.nb(len(t)), "icone": "directions_bus", "note": f"{ui.nb(len(t) / len(q))} par jour en moyenne", "serie": q["trajets"], "aide": "Trajets dont l'arrivée a été mesurée"},
    {"nom": "Trajets en retard", "valeur": ui.nb(t["en_retard"].sum()), "icone": "running_with_errors", "note": f"{ui.nb(q['retards'].mean())} par jour en moyenne", "serie": q["retards"]},
    {"nom": "Taux de retard", "valeur": ui.pc(t["en_retard"].mean()), "icone": "percent", "note": ecart(True), "serie": q["taux"], "aide": "Trajets en retard divisés par trajets mesurés"},
    {"nom": "Retard moyen", "valeur": ui.nb(t["retard_s"].mean() / 60, 1) + " min", "icone": "timer", "note": ecart(False), "serie": q["retard_moyen"], "aide": "Une avance compte en négatif"},
    {"nom": "Lignes", "valeur": ui.nb(t["ligne_id"].nunique()), "icone": "route", "note": f"{t.groupby(['ligne_id', 'heure_depart'], observed=True).ngroups} créneaux ligne et heure"}])

g, h = st.columns([2, 1])
with g, ui.carte("tendance", "Évolution quotidienne", "Les bandes grises marquent les week-ends."):
    m = st.segmented_control("Mesure", ["Taux de retard", "Trajets en retard", "Retard moyen"], default="Taux de retard", key="f_ap_mesure", label_visibility="collapsed") or "Taux de retard"
    col, suf = {"Taux de retard": ("taux", ".1%"), "Trajets en retard": ("retards", ",.0f"), "Retard moyen": ("retard_moyen", ".1f")}[m]
    f = go.Figure(go.Scatter(x=q["date"], y=q[col], mode="lines+markers", name=m, line=dict(color=j["s1"], width=2.5), marker=dict(size=7, line=dict(color=j["surface"], width=2)), fill="tozeroy", fillcolor=alpha(j["s1"], .12),
                             customdata=q[["trajets", "retards"]], hovertemplate="<b>%{x|%d/%m/%Y}</b><br>" + m + " : %{y:" + suf + "}" + (" min" if col == "retard_moyen" else "") + "<br>%{customdata[1]:,} en retard sur %{customdata[0]:,}<extra></extra>"))
    for x in q.loc[q["date"].dt.day_of_week >= 5, "date"]:
        f.add_vrect(x0=x - np.timedelta64(12, "h"), x1=x + np.timedelta64(12, "h"), fillcolor=j["neutre"], opacity=.13, line_width=0, layer="below")
    f.update_xaxes(tickformat="%d/%m", showspikes=True, spikecolor=j["neutre"], spikethickness=1); f.update_yaxes(tickformat=".0%" if col == "taux" else "", rangemode="tozero", ticksuffix=" min" if col == "retard_moyen" else "")
    ui.figure(f, "g_tendance", 330)
with h, ui.carte("ecarts", "Écart à l'arrivée", "Répartition des trajets. À droite du trait, ils comptent en retard."):
    e = (t["retard_s"] / 60).clip(-15, 45); n, bords = np.histogram(e, bins=np.arange(-15, 46, 2.5)); mil = (bords[:-1] + bords[1:]) / 2
    f = go.Figure(go.Bar(x=mil, y=n, marker_color=[j["s2"] if x >= d.SEUIL else j["s1"] for x in mil], customdata=np.c_[bords[:-1], bords[1:], n / n.sum()], hovertemplate="De %{customdata[0]} à %{customdata[1]} min<br>%{y:,} trajets (%{customdata[2]:.1%})<extra></extra>"))
    f.add_vline(x=d.SEUIL, line=dict(color=j["texte"], width=1.5, dash="dot")); f.update_layout(bargap=.12); f.update_xaxes(ticksuffix=" min", tickvals=[-10, 0, 10, 20, 30, 40])
    ui.figure(f, "g_ecarts", 384)

g, h = st.columns([1, 1])
with g, ui.carte("lignes", "Les lignes qui cumulent le plus de retards", "Barre pâle : tous les trajets. Barre vive : trajets en retard."):
    l = d.taux(t, "ligne_id").nlargest(12, "retards")[::-1]
    f = go.Figure([go.Bar(y=l["ligne_id"], x=l["trajets"], orientation="h", name="Trajets", marker_color=j["total"], hovertemplate="Ligne %{y} : %{x:,} trajets<extra></extra>"),
                   go.Bar(y=l["ligne_id"], x=l["retards"], orientation="h", name="En retard", marker_color=j["s1"], customdata=l["taux"], text=[ui.pc(v, 0) for v in l["taux"]], textposition="outside", textfont=dict(color=j["texte"]), hovertemplate="Ligne %{y} : %{x:,} en retard (%{customdata:.1%})<extra></extra>")])
    f.update_layout(barmode="overlay"); f.update_yaxes(type="category", showgrid=False); f.update_xaxes(showgrid=True)
    ui.figure(f, "g_lignes", 400)
with h, ui.carte("niveaux", "Répartition des créneaux par niveau", d.REGLE_NIVEAUX):
    s = d.taux(t[t["heure_depart"].between(d.H0, d.H1)], ["ligne_id", "heure_depart"]); s = s[s["trajets"] >= d.MIN]
    if s.empty: ui.note(f"Aucun créneau n'atteint {d.MIN} trajets avec ces filtres : aucun niveau n'est affiché.")
    else:
        c = s["taux"].map(d.niveau).value_counts().reindex(d.NIVEAUX, fill_value=0)
        f = go.Figure(go.Pie(labels=c.index, values=c, hole=.68, sort=False, direction="clockwise", marker=dict(colors=[j[n] for n in c.index], line=dict(color=j["surface"], width=3)), textinfo="none", hovertemplate="%{label} : %{value} créneaux (%{percent})<extra></extra>"))
        f.add_annotation(text=f"<b>{ui.nb(len(s))}</b>", font=dict(size=28, color=j["texte"]), showarrow=False, y=.55); f.add_annotation(text="créneaux classés", font=dict(size=12, color=j["doux"]), showarrow=False, y=.42)
        f.update_layout(showlegend=False, margin=dict(t=8, b=8))
        p1, p2 = st.columns([1.2, 1], vertical_alignment="center")
        with p1: ui.figure(f, "g_niveaux", 290)
        with p2: st.html('<div class="defs">' + "".join(f"<span>{ui.badge(n)}</span><b>{ui.nb(v)}</b>" for n, v in c.items()) + "</div>")
        pire = s.loc[s["taux"].idxmax()]; hh = d.taux(t[t["heure_depart"].between(d.H0, d.H1)], "heure_depart"); hh = hh[hh["trajets"] >= d.MIN]; ph = hh.loc[hh["taux"].idxmax()]
        ui.note(f"Le taux le plus élevé est celui de la <b>ligne {pire['ligne_id']} à {pire['heure_depart']} h</b> : {pire['retards']} retards sur {pire['trajets']} trajets. Toutes lignes confondues, entre {d.H0} h et {d.H1} h, l'heure la plus touchée est <b>{ph['heure_depart']:.0f} h</b> ({ui.pc(ph['taux'])}).", "lightbulb")
