"""Plateforme d'analyse des navettes. Lancement : streamlit run plateforme/app.py, depuis la racine du depot."""
import sys
from pathlib import Path

import streamlit as st

ICI = Path(__file__).resolve().parent
if str(ICI) not in sys.path: sys.path.insert(0, str(ICI))
st.set_page_config(page_title="Navettes du campus · Pilotage", page_icon=":material/directions_bus:", layout="wide", initial_sidebar_state="auto")

from coeur.services import autonome, etat
from coeur.version import commit
from composants import theme, ui

theme.initialiser()
for cle in [c for c in st.session_state if str(c).startswith("f_")]:  # garde les filtres quand on change de page
    st.session_state[cle] = st.session_state[cle]


def changer_theme():
    st.session_state.theme = st.session_state.theme_choisi or st.session_state.theme


P = lambda f, t, i, **k: st.Page(ICI / "vues" / f"{f}.py", title=t, icon=f":material/{i}:", url_path=f, **k)
page = st.navigation({"Analyse": [P("apercu", "Vue d'ensemble", "dashboard", default=True), P("reseau", "Carte du réseau", "map"), P("creneaux", "Créneaux horaires", "schedule")],
                      "Intelligence artificielle": [P("ia", "Centre de prédiction", "neurology"), P("decision", "Aide à la décision", "alt_route")],
                      "Plateforme": [P("systeme", "Données et services", "dns")]})
theme.appliquer()
with st.sidebar:
    st.segmented_control("Apparence", ["clair", "sombre"], key="theme_choisi", on_change=changer_theme, width="stretch",
                         format_func={"clair": ":material/light_mode: Clair", "sombre": ":material/dark_mode: Sombre"}.get)
    voyants = st.empty()
try:
    ui.executer(page)
finally:  # apres la page : un service arrete ne retarde pas l'affichage
    E = etat()
    if autonome(E): puces = f'<span class="large">{ui.ico("inventory_2")}Résultats enregistrés</span>'
    else: puces = "".join(f'<span><i class="pt {"" if s["ok"] else "non"}"></i>{n}{"" if s["ok"] else " arrêté"}</span>' for n, s in E.items())
    voyants.html(f'<div class="etats">{puces}</div><p class="version">Version {commit()}</p>')
