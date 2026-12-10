"""Las pruebas del camino no corren las del legado (spec A4). Las del legado se lanzan aparte, nombrándolas:
    python -m pytest legado -q"""
import sys

collect_ignore = [] if any("legado" in a for a in sys.argv[1:]) else ["legado"]
