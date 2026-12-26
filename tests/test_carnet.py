"""Le carnet du dossier notebooks doit s'executer du debut a la fin sur l'echantillon."""
import json
import os
import subprocess
import sys


def test_le_carnet_s_execute(racine):
    carnets = sorted((racine / "notebooks").glob("*.ipynb"))
    assert carnets
    for carnet in carnets:
        cellules = json.loads(carnet.read_text(encoding="utf-8"))["cells"]
        code = "\n".join("".join(c["source"]) for c in cellules if c["cell_type"] == "code")
        r = subprocess.run([sys.executable, "-c", code], cwd=racine, env={**os.environ, "MPLBACKEND": "Agg", "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8", timeout=120)
        assert r.returncode == 0, r.stderr[-1500:]
