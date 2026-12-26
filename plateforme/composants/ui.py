"""Composants reutilisables : en-tete, KPI, cartes, badges, tableaux, encarts, gestion des erreurs."""
from contextlib import contextmanager
from html import escape

import streamlit as st
from coeur.donnees import NIVEAUX, PERIODE, DonneesAbsentes, niveau

from composants.theme import J

CONFIG = {"displayModeBar": False, "responsive": True}
VAR = {"Faible": "Faible", "Modéré": "Modere", "Élevé": "Eleve", "Critique": "Critique"}
ICONE = {"Faible": "check_circle", "Modéré": "info", "Élevé": "warning", "Critique": "error"}
nb = lambda n, d=0: f"{n:,.{d}f}".replace(",", "\u00a0").replace(".", ",")
pc = lambda x, d=1: f"{100 * x:.{d}f}".replace(".", ",") + "\u00a0%"
ico = lambda n: f'<span class="ms" aria-hidden="true">{n}</span>'


def entete(titre, sous_titre, jetons=()):
    tous = [("calendar_month", PERIODE.capitalize()), ("location_on", "Bus de Boston (MBTA)"), *jetons]
    st.html(f'<div class="entete"><div><h1>{titre}</h1><p>{sous_titre}</p></div><div class="jetons">' + "".join(f'<span class="jeton">{ico(i)}{escape(t)}</span>' for i, t in tous) + "</div></div>")


def courbe(valeurs, couleur):
    v = [float(x) for x in valeurs]
    if len(v) < 2: return ""
    a, e = min(v), (max(v) - min(v)) or 1
    p = [(i * 200 / (len(v) - 1), 31 - 27 * (x - a) / e) for i, x in enumerate(v)]
    l = " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
    from urllib.parse import quote
    return "<img alt='' src=\"data:image/svg+xml," + quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 34" preserveAspectRatio="none"><polygon points="0,34 {l} 200,34" fill="{couleur}" opacity=".14"/>'
            f'<polyline points="{l}" fill="none" stroke="{couleur}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>') + '">'


def kpis(liste):
    """liste de dict : nom, valeur, icone, note (html), serie, aide."""
    st.html('<div class="kpis">' + "".join(
        f'<div class="kpi" title="{escape(k.get("aide", ""))}"><div class="h">{k["nom"]}{ico(k["icone"])}</div><div class="v">{k["valeur"]}</div><div class="n">{k.get("note", "")}</div>{courbe(k.get("serie", []), J()["s1"])}</div>'
        for k in liste) + "</div>")


@contextmanager
def carte(cle, titre=None, texte=None):
    with st.container(key=f"carte_{cle}"):
        if titre: st.html(f'<div class="titre"><h3>{titre}</h3>' + (f"<p>{texte}</p>" if texte else "") + "</div>")
        yield


def figure(fig, cle, hauteur=340, **k):
    fig.update_layout(height=hauteur, uirevision="fixe")
    return st.plotly_chart(fig, key=cle, theme=None, width="stretch", config=k.pop("config", CONFIG), **k)


def badge(x):
    n = x if x in NIVEAUX else niveau(x)
    return f'<span class="badge" style="--c:var(--{VAR[n]})">{ico(ICONE[n])}{n}</span>'


def jauge(x, maxi=1.0):
    return f'<span class="jauge">{pc(x)}<i style="--w:{min(100, 100 * x / maxi):.0f}%;--c:var(--{VAR[niveau(x)]})"></i></span>'


def tableau(lignes, colonnes, hauteur=None, fort=None):
    """colonnes : {cle: (titre, format, numerique)} ; le format renvoie du HTML."""
    th = "".join(f'<th class="{"num" if n else ""}" scope="col">{t}</th>' for t, _, n in colonnes.values())
    tr = "".join(f'<tr class="{"fort" if i == fort else ""}">' + "".join(f'<td class="{"num" if n else ""}">{(f or (lambda x: escape(str(x))))(l[c])}</td>' for c, (_, f, n) in colonnes.items()) + "</tr>" for i, l in enumerate(lignes))
    st.html(f'<div class="tab" tabindex="0" style="{f"max-height:{hauteur}px" if hauteur else ""}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>')


def note(html, icone="info", couleur=None):
    st.html(f'<div class="note" style="{f"--c:var(--{couleur})" if couleur else ""}">{ico(icone)}<div>{html}</div></div>')


def vide(titre, texte, icone="search_off"):
    with st.container(key="carte_vide"):
        st.html(f'<div class="vide">{ico(icone)}<h3>{titre}</h3><p>{texte}</p></div>')


def telecharger(df, nom, cle):
    st.download_button("Télécharger en CSV", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), nom, "text/csv", icon=":material/download:", key=cle)


def executer(page):
    """Affiche une page ; une panne devient un message clair, pas une trace technique."""
    from pymongo.errors import PyMongoError
    try:
        page.run()
    except DonneesAbsentes as e:
        vide("Données non préparées", f"Le fichier <code>{escape(str(e))}</code> manque. Lancez les trois scripts du dossier <code>preparation</code>, puis rechargez.", "database_off")
    except PyMongoError:
        vide("MongoDB ne répond pas", "Cette page a besoin de la base. Démarrez <code>mongod</code> dans la machine virtuelle, puis rechargez.", "cloud_off")
