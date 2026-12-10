"""Saca de visor_stl.html (copia autónoma) la página para publicar como Artifact: sin doctype/charset/viewport (los pone el servicio)
y con la etiqueta claude:viewport-fit-sides al principio. Uso: python3 para_artefacto.py salida.html"""
import sys, re, os
s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "visor_stl.html"), encoding="utf-8").read()
s2 = re.sub(r"\A<!doctype html>\n<html lang=\"es\">\n<meta charset=\"utf-8\">\n<meta name=\"viewport\"[^\n]*\n<!--.*?-->\n", '<meta name="claude:viewport-fit-sides" content="cover">\n', s, count=1, flags=re.S)
assert s2 != s and s2.startswith('<meta name="claude:viewport-fit-sides" content="cover">\n<title>Visor STL</title>'), "cabecera inesperada"
open(sys.argv[1], "w", encoding="utf-8").write(s2)
print(sys.argv[1], len(s2), "bytes")
