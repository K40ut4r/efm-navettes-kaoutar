"""Carte interactive : lignes, arrets, departs et arrivees."""
import plotly.graph_objects as go
import streamlit as st
from coeur import donnees as d
from composants import carte, ui
from composants.theme import J

j, R, A, T = J(), d.reseau(), d.arrets(), d.trajets()
ui.entete("Carte du réseau", "Quelles lignes et quels arrêts concentrent les retards ? Choisissez une ligne, ou cliquez sur un tracé ou un arrêt.", [("verified", "Positions officielles, avril 2024")])
with st.container(key="carte_filtres"):
    a, b, c, e = st.columns([3, 2.4, 1.6, 1.6])
    choix = a.multiselect("Lignes (6 au plus)", d.lignes(), key="f_ca_lignes", placeholder="Tout le réseau", max_selections=6, format_func=d.nom_ligne)
    heures = b.slider("Heure de départ", 0, 23, (0, 23), key="f_ca_heures", format="%d h")
    sens = c.selectbox("Sens", ["Tous", "Outbound", "Inbound"], key="f_ca_sens", format_func={"Tous": "Les deux", "Outbound": "Aller (Outbound)", "Inbound": "Retour (Inbound)"}.get)
    couleur = e.selectbox("Couleur des tracés", ["Niveau de retard", "Ligne"], key="f_ca_couleur", disabled=not choix, help="Pour colorer par ligne, choisissez d'abord une à six lignes.")
    fond = st.toggle("Afficher les rues (connexion Internet nécessaire)", True, key="f_ca_fond")

t = d.filtrer(T, choix, heures=heures, sens=sens)
x = A[A["heure"].between(*heures)]
if choix: x = x[x["ligne_id"].isin(choix)]
if sens != "Tous": x = x[x["direction"] == sens]
s = x.groupby("stop_id")[["n", "tard"]].sum().query("n > 0").reset_index(); total = s["n"].sum()
s = s[s["stop_id"].isin(R["arrets"])]
for k in ("nom", "ville", "lat", "lon"): s[k] = s["stop_id"].map(lambda i: R["arrets"][i][k])
s["taux"] = s["tard"] / s["n"]
if t.empty:
    ui.vide("Aucun trajet", "Aucun départ dans cette plage horaire pour ces lignes."); st.stop()

g, h = st.columns([2.3, 1])
with g, ui.carte("plan"):
    fig = carte.construire(d.taux(t, ["ligne_id", "direction"]).query("trajets > 0"), s, choix, couleur == "Ligne" and bool(choix), fond, st.session_state.theme)
    clic = ui.figure(fig, f"g_carte_{'_'.join(choix)}", 640, on_select="rerun", selection_mode="points", config={**ui.CONFIG, "scrollZoom": True})
    st.caption(("Les halos marquent les arrêts de départ et d'arrivée. " if choix else "") + "Couleur d'un arrêt : part des passages avec au moins 10 minutes de retard. " + d.REGLE_NIVEAUX)
points = [p["customdata"] for p in clic.selection.points if p.get("customdata")] if clic else []
with h, ui.carte("detail"):
    ligne_clic = str(points[0][1]) if points and points[0][0] == "ligne" else None
    if points and not ligne_clic:
        i = str(points[0][0]); p = R["arrets"].get(i); u = x[x["stop_id"] == i]
        st.html(f'<div class="titre"><h3>{p["nom"]}</h3><p>{p["ville"]}, arrêt n° {i}</p></div>')
        n, k = int(u["n"].sum()), int(u["tard"].sum())
        st.html(f'<div class="defs"><span>Niveau</span><b>{ui.badge(k / n)}</b><span>Passages mesurés</span><b>{ui.nb(n)}</b><span>En retard</span><b>{ui.nb(k)} ({ui.pc(k / n)})</b><span>Retard moyen</span><b>{ui.nb(u["somme"].sum() / n, 1)} min</b><span>Lignes</span><b>{", ".join(sorted(u["ligne_id"].unique(), key=d.cle_ligne)[:8])}</b><span>Position</span><b>{p["lat"]:.4f}, {p["lon"]:.4f}</b></div>')
        v = u.groupby("heure")[["n", "tard"]].sum().reset_index(); v = v[(v["n"] >= 5) & v["heure"].between(d.H0, d.H1)]; v["taux"] = v["tard"] / v["n"]
        f = go.Figure(go.Bar(x=v["heure"], y=v["taux"], marker_color=j["s1"], customdata=v[["tard", "n"]], hovertemplate="%{x} h : %{y:.1%}<br>%{customdata[0]} sur %{customdata[1]} passages<extra></extra>"))
        f.update_xaxes(ticksuffix=" h", nticks=6); f.update_yaxes(tickformat=".0%"); f.update_layout(title=dict(text="Retards selon l'heure de départ du trajet", font=dict(size=13)))
        ui.figure(f, "g_arret", 240); st.caption("Heures avec au moins 5 passages, de 5 h à 23 h. Double-cliquez sur la carte pour fermer cette fiche.")
    elif choix or ligne_clic:
        l = ligne_clic or choix[0] if ligne_clic or len(choix) == 1 else st.selectbox("Détail de la ligne", choix, key="f_ca_detail", format_func=d.nom_ligne)
        u, q = t[t["ligne_id"] == l], R["lignes"][l]
        st.html(f'<div class="titre"><h3>Ligne {l}</h3><p>{q["nom"] or "Nom absent du fichier officiel"}</p></div>')
        if u.empty: ui.note("Aucun trajet de cette ligne dans cette plage.")
        else:
            st.html(f'<div class="defs"><span>Niveau</span><b>{ui.badge(u["en_retard"].mean())}</b><span>Trajets</span><b>{ui.nb(len(u))}</b><span>En retard</span><b>{ui.nb(u["en_retard"].sum())} ({ui.pc(u["en_retard"].mean())})</b><span>Retard moyen</span><b>{ui.nb(u["retard_s"].mean() / 60, 1)} min</b><span>Durée prévue médiane</span><b>{ui.nb(u["duree_prevue_min"].median())} min</b></div>')
            for z, (o, a2) in q["terminus"].items():
                if sens in ("Tous", z):
                    nom = lambda i: R["arrets"].get(i, {}).get("nom", f"arrêt {i}, sans position")
                    ui.note(f"<b>{'Aller' if z == 'Outbound' else 'Retour'}</b><br>Départ : {nom(o)}<br>Arrivée : {nom(a2)}", "trip_origin")
        if not q["traces"]: ui.note("Le fichier officiel ne donne pas de tracé pour cette ligne. Elle n'est donc pas dessinée.", "wrong_location")
    else:
        st.html('<div class="titre"><h3>Lignes au taux le plus élevé</h3><p>Dans la plage horaire choisie, à partir de 30 trajets.</p></div>')
        v = d.taux(t, "ligne_id"); v = v[v["trajets"] >= d.MIN].nlargest(12, "taux")
        ui.tableau(v.to_dict("records"), {"ligne_id": ("Ligne", None, False), "trajets": ("Trajets", ui.nb, True), "taux": ("Taux", ui.jauge, True)}, 500)
sans = [l for l in (choix or d.lignes()) if not R["lignes"][l]["traces"]]
ui.note(f"<b>{len(s)} arrêts affichés</b>, soit {ui.pc(s['n'].sum() / total)} des passages de la sélection. Les positions viennent de l'horaire officiel MBTA des 16 et 17 avril 2024. "
        + (f"Lignes sans tracé officiel : {', '.join(sans)}. " if sans else "") + "Un arrêt sans position officielle n'est pas affiché : aucune position n'est estimée.", "verified")
