"""Creneaux horaires : carte de chaleur, comparaisons et detail d'une ligne lu par le cache Redis."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from coeur import donnees as d
from composants import ui
from composants.theme import J, echelle

j, T = J(), d.trajets(); C, source = d.creneaux()
ui.entete("Créneaux horaires", "À quelle heure et sur quelle ligne les bus prennent-ils du retard ? Un créneau réunit une ligne et une heure de départ.", [("database", source)])
with st.container(key="carte_filtres"):
    a, b, c = st.columns([3, 2.4, 1.6])
    choix = a.multiselect("Lignes", d.lignes(), key="f_cr_lignes", placeholder="Les plus touchées", format_func=d.nom_ligne)
    heures = b.slider("Heure de départ", 0, 23, (d.H0, d.H1), key="f_cr_heures", format="%d h")
    top = c.selectbox("Nombre de lignes", [15, 25, 40], key="f_cr_top", disabled=bool(choix))
s = C[C["heure"].between(*heures)]; s = s[s["ligne_id"].isin(choix)] if choix else s
fiables = s[(s["nb_trajets"] >= d.MIN) & s["heure"].between(d.H0, d.H1)]
if s.empty: ui.vide("Aucun créneau", "Élargissez la plage horaire."); st.stop()

with ui.carte("chaleur", "Taux de retard par ligne et par heure", f"Case vide : moins de {d.MIN} trajets, le taux serait trop fragile. Lignes triées par nombre de retards."):
    ordre = s.groupby("ligne_id")["nb_retards"].sum().nlargest(top if not choix else 200).index.tolist()
    v = s[s["ligne_id"].isin(ordre) & (s["nb_trajets"] >= d.MIN)]
    axe = range(heures[0], heures[1] + 1); p = lambda col: v.pivot(index="ligne_id", columns="heure", values=col).reindex(index=ordre[::-1], columns=axe)
    f = go.Figure(go.Heatmap(z=p("taux_retard"), x=[f"{h} h" for h in axe], y=ordre[::-1], customdata=pd.concat({k: p(k) for k in ("nb_retards", "nb_trajets")}, axis=1).to_numpy().reshape(len(ordre), 2, -1).transpose(0, 2, 1), colorscale=echelle(), zmin=0, zmax=.6, xgap=2, ygap=2, hoverongaps=False,
                             colorbar=dict(tickformat=".0%", thickness=10, outlinewidth=0, tickfont=dict(color=j["doux"]), title=dict(text="Taux", font=dict(color=j["doux"]))), hovertemplate="<b>Ligne %{y} à %{x}</b><br>Taux : %{z:.1%}<br>%{customdata[0]} retards sur %{customdata[1]} trajets<extra></extra>"))
    f.update_yaxes(type="category", showgrid=False, dtick=1); f.update_xaxes(side="top", type="category")
    ui.figure(f, "g_chaleur", 110 + 23 * len(ordre))

g, h = st.columns(2)
with g, ui.carte("volumes", "Trajets et retards par heure", "La barre vive fait partie de la barre pâle."):
    q = s.groupby("heure")[["nb_trajets", "nb_retards"]].sum().reset_index(); q["taux"] = q["nb_retards"] / q["nb_trajets"]
    f = go.Figure([go.Bar(x=q["heure"], y=q["nb_trajets"], name="Tous les trajets", marker_color=j["total"], hovertemplate="%{x} h : %{y:,} trajets<extra></extra>"),
                   go.Bar(x=q["heure"], y=q["nb_retards"], name="En retard", marker_color=j["s1"], customdata=q["taux"], hovertemplate="%{x} h : %{y:,} en retard (%{customdata:.1%})<extra></extra>")])
    f.update_layout(barmode="overlay", bargap=.25); f.update_xaxes(ticksuffix=" h"); ui.figure(f, "g_volumes", 340)
t = d.filtrer(T, choix, heures=heures)
with h, ui.carte("profil", "Profil horaire : semaine et week-end", f"Heures avec au moins {d.MIN} trajets."):
    f = go.Figure()
    for nom, c in (("Semaine", j["s1"]), ("Week-end", j["s2"])):
        q = d.taux(d.filtrer(t, jours=nom), "heure_depart"); q = q[q["trajets"] >= d.MIN]
        f.add_trace(go.Scatter(x=q["heure_depart"], y=q["taux"], name=nom, mode="lines+markers", line=dict(color=c, width=2.5), marker=dict(size=7, symbol="circle" if nom == "Semaine" else "diamond", line=dict(color=j["surface"], width=1.5)), customdata=q[["retards", "trajets"]], hovertemplate=nom + ", %{x} h : %{y:.1%}<br>%{customdata[0]:,} sur %{customdata[1]:,}<extra></extra>"))
    f.update_xaxes(ticksuffix=" h"); f.update_yaxes(tickformat=".0%", rangemode="tozero"); ui.figure(f, "g_profil", 340)

g, h = st.columns(2)
with g, ui.carte("semaine", "Taux de retard par jour et par heure", "Tous les trajets des lignes choisies."):
    q = d.taux(t, ["jour", "heure_depart"]); q = q[q["trajets"] >= d.MIN]; z = q.pivot(index="jour", columns="heure_depart", values="taux").reindex(index=range(7, 0, -1))
    n = q.pivot(index="jour", columns="heure_depart", values="trajets").reindex_like(z)
    f = go.Figure(go.Heatmap(z=z, x=[f"{i} h" for i in z.columns], y=[d.JOURS[i - 1] for i in z.index], customdata=n, colorscale=echelle(), zmin=0, xgap=2, ygap=2, hoverongaps=False, showscale=False, hovertemplate="<b>%{y} %{x}</b><br>%{z:.1%} de %{customdata:,} trajets<extra></extra>"))
    f.update_yaxes(showgrid=False); f.update_xaxes(type="category"); ui.figure(f, "g_semaine", 330)
with h, ui.carte("pires", "Créneaux les plus problématiques", f"Au moins {d.MIN} trajets, départ entre {d.H0} h et {d.H1} h."):
    tri = st.segmented_control("Classer par", ["Taux de retard", "Nombre de retards"], default="Taux de retard", key="f_cr_tri", label_visibility="collapsed") or "Taux de retard"
    v = fiables.nlargest(30, ["taux_retard", "nb_retards"] if tri == "Taux de retard" else ["nb_retards", "taux_retard"])
    if v.empty: ui.note("Aucun créneau n'a assez de trajets avec ces filtres.")
    else: ui.tableau(v.to_dict("records"), {"ligne_id": ("Ligne", None, False), "heure": ("Départ", lambda x: f"{x} h", False), "nb_retards": ("En retard", ui.nb, True), "nb_trajets": ("Trajets", ui.nb, True), "taux_retard": ("Taux", ui.jauge, True)}, 278)

with ui.carte("ligne", "Fiche d'une ligne", "Cette fiche est lue par le cache Redis du projet : la première lecture vient de MongoDB, les suivantes de Redis pendant 60 secondes." if source == "MongoDB" else "Créneaux de la ligne, tels que MongoDB les a exportés."):
    toutes = d.lignes(); a, b = st.columns([1, 2], vertical_alignment="bottom")
    l = a.selectbox("Ligne", toutes, index=toutes.index("28") if "28" in toutes else 0, key="f_cr_fiche", format_func=d.nom_ligne)
    q, src, ms = d.creneaux_ligne(l)
    with b: ui.note(f"Lu depuis <b>{src}</b> en {ui.nb(ms, 1)} ms", "bolt", "Faible" if src == "Redis" else None)
    q["ok"] = (q["nb_trajets"] >= d.MIN) & q["heure"].between(d.H0, d.H1)
    f = go.Figure()
    for ok, nom, c in ((True, "Classé", j["s1"]), (False, "Non classé", j["neutre"])):
        u = q[q["ok"] == ok]
        if len(u): f.add_trace(go.Bar(x=u["heure"], y=u["taux_retard"], name=nom, marker_color=c, customdata=u[["nb_retards", "nb_trajets", "retard_moyen_min"]], hovertemplate="<b>%{x} h</b> : %{y:.1%}<br>%{customdata[0]} retards sur %{customdata[1]} trajets<br>Retard moyen : %{customdata[2]:.1f} min<extra></extra>"))
    f.add_hline(y=d.taux_global(), line=dict(color=j["texte"], dash="dot", width=1.5), annotation=dict(text=f"Moyenne du réseau : {ui.pc(d.taux_global())}", font=dict(color=j["doux"]), xanchor="right"))
    f.update_xaxes(ticksuffix=" h"); f.update_yaxes(tickformat=".0%"); ui.figure(f, "g_fiche", 320)
    ui.telecharger(q.drop(columns=["ok", "par_jour", "_id"], errors="ignore"), f"creneaux_ligne_{l}.csv", "dl_ligne")
