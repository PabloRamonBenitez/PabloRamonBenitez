"""PROBETA DE AJUSTE del encaje del Salut desmontable 1:300 (dimensiones en mm, ya a escala de impresión).

Una llave igual que la del modelo (Ø 30,00 × 10 mm) sobre un disco, y cuatro bloques con el alojamiento (hueco ciego de 10,1 mm de
profundidad) a cuatro holguras por lado: 0,05 · 0,10 · 0,15 · 0,20 mm. Cada bloque lleva tantas muescas en el borde como su número
(1 = 0,05 … 4 = 0,20). Se imprime en pocos minutos y dice qué holgura entra bien en la impresora y la resina elegidas.
Con la que mejor encaje se regenera el modelo: HOLG_MM en salut_desmontable.py."""
import numpy as np, trimesh
from manifold3d import Manifold, OpType
import stl_limpio as SL

SEG = 96
R_LLAVE, L_LLAVE = 15.0, 10.0
HOLGURAS = (0.05, 0.10, 0.15, 0.20)
H_BLOQUE, OD, PROF = 12.0, 40.0, 10.1


def cil(r, h, x=0.0):
    return Manifold.cylinder(h, r, r, SEG).translate((x, 0.0, 0.0))


# llave: disco de apoyo + cilindro de la llave
llave = cil(20.0, 2.0) + cil(R_LLAVE, L_LLAVE + 2.0)
piezas = [llave]
for i, h in enumerate(HOLGURAS, start=1):
    x = 48.0 * i
    b = cil(OD / 2, H_BLOQUE, x) - cil(R_LLAVE + h, PROF + 0.5, x).translate((0, 0, H_BLOQUE - PROF))
    for k in range(i):                                    # i muescas en el borde, a 30° entre sí
        a = 30.0 * k - 15.0 * (i - 1)
        m = Manifold.cube((3.0, 2.4, 3.0)).translate((OD / 2 - 1.6, -1.2, H_BLOQUE - 3.0 + 0.01)).rotate((0, 0, a)).translate((x, 0, 0))
        b = b - m
    piezas.append(b)

salida = "Prueba_encaje_1-300.stl"
mallas = []
for p in piezas:
    me = p.to_mesh(); mallas.append(trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True))
conj = trimesh.util.concatenate(mallas); conj.export(salida)
print(SL.comprobar(salida))
for nombre, t in zip(["llave"] + [f"bloque {i + 1} (holgura {h:.2f} mm)" for i, h in enumerate(HOLGURAS)], mallas):
    b = t.bounds[1] - t.bounds[0]; print(f"  {nombre}: {b[0]:.1f} × {b[1]:.1f} × {b[2]:.1f} mm · estanco {t.is_watertight} · {t.volume / 1000:.2f} cm³")
