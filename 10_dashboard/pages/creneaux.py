"""Page Creneaux (Kaoutar) : les cinq KPI et les creneaux d'une ligne."""
import altair as alt
import pandas as pd
import streamlit as st

from commun.acces import creneaux_ligne, indicateurs, lignes, taux_par_heure
from commun.config import BLEU, GRIS, HEURES_CLASSEES, MIN_TRAJETS, ORANGE, PERIODE

sp = lambda n: f"{n:,}".replace(",", " ")
pc = lambda x: f"{100 * x:.1f} %".replace(".", ",")

st.title("Où les retards se concentrent-ils ?")
choix = st.selectbox("Ligne", ["Toutes les lignes"] + lignes())
filtre = None if choix == "Toutes les lignes" else {"ligne_id": choix}

k = indicateurs(filtre)
for col, (nom, valeur, aide) in zip(st.columns(5), [
    ("Trajets", sp(k["trajets"]), "Nombre de trajets dont l'arrivée a été mesurée."),
    ("Trajets en retard", sp(k["retards"]), "Trajets arrivés au dernier point avec au moins 10 minutes de retard."),
    ("Taux de retard", pc(k["taux"]), "Trajets en retard (numérateur) / trajets mesurés (dénominateur)."),
    ("Retard moyen", f"{k['retard_moyen_min']:.1f} min".replace(".", ","), "Somme des écarts à l'arrivée / nombre de trajets. Une avance compte en négatif."),
    ("Créneau au taux le plus élevé", f"L. {k['pire']['ligne_id']} à {k['pire']['heure']} h" if k["pire"] else "aucun",
     f"Parmi les créneaux de {MIN_TRAJETS} trajets ou plus, de {HEURES_CLASSEES[0]} h à {HEURES_CLASSEES[1]} h."),
]):
    col.metric(nom, valeur, help=aide)
detail = f" Créneau au taux le plus élevé : {pc(k['pire']['taux_retard'])} de {k['pire']['nb_trajets']} trajets." if k["pire"] else ""
st.caption(f"Période : {PERIODE}. Bus de Boston (MBTA), utilisés à la place des navettes.{detail}")

if filtre:
    docs, source = creneaux_ligne(choix)
    titre = f"Ligne {choix} : taux de retard par heure de départ"
else:
    docs, source = taux_par_heure(), "MongoDB"
    titre = "Toutes les lignes : taux de retard par heure de départ"
df = pd.DataFrame(docs)
df["classe"] = (df["nb_trajets"] >= MIN_TRAJETS) & df["heure"].between(*HEURES_CLASSEES)
df["État"] = df["classe"].map({True: "Classé", False: "Non classé"})

st.subheader(titre)
barres = alt.Chart(df).mark_bar(cornerRadiusEnd=4, size=20).encode(
    x=alt.X("heure:O", title="Heure de départ", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("taux_retard:Q", title="Trajets en retard", axis=alt.Axis(format=".0%")),
    color=alt.Color("État:N", scale=alt.Scale(domain=["Classé", "Non classé"], range=[BLEU, GRIS]), legend=alt.Legend(orient="top", title=None)),
    tooltip=[alt.Tooltip("heure:O", title="Heure"), alt.Tooltip("nb_trajets:Q", title="Trajets"),
             alt.Tooltip("nb_retards:Q", title="En retard"), alt.Tooltip("taux_retard:Q", title="Taux", format=".1%")])
moyenne = alt.Chart(pd.DataFrame({"y": [k["taux"]]})).mark_rule(color=ORANGE, strokeDash=[5, 4], size=2).encode(y="y:Q")
st.altair_chart((barres + moyenne).properties(height=320), width="stretch")
st.caption(f"Tirets : taux moyen ({pc(k['taux'])}). Un créneau n'est pas classé s'il a moins de {MIN_TRAJETS} trajets ou part entre 0 h et 4 h.")

with st.expander("Voir les valeurs"):
    colonnes = ["heure", "nb_trajets", "nb_retards", "taux_retard", "retard_moyen_min"]
    st.dataframe(df[[c for c in colonnes if c in df]].rename(columns={
        "heure": "Heure", "nb_trajets": "Trajets", "nb_retards": "En retard", "taux_retard": "Taux", "retard_moyen_min": "Retard moyen (min)"}),
        hide_index=True, column_config={"Taux": st.column_config.NumberColumn(format="percent")})
st.caption(f"Créneaux lus depuis : **{source}**")
