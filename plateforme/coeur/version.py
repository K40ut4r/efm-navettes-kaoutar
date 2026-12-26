"""Version deployee : le commit Git du code en cours d'execution, lu sans lancer git."""
from coeur.chemins import RACINE


def commit():
    try:
        git = RACINE / ".git"
        tete = (git / "HEAD").read_text(encoding="utf-8").strip()
        if not tete.startswith("ref: "): return tete[:7]
        ref = tete[5:]
        if (git / ref).is_file(): return (git / ref).read_text(encoding="utf-8").strip()[:7]
        for ligne in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
            if ligne.endswith(f" {ref}"): return ligne[:7]
    except OSError:
        pass
    return "inconnue"
