"""Las pruebas de los specs se lanzan desde producto/:  python -m pytest specs -q
Hoy fallan casi todas: dicen lo que el programa tiene que hacer y todavía no hace (specs/README.md)."""
import os, sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def pytest_configure(config):
    config.addinivalue_line("markers", "lenta: prueba que hoy tarda minutos (se puede saltar con -m 'not lenta')")
