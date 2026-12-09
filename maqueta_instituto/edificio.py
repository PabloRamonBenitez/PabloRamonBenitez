"""Volumen del Instituto de Información Científica (UkrINTEI) desde cotas.py.

    python3 edificio.py [salida.stl]      # por defecto: Instituto_1-300.stl (milímetros, escala 1:300)
"""
import math
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, Manifold, OpType
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import cotas as C

ESCALA = 1000.0 / 300.0   # m -> mm a 1:300
SEG = 128                 # segmentos de las piezas redondas
R = C.D_OVNI / 2
OX = C.LARGO - C.OVNI_S   # centro del ovni en x
Z_LENTE_ABAJO = C.Z_ANILLO[0] - (C.R_LENTE - math.sqrt(C.R_LENTE ** 2 - R ** 2))
X_BASE = C.LARGO - C.S_BASE
X_CAMBIO = C.LARGO - C.S_CAMBIO
X_PASO = C.LARGO - C.S_PASO
TORRE_X = (C.LARGO - C.S_TORRE[1], C.LARGO - C.S_TORRE[0])


def caja(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def union(partes):
    return Manifold.batch_boolean(list(partes), OpType.Add)


def extruir(poligono, z0, z1):
    """Polígono de shapely (con o sin agujeros) extruido entre z0 y z1."""
    polys = getattr(poligono, "geoms", [poligono])
    anillos = []
    for p in polys:
        anillos.append(list(p.exterior.coords)[:-1])
        anillos += [list(i.coords)[:-1] for i in p.interiors]
    return Manifold.extrude(CrossSection(anillos, FillRule.EvenOdd), z1 - z0).translate([0, 0, z0])


def revolucion(perfil, cx, cy):
    return Manifold.revolve(CrossSection([perfil]), SEG).translate([cx, cy, 0])


# --- Cuerpo bajo -------------------------------------------------------------------------
def planta_bloque():
    xp = C.LARGO - C.PICO_LARGO
    return unary_union([
        box(0, 0, X_BASE, C.BASE_FONDO),                       # base de la torre, rectangular
        box(X_BASE - 0.01, 0, X_CAMBIO, C.FONDO_MEDIO),        # de la base al borde NO del disco
        Polygon([(X_CAMBIO - 0.01, 0), (C.LARGO, 0), (C.LARGO, C.PICO_FONDO), (xp, C.FONDO_PICO),
                 (X_PASO, C.FONDO_PICO), (X_PASO, C.FONDO_CALLE), (X_CAMBIO - 0.01, C.FONDO_CALLE)]),
    ]).simplify(0.001)


def ventanas_banda(x0, x1, cara=0.0, eje="x", hondo=C.VIDRIO_HONDO, poste=C.MONTANTE, atras=False):
    """Huecos de las dos bandas de ventanas en una fachada, con montantes cada MODULO.
    atras=True: la fachada mira hacia +y (o +x) y el hueco entra hacia −y (o −x)."""
    if atras:
        return [h.translate([0, -hondo, 0] if eje == "x" else [-hondo, 0, 0])
                for h in ventanas_banda(x0, x1, cara, eje, hondo, poste)]
    huecos = []
    n = max(1, round((x1 - x0) / C.MODULO))
    paso = (x1 - x0) / n
    for z0, z1 in (C.VENT_ALTA, C.VENT_BAJA):
        for i in range(n):
            a, b = x0 + i * paso + poste / 2, x0 + (i + 1) * paso - poste / 2
            if eje == "x":
                huecos.append(caja(a, b, cara - 0.01, cara + hondo, z0, z1))
            else:   # fachada en el plano x = cara
                huecos.append(caja(cara - 0.01, cara + hondo, a, b, z0, z1))
    return huecos


def cuerpo_bajo():
    planta = planta_bloque()
    m = extruir(planta, 0, C.H_BLOQUE)
    # Desnivel en el extremo A: el zócalo baja con el terreno
    largo_cuna = 22.37 * C.K_ALZADO
    cuna = Manifold.extrude(CrossSection([[(0, 0), (0, -C.DESNIVEL_A), (largo_cuna, 0)]]), C.BASE_FONDO)
    m = m + cuna.rotate([90, 0, 0]).translate([0, C.BASE_FONDO, 0])
    # Cubierta con pollete perimetral
    g, h = C.PRETIL
    m = m - extruir(planta.buffer(-g, join_style="mitre"), C.H_BLOQUE - h, C.H_BLOQUE + 1)
    # Ventanas. Delante: a todo lo largo, también bajo la lente (fotos 109, 111). La base de la torre, con ventanas
    # todo alrededor (foto de la obra, Pablo). Detrás, las mismas bandas (Pablo: suponerlas), y bajo el disco el
    # ventanal grande hasta la lente (foto de la parte de atrás).
    dx = math.sqrt(R ** 2 - (C.FONDO_MEDIO - C.OVNI_Y) ** 2)   # el disco cubre la fachada trasera en OX ± dx
    huecos = []
    huecos += ventanas_banda(0.5, C.LARGO - 0.5)
    huecos += ventanas_banda(0.6, C.BASE_FONDO - 0.6, cara=0.0, eje="y")                       # testero A
    huecos += ventanas_banda(0.6, X_BASE - 0.6, cara=C.BASE_FONDO, atras=True)               # base, detrás
    huecos += ventanas_banda(C.FONDO_MEDIO + 0.6, C.BASE_FONDO - 0.6, cara=X_BASE, eje="y", atras=True)  # base, NO
    huecos += ventanas_banda(X_BASE + 0.6, OX - dx - 0.3, cara=C.FONDO_MEDIO, atras=True)   # tramo medio, detrás
    huecos += ventanas_banda(X_CAMBIO + 0.6, X_PASO - 0.6, cara=C.FONDO_CALLE, atras=True)     # pico, segundo ancho
    huecos += ventanas_banda(X_PASO + 0.6, C.LARGO - C.PICO_LARGO - 0.6, cara=C.FONDO_PICO, atras=True)  # primero
    # Ventanal de detrás bajo el disco: paños de 3 × 1,5 m desde 0,5 m hasta la lente
    n = max(1, round(2 * dx / C.VENTANAL_PASO[0]))
    pw = 2 * dx / n
    filas = int((C.H_BLOQUE - 0.5) / C.VENTANAL_PASO[1])
    for i in range(n):
        for j in range(filas):
            z0 = 0.5 + j * C.VENTANAL_PASO[1]
            huecos.append(caja(OX - dx + i * pw + C.MONTANTE / 2, OX - dx + (i + 1) * pw - C.MONTANTE / 2,
                               C.FONDO_MEDIO - C.VIDRIO_HONDO, C.FONDO_MEDIO + 0.01,
                               z0 + C.MONTANTE / 2, z0 + C.VENTANAL_PASO[1] - C.MONTANTE / 2))
    return m - union(huecos)


# --- Torre -------------------------------------------------------------------------------
def letras():
    fp = FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
    piezas = []
    x_centro = TORRE_X[1] - C.TORRE_MACIZO + 1.6
    z = C.H_TORRE - C.TORRE_BANDA_ARRIBA - 0.4
    for ch in C.LETRAS:
        tp = TextPath((0, 0), ch, size=1.0, prop=fp)
        polys = [p for p in tp.to_polygons() if len(p) >= 3]
        pts = np.vstack(polys)
        x0, y0 = pts.min(0)
        x1, y1 = pts.max(0)
        s = C.LETRA_ALTO / (y1 - y0)
        anillos = [[((px - (x0 + x1) / 2) * s, (py - y0) * s) for px, py in p] for p in polys]
        z -= C.LETRA_ALTO + 0.45
        sol = Manifold.extrude(CrossSection(anillos, FillRule.EvenOdd), C.LETRA_SALIENTE + 0.02).rotate([90, 0, 0])
        piezas.append(sol.translate([x_centro, C.TORRE_Y[0] + 0.02, z]))
    return union(piezas)


def torre():
    x0, x1 = TORRE_X
    y0, y1 = C.TORRE_Y
    g, h = C.PRETIL
    m = caja(x0, x1, y0, y1, C.H_BLOQUE - h - 0.01, C.H_TORRE)
    m = m - caja(x0 + g, x1 - g, y0 + g, y1 - g, C.H_TORRE - h, C.H_TORRE + 1)
    gx0, gx1 = x0 + C.TORRE_BORDE, x1 - C.TORRE_MACIZO
    gz0, gz1 = C.H_BLOQUE + C.TORRE_BANDA_ABAJO, C.H_TORRE - C.TORRE_BANDA_ARRIBA
    pw = (gx1 - gx0) / C.TORRE_COLUMNAS
    ph = (gz1 - gz0) / C.TORRE_FILAS
    gy0, gy1 = y0 + C.TORRE_BORDE, y1 - C.TORRE_BORDE
    pt = (gy1 - gy0) / C.TORRE_COLUMNAS_TESTERO
    huecos = []
    m2, hv = C.MONTANTE / 2, C.VIDRIO_HONDO
    for j in range(C.TORRE_FILAS):
        c, d = gz0 + j * ph + m2, gz0 + (j + 1) * ph - m2
        for i in range(C.TORRE_COLUMNAS):
            a, b = gx0 + i * pw + m2, gx0 + (i + 1) * pw - m2
            huecos.append(caja(a, b, y0 - 0.01, y0 + hv, c, d))
            huecos.append(caja(a, b, y1 - hv, y1 + 0.01, c, d))
        for i in range(C.TORRE_COLUMNAS_TESTERO):
            a, b = gy0 + i * pt + m2, gy0 + (i + 1) * pt - m2
            huecos.append(caja(x0 - 0.01, x0 + hv, a, b, c, d))
    return m - union(huecos) + letras()


# --- Ovni --------------------------------------------------------------------------------
def ovni():
    zc = Z_LENTE_ABAJO + C.R_LENTE
    n = 40
    lente = [(0.0, Z_LENTE_ABAJO)]
    for k in range(1, n + 1):
        rr = R * k / n
        lente.append((rr, zc - math.sqrt(C.R_LENTE ** 2 - rr ** 2)))
    lente += [(R, C.Z_ANILLO[0]), (0.0, C.Z_ANILLO[0])]
    m = revolucion(lente, OX, C.OVNI_Y)
    # Anillo de vidrio casi al borde, bajo el vuelo de la cúpula, con montantes finos (fotos 109, 111, 113)
    rv = R - C.VIDRIO_ANILLO_DENTRO
    m = m + revolucion([(0, C.Z_ANILLO[0] - 0.01), (rv, C.Z_ANILLO[0] - 0.01),
                        (rv, C.Z_ANILLO[1] + 0.01), (0, C.Z_ANILLO[1] + 0.01)], OX, C.OVNI_Y)
    postes = []
    for k in range(C.ANILLO_MONTANTES):
        post = caja(-C.MONTANTE / 2, C.MONTANTE / 2, rv - 0.05, rv + 0.12, C.Z_ANILLO[0] - 0.01, C.Z_ANILLO[1] + 0.01)
        postes.append(post.rotate([0, 0, 360.0 * k / C.ANILLO_MONTANTES]).translate([OX, C.OVNI_Y, 0]))
    m = m + union(postes)
    z_borde = C.Z_ANILLO[1] + 0.35
    sag = C.Z_TOPE - z_borde
    Rc = (R ** 2 + sag ** 2) / (2 * sag)
    zc2 = C.Z_TOPE - Rc
    cup = [(0.0, C.Z_ANILLO[1]), (R, C.Z_ANILLO[1])]
    for k in range(n, -1, -1):
        rr = R * k / n
        cup.append((rr, zc2 + math.sqrt(Rc ** 2 - rr ** 2)))
    return m + revolucion(cup, OX, C.OVNI_Y)


def sobre_la_lente():
    """Dentro del disco, el bloque llega solo hasta la cara de abajo de la lente: su cornisa y su pretil acaban
    en el borde del disco (foto de la parte de atrás) y no tocan el vidrio del anillo."""
    zc = Z_LENTE_ABAJO + C.R_LENTE
    n = 40
    p = [(0.0, Z_LENTE_ABAJO + 0.02)]
    for k in range(1, n + 1):
        rr = R * k / n
        p.append((rr, zc - math.sqrt(C.R_LENTE ** 2 - rr ** 2) + 0.02))
    p += [(R, 40.0), (0.0, 40.0)]
    return revolucion(p, OX, C.OVNI_Y)


def modelo():
    return (cuerpo_bajo() - sobre_la_lente()) + torre() + ovni()


def a_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 else "Instituto_1-300.stl"
    t = a_trimesh(modelo().scale([ESCALA] * 3))
    t.export(salida)
    print(salida, "estanco" if t.is_watertight else "NO ESTANCO", "x".join(f"{v:.1f}" for v in t.extents), "mm",
          f"{t.volume / 1000:.1f} cm3", len(t.faces), "triángulos")
