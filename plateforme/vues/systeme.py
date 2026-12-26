"""Donnees et services : etat reel de HDFS, YARN, MongoDB et Redis, et chaine de traitement."""
from datetime import datetime
from html import escape

import streamlit as st
from coeur import donnees as d
from coeur.chemins import config
from coeur.services import autonome, etat
from composants import ui

with st.spinner("Interrogation des services…"): E = etat()
hors_ligne = autonome(E)
ui.entete("Données et services", "Les résultats enregistrés du projet et le chemin suivi par les données." if hors_ligne else "Les services Big Data du projet, interrogés en direct, et le chemin suivi par les données.")


def en_direct():
    if st.button("Actualiser", icon=":material/refresh:"): etat.clear(); st.rerun()
    go_ = lambda o: f"{ui.nb(o / 1e6, 1)} Mo"
    h, y, m, r = (E[k] for k in ("HDFS", "YARN", "MongoDB", "Redis"))
    def bloc(nom, s, icone, valeur, detail): return {"nom": nom, "icone": icone, "valeur": valeur(s) if s["ok"] else "Arrêté", "note": f"{detail(s)}, réponse en {ui.nb(s['ms'])} ms" if s["ok"] else '<b class="pire">Aucune réponse.</b> Démarrez ce service dans la machine virtuelle.'}
    ui.kpis([bloc("HDFS", h, "folder_data", lambda s: f"{ui.nb(s['blocs'])} blocs", lambda s: f"{s['noeuds']} DataNode, {s['manquants']} bloc manquant"),
             bloc("YARN", y, "memory", lambda s: f"{s['termines']} jobs", lambda s: f"{s['actifs']} nœud actif, {s['en_cours']} job en cours"),
             bloc("MongoDB", m, "database", lambda s: f"{ui.nb(s['collections'].get('creneaux', 0))} créneaux", lambda s: f"version {s['version']}"),
             bloc("Redis", r, "bolt", lambda s: f"{s['cles']} clé{'s' if s['cles'] > 1 else ''} en cache", lambda s: f"version {s['version']}, {s['memoire']}, durée {s['ttl']} s")])
    a, b = st.columns(2)
    with a, ui.carte("hdfs", "Fichiers du projet dans HDFS", "Lus par WebHDFS."):
        if h["ok"]: ui.tableau(h["fichiers"], {"chemin": ("Fichier", None, False), "octets": ("Taille", go_, True), "bloc": ("Bloc", lambda x: f"{x / 1048576:.0f} Mio", True), "replication": ("Copies", None, True)}, 330)
        else: ui.note("HDFS ne répond pas : la liste ne peut pas être lue.", "cloud_off", "Critique")
    with b, ui.carte("yarn", "Jobs MapReduce", "Applications connues de YARN depuis son dernier démarrage."):
        if y["ok"] and y["jobs"]: ui.tableau(y["jobs"], {"nom": ("Job", None, False), "debut": ("Début", lambda x: f"{datetime.fromtimestamp(x / 1000):%d/%m %H:%M}", False), "duree": ("Durée", lambda x: f"{ui.nb(x, 1)} s", True), "etat": ("Résultat", lambda x: {"SUCCEEDED": "Réussi", "FAILED": "Échec", "KILLED": "Arrêté"}.get(x, "En cours"), False)}, 330)
        elif y["ok"]: ui.note("YARN a redémarré depuis le dernier job : aucun job en mémoire.")
        else: ui.note("YARN ne répond pas : les jobs ne peuvent pas être lus.", "cloud_off", "Critique")
    with ui.carte("cache", "Mesurer le cache Redis", "Lit deux fois de suite les créneaux d'une ligne avec le code de cache du projet."):
        x, z = st.columns([1, 2], vertical_alignment="bottom"); l = x.selectbox("Ligne", d.lignes(), key="f_sy_ligne", format_func=d.nom_ligne)
        if x.button("Lancer la mesure", icon=":material/speed:"): st.session_state.mesure = [(l, *d.creneaux_ligne(l)[1:]) for _ in range(2)]
        with z:
            if "mesure" in st.session_state: ui.tableau([{"n": f"Lecture {k + 1}", "l": q[0], "s": q[1], "t": q[2]} for k, q in enumerate(st.session_state.mesure)], {"n": ("Lecture", None, False), "l": ("Ligne", None, False), "s": ("Source", None, False), "t": ("Durée", lambda v: f"{ui.nb(v, 2)} ms", True)})
            else: ui.note("Choisissez une ligne, puis lancez la mesure.", "speed")


