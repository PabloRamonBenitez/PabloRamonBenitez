"""Comprueba el volumen del Instituto contra cada medida de Pablo, la sección, el alzado y las juntas.

    python3 comprobar.py [CARPETA_IMAGENES SALIDA]   # con las imágenes, dibuja además la planta del volumen
                                                     # sobre la vista de Google enderezada y el alzado encima
Sale con error si algo no pasa. Las imágenes no están en el repositorio.
"""
import math
import sys

import numpy as np
from shapely.geometry import Point

import cotas as C
import edificio as E

R = C.D_OVNI / 2
fallos = []


def ver(nombre, valor, objetivo, tol, unidad="m"):
    ok = abs(valor - objetivo) <= tol
    print(f"{'✓' if ok else '✗'} {nombre}: {valor:.2f} {unidad} (objetivo {objetivo} ± {tol})")
    if not ok:
        fallos.append(nombre)


def si(nombre, ok, detalle=""):
    print(f"{'✓' if ok else '✗'} {nombre} {detalle}")
    if not ok:
        fallos.append(nombre)


# 1. Medidas de Pablo en Google (desde la esquina del pico, marco s = LARGO − x)
cs, cy = C.OVNI_S, C.OVNI_Y
ver("esquina → disco en línea recta (Pablo 34,87)", math.hypot(cs, cy) - R, 34.87, 0.4)
ver("esquina → disco por la fachada (Pablo 35,56)", cs - math.sqrt(R ** 2 - cy ** 2), 35.56, 0.4)
ver("testero del pico (Pablo 13,5 y 13,68)", C.PICO_FONDO, 13.59, 0.2)
ver("diagonal del pico (Pablo 12,87; la lectura en la captura sale 1,4 más corta)", math.hypot(C.PICO_LARGO, C.PICO_FONDO - C.FONDO_PICO), 12.87, 1.6)
ver("testero trasero → segunda esquina (Pablo 20,69)", math.hypot(C.S_PASO, C.PICO_FONDO - C.FONDO_PICO), 20.69, 0.8)
ver("fondo junto al disco (Pablo 6,77)", C.FONDO_CALLE, 6.77, 0.3)
si("dos anchos: el primero más ancho que el segundo", C.FONDO_PICO > C.FONDO_CALLE and C.PICO_LARGO < C.S_PASO < C.S_CAMBIO)
ver("largo hasta la esquina de la calle de la base (Pablo 150,54; alzado 152)", C.LARGO, 151.0, 1.5)
ver("esquina → fin de la diagonal (Pablo 13,27)", math.hypot(C.PICO_LARGO, C.FONDO_PICO), 13.27, 1.0)
ver("esquina → borde de la base (Pablo 97,27–98,75)", C.S_BASE, 98.0, 1.0)
ver("base más allá de la torre hacia el ovni (Pablo «2 o 3 m»)", C.S_TORRE[0] - C.S_BASE, 2.5, 1.0)
ver("fondo del tramo entre base y ovni (Pablo 11,44 / 11,6 / 11,71)", C.FONDO_MEDIO, 11.58, 0.2)
ver("diámetro del ovni (corte 34,28; Google 34)", C.D_OVNI, 34.2, 0.5)

# 2. Sección y alzado
ver("fondo de la base (sección de la torre 5+5+3+5+5)", C.BASE_FONDO, 23.0, 0.3)
ver("torre centrada en la base", (C.TORRE_Y[0] + C.TORRE_Y[1]) / 2, C.BASE_FONDO / 2, 0.1)
ver("largo de la torre (alzado 40,7 × 0,94; Google 38)", C.S_TORRE[1] - C.S_TORRE[0], 38.0, 1.0)
ver("base más allá de la torre en A (alzado 12,84 × 0,94)", C.LARGO - C.S_TORRE[1], 12.84 * 0.94, 1.0)
ver("centro del ovni (Google enderezado 53; alzado 53,5)", C.OVNI_S, 53.0, 1.5)
ver("alto de la torre (sección +60,0)", C.H_TORRE, 60.0, 0.1)
ver("alto del ovni sobre la cornisa: anillo + cúpula (corte 1,8 + 7,36)", C.Z_TOPE - C.Z_ANILLO[0], 9.16, 0.2)

ver("ventanas de abajo, arranque (alzado 1,4)", C.VENT_BAJA[0], 1.4, 0.2)
ver("ventanas de abajo, dintel (alzado 4,6)", C.VENT_BAJA[1], 4.6, 0.2)
ver("ventanas de arriba, arranque (alzado 7,3)", C.VENT_ALTA[0], 7.3, 0.2)
ver("ventanas de arriba, dintel (alzado 9,8)", C.VENT_ALTA[1], 9.8, 0.2)
ver("imposta / ventana de arriba (foto 113 ≈ 0,8; alzado 0,7)", (C.H_BLOQUE - C.VENT_ALTA[1]) / (C.VENT_ALTA[1] - C.VENT_ALTA[0]), 0.75, 0.1, "")

