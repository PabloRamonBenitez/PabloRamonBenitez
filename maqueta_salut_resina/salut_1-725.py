"""Maqueta pequeña del Hotel Salut, 7 cm de alto montado (escala 1:725), para imprimir en resina.

Sale del mismo programa que la maqueta de 1:300 (maqueta_salut/edificio.py, que aquí solo se lee), en su versión
simplificada para molde (SALUT_MOLDE=1):
- sin barandillas ni montantes;
- petos y muros de 0,6 m reales como mínimo (0,8 mm a esta escala);
- aletas de 0,7 m (1 mm);
- balcones del barril en una banda maciza con su ranura de 0,27 m (0,37 mm) como línea marcada;
- letras pegadas al remate.
Las ventanas, los ojos del tambor y las juntas quedan como ranuras.

En DOS PARTES QUE ENCAJAN, como la maqueta de 1:300 (salut_desmontable.py), porque así se hace el molde:
- A, la base: planta baja, alas, rampa, columna y cuello hasta el corte (z = 13,60 m), con una llave redonda hacia arriba
  (Ø 9,0 × 3,0 m reales = Ø 12,4 × 4,1 mm);
- B, el tambor: del corte hacia arriba (barril, tambor, banda, visera, remate), con el hueco de la llave y 0,1 mm de
  holgura por lado. Gira para alinearse con la caja de escalera.

    python3 salut_1-725.py [CARPETA]     # escribe en CARPETA (por defecto, la actual), en milímetros:
        Hotel_Salut_1-725_A_base.stl, Hotel_Salut_1-725_B_tambor.stl     una pieza cada uno, para imprimir
        Hotel_Salut_1-725_2partes.stl     las dos en un archivo, separadas 10 mm
        Hotel_Salut_1-725_montado_VISTA.stl     montado, solo para ver
Comprueba cada parte (estanca, una pieza), que no se solapen, que montado mida 7 cm y las medidas de las líneas; después
pasa la revisión de grosores de la maqueta (revisar_grosores.py) con el mínimo de la resina, 0,3 mm.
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
CARPETA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
os.chdir(SALUT)                    # el programa de la maqueta lee sus datos desde su carpeta; no escribe nada en ella
sys.path.insert(0, SALUT)

import numpy as np, trimesh        # noqa: E402
import edificio as E, stl_limpio as SL   # noqa: E402

import math                      # noqa: E402
from manifold3d import CrossSection, Manifold, OpType   # noqa: E402
import ventanas as VT            # noqa: E402

HONDO = 0.25                     # m reales: 0,34 mm de hondo a 1:725
T = E.T
_v = E._v


def detalles_resina(m):
    """Lo que Pablo pidió el 10/12 sobre la versión de molde:
    - cada balcón del barril con su línea: la ranura entre el canto del forjado y el poyete (FOR_R = 0,27 m, 0,37 mm),
      hundida HONDO, sin cortar las aletas ni la caja de escalera;
    - cada ojo del tambor con un círculo hundido dentro (Ø 1,0 m = 1,4 mm; borde de 0,3 m = 0,4 mm)."""
    fc, fr = _v["FOR_C"], _v["FOR_R"]
    ranuras = []
    for i in range(1, E.N_PL):
        z = E.Z_B0 + i * E.F + fc
        perfil = [(E.R_B - HONDO, z), (E.R_B + 0.2, z), (E.R_B + 0.2, z + fr), (E.R_B - HONDO, z + fr)]
        ranuras.append(Manifold.revolve(CrossSection([perfil]), 192).translate((T[0], T[1], 0)))
    r = Manifold.batch_boolean(ranuras, OpType.Add)
    respeta = []
    for k in range(E.N_AL):                                    # aletas (0,7 m en la versión de molde)
        a = 360.0 * k / E.N_AL + math.degrees(E.FASE_AL)
        respeta.append(Manifold.cube((E.R_AL + 1, 0.7, 40)).translate((E.RF - 1, -0.35, 10)).rotate((0, 0, a)).translate((T[0], T[1], 0)))
    ha = E.ESC_HA + math.radians(1.0)                          # caja de escalera
    cuna = [(0, 0)] + [(30 * math.cos(E.ESC_ANG - ha + 2 * ha * j / 16), 30 * math.sin(E.ESC_ANG - ha + 2 * ha * j / 16)) for j in range(17)]
    respeta.append(Manifold.extrude(CrossSection([cuna]), 40).translate((T[0], T[1], 10)))
    m = m - (r - Manifold.batch_boolean(respeta, OpType.Add))
    ojos = []
    for oj in [h for h in VT.catalogo() if h["tipo"] == "ojo"]:
        a = math.degrees(math.atan2(oj["n"][1], oj["n"][0]))
        cara = E.R_T + _v["OJO_V"]                             # cara del ojo
        c = Manifold.cylinder(HONDO + 0.2, 0.5, 0.5, 48).rotate((0, 90, 0)).translate((cara - HONDO, 0, _v["OJO_Z"]))
        ojos.append(c.rotate((0, 0, a)).translate((T[0], T[1], 0)))
    return m - Manifold.batch_boolean(ojos, OpType.Add)


ZC = 13.60                         # corte, como en la maqueta de 1:300 (por debajo de las vigas del barril)
RP, HP = 4.5, 3.0                  # llave: radio y largo (m reales)
HOLG_MM = 0.1
H = HOLG_MM / MM                   # holgura por lado en m reales
SEP_MM = 10.0                      # separación entre las dos partes en el archivo de las dos

m = detalles_resina(E.edificio())
G = 400.0
arriba = Manifold.cube((G, G, 100.0)).translate((T[0] - G / 2, T[1] - G / 2, ZC))
abajo = Manifold.cube((G, G, 100.0)).translate((T[0] - G / 2, T[1] - G / 2, ZC - 100.0))
A = Manifold.batch_boolean([m, abajo], OpType.Intersect) + E.cil(T, RP, ZC - 0.6, ZC + HP)
B = Manifold.batch_boolean([m, arriba], OpType.Intersect) - E.cil(T, RP + H, ZC - 0.05, ZC + HP + H)
solape = Manifold.batch_boolean([A, B], OpType.Intersect).volume()

fallos = []


def ver(nombre, ok, detalle):
    print(f"{'✓' if ok else '✗'} {nombre}: {detalle}")
    if not ok:
        fallos.append(nombre)


def exporta(man, archivo):
    me = man.to_mesh()
    F = np.asarray(me.tri_verts)
    V2, _ = SL.separar_contactos(np.asarray(me.vert_properties)[:, :3] * MM, F)
    t = trimesh.Trimesh(V2, F, process=True)
    partes = sorted(t.split(only_watertight=False), key=lambda p: -len(p.faces))
    for p in partes[1:]:
        print(f"  quitada pieza suelta de {len(p.faces)} caras en {np.round(p.bounds / MM, 1).tolist()} m")
    ruta = os.path.join(CARPETA, archivo)
    partes[0].export(ruta)
    return ruta, partes[0]


os.makedirs(CARPETA, exist_ok=True)
ra, ta = exporta(A, "Hotel_Salut_1-725_A_base.stl")
rb, tb = exporta(B, "Hotel_Salut_1-725_B_tambor.stl")
for nombre, ruta in (("A base", ra), ("B tambor", rb)):
    c = SL.comprobar(ruta)
    x, y, z = c["caja_mm"]
    ver(f"{nombre}: estanca, una pieza", c["estanco"] and c["cuerpos"] == 1 and c["abiertas"] == 0 and c["no_manifold"] == 0,
        f"cuerpos={c['cuerpos']} abiertas={c['abiertas']} dobles={c['no_manifold']} · {x:.1f} × {y:.1f} × {z:.1f} mm · "
        f"{c['volumen_cm3']:.1f} cm3 · {c['caras']} triángulos")
ver("las dos partes no se solapan", solape < 1e-9, f"{solape:.2e} m3")
montado = trimesh.util.concatenate([ta, tb])
ver("alto montado", abs(montado.extents[2] - 70.0) < 0.5, f"{montado.extents[2]:.1f} mm (objetivo 70)")
ver("llave", True, f"Ø {2 * RP * MM:.2f} × {HP * MM:.2f} mm; hueco Ø {2 * (RP + H) * MM:.2f} × {(HP + H) * MM:.2f} mm (0,1 mm por lado)")
ver("pared del cuello alrededor del hueco", (E.R_CU - RP - H) * MM >= MIN_MM, f"{(E.R_CU - RP - H) * MM:.2f} mm")
for nombre, v in (("línea de balcón, alto", _v["FOR_R"]), ("línea de balcón y círculo del ojo, hondo", HONDO),
                  ("borde del ojo alrededor del círculo", _v["OJO_D"] / 2 - 0.5), ("círculo del ojo, diámetro", 1.0)):
    ver(nombre, v * MM >= MIN_MM, f"{v * MM:.2f} mm")
montado.export(os.path.join(CARPETA, "Hotel_Salut_1-725_montado_VISTA.stl"))
# las dos en un archivo: B de pie, al lado de A, a SEP_MM
tb2 = tb.copy()
tb2.apply_translation([ta.bounds[1][0] + SEP_MM - tb2.bounds[0][0], 0, -tb2.bounds[0][2]])
dos = trimesh.util.concatenate([ta, tb2])
dos.export(os.path.join(CARPETA, "Hotel_Salut_1-725_2partes.stl"))
print(f"  dos partes en un archivo: {' × '.join(f'{v:.1f}' for v in dos.extents)} mm")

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
sys.exit(1 if fallos else 0)
