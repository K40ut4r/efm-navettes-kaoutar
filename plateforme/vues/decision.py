"""Aide a la decision : applique la regle du projet et montre les preuves."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from coeur import donnees as d
from composants import ui
from composants.theme import J
from recommander import FACTEUR

j, T = J(), d.trajets(); R, G = d.decision(); C, source = d.creneaux(); M, _ = d.mesures()
F, B = "foret_aleatoire", "gradient_boosting"
ui.entete("Aide à la décision", "Où ajouter un départ en priorité ? La réponse croise les retards d'avril et le risque annoncé par les deux modèles.", [("database", source)])
if not R: ui.vide("Aucun créneau retenu", "Aucun créneau ne remplit tous les critères."); st.stop()
nom = lambda c: f"Ligne {c['ligne_id']}, {c['heure']} h"
i = st.selectbox("Créneau examiné", range(len(R)), key="f_de_choix", format_func=lambda k: f"{k + 1}. {nom(R[k])}" + (" (recommandé)" if k == 0 else ""), width=340)
c = R[i]; jr = sorted(c["par_jour"], key=lambda x: x["nb_retards"] / x["nb_trajets"], reverse=True)[:2]
st.html(f'<div class="heros"><p><b>{"Recommandation" if i == 0 else f"Candidat n° {i + 1}"}</b></p><h2>{"Essayer un départ de plus" if i == 0 else "Créneau à surveiller"} : ligne {c["ligne_id"]}, entre {c["heure"]} h et {c["heure"] + 1} h</h2>'
        f'<p>{c["nb_retards"]} trajets sur {c["nb_trajets"]} sont arrivés avec au moins {d.SEUIL} minutes de retard en avril 2024. Jours à cibler : {jr[0]["nom"]} et {jr[1]["nom"]}.</p>'
        f'<div class="g"><div><b>{ui.pc(c["taux_retard"])}</b><span>taux de retard observé</span></div><div><b>{ui.nb(c["taux_retard"] / G, 1)} fois</b><span>la moyenne du réseau</span></div><div><b>{ui.pc(c["risques"][F])}</b><span>risque selon la forêt</span></div><div><b>{ui.pc(c["risques"][B])}</b><span>risque selon le boosting</span></div></div></div>')

g, h = st.columns([1.15, 1])
u = T[(T["ligne_id"] == c["ligne_id"]) & (T["heure_depart"] == c["heure"])]
with g, ui.carte("pourquoi", "Pourquoi ce créneau ?" if i else "Pourquoi renforcer ce départ ?"):
    s1, s2 = u[u["date"].dt.day <= 15], u[u["date"].dt.day > 15]; tx = lambda x: ui.pc(x["en_retard"].mean()) if len(x) else "sans trajet"
    partis = int(((u["retard_depart_s"] >= 60 * d.SEUIL) & u["en_retard"].eq(1)).sum()); origine = partis / c["nb_retards"] >= .5
    pr = [("bar_chart", f"<b>Le retard est fréquent.</b> {c['nb_retards']} retards sur {c['nb_trajets']} trajets, contre {ui.pc(G)} en moyenne sur le réseau."),
          ("leaderboard", f"<b>Il touche beaucoup de trajets.</b> Parmi les créneaux qui remplissent les critères, il est n° {i + 1} par nombre de retards."),
          ("logout", f"<b>{'Le bus part souvent déjà en retard' if origine else 'Le retard se forme surtout en route'}.</b> Sur les {c['nb_retards']} trajets arrivés en retard, {partis} avaient déjà quitté le premier arrêt avec au moins {d.SEUIL} minutes de retard. {'Un bus de plus au départ vise ce problème.' if origine else 'Un départ de plus agirait moins directement ici.'}"),
          ("event_repeat", f"<b>Il se répète.</b> Taux du 1<sup>er</sup> au 15 avril : {tx(s1)}. Du 16 au 30 avril : {tx(s2)}."),
          ("neurology", f"<b>Les deux modèles le confirment.</b> Le risque moyen annoncé pour la fin avril est de {ui.pc(c['risques'][F])} (forêt) et {ui.pc(c['risques'][B])} (boosting).")]
    st.html('<div class="preuves">' + "".join(f"<div>{ui.ico(a)}<p>{b}</p></div>" for a, b in pr) + "</div>")
with h, ui.carte("jours", "Retards par jour de la semaine", nom(c)):
    p = pd.DataFrame(c["par_jour"]).sort_values("jour")
    f = go.Figure([go.Bar(x=p["nom"], y=p["nb_trajets"], name="Tous les trajets", marker_color=j["total"], hovertemplate="%{x} : %{y} trajets<extra></extra>"),
                   go.Bar(x=p["nom"], y=p["nb_retards"], name="En retard", marker_color=j["s1"], text=[ui.pc(a / b, 0) for a, b in zip(p["nb_retards"], p["nb_trajets"])], textposition="outside", textfont=dict(color=j["texte"]), hovertemplate="%{x} : %{y} en retard<extra></extra>")])
    f.update_layout(barmode="overlay"); ui.figure(f, "g_jours", 400)

with ui.carte("croisement", "Retards observés et risque prédit", f"Chaque point est un créneau d'au moins {d.MIN} trajets. En haut à droite, l'historique et les modèles sont d'accord. La taille suit le nombre de retards."):
    v = C[(C["nb_trajets"] >= d.MIN) & C["heure"].between(d.H0, d.H1)].copy()
    v["risque"] = [(M[F]["risque_par_creneau"].get(k, float("nan")) + M[B]["risque_par_creneau"].get(k, float("nan"))) / 2 for k in v["_id"]]; v = v.dropna(subset=["risque"])
    ids = {x["_id"] for x in R}; f = go.Figure()
    for m, n, k in ((~v["_id"].isin(ids), "Autres créneaux", j["neutre"]), (v["_id"].isin(ids - {c["_id"]}), "Dix premiers candidats", j["s1"]), (v["_id"].eq(c["_id"]), "Créneau examiné", j["s2"])):
        q = v[m]; f.add_trace(go.Scatter(x=q["taux_retard"], y=q["risque"], mode="markers", name=n, marker=dict(color=k, size=5 + 1.7 * q["nb_retards"] ** .5, opacity=.38 if n.startswith("Autres") else .95, line=dict(color=j["surface"], width=1)), customdata=q[["ligne_id", "heure", "nb_retards", "nb_trajets"]],
                                         hovertemplate="<b>Ligne %{customdata[0]}, %{customdata[1]} h</b><br>Observé : %{x:.1%} (%{customdata[2]} sur %{customdata[3]})<br>Risque moyen prédit : %{y:.1%}<extra></extra>"))
    f.add_vline(x=FACTEUR * G, line=dict(color=j["doux"], dash="dot", width=1), annotation=dict(text=f"{FACTEUR} fois la moyenne", font=dict(color=j["doux"]), xanchor="left"))
    f.update_xaxes(tickformat=".0%", title="Taux de retard observé en avril", showgrid=True); f.update_yaxes(tickformat=".0%", title="Risque moyen des deux modèles"); ui.figure(f, "g_croisement", 430)

with ui.carte("classement", "Classement des créneaux à renforcer", f"Critères : au moins {d.MIN} trajets, départ entre {d.H0} h et {d.H1} h, taux observé et risque des deux modèles au moins {FACTEUR} fois supérieurs à la moyenne. Tri par nombre de retards."):
    L = [{"rang": k + 1, "ligne": x["ligne_id"], "heure": x["heure"], "retards": x["nb_retards"], "trajets": x["nb_trajets"], "taux": x["taux_retard"], "tardifs": x["nb_departs_tardifs"], "foret": x["risques"][F], "boosting": x["risques"][B], "niveau": x["taux_retard"]} for k, x in enumerate(R)]
    ui.tableau(L, {"rang": ("Rang", None, False), "ligne": ("Ligne", None, False), "heure": ("Départ", lambda x: f"{x} h à {x + 1} h", False), "retards": ("En retard", ui.nb, True), "trajets": ("Trajets", ui.nb, True), "taux": ("Taux", ui.jauge, True), "tardifs": ("Départs tardifs", ui.nb, True), "foret": ("Risque forêt", ui.jauge, True), "boosting": ("Risque boosting", ui.jauge, True), "niveau": ("Niveau", ui.badge, False)}, fort=i)
    ui.telecharger(pd.DataFrame(L).drop(columns="niveau"), "classement_creneaux.csv", "dl_dec")
ui.note("<b>À vérifier avant de généraliser.</b> Cette analyse montre où sont les retards. Elle ne prouve pas qu'un départ de plus les réduira : il faut mener un essai et comparer avant et après. Certaines lignes, dont la 28, sont gérées à la fréquence : il faut alors regarder aussi l'intervalle entre deux bus. Les chiffres décrivent des bus de Boston, le campus doit relancer la chaîne sur ses propres horaires.", "science", "Modere")
