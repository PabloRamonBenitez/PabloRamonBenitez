"""La maqueta a mano del Instituto pasa su comprobador: cada medida de Pablo en Google, la sección, el alzado y las juntas."""
import os
import subprocess
import sys

CARPETA = os.path.join(os.path.dirname(__file__), "..", "..", "..", "maqueta_instituto")


def test_maqueta_instituto_pasa_su_comprobador():
    r = subprocess.run([sys.executable, "comprobar.py"], cwd=CARPETA, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
