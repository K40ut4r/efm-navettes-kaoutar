"""Ouvre l'application publique dans un navigateur sans compte et verifie qu'elle execute le commit attendu.

Usage : python verifier_en_ligne.py https://exemple.streamlit.app abc1234
"""
import sys
import time

from playwright.sync_api import Error, sync_playwright

PAGES = {"": "Vue d'ensemble", "reseau": "Carte du réseau", "creneaux": "Créneaux", "ia": "prédiction", "decision": "ligne 28, entre 17 h et 18 h", "systeme": "Données et services"}
REVEIL = "Yes, get this app back up"


def texte(page):
    """Texte de la page et de ses cadres : Community Cloud place l'application dans un cadre."""
    morceaux = []
    for cadre in page.frames:
        try:
            morceaux.append(cadre.locator("body").inner_text(timeout=2000))
            if cadre.locator('[data-testid="stException"]').count(): morceaux.append("ERREUR_STREAMLIT")
        except Error: pass  # cadre en cours de chargement
    return "\n".join(morceaux)


def attendre(page, attendus, secondes):
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        contenu = texte(page)
        if "ERREUR_STREAMLIT" in contenu: return False
        if all(a in contenu for a in attendus): return True
        bouton = page.get_by_text(REVEIL)
        if bouton.count():
            print("Application en veille : reveil"); bouton.first.click()
        page.wait_for_timeout(2000)
    return False


def principal(url, commit):
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": 1440, "height": 1000}, locale="fr-FR")
        debut = time.monotonic()
        while True:  # le nouveau code, et parfois ses dependances, mettent quelques minutes a arriver
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            if attendre(page, [f"Version {commit}"], 45): break
            if time.monotonic() - debut > 600:
                print(texte(page)[:1500]); return f"La version {commit} n'est pas en ligne apres 10 minutes"
        print(f"Version {commit} en ligne ({time.monotonic() - debut:.0f} s)")
        for chemin, attendu in PAGES.items():
            page.goto(f"{url}/{chemin}", wait_until="domcontentloaded", timeout=60000)
            if not attendre(page, [attendu, f"Version {commit}"], 90): return f"Page /{chemin} : contenu attendu absent"
            print(f"Page /{chemin} : correcte")
        navigateur.close()


if __name__ == "__main__":
    erreur = principal(sys.argv[1].rstrip("/"), sys.argv[2])
    if erreur: sys.exit(f"::error::{erreur}")