# 3. Planta: ángulos rectos salvo la diagonal del pico
p = E.planta_bloque()
xy = list(p.exterior.coords)[:-1]
oblicuos = []
for i in range(len(xy)):
    a, b, c = np.array(xy[i - 1]), np.array(xy[i]), np.array(xy[(i + 1) % len(xy)])
    u, v = a - b, c - b
    ang = math.degrees(math.acos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
    if abs(ang - 90) > 0.5 and abs(ang - 270) > 0.5:
        oblicuos.append((tuple(np.round(b, 2)), round(ang, 1)))
pico = {(round(C.LARGO, 2), round(C.PICO_FONDO, 2)), (round(C.LARGO - C.PICO_LARGO, 2), round(C.FONDO_PICO, 2))}
si("planta en ángulo recto salvo la diagonal del pico", {o[0] for o in oblicuos} <= pico, str(oblicuos))

# 4. Juntas
disco = Point(E.OX, cy).buffer(R, 256)
paso = [(E.X_CAMBIO, C.FONDO_CALLE), (E.X_CAMBIO, C.FONDO_MEDIO)]
si("el cambio de fondo no asoma fuera del disco (queda en su borde)",
   all(disco.buffer(0.05).contains(Point(q)) for q in paso))
cb = E.a_trimesh(E.cuerpo_bajo() - E.sobre_la_lente())
v = cb.vertices
dentro = np.hypot(v[:, 0] - E.OX, v[:, 1] - cy) < R
si("el pretil y la cubierta no suben por encima del arranque del vidrio del ovni",
   v[dentro, 2].max() <= C.Z_ANILLO[0] + 1e-3, f"(máx {v[dentro, 2].max():.2f} ≤ {C.Z_ANILLO[0]})")
si("el borde de la lente a la altura de la cornisa", abs(C.Z_ANILLO[0] - C.H_BLOQUE) < 0.05)
cbc = E.a_trimesh(E.cuerpo_bajo() - E.sobre_la_lente())
w = cbc.vertices
den = np.hypot(w[:, 0] - E.OX, w[:, 1] - cy) < R - 0.3
zl = E.Z_LENTE_ABAJO + C.R_LENTE - np.sqrt(C.R_LENTE ** 2 - np.hypot(w[den, 0] - E.OX, w[den, 1] - cy) ** 2)
si("dentro del disco, el bloque no sube por encima de la lente (la cornisa acaba en el borde del disco)",
   (w[den, 2] <= zl + 0.05).all())
to = E.a_trimesh(E.torre())
si("la torre arranca en la cubierta de la base", abs(to.bounds[0, 2] - (C.H_BLOQUE - C.PRETIL[1])) < 0.05)

# 5. Carpinterías (Pablo: el vidrio al borde de los montantes, montantes finos)
si("vidrio casi enrasado", C.VIDRIO_HONDO <= 0.08, f"({C.VIDRIO_HONDO} m)")
si("vidrio del anillo del ovni casi al borde, no metido en la circunferencia", C.VIDRIO_ANILLO_DENTRO <= 0.6,
   f"({C.VIDRIO_ANILLO_DENTRO} m)")
ver("diámetro de la cúpula frente a Google (33,6–34,1 con la regla de 97,27)", C.D_OVNI, 33.85, 0.6)
si("montantes finos", C.MONTANTE <= 0.15, f"({C.MONTANTE} m)")

# 6. Volumen
t = E.a_trimesh(E.modelo())
si("volumen estanco (imprimible)", t.is_watertight)

if len(sys.argv) > 2:
    import os
    from PIL import Image, ImageDraw
    ruta = os.path.join(sys.argv[2], "planta_sobre_google.png")
    im = Image.open(sys.argv[2] + "/r121.png").convert("RGB")      # Google enderezado, 8 px/m, s −10..160, y −25..45
    d = ImageDraw.Draw(im)
    def P(x, y):
        return ((C.LARGO - x + 10) * 8, (y + 25) * 8)
    d.line([P(*q) for q in xy + [xy[0]]], fill=(255, 40, 40), width=3)
    xa, xn = E.TORRE_X
    d.line([P(xa, 5), P(xn, 5), P(xn, 18), P(xa, 18), P(xa, 5)], fill=(255, 220, 0), width=2)
    d.ellipse([P(E.OX + R, cy - R), P(E.OX - R, cy + R)], outline=(0, 255, 120), width=3)
    im.save(ruta)
    print("lámina:", ruta)

print("\nNO PASA:" if fallos else "\nPasa todo.", ", ".join(fallos))
sys.exit(1 if fallos else 0)
