"""Etape 10 - Tableau de bord. Lancement : streamlit run 10_dashboard/app.py

Chaque depot contient sa page ; le projet assemble affiche les deux.
"""
import sys
from pathlib import Path

import streamlit as st
from pymongo.errors import PyMongoError

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI.parent), str(ICI)]
st.set_page_config(page_title="Navettes du campus", page_icon=":material/directions_bus:", layout="wide")

PAGES = {"creneaux.py": ("Créneaux", ":material/schedule:"), "decision.py": ("Décision", ":material/add_road:")}
pages = [st.Page(ICI / "pages" / f, title=t, icon=i) for f, (t, i) in PAGES.items() if (ICI / "pages" / f).exists()]
try:
    st.navigation(pages, position="top").run()
except PyMongoError as erreur:
    st.error("MongoDB ne répond pas. Démarrez mongod dans la VM, puis rechargez la page.")
    st.caption(str(erreur)[:200])