def enregistres():
    ui.note("<b>Hadoop, MongoDB et Redis tournent dans la machine virtuelle du projet, pas ici.</b> Cette page montre leurs sorties, enregistrées pendant l'exécution réelle. L'application lit l'export de MongoDB et applique la même règle de décision.", "inventory_2")
    with ui.carte("traces", "Sorties enregistrées", "Copies des fichiers produits par les étapes 7, 8 et 9."):
        for onglet, nom in zip(st.tabs(["HDFS", "MongoDB", "Redis"]), ("hdfs_blocs.txt", "mongodb.txt", "redis.txt")):
            f = config.RESULTATS / nom
            with onglet: st.html(f'<pre class="trace" tabindex="0">{escape(f.read_text(encoding="utf-8"))}</pre>' if f.exists() else "<p>Fichier absent.</p>")


if hors_ligne: enregistres()
else: en_direct()
R = d.reseau(); n = len(d.trajets())
with ui.carte("chaine", "D'où viennent les chiffres ?"):
    st.html('<div class="preuves">' + "".join(f"<div>{ui.ico(i)}<p><b>{t}</b><br>{x}</p></div>" for i, t, x in (
        ("table_rows", "Horaires réels", f"Fichier public MBTA d'avril 2024, nettoyé puis réduit à {ui.nb(n)} trajets."),
        ("account_tree", "Hadoop Streaming", "Deux jobs comptent les trajets et les retards par créneau et par jour. Leurs résultats remplissent MongoDB."),
        ("database", "MongoDB et Redis", "MongoDB garde 2 601 créneaux et les mesures des modèles. Redis accélère la lecture d'une ligne."),
        ("neurology", "Modèles", "Les deux modèles du projet, reconstruits avec les mêmes réglages. La préparation s'arrête si une mesure diffère de celle du projet."),
        ("map", "Positions", f"{R['version']} : {len(R['arrets'])} arrêts placés, {len(R['arrets_sans_position'])} sans position officielle."))) + "</div>")

ETAPES = (("1", "Télécharger et nettoyer les données", "Kaoutar", "Vue d'ensemble"),
          ("2", "Une ligne par trajet, avec son retard", "Kaoutar", "Vue d'ensemble"),
          ("3", "Variables connues avant le départ", "Aya", "Centre de prédiction"),
          ("4", "Retards par heure, par jour et par ligne", "Aya", "Créneaux horaires"),
          ("5", "WordCount avec MapReduce", "Kaoutar", "Dépôt GitHub"),
          ("6", "Hadoop Streaming : deux mappers, un reducer", "Aya", "Créneaux horaires"),
          ("7", "Blocs et réplication dans HDFS", "Kaoutar", "Données et services"),
          ("8", "Import, index et requêtes MongoDB", "Kaoutar", "Données et services"),
          ("9", "Cache Redis devant MongoDB", "Aya", "Données et services"),
          ("10", "Page Créneaux et cinq KPI", "Kaoutar", "Créneaux horaires"),
          ("10", "Page Décision et règle de recommandation", "Aya", "Aide à la décision"),
          ("11", "Forêt aléatoire et référence", "Kaoutar", "Centre de prédiction"),
          ("11", "Gradient boosting", "Aya", "Centre de prédiction"))
with ui.carte("equipe", "Qui a fait quoi ?", "Chaque étape du projet, qui l'a réalisée et la page où la montrer."):
    ui.tableau([dict(zip(("n", "t", "q", "p"), e)) for e in ETAPES], {"n": ("Étape", None, False), "t": ("Travail", None, False), "q": ("Réalisé par", None, False), "p": ("À montrer dans", None, False)})
