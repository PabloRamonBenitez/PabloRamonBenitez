"""Volumen del Instituto de Información Científica (UkrINTEI) desde cotas.py.

    python3 edificio.py [salida.stl]      # por defecto: Instituto_1-300.stl (milímetros, escala 1:300)
"""
import math
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

import cotas as C

ESCALA = 1000.0 / 300.0   # m -> mm a 1:300
SEG = 128                 # segmentos de las piezas redondas


def caja(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prisma(pts, z0, z1):
    return Manifold.extrude(CrossSection([pts]), z1 - z0).translate([0, 0, z0])


def revolucion(perfil, cx, cy):
    """perfil: [(r, z)] cerrado, r >= 0, en sentido antihorario en el plano (r, z)."""
    return Manifold.revolve(CrossSection([perfil]), SEG).translate([cx, cy, 0])


def fachada_ventanas(x0, x1, hondo=0.25):
    """Bandas de ventanas metidas en la fachada principal (y = 0), con montantes cada MODULO."""
    huecos = []
    for z0, z1 in (C.VENT_ALTA, C.VENT_BAJA):
        n = max(1, round((x1 - x0) / C.MODULO))
        paso = (x1 - x0) / n
        for i in range(n):
            a = x0 + i * paso + 0.15
            b = x0 + (i + 1) * paso - 0.15
            huecos.append(caja(a, b, -0.01, hondo, z0, z1))
    return huecos


def cuerpo_bajo():
    partes = [
        caja(0, C.TORRE_X[1], 0, C.FONDO_TORRE, 0, C.H_BLOQUE),
        caja(C.TORRE_X[1], C.OVNI_X, 0, C.FONDO_NO, 0, C.H_BLOQUE),
        caja(C.OVNI_X, C.ZAPATO_X0, 0, C.FONDO_SE, 0, C.H_BLOQUE),
        prisma([(C.ZAPATO_X0, 0), (C.LARGO, 0), (C.LARGO, C.ZAPATO_FONDO),
                (C.ZAPATO_X0 - C.ZAPATO_SESGO, C.ZAPATO_FONDO)], 0, C.H_BLOQUE),
    ]
    # Desnivel en el extremo A: el zócalo baja con el terreno
    cuna = Manifold.extrude(CrossSection([[(0, 0), (0, -C.DESNIVEL_A), (22.37, 0)]]), C.FONDO_TORRE)
    cuna = cuna.rotate([90, 0, 0]).translate([0, C.FONDO_TORRE, 0])
    partes.append(cuna)
    m = Manifold.batch_boolean(partes, _union())
    # Ventanas de la fachada principal, salvo bajo el ovni (allí manda la lente)
    r = C.D_OVNI / 2
    for a, b in ((0.6, C.OVNI_X - r - 0.3), (C.OVNI_X + r + 0.3, C.LARGO - 0.6)):
        for h in fachada_ventanas(a, b):
            m = m - h
    return m


def torre():
    x0, x1 = C.TORRE_X
    y0, y1 = C.TORRE_Y
    m = caja(x0, x1, y0, y1, C.H_BLOQUE - 0.01, C.H_TORRE)
    # Muro cortina en las dos caras largas: paños metidos 0,3 m con montantes y travesaños de 0,25 m
    gx0, gx1 = x0 + C.TORRE_BORDE, x1 - C.TORRE_MACIZO
    gz0, gz1 = C.H_BLOQUE + C.TORRE_BANDA_ABAJO, C.H_TORRE - C.TORRE_BANDA_ARRIBA
    pw = (gx1 - gx0) / C.TORRE_COLUMNAS
    ph = (gz1 - gz0) / C.TORRE_FILAS
    huecos = []
    for i in range(C.TORRE_COLUMNAS):
        for j in range(C.TORRE_FILAS):
            a, b = gx0 + i * pw + 0.125, gx0 + (i + 1) * pw - 0.125
            c, d = gz0 + j * ph + 0.125, gz0 + (j + 1) * ph - 0.125
            huecos.append(caja(a, b, y0 - 0.01, y0 + 0.3, c, d))
            huecos.append(caja(a, b, y1 - 0.3, y1 + 0.01, c, d))
    # Testero NO (x = x0), también muro cortina
    gy0, gy1 = y0 + C.TORRE_BORDE, y1 - C.TORRE_BORDE
    pt = (gy1 - gy0) / C.TORRE_COLUMNAS_TESTERO
    for i in range(C.TORRE_COLUMNAS_TESTERO):
        for j in range(C.TORRE_FILAS):
            a, b = gy0 + i * pt + 0.125, gy0 + (i + 1) * pt - 0.125
            c, d = gz0 + j * ph + 0.125, gz0 + (j + 1) * ph - 0.125
            huecos.append(caja(x0 - 0.01, x0 + 0.3, a, b, c, d))
    return m - Manifold.batch_boolean(huecos, _union())


def _union():
    from manifold3d import OpType
    return OpType.Add


def ovni():
    r = C.D_OVNI / 2
    zc = C.Z_LENTE_ABAJO + C.R_LENTE
    n = 40
    # Lente inferior: casquete de radio 32 hasta el borde, canto plano hasta el anillo
    lente = [(0.0, C.Z_LENTE_ABAJO)]
    for k in range(1, n + 1):
        rr = r * k / n
        lente.append((rr, zc - math.sqrt(C.R_LENTE ** 2 - rr ** 2)))
    lente += [(r, C.Z_ANILLO[0]), (0.0, C.Z_ANILLO[0])]
    m = revolucion(lente, C.OVNI_X, C.OVNI_Y)
    # Banda acristalada metida
    m = m + revolucion([(0, C.Z_ANILLO[0] - 0.01), (C.R_ANILLO_VIDRIO, C.Z_ANILLO[0] - 0.01),
                        (C.R_ANILLO_VIDRIO, C.Z_ANILLO[1] + 0.01), (0, C.Z_ANILLO[1] + 0.01)],
                       C.OVNI_X, C.OVNI_Y)
    # Montantes del anillo
    nm = 48
    for k in range(nm):
        t = 2 * math.pi * k / nm
        post = caja(-0.1, 0.1, C.R_ANILLO_VIDRIO - 0.05, r - 0.25, C.Z_ANILLO[0] - 0.01, C.Z_ANILLO[1] + 0.01)
        m = m + post.rotate([0, 0, math.degrees(t)]).translate([C.OVNI_X, C.OVNI_Y, 0])
    # Cúpula: canto de 0,35 m y casquete hasta +19,66
    z_borde = C.Z_ANILLO[1] + 0.35
    sag = C.Z_TOPE - z_borde
    R = (r ** 2 + sag ** 2) / (2 * sag)
    zc2 = C.Z_TOPE - R
    cup = [(0.0, C.Z_ANILLO[1]), (r, C.Z_ANILLO[1])]
    for k in range(n, -1, -1):
        rr = r * k / n
        cup.append((rr, zc2 + math.sqrt(R ** 2 - rr ** 2)))
    m = m + revolucion(cup, C.OVNI_X, C.OVNI_Y)
    return m


def sobre_la_lente():
    """Lo que queda por encima de la cara de abajo de la lente, dentro del disco: el bloque no entra ahí."""
    r = C.D_OVNI / 2
    zc = C.Z_LENTE_ABAJO + C.R_LENTE
    n = 40
    p = [(0.0, C.Z_LENTE_ABAJO + 0.05)]
    for k in range(1, n + 1):
        rr = r * k / n
        p.append((rr, zc - math.sqrt(C.R_LENTE ** 2 - rr ** 2) + 0.05))
    p += [(r, 40.0), (0.0, 40.0)]
    return revolucion(p, C.OVNI_X, C.OVNI_Y)


def modelo():
    bajo = cuerpo_bajo() - sobre_la_lente()
    return bajo + torre() + ovni()


def a_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 else "Instituto_1-300.stl"
    t = a_trimesh(modelo().scale([ESCALA] * 3))
    t.export(salida)
    print(salida, "estanco" if t.is_watertight else "NO ESTANCO", "x".join(f"{v:.1f}" for v in t.extents), "mm",
          f"{t.volume / 1000:.1f} cm3", len(t.faces), "triángulos")
