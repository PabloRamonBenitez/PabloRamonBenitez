"""Maqueta pequeña del Instituto a 1:1250 (unos 12 cm de largo), para imprimir en resina.

Los volúmenes salen de edificio.py y cotas.py. Los detalles finos (montantes, letras, vidrio enrasado) se quitan y lo
que se ve a ese tamaño se marca con ranuras de 0,3 mm de ancho y 0,3 mm de hondo:
- las dos bandas de ventanas del bloque bajo, en todas las fachadas que las tienen, y el ventanal bajo el disco;
- la torre: una línea por planta (14) y una por paño (10 de frente y detrás, 4 en el testero); el núcleo, liso;
- el disco: el anillo de vidrio metido 0,4 mm bajo la cúpula;
- la cubierta del bloque y de la torre, hundida dentro de un pretil de 0,4 mm.

    python3 edificio_1250.py [salida.stl]     # por defecto: Instituto_1-1250.stl (milímetros)
Sale con error si la pieza no es estanca o si alguna línea o pared queda por debajo de lo que imprime la resina.
"""
import math
import sys

import cotas as C
import edificio as E
from edificio import caja, extruir, union, revolucion

ESCALA_N = 1250
MM = 1000.0 / ESCALA_N          # mm por metro
MIN_MM = 0.3                    # línea y pared mínimas en resina
RANURA = MIN_MM / MM            # 0,375 m reales: ancho y hondo de cada ranura
PRETIL_1250 = 0.4 / MM          # pretil de 0,4 mm
ANILLO_DENTRO = 0.4 / MM        # vidrio del disco 0,4 mm hacia dentro
R = E.R


def banda(x0, x1, cara, eje="x", atras=False, zs=(C.VENT_BAJA, C.VENT_ALTA)):
    """Las bandas de ventanas como franjas hundidas, sin montantes."""
    d = -RANURA if atras else 0.0
    out = []
    for z0, z1 in zs:
        if eje == "x":
            out.append(caja(x0, x1, cara + d - (0.01 if not atras else 0), cara + d + RANURA + (0.01 if atras else 0), z0, z1))
        else:
            out.append(caja(cara + d - (0.01 if not atras else 0), cara + d + RANURA + (0.01 if atras else 0), x0, x1, z0, z1))
    return out


def cuerpo_bajo():
    planta = E.planta_bloque()
    m = extruir(planta, 0, C.H_BLOQUE)
    largo_cuna = 22.37 * C.K_ALZADO
    from manifold3d import CrossSection, Manifold
    cuna = Manifold.extrude(CrossSection([[(0, 0), (0, -C.DESNIVEL_A), (largo_cuna, 0)]]), C.BASE_FONDO)
    m = m + cuna.rotate([90, 0, 0]).translate([0, C.BASE_FONDO, 0])
    m = m - extruir(planta.buffer(-PRETIL_1250, join_style="mitre"), C.H_BLOQUE - RANURA, C.H_BLOQUE + 1)
    dx = math.sqrt(R ** 2 - (C.FONDO_MEDIO - C.OVNI_Y) ** 2)
    h = []
    h += banda(0.5, C.LARGO - 0.5, 0.0)                                               # delante, todo el largo
    h += banda(0.6, C.BASE_FONDO - 0.6, 0.0, eje="y")                                 # testero A
    h += banda(0.6, E.X_BASE - 0.6, C.BASE_FONDO, atras=True)                         # base, detrás
    h += banda(C.FONDO_MEDIO + 0.6, C.BASE_FONDO - 0.6, E.X_BASE, eje="y", atras=True)  # base, lado NO
    h += banda(E.X_BASE + 0.6, E.OX - dx - 0.3, C.FONDO_MEDIO, atras=True)            # tramo medio, detrás
    h += banda(E.X_CAMBIO + 0.6, E.X_PASO - 0.6, C.FONDO_CALLE, atras=True)           # pico, segundo ancho
    h += banda(E.X_PASO + 0.6, C.LARGO - C.PICO_LARGO - 0.6, C.FONDO_PICO, atras=True)  # pico, primer ancho
    h += banda(E.OX - dx, E.OX + dx, C.FONDO_MEDIO, atras=True, zs=[(0.5, C.H_BLOQUE)])  # ventanal bajo el disco
    return m - union(h)


def torre():
    x0, x1 = E.TORRE_X
    y0, y1 = C.TORRE_Y
    m = caja(x0, x1, y0, y1, C.H_BLOQUE - 0.5, C.H_TORRE)
    m = m - caja(x0 + PRETIL_1250, x1 - PRETIL_1250, y0 + PRETIL_1250, y1 - PRETIL_1250, C.H_TORRE - RANURA, C.H_TORRE + 1)
    gx0, gx1 = x0 + C.TORRE_BORDE, x1 - C.TORRE_MACIZO
    gz0, gz1 = C.H_BLOQUE + C.TORRE_BANDA_ABAJO, C.H_TORRE - C.TORRE_BANDA_ARRIBA
    gy0, gy1 = y0 + C.TORRE_BORDE, y1 - C.TORRE_BORDE
    plantas = C.TORRE_FILAS // 2
    w = RANURA / 2
    r = []
    for j in range(plantas + 1):                       # líneas de planta, en las tres caras de vidrio
        z = gz0 + j * (gz1 - gz0) / plantas
        r += [caja(gx0 - w, gx1 + w, y0 - 0.01, y0 + RANURA, z - w, z + w),
              caja(gx0 - w, gx1 + w, y1 - RANURA, y1 + 0.01, z - w, z + w),
              caja(x0 - 0.01, x0 + RANURA, gy0 - w, gy1 + w, z - w, z + w)]
    for i in range(C.TORRE_COLUMNAS + 1):              # paños, delante y detrás
        x = gx0 + i * (gx1 - gx0) / C.TORRE_COLUMNAS
        r += [caja(x - w, x + w, y0 - 0.01, y0 + RANURA, gz0 - w, gz1 + w),
              caja(x - w, x + w, y1 - RANURA, y1 + 0.01, gz0 - w, gz1 + w)]
    for i in range(C.TORRE_COLUMNAS_TESTERO + 1):      # paños del testero A
        y = gy0 + i * (gy1 - gy0) / C.TORRE_COLUMNAS_TESTERO
        r.append(caja(x0 - 0.01, x0 + RANURA, y - w, y + w, gz0 - w, gz1 + w))
    return m - union(r)


