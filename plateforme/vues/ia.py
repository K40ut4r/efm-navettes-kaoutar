"""Centre de prediction : comparaison des deux modeles, importance des variables, simulateur de risque."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from coeur import donnees as d
from composants import ui
from composants.theme import J

j = J(); (I, P), (M, source) = d.ia(), d.mesures()
COUL = {"foret_aleatoire": j["s1"], "gradient_boosting": j["s2"], "reference": j["neutre"]}
VARS = {"ligne_id": "Ligne", "direction": "Sens", "heure_depart": "Heure de départ", "jour": "Jour", "duree_prevue_min": "Durée prévue", "nb_arrets": "Points de contrôle"}
NOMS = {"precision": "Précision", "rappel": "Rappel", "f1": "F1", "pr_auc": "PR-AUC"}
y = P["en_retard"].to_numpy()
ui.entete("Centre de prédiction", "Les deux modèles repèrent-ils les trajets qui seront en retard ? Ils sont testés du 23 au 30 avril, sur des trajets qu'ils n'ont jamais vus.", [("database", source)])
ref = M["reference"]["mesures"]["pr_auc"]
ui.kpis([{"nom": d.MODELES[n], "valeur": ui.nb(M[n]["mesures"]["pr_auc"], 3), "icone": i, "aide": "PR-AUC : 1 est parfait, le hasard donne le taux de retard du test", "note": f'PR-AUC, soit <b class="mieux">+{ui.nb(100 * (M[n]["mesures"]["pr_auc"] / ref - 1))} %</b> par rapport à la référence' if n != "reference" else "PR-AUC du simple taux passé du créneau"} for n, i in (("gradient_boosting", "stacked_line_chart"), ("foret_aleatoire", "forest"), ("reference", "history"))]
        + [{"nom": "Trajets de test", "valeur": ui.nb(len(P)), "icone": "science", "note": f"dont {ui.pc(y.mean())} en retard, le niveau du hasard"}])

g, h = st.columns(2)
with g, ui.carte("mesures", "Mesures sur le test", "Chaque modèle utilise le seuil choisi sur la période de validation."):
    f = go.Figure([go.Bar(x=list(NOMS.values()), y=[M[n]["mesures"][k] for k in NOMS], name=d.MODELES[n], marker_color=COUL[n], text=[ui.nb(M[n]["mesures"][k], 2) for k in NOMS], textposition="outside", textfont=dict(color=j["texte"], size=11), hovertemplate="%{x} : %{y:.3f}<extra>" + d.MODELES[n] + "</extra>") for n in COUL])
    f.update_layout(barmode="group", bargap=.28, bargroupgap=.08); f.update_yaxes(range=[0, .58]); ui.figure(f, "g_mesures", 350)
with h, ui.carte("courbe", "Précision selon le rappel", "Plus la courbe est haute, mieux le modèle trouve les retards sans fausse alerte."):
    f = go.Figure([go.Scatter(x=I["courbes"][n]["rappel"], y=I["courbes"][n]["precision"], name=d.MODELES[n], mode="lines", line=dict(color=COUL[n], width=2.5, dash="dot" if n == "reference" else "solid"), hovertemplate="Rappel %{x:.0%}, précision %{y:.0%}<extra>" + d.MODELES[n] + "</extra>") for n in COUL])
    f.add_hline(y=I["taux_test"], line=dict(color=j["faible"], width=1, dash="dash"), annotation=dict(text="Hasard", font=dict(color=j["doux"]), xanchor="left", x=.02)); f.update_xaxes(tickformat=".0%", title="Rappel", range=[0, 1]); f.update_yaxes(tickformat=".0%", title="Précision", range=[0, 1])
    ui.figure(f, "g_courbe", 350)

with ui.carte("simulateur", "Simuler un départ", "Les deux modèles calculent le risque d'arriver avec au moins 10 minutes de retard."):
    T = d.trajets(); a, b, c, e = st.columns([2.4, 1.6, 1.2, 1.4]); L = d.lignes()
    l = a.selectbox("Ligne", L, index=L.index("28") if "28" in L else 0, key="f_ia_ligne", format_func=d.nom_ligne); u = T[T["ligne_id"] == l]
    s = b.selectbox("Sens", sorted(u["direction"].unique(), reverse=True), key="f_ia_sens", format_func={"Outbound": "Aller (Outbound)", "Inbound": "Retour (Inbound)"}.get)
    H = sorted(u.loc[u["direction"] == s, "heure_depart"].unique().tolist()); hh = c.selectbox("Départ", H, index=H.index(17) if 17 in H else 0, key="f_ia_heure", format_func=lambda x: f"{x} h")
    jj = e.selectbox("Jour", range(1, 8), index=3, key="f_ia_jour", format_func=lambda i: ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"][i - 1])
    with st.spinner("Calcul des deux prédictions…"): r = d.predire(l, s, hh, jj)
    cols = st.columns([1, 1, 1.25], vertical_alignment="center")
    for col, n in zip(cols, ("foret_aleatoire", "gradient_boosting")):
        f = go.Figure(go.Indicator(mode="gauge+number", value=100 * r[n], number=dict(suffix=" %", valueformat=".1f", font=dict(size=34, color=j["texte"])), title=dict(text=d.MODELES[n], font=dict(size=13, color=j["doux"])),
                                   gauge=dict(axis=dict(range=[0, 100], tickvals=[0, 25, 50, 75, 100], tickfont=dict(color=j["faible"])), bar=dict(color=j[d.niveau(r[n])], thickness=.72), bgcolor=j["surface2"], borderwidth=0, threshold=dict(value=100 * d.taux_global(), line=dict(color=j["texte"], width=2), thickness=.85))))
        f.update_layout(margin=dict(l=28, r=28, t=48, b=6))
        with col: ui.figure(f, f"g_jauge_{n}", 215); st.html(f'<div style="text-align:center">{ui.badge(r[n])}</div>')
    with cols[2]:
        vu = f"{r['retards']} retards sur {r['vus']} trajets, soit {ui.pc(r['retards'] / r['vus'])}" if r["vus"] else "aucun trajet observé ce jour-là"
        ui.note(f"<b>Observé en avril</b><br>Même créneau, même jour : {vu}.<br>Tous les jours : {r['retards_tous']} sur {r['vus_tous']} ({ui.pc(r['retards_tous'] / r['vus_tous'])}).", "fact_check")
        st.caption(f"Trait sur la jauge : moyenne du réseau ({ui.pc(d.taux_global())}). Trajet type : {r['duree']} min et {r['points']} points de contrôle, médianes des trajets réels. Les modèles ont appris sur avril jusqu'au 22.")

g, h = st.columns(2)
with g, ui.carte("importance", "Variables les plus utiles", "Baisse de la PR-AUC quand on mélange la variable. Plus la barre est longue, plus le modèle en dépend."):
    o = sorted(VARS, key=lambda v: I["importance"]["foret_aleatoire"][v])
    f = go.Figure([go.Bar(y=[VARS[v] for v in o], x=[I["importance"][n][v] for v in o], orientation="h", name=d.MODELES[n], marker_color=COUL[n], hovertemplate="%{y} : %{x:.3f}<extra>" + d.MODELES[n] + "</extra>") for n in ("gradient_boosting", "foret_aleatoire")])
    f.update_layout(barmode="group", bargap=.3, legend_traceorder="reversed"); f.update_xaxes(showgrid=True); f.update_yaxes(showgrid=False); ui.figure(f, "g_importance", 370)
with h, ui.carte("calibration", "Le risque annoncé est-il réaliste ?", "Trajets de test groupés par risque prédit. Un modèle parfait suit la diagonale."):
    f = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=j["faible"], dash="dash", width=1), name="Idéal", hoverinfo="skip"))
    for n in ("foret_aleatoire", "gradient_boosting"):
        k = np.minimum((P[n] * 10).astype(int), 9); q = P.assign(k=k).groupby("k").agg(p=(n, "mean"), r=("en_retard", "mean"), n=("en_retard", "size")); q = q[q["n"] >= d.MIN]
        f.add_trace(go.Scatter(x=q["p"], y=q["r"], name=d.MODELES[n], mode="lines+markers", line=dict(color=COUL[n], width=2.5), marker=dict(size=9, line=dict(color=j["surface"], width=2)), customdata=q["n"], hovertemplate="Risque prédit %{x:.0%}, retards observés %{y:.0%}<br>%{customdata:,} trajets<extra>" + d.MODELES[n] + "</extra>"))
    m = 1; f.update_xaxes(tickformat=".0%", title="Risque prédit", range=[0, m], showgrid=True); f.update_yaxes(tickformat=".0%", title="Retards observés", range=[0, m]); ui.figure(f, "g_calibration", 370)

with ui.carte("seuil", "Régler le seuil d'alerte", "Un seuil bas trouve plus de retards, mais déclenche plus de fausses alertes."):
    a, b = st.columns([1, 2]); n = a.selectbox("Modèle", ["gradient_boosting", "foret_aleatoire"], key="f_ia_modele", format_func=d.MODELES.get)
    s0 = M[n]["mesures"]["seuil"]; x = b.slider("Seuil d'alerte", .05, .70, round(s0, 3), .001, key=f"f_ia_seuil_{n}", format="%.3f", help=f"Seuil du projet : {ui.nb(s0, 3)}")
    z = P[n].to_numpy() >= x; vp, fp, fn, vn = (int(v.sum()) for v in (z & (y == 1), z & (y == 0), ~z & (y == 1), ~z & (y == 0)))
    pr, ra = vp / max(vp + fp, 1), vp / (vp + fn)
    c1, c2 = st.columns([1.1, 1], vertical_alignment="center")
    with c1:
        f = go.Figure(go.Heatmap(z=[[fn / (fn + vp), vp / (fn + vp)], [vn / (vn + fp), fp / (vn + fp)]], x=["Prédit à l'heure", "Prédit en retard"], y=["Vraiment en retard", "Vraiment à l'heure"], colorscale=[[0, j["surface2"]], [1, j["accent_fonce"]]], zmin=0, zmax=1, showscale=False, xgap=4, ygap=4, hoverinfo="skip"))
        for xx, yy, nn, tt, part in ((0, 0, fn, "retards manqués", fn / (fn + vp)), (1, 0, vp, "retards trouvés", vp / (fn + vp)), (0, 1, vn, "corrects", vn / (vn + fp)), (1, 1, fp, "fausses alertes", fp / (vn + fp))):
            f.add_annotation(x=xx, y=yy, text=f"<b>{ui.nb(nn)}</b><br>{tt}", showarrow=False, font=dict(color="#fff" if part > .5 else j["texte"], size=14))
        f.update_yaxes(autorange="reversed", showgrid=False); f.update_xaxes(side="top"); ui.figure(f, "g_confusion", 260)
    with c2: st.html(f'<div class="defs"><span>Précision : alertes justifiées</span><b>{ui.pc(pr)}</b><span>Rappel : retards trouvés</span><b>{ui.pc(ra)}</b><span>F1</span><b>{ui.nb(2 * pr * ra / max(pr + ra, 1e-9), 3)}</b><span>Trajets signalés</span><b>{ui.nb(z.sum())} ({ui.pc(z.mean())})</b></div>')

with ui.carte("predictions", "Prédictions sur les trajets de test", "Risque prédit avant le départ, comparé à ce qui s'est vraiment passé."):
    a, b, c = st.columns([2, 1.6, 1.6]); lg = a.multiselect("Lignes", d.lignes(), key="f_ia_lignes", placeholder="Toutes les lignes"); nv = b.selectbox("Niveau de risque", ["Tous", *d.NIVEAUX], key="f_ia_niveau"); mo = c.selectbox("Trier selon", ["gradient_boosting", "foret_aleatoire"], key="f_ia_tri", format_func=d.MODELES.get)
    q = P[P["ligne_id"].isin(lg)] if lg else P
    if nv != "Tous": k = d.NIVEAUX.index(nv); r_ = q[mo] / d.taux_global(); q = q[(r_ >= k) & ((r_ < k + 1) | (k == 3))]
    if q.empty: ui.note("Aucun trajet ne correspond à ces filtres.")
    else:
        v = q.nlargest(200, mo)
        ui.tableau(v.to_dict("records"), {"date": ("Date", lambda x: f"{x:%d/%m}", False), "ligne_id": ("Ligne", None, False), "direction": ("Sens", lambda x: "Aller" if x == "Outbound" else "Retour", False), "depart_prevu": ("Départ", None, False), "foret_aleatoire": ("Forêt", ui.jauge, True), "gradient_boosting": ("Boosting", ui.jauge, True), "retard_min": ("Écart réel", lambda x: f"{ui.nb(x, 1)} min", True), "en_retard": ("Résultat", lambda x: "En retard" if x else "À l'heure", False)}, 380)
        st.caption(f"{ui.nb(min(200, len(q)))} trajets affichés sur {ui.nb(len(q))}, du risque le plus élevé au plus faible. Couleur des jauges : niveau de risque."); ui.telecharger(q, "predictions_test.csv", "dl_pred")
ui.note("Ces modèles classent les risques, ils ne donnent pas de certitude. " + f"Au seuil du projet, le gradient boosting trouve {ui.pc(M['gradient_boosting']['mesures']['rappel'], 0)} des retards, et {ui.pc(M['gradient_boosting']['mesures']['precision'], 0)} de ses alertes sont justes. Ils ne connaissent ni la météo, ni la circulation, ni l'affluence.", "gpp_maybe", "Modere")
