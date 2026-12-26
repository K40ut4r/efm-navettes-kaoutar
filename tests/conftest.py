"""Reglages communs. Les tests n'ont besoin ni de Hadoop, ni de MongoDB, ni de Redis."""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
# Adresses volontairement fermees : les tests donnent le meme resultat sur un PC relie a la VM et sur GitHub.
os.environ.update(EFM_MONGO="mongodb://127.0.0.1:9", EFM_REDIS_PORT="9", EFM_HDFS="http://127.0.0.1:9", EFM_YARN="http://127.0.0.1:9")
os.environ.pop("EFM_DONNEES", None)
for d in (RACINE, RACINE / "plateforme"):
    sys.path.insert(0, str(d))
import coeur.chemins  # noqa: E402, F401  (fixe le dossier des donnees avant tout autre import)


def charger_script(chemin):
    """Importe un script dont le dossier commence par un chiffre, comme 01_nettoyage."""
    spec = importlib.util.spec_from_file_location(Path(chemin).stem, RACINE / chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="session")
def racine():
    return RACINE
