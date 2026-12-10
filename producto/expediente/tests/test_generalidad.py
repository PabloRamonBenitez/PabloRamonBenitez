"""El proceso tiene que servir para cualquier edificio: ningún archivo de código genérico puede nombrar un edificio concreto.
Los scripts propios de un caso llevan el nombre del caso en el nombre del archivo (exportar_salut.py…) y quedan fuera."""
import os, re

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
GENERICO = ["expediente", "representador", "pantalla", "proceso"]
NOMBRES = r"salut|салют|crematori|крематор|kyiv|kiev|київ|киев|podgorn|miletsk|alamy|torres blancas|narkomfin|ukrinte|casa de las flores"
CASOS = ("salut", "crematorio", "instituto")


def _archivos():
    for d in GENERICO:
        base = os.path.join(RAIZ, d)
        if not os.path.isdir(base): continue
        for raiz, dirs, fs in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("tests", "__pycache__")]
            for f in fs:
                if f.endswith((".py", ".html", ".js")) and not any(c in f for c in CASOS):
                    yield os.path.join(raiz, f)


def test_ningun_codigo_generico_nombra_un_edificio():
    malos = []
    for p in _archivos():
        for i, linea in enumerate(open(p, encoding="utf-8"), 1):
            if re.search(NOMBRES, linea, re.I): malos.append(f"{os.path.relpath(p, RAIZ)}:{i}: {linea.strip()[:100]}")
    assert not malos, "Código genérico con nombres de edificios:\n" + "\n".join(malos)
