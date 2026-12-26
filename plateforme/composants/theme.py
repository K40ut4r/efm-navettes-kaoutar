"""Les deux themes : jetons de couleur, feuille de style et modele Plotly. Tout le reste lit ces jetons."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

JETONS = {
    "sombre": dict(fond="#080c1a", fond2="#0c1226", surface="#10172e", surface2="#172040", bord="#222d52", bord2="#34427a", texte="#e8ecfb", doux="#a3aed0", faible="#7f8bb3",
                   accent="#7c6cff", accent2="#4f8dff", accent_fonce="#5b4be0", halo="rgba(124,108,255,.20)", ombre="0 1px 0 rgba(255,255,255,.03) inset, 0 10px 30px rgba(0,0,0,.28)",
                   grille="#1e294b", s1="#4f8dff", s2="#f06595", s3="#14a08d", neutre="#5d6a94", total="#33406e",
                   Faible="#2fb67c", Modéré="#f2b93b", Élevé="#f58549", Critique="#f0506e", rampe=["#141c38", "#2b2c69", "#4b3da6", "#7857e0", "#a986ff", "#dccbff"], carte="carto-darkmatter", schema="dark"),
    "clair": dict(fond="#f5f7fc", fond2="#ffffff", surface="#ffffff", surface2="#eef2fb", bord="#dfe5f2", bord2="#b9c4de", texte="#111a3a", doux="#4c587d", faible="#5d6890",
                  accent="#5b4be0", accent2="#2563eb", accent_fonce="#4a3bc9", halo="rgba(91,75,224,.12)", ombre="0 1px 2px rgba(17,26,58,.05), 0 8px 24px rgba(17,26,58,.06)",
                  grille="#e6ebf5", s1="#2563eb", s2="#be185d", s3="#0d9488", neutre="#8b97b8", total="#c3cde4",
                  Faible="#15885a", Modéré="#b7791f", Élevé="#d9601f", Critique="#d42a50", rampe=["#f1effd", "#d6cffa", "#b1a4f3", "#8874e6", "#6147cf", "#3b2596"], carte="carto-positron", schema="light"),
}


def initialiser():
    """Theme de la session : choix en cours, sinon cookie de la derniere visite, sinon sombre."""
    if "theme" not in st.session_state:
        choix = st.context.cookies.get("efm_theme")
        st.session_state.theme = choix if choix in JETONS else "sombre"
    st.session_state.theme_choisi = st.session_state.theme


def J():
    return JETONS[st.session_state.get("theme", "sombre")]


def alpha(c, a):
    return f"rgba({int(c[1:3], 16)},{int(c[3:5], 16)},{int(c[5:7], 16)},{a})"


def echelle():
    r = J()["rampe"]
    return [[i / (len(r) - 1), c] for i, c in enumerate(r)]


def modele_plotly():
    j = J()
    axe = dict(gridcolor=j["grille"], linecolor=j["bord"], zeroline=False, tickfont=dict(color=j["faible"], size=11), title=dict(font=dict(color=j["doux"], size=12), standoff=10), automargin=True)
    return go.layout.Template(layout=dict(
        font=dict(family="Manrope, sans-serif", color=j["texte"], size=12), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", colorway=[j["s1"], j["s2"], j["s3"]],
        margin=dict(l=8, r=12, t=34, b=8), xaxis={**axe, "showgrid": False}, yaxis=axe, separators=", ", bargap=.35, barcornerradius=4,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(color=j["doux"]), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=j["surface2"], bordercolor=j["bord2"], font=dict(color=j["texte"], family="Manrope, sans-serif", size=12), align="left"),
        coloraxis=dict(colorscale=echelle())))


def appliquer():
    j = J(); pio.templates["navettes"] = modele_plotly(); pio.templates.default = "navettes"
    v = "".join(f"--{k}:{x};" for k, x in j.items() if isinstance(x, str) and k not in ("carte", "schema")).replace("--Modéré", "--Modere").replace("--Élevé", "--Eleve")
    from pathlib import Path
    css = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
    st.html(f"<style>:root{{{v}color-scheme:{j['schema']};}}{css}</style>")
    # Le choix est garde un an dans un cookie du navigateur : il ne contient que « sombre » ou « clair ».
    st.html(f"<script>document.cookie='efm_theme={st.session_state.theme};path=/;max-age=31536000;SameSite=Lax'</script>", unsafe_allow_javascript=True)