def ovni():
    zc = E.Z_LENTE_ABAJO + C.R_LENTE
    n = 40
    lente = [(0.0, E.Z_LENTE_ABAJO)] + [(R * k / n, zc - math.sqrt(C.R_LENTE ** 2 - (R * k / n) ** 2)) for k in range(1, n + 1)]
    lente += [(R, C.Z_ANILLO[0]), (0.0, C.Z_ANILLO[0])]
    m = revolucion(lente, E.OX, C.OVNI_Y)
    rv = R - ANILLO_DENTRO
    m = m + revolucion([(0, C.Z_ANILLO[0] - 0.01), (rv, C.Z_ANILLO[0] - 0.01),
                        (rv, C.Z_ANILLO[1] + 0.01), (0, C.Z_ANILLO[1] + 0.01)], E.OX, C.OVNI_Y)
    z_borde = C.Z_ANILLO[1] + 0.35
    sag = C.Z_TOPE - z_borde
    Rc = (R ** 2 + sag ** 2) / (2 * sag)
    zc2 = C.Z_TOPE - Rc
    cup = [(0.0, C.Z_ANILLO[1]), (R, C.Z_ANILLO[1])] + [(R * k / n, zc2 + math.sqrt(Rc ** 2 - (R * k / n) ** 2)) for k in range(n, -1, -1)]
    return m + revolucion(cup, E.OX, C.OVNI_Y)


def modelo():
    return (cuerpo_bajo() - E.sobre_la_lente()) + torre() + ovni()


def comprobar(t):
    """Lo que la resina necesita y lo que tiene que medir."""
    fallos = []

    def ver(nombre, ok, detalle):
        print(f"{'✓' if ok else '✗'} {nombre}: {detalle}")
        if not ok:
            fallos.append(nombre)

    x, y, z = t.extents
    ver("estanca", t.is_watertight, "sí" if t.is_watertight else "no")
    ver("largo", abs(x - C.LARGO * MM) < 0.2, f"{x:.1f} mm (152 m a 1:{ESCALA_N} = {C.LARGO * MM:.1f})")
    ver("alto", abs(z - (C.H_TORRE + C.DESNIVEL_A) * MM) < 0.2, f"{z:.1f} mm")
    ver("ancho y hondo de ranura", RANURA * MM >= MIN_MM - 1e-9, f"{RANURA * MM:.2f} mm")
    ver("pretil", PRETIL_1250 * MM >= MIN_MM, f"{PRETIL_1250 * MM:.2f} mm")
    # Lo que queda entre dos ranuras o entre bandas
    paso_planta = (C.H_TORRE - C.TORRE_BANDA_ARRIBA - C.H_BLOQUE - C.TORRE_BANDA_ABAJO) / (C.TORRE_FILAS // 2)
    paso_pano = (E.TORRE_X[1] - E.TORRE_X[0] - C.TORRE_BORDE - C.TORRE_MACIZO) / C.TORRE_COLUMNAS
    paso_test = (C.TORRE_Y[1] - C.TORRE_Y[0] - 2 * C.TORRE_BORDE) / C.TORRE_COLUMNAS_TESTERO
    for nombre, p in (("entre plantas", paso_planta), ("entre paños", paso_pano), ("entre paños del testero", paso_test)):
        ver(nombre, (p - RANURA) * MM >= MIN_MM, f"{p * MM:.2f} mm de paso, {(p - RANURA) * MM:.2f} mm de pared")
    for nombre, (a, b) in (("zócalo", (0, C.VENT_BAJA[0])), ("granito", (C.VENT_BAJA[1], C.VENT_ALTA[0])),
                           ("imposta", (C.VENT_ALTA[1], C.H_BLOQUE))):
        ver(nombre, (b - a) * MM >= MIN_MM, f"{(b - a) * MM:.2f} mm")
    return fallos


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 else "Instituto_1-1250.stl"
    import numpy as np, trimesh
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "maqueta_salut"))
    sys.dont_write_bytecode = True
    import stl_limpio as SL            # separa las aristas donde dos sólidos se tocan (las ve doble quien funde vértices)
    me = modelo().scale([MM] * 3).to_mesh()
    F = np.asarray(me.tri_verts)
    V, _ = SL.separar_contactos(np.asarray(me.vert_properties)[:, :3], F)
    trimesh.Trimesh(V, F, process=False).export(salida)
    t = trimesh.load(salida, process=True)   # lo que verá la impresora: vértices fundidos
    fallos = comprobar(t)
    c = SL.comprobar(salida)
    if c["no_manifold"] or c["abiertas"] or c["cuerpos"] != 1:
        print("✗ malla:", c)
        fallos.append("malla")
    print(salida, "x".join(f"{v:.1f}" for v in t.extents), "mm", f"{t.volume / 1000:.2f} cm3", len(t.faces), "triángulos")
    sys.exit(1 if fallos else 0)
