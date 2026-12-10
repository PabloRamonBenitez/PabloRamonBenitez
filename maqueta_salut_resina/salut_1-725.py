"""Maqueta pequeña del Hotel Salut, 7 cm de alto montado (escala 1:725), para imprimir en resina.

Sale del mismo programa que la maqueta de 1:300 (maqueta_salut/edificio.py, que aquí solo se lee), en su versión
simplificada para molde (SALUT_MOLDE=1):
- sin barandillas ni montantes;
- petos y muros de 0,6 m reales como mínimo (0,8 mm a esta escala);
- aletas de 0,7 m (1 mm);
- balcones del barril en una banda maciza con su ranura de 0,27 m (0,37 mm) como línea marcada;
- letras pegadas al remate.
Las ventanas, los ojos del tambor y las juntas quedan como ranuras.

    python3 salut_1-725.py [salida.stl]     # por defecto: Salut_1-725_resina.stl (milímetros), una sola pieza
Después pasa la revisión de grosores de la maqueta (revisar_grosores.py) con el mínimo de la resina, 0,3 mm, y lo
cuenta en milímetros de esta escala. Sale con error si la pieza no es estanca o no mide 7 cm.
"""
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SALUT = os.path.join(AQUI, "..", "maqueta_salut")
ESCALA_N = 725
MM = 1000.0 / ESCALA_N
MIN_MM = 0.3

os.environ["SALUT_MOLDE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True
salida = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "Salut_1-725_resina.stl")
os.chdir(SALUT)                    # el programa de la maqueta lee sus datos desde su carpeta; no escribe nada en ella
sys.path.insert(0, SALUT)

import numpy as np, trimesh        # noqa: E402
import edificio as E, stl_limpio as SL   # noqa: E402

m = E.edificio()
me = m.to_mesh()
V = np.asarray(me.vert_properties)[:, :3] * MM
V2, _ = SL.separar_contactos(V, np.asarray(me.tri_verts))
t = trimesh.Trimesh(V2, np.asarray(me.tri_verts), process=True)
partes = sorted(t.split(only_watertight=False), key=lambda p: -len(p.faces))
for p in partes[1:]:
    print(f"quitada pieza suelta de {len(p.faces)} caras en {np.round(p.bounds / MM, 1).tolist()} m")
partes[0].export(salida)
c = SL.comprobar(salida)

fallos = []


def ver(nombre, ok, detalle):
    print(f"{'✓' if ok else '✗'} {nombre}: {detalle}")
    if not ok:
        fallos.append(nombre)


x, y, z = c["caja_mm"]
ver("estanca, una pieza", c["estanco"] and c["cuerpos"] == 1 and c["abiertas"] == 0 and c["no_manifold"] == 0,
    f"estanca={c['estanco']} cuerpos={c['cuerpos']} aristas abiertas={c['abiertas']} dobles={c['no_manifold']}")
ver("alto montado", abs(z - 70.0) < 0.5, f"{z:.1f} mm (objetivo 70)")
print(f"  planta: {x:.1f} × {y:.1f} mm · {c['volumen_cm3']:.1f} cm3 · {c['caras']} triángulos")

# Revisión de grosores con el mínimo de la resina, pasado a metros reales de esta escala
g = MIN_MM / MM
r = subprocess.run([sys.executable, "revisar_grosores.py", f"{g:.4f}", f"{g:.4f}"], capture_output=True, text=True,
                   env=dict(os.environ), cwd=SALUT)
k = 300.0 / ESCALA_N               # revisar_grosores da los mm a 1:300
finos = 0
for linea in r.stdout.splitlines():
    mm = re.search(r"(fino|rendija)\s+(\S+)\s+(.+?)\s+n=\s*(\d+)\s+grosor ([\d.]+)–([\d.]+) mm\s+largo hasta ([\d.]+) mm", linea)
    if mm:
        tipo, corte, zona, n, g0, g1, lg = mm.groups()
        if tipo == "fino":
            finos += int(n)
        efecto = "se rompe o no sale" if tipo == "fino" else "se cierra (la línea no se ve)"
        print(f"  {tipo:8s} {zona:45s} {n:>3s} sitios · {float(g0) * k:.2f}–{float(g1) * k:.2f} mm · {efecto}")
ver("piezas finas sueltas (< 0,3 mm)", finos <= 1, f"{finos} (se admite 1: una arista de 4 mm en el barril)")
print(salida)
sys.exit(1 if fallos else 0)
