"""Genera casos/salut/tres_vistas.json: el Hotel Salut sacado solo de sus fuentes, por el método de tres vistas.

Fuentes (ninguna imagen se copia al repositorio: aquí solo van nombres de archivo y coordenadas en píxeles):
  - satélite salut_z19.png (1792 × 1792) con su escala, 0,19016 m por píxel (salut_z19.json);
  - fotos F70 (postal en color, de frente y de lejos: el alzado), F02 (otra foto de frente, para comprobar), F01 y F23 (desde
    arriba: radios del fuste y del tambor de abajo, y fondo del cuerpo bajo);
  - una medida de Google Earth de Pablo: la visera mide 24,35 m de diámetro.
La escala sale de esa medida y del satélite; nunca de personas ni de tamaños supuestos.

Uso (desde producto/): python casos/salut/trazar_tres_vistas.py"""
import json, math, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", ".."))
from proceso import tres_vistas as tv

r1 = lambda P: [[round(float(x), 1), round(float(y), 1)] for x, y in P]
circulo = lambda c, r, n=96: [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

# =====================================================================================================================
# 1. Las dos medidas que dan la escala
# =====================================================================================================================
VISERA = 24.35                       # diámetro de la visera, Google Earth (Pablo)
M_PX = 0.19015645267558934           # metros por píxel del satélite (salut_z19.json)

# =====================================================================================================================
# 2. Satélite: lo que se ve desde arriba
# =====================================================================================================================
# Circunferencias ajustadas a los bordes de la imagen (saltos de brillo en rayos desde el centro):
SAT_VISERA_C, SAT_VISERA_R = (743.4, 1154.5), 65.9      # borde de la visera (sale 25,06 m: algo más que los 24,35 de Google)
SAT_TAMBOR_C, SAT_TAMBOR_R = (764.3, 1143.5), 25.3      # cubierta del tambor de arriba (sale 9,62 m de diámetro)
# La foto de satélite no está tomada desde la vertical: lo alto sale corrido hacia el sureste. Se ve la fachada noroeste de la
# torre, con las franjas de los pisos de balcones una al lado de otra: están a 8,5 px entre sí, más separadas hacia N38°O.
# Cada piso mide 2,66 m (alzado F70, más abajo): lo alto se corre 8,5 / 2,66 = 3,2 px por metro de altura, hacia S38°E.
CORRE = 3.2 * np.array([math.sin(math.radians(38)), math.cos(math.radians(38))])     # px por metro de altura (x a la derecha, y abajo)

# =====================================================================================================================
# 3. F70: el alzado (postal en color, 918 × 1214 px). La cámara no está inclinada (sus verticales son paralelas: el punto de fuga
#    está a 135 000 px), así que un alzado sale de ella por proporción en cada plano vertical, sin enderezar nada.
# =====================================================================================================================
F70 = dict(archivo="F70.webp", tamano=[918, 1214])
X_EJE, Y_SUELO = 446.6, 1112.0       # eje de la torre (centro de las elipses de los anillos de balcones y del tambor de ojos) y pie
                                     # del fuste entre las dos alas del cuerpo bajo
# Los anillos de balcones son elipses: cuanto más altos, más curvos (se ven desde abajo). Ajustando cinco anillos, la curvatura
# (b/a) crece en línea recta con la altura en la foto: b/a = (Y_HORIZONTE − y) / FOCAL. De ahí la altura de los ojos y la focal.
Y_HORIZONTE, FOCAL = 1099.0, 3247.0
X_PRINCIPAL = 459.0                  # centro de la imagen (SUPUESTO: la postal no está recortada de lado)
# Visera vista de lado a lado (sus dos extremos, que están en el plano de su centro):
VIS_IZQ, VIS_DER = 89.5, 682.0
VIS_ARR, VIS_ABA = 153.5, 189.0      # canto de arriba y de abajo en los extremos (media de los dos lados)
VIS_CENTRO = (VIS_IZQ + VIS_DER) / 2
s_vis = VISERA / (VIS_DER - VIS_IZQ)                      # m/px en el plano de la visera

# La visera está descentrada respecto del eje de la torre, y eso cambia el plano de la escala:
#   - en F70 (y en F09, F02, F01, F73) el centro de la visera se ve corrido a un lado respecto del tambor de ojos, distinto en cada foto;
#   - en el satélite, el centro de la cubierta del tambor de arriba (que va en el eje: en F70, F09 y F01 cae sobre el eje) y el de la
#     visera están a 6,6 m de altura uno de otro; quitando lo que el satélite corre esa altura, la visera queda descentrada:
DH_TAMBOR_VISERA = 6.57              # de la cara de arriba de la visera a la de arriba del tambor (F70, más abajo)
e_px = np.subtract(SAT_VISERA_C, SAT_TAMBOR_C) + CORRE * DH_TAMBOR_VISERA
e_m = e_px * M_PX                                         # (este, sur) en metros: hacia dónde está corrida la visera
# En F70 el centro de la visera cae X_VIS metros a la izquierda del eje; eso fija hacia dónde mira la foto:
X_CAMARA_PROV = (X_PRINCIPAL - X_EJE) * s_vis
x_lat = X_CAMARA_PROV + (VIS_CENTRO - X_PRINCIPAL) * s_vis               # corrimiento lateral visto en F70 (m)
R_e = math.hypot(*e_m); fi = math.atan2(-e_m[0], e_m[1])                  # e·(cos A, sin A) = R_e·sin(A − fi)
A70 = fi + math.asin(x_lat / R_e)                                         # rumbo hacia el que mira F70 (desde el norte, horario)
DER = np.array([math.cos(A70), math.sin(A70)])           # derecha de F70 en el satélite (x a la derecha, y abajo): eje X
DENTRO = np.array([math.sin(A70), -math.cos(A70)])       # hacia dentro (lejos de la cámara de F70): eje Y
Y_VIS = float(e_m @ DENTRO); X_VIS = float(e_m @ DER)     # centro de la visera en los ejes del edificio
# La visera está |Y_VIS| m más cerca de la cámara que el eje: se ve más grande que lo que está en el plano del eje.
#   escala en un plano a Y metros del eje (Y < 0: más cerca): s(Y) = (D + Y) / FOCAL, con D la distancia al eje.
D_EJE = s_vis * FOCAL - Y_VIS                             # la visera está a D + Y_VIS = s_vis·FOCAL
s_eje = D_EJE / FOCAL
Z_OJO = (Y_SUELO - Y_HORIZONTE) * s_eje                   # altura de la cámara sobre el pie de la torre
X_CAMARA = (X_PRINCIPAL - X_EJE) * s_eje
def z_eje(y): return (Y_SUELO - y) * s_eje                # altura de un punto de F70 que está en el plano del eje
def x_eje(x): return (x - X_EJE) * s_eje

# --- medidas de F70 en el plano del eje (extremos de cada cuerpo: los puntos donde su contorno toca el cielo) ---
Y_TAMBOR_ARR, Y_CUPULA = 33.0, 6.0                        # canto de arriba del tambor de arriba (en sus extremos) y lo más alto de la cúpula
X_TAMBOR = (326.7, 563.3)                                 # tambor de arriba, de lado a lado
X_OJOS, Y_OJOS_ARR = (131.5, 762.0), 273.0                # tambor de ojos de buey: de lado a lado; su canto de arriba en el extremo derecho (a la
                                                          # izquierda lo tapa la visera)
Y_BALC_ARR, Y_BALC_ABA = 384.0, 690.0                     # pisos de balcones: canto de arriba del último y de abajo del primero
X_BALC_DER = 798.6                                        # borde de los forjados (entre aleta y aleta, lado derecho)
X_ALETAS = (72.0, 825.0)                                  # punta de las aletas (las placas que separan balcones), a cada lado
X_BLOQUES_IZQ, Y_BLOQUES_ABA = 113.0, 760.0               # planta de pavés de vidrio, debajo de los balcones: borde izquierdo y canto de abajo
X_TINF_IZQ, Y_TINF_ABA = 241.4, 855.0                     # tambor de abajo: borde izquierdo (el derecho se confunde con una sombra) y canto de abajo

R_TAMBOR = (X_TAMBOR[1] - X_TAMBOR[0]) / 2 * s_eje
R_OJOS = (X_OJOS[1] - X_OJOS[0]) / 2 * s_eje
R_BALC = (X_BALC_DER - X_EJE) * s_eje
R_ALETA = ((X_ALETAS[1] - X_EJE) + (X_EJE - X_ALETAS[0])) / 2 * s_eje
R_BLOQUES = (X_EJE - X_BLOQUES_IZQ) * s_eje
R_TINF = (X_EJE - X_TINF_IZQ) * s_eje
# El fuste no se ve entero en ninguna foto de frente (lo tapan las alas). Desde arriba (F01 y F23) mide 0,436 y 0,38 veces el ancho
# del tambor de abajo: se toma la media.
R_FUSTE = 0.41 * R_TINF
# Alturas (m), todas desde el pie del fuste:
Z_TINF = z_eje(Y_TINF_ABA); Z_BLOQUES = z_eje(Y_BLOQUES_ABA); Z_BALC = z_eje(Y_BALC_ABA); Z_BALC_ARR = z_eje(Y_BALC_ARR)
Z_OJOS = z_eje(Y_OJOS_ARR); Z_TAMBOR = z_eje(Y_TAMBOR_ARR); Z_CUPULA = z_eje(Y_CUPULA)
def z_vis(y): return Z_OJO + (Y_HORIZONTE - y) * s_vis    # altura de un punto que está en el plano de la visera
Z_VIS_ABA, Z_VIS_ARR = z_vis(VIS_ABA), z_vis(VIS_ARR)
# Banda de vidrio (el restaurante, entre el tambor de ojos y la visera): va con la visera (en F01 su centro se corre igual que el de
# la visera). En F70 su extremo derecho está en x = 647,5 (en el plano de la visera):
R_VIDRIO = (647.5 - VIS_CENTRO) * s_vis
# Aletas: 16 alrededor (en F70, en la parte de delante, una cada 21-22°), una de ellas 5,6° a la derecha del frente; 0,4 m de grueso.
N_ALETAS, FASE_ALETAS, GRUESO_ALETA = 16, 5.6, 0.4

# =====================================================================================================================
# 4. El sitio: el pie del eje en el satélite y los ejes del edificio
# =====================================================================================================================
PIE = np.asarray(SAT_TAMBOR_C) - CORRE * Z_TAMBOR         # la cubierta del tambor está a Z_TAMBOR: su pie, corrido hacia atrás
escala_sat = dict(de=[100, 1700], a=[1100, 1700], metros=round(1000 * M_PX, 3), viene_de="escala del satélite: 0,19016 m por píxel (salut_z19.json)")
def planta_en(Y0):
    """La captura de arriba con los ejes del edificio y el origen en el eje de la torre, Y0 metros hacia dentro (Y0 < 0: hacia la cámara de F70)."""
    o = PIE + Y0 / M_PX * DENTRO
    return dict(tipo="planta", fuente="satélite salut_z19 (0,19016 m/px)", archivo="../../sat/salut_z19.png", tamano=[1792, 1792], escala=escala_sat,
                eje=dict(de=r1([o])[0], a=r1([o + 100 * DER])[0], nota=f"X: la derecha de la foto F70, rumbo {math.degrees(A70) + 90:.1f}° (F70 mira a {math.degrees(A70):.1f}°)"),
                ancla=dict(punto=r1([o])[0], vale=[0, 0]))
planta = planta_en(0.0)
planta["ancla"]["nota"] = (f"el pie del eje: el centro de la cubierta del tambor de arriba ({SAT_TAMBOR_C[0]}, {SAT_TAMBOR_C[1]}) corrido hacia atrás lo que "
                           f"el satélite corre {Z_TAMBOR:.2f} m de altura")
Y_FRENTE = -5.0                                           # plano de las fachadas del cuerpo bajo (SUPUESTO, ver notas) y casi el de la visera
planta_frente = planta_en(Y_FRENTE)
planta_frente["nota"] = "la misma captura, con el origen 5 m hacia la cámara de F70: hace de marco del plano de la visera y de las fachadas del cuerpo bajo"

frontal = dict(tipo="frontal", fuente="F70 (postal en color, de frente y de lejos)", **F70,
               escala=dict(de=[VIS_IZQ, 170], a=[VIS_DER, 170], metros=round(VISERA * D_EJE / (D_EJE + Y_VIS), 3),
                           viene_de=f"los 24,35 m de la visera (Google Earth) llevados al plano del eje: la visera está {-Y_VIS:.2f} m más cerca de la cámara que el eje y la "
                                    f"cámara a {D_EJE:.1f} m, así que se ve {D_EJE / (D_EJE + Y_VIS) * 100 - 100:.1f} % más grande", mecanismo="google_earth"),
               eje=dict(de=[X_EJE, Y_SUELO], a=[X_EJE + 100, Y_SUELO]), ancla=dict(punto=[X_EJE, Y_SUELO], vale=[0, 0], nota="pie del fuste, en el eje"),
               distancia=round(D_EJE, 2), ojo=[round(X_CAMARA, 3), round(Z_OJO, 3)],
               nota_distancia="de la curvatura de los anillos de balcones: la cámara está a esa distancia del eje, con los ojos a esa altura y sin inclinar")
d_fr = D_EJE + Y_FRENTE
x_frente = lambda x: X_CAMARA + (x - X_PRINCIPAL) * d_fr / FOCAL
y_suelo_frente = Y_HORIZONTE + Z_OJO * FOCAL / d_fr
frontal_frente = dict(tipo="frontal", fuente="F70, en el plano que está 5 m más cerca de la cámara que el eje (el de la visera y las fachadas del cuerpo bajo)", **F70,
                      marco="planta_frente",
                      escala=dict(de=[VIS_IZQ, 170], a=[VIS_DER, 170], metros=round(VISERA * d_fr / (D_EJE + Y_VIS), 3),
                                  viene_de="los 24,35 m de la visera llevados a ese plano (está 0,14 m detrás de él)", mecanismo="google_earth"),
                      eje=dict(de=[round(X_PRINCIPAL - X_CAMARA * FOCAL / d_fr, 2), round(y_suelo_frente, 2)], a=[round(X_PRINCIPAL - X_CAMARA * FOCAL / d_fr, 2) + 100, round(y_suelo_frente, 2)]),
                      ancla=dict(punto=[round(X_PRINCIPAL - X_CAMARA * FOCAL / d_fr, 2), round(y_suelo_frente, 2)], vale=[0, 0], nota="el eje y el suelo, vistos en ese plano"),
                      distancia=round(d_fr, 2), ojo=[round(X_CAMARA, 3), round(Z_OJO, 3)])
V = dict(planta=planta, planta_frente=planta_frente, frontal=frontal, frontal_frente=frontal_frente)
px = lambda vista, U: r1(tv.a_pixeles(V[vista], np.asarray(U, float), V[vista]["tipo"]))
def rect(x0, x1, y_arr, y_aba): return r1([(x0, y_aba), (x1, y_aba), (x1, y_arr), (x0, y_arr)])

# =====================================================================================================================
# 5. Trazos
# =====================================================================================================================
x_simetrico = lambda x: 2 * X_EJE - x
y_eje = lambda z: Y_SUELO - z / s_eje                     # de una altura al píxel de F70 en el plano del eje
yv = lambda z: Y_HORIZONTE - (z - Z_OJO) / s_vis          # ídem en el plano de la visera
estrella = []
for k in range(N_ALETAS):
    t0 = math.radians(FASE_ALETAS + 360.0 * k / N_ALETAS); t1 = math.radians(FASE_ALETAS + 360.0 * (k + 1) / N_ALETAS)
    d = np.array([math.sin(t0), -math.cos(t0)]); n = np.array([math.cos(t0), math.sin(t0)]); g = GRUESO_ALETA / 2
    estrella += [R_BALC * d - g * n, R_ALETA * d - g * n, R_ALETA * d + g * n, R_BALC * d + g * n]
    for a in np.linspace(t0, t1, 7)[1:-1]: estrella.append(R_BALC * np.array([math.sin(a), -math.cos(a)]))
C_VIS = (X_VIS, Y_VIS)

T = {
 # --- satélite ---
 "visera_vista": dict(vista="planta", puntos=r1(circulo(SAT_VISERA_C, SAT_VISERA_R)), nota="satélite: borde de la visera tal como se ve (corrido hacia el sureste por su altura). Solo se dibuja"),
 "tambor_vista": dict(vista="planta", puntos=r1(circulo(SAT_TAMBOR_C, SAT_TAMBOR_R, 48)), nota="satélite: cubierta del tambor de arriba tal como se ve (corrida por su altura). Solo se dibuja"),
 "visera_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo(C_VIS, VISERA / 2)),
                       nota=f"CONSTRUIDO: la visera en planta, 24,35 m (Google Earth), con su centro donde la deja el satélite quitando lo que corre la altura: "
                            f"{X_VIS:.2f} m a la izquierda y {-Y_VIS:.2f} m hacia la cámara de F70"),
 "vidrio_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo(C_VIS, R_VIDRIO)), nota="CONSTRUIDO: la banda de vidrio, con el centro de la visera y el radio de F70"),
 "tambor_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_TAMBOR, 48)), nota="CONSTRUIDO: tambor de arriba en el eje, con el diámetro de F70"),
 "ojos_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_OJOS)), nota="CONSTRUIDO: tambor de ojos de buey en el eje, diámetro de F70"),
 "balcones_planta": dict(construido=True, vista="planta", puntos=px("planta", estrella),
                         nota=f"CONSTRUIDO: pisos de balcones, el borde de los forjados (F70) y las {N_ALETAS} aletas que sobresalen (F70: hasta donde llegan a cada lado y cada cuántos grados)"),
 "bloques_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_BLOQUES)), nota="CONSTRUIDO: planta de pavés bajo los balcones, radio de F70"),
 "tinf_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_TINF)), nota="CONSTRUIDO: tambor de abajo en el eje, radio de F70 (borde izquierdo)"),
 "fuste_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_FUSTE, 48)), nota="CONSTRUIDO: fuste en el eje, radio de F01 y F23 (en proporción al tambor de abajo)"),
 # --- F70, plano del eje ---
 "tambor_frente": dict(vista="frontal", puntos=rect(X_TAMBOR[0], X_TAMBOR[1], Y_TAMBOR_ARR, y_eje(Z_VIS_ARR)),
                       nota="F70: tambor de arriba, de lado a lado y su canto de arriba; por abajo llega a la visera (lo de abajo lo tapa ella)"),
 "ojos_frente": dict(vista="frontal", puntos=rect(X_OJOS[0], X_OJOS[1], Y_OJOS_ARR, y_eje(Z_BALC_ARR)), nota="F70: tambor de ojos de buey, de lado a lado; arriba, su canto en el extremo derecho"),
 "balcones_frente": dict(vista="frontal", puntos=rect(X_ALETAS[0], X_ALETAS[1], Y_BALC_ARR, Y_BALC_ABA), nota="F70: pisos de balcones, de punta a punta de las aletas"),
 "bloques_frente": dict(vista="frontal", puntos=rect(X_BLOQUES_IZQ, x_simetrico(X_BLOQUES_IZQ), Y_BALC_ABA, Y_BLOQUES_ABA), nota="F70: planta de pavés bajo los balcones (borde izquierdo y su simétrico)"),
 "tinf_frente": dict(vista="frontal", puntos=rect(X_TINF_IZQ, x_simetrico(X_TINF_IZQ), Y_BLOQUES_ABA, Y_TINF_ABA), nota="F70: tambor de abajo (borde izquierdo y su simétrico; el derecho se confunde con una sombra)"),
 "fuste_frente": dict(construido=True, vista="frontal", puntos=rect(X_EJE - R_FUSTE / s_eje, X_EJE + R_FUSTE / s_eje, Y_TINF_ABA, Y_SUELO),
                      nota="CONSTRUIDO: fuste, del suelo al tambor de abajo; su ancho no se ve en F70 (lo tapan las alas): sale de F01 y F23"),
 # --- F70, plano de la visera (5 m hacia la cámara) ---
 "visera_frente": dict(vista="frontal_frente", puntos=rect(VIS_IZQ, VIS_DER, VIS_ARR, VIS_ABA), nota="F70: la visera de punta a punta, canto de arriba y de abajo en los extremos"),
 "vidrio_frente": dict(vista="frontal_frente", puntos=rect(VIS_CENTRO - R_VIDRIO / s_vis, 647.5, VIS_ABA, yv(Z_OJOS)),
                       nota="F70: banda de vidrio bajo la visera (extremo derecho medido; el izquierdo, simétrico respecto del centro de la visera), del tambor de ojos a la visera"),
}

# =====================================================================================================================
# 6. Cuerpo bajo (en F70, plano de las fachadas a 5 m del eje hacia la cámara)
# =====================================================================================================================
# Ala izquierda (restaurante): fachada de x = 45 a 343, canto de arriba en y = 925,5. Encima, retranqueada, una caja más alta de x = 15 a 208
# con el canto en y = 840. Ala derecha (hotel): de x = 486,7 a 731, canto de arriba en y = 895,6. El suelo, en y_suelo_frente.
ys = y_suelo_frente
T["ala_izq_frente"] = dict(vista="frontal_frente", puntos=rect(45.0, 343.0, 925.5, ys), nota="F70: ala izquierda (restaurante), de su esquina izquierda hasta el fuste, del suelo al canto de arriba")
T["caja_izq_frente"] = dict(vista="frontal_frente", puntos=rect(15.0, 208.0, 840.0, ys), nota="F70: caja alta sobre el ala izquierda (de la esquina de ladrillo al canto de arriba)")
T["ala_der_frente"] = dict(vista="frontal_frente", puntos=rect(486.7, 731.0, 895.6, ys), nota="F70: ala derecha (hotel), del fuste a su esquina derecha, del suelo al canto de arriba")
FONDO_ALAS, FONDO_CAJA = 8.0, 8.0                         # SUPUESTO: fondo de las alas y de la caja (desde arriba, F01 y F23, se ven estrechas)
RETRANQUEO_CAJA = 3.0                                     # SUPUESTO: la caja está detrás de la fachada (en F70 se ve la barandilla del ala por delante)

doc = dict(
  nombre="Hotel Salut (Kiev) · sacado de sus fuentes",
  nota=("Torre de cuerpos redondos sobre un fuste, con la visera descentrada, y un cuerpo bajo de dos alas. Escala: la visera (24,35 m, Google Earth) y el "
        "satélite (0,19016 m/px). La foto de alzado (F70) no está inclinada; de la curvatura de sus anillos salen la distancia y la altura de la cámara, y con "
        "ellas la escala de cada plano (lo que está más cerca de la cámara se ve más grande)."),
  vistas=V, trazos=T,
  piezas=[
    dict(id="fuste", nombre="Fuste", modo="interseccion", recortes=["fuste_planta", "fuste_frente"]),
    dict(id="tambor_bajo", nombre="Tambor de abajo", modo="interseccion", recortes=["tinf_planta", "tinf_frente"]),
    dict(id="paves", nombre="Planta de pavés", modo="interseccion", recortes=["bloques_planta", "bloques_frente"]),
    dict(id="balcones", nombre="Pisos de balcones con sus aletas", modo="interseccion", recortes=["balcones_planta", "balcones_frente"]),
    dict(id="ojos", nombre="Tambor de ojos de buey", modo="interseccion", recortes=["ojos_planta", "ojos_frente"]),
    dict(id="vidrio", nombre="Banda de vidrio (restaurante)", modo="interseccion", recortes=["vidrio_planta", "vidrio_frente"]),
    dict(id="visera", nombre="Visera", modo="interseccion", recortes=["visera_planta", "visera_frente"]),
    dict(id="tambor_alto", nombre="Tambor de arriba", modo="interseccion", recortes=["tambor_planta", "tambor_frente"]),
    dict(id="cupula", nombre="Cúpula del tambor de arriba", modo="cono", vertice=[0.0, 0.0, round(Z_CUPULA, 2)], base={"planta": "tambor_planta", "z": round(Z_TAMBOR, 2)}),
    dict(id="ala_izq", nombre="Ala izquierda (restaurante)", modo="extrusion", trazo="ala_izq_frente", desde=0.0, hasta=FONDO_ALAS),
    dict(id="caja_izq", nombre="Caja alta del ala izquierda", modo="extrusion", trazo="caja_izq_frente", desde=RETRANQUEO_CAJA, hasta=RETRANQUEO_CAJA + FONDO_CAJA),
    dict(id="ala_der", nombre="Ala derecha (hotel)", modo="extrusion", trazo="ala_der_frente", desde=0.0, hasta=FONDO_ALAS),
  ],
  corre_satelite=dict(px_por_m=[round(float(c), 4) for c in CORRE], nota="cuánto corre el satélite lo alto: píxeles por metro de altura (x a la derecha, y abajo); "
                      "sirve para dibujar el volumen sobre la captura tal como la ve el satélite"),
  comprobaciones=[
    dict(nombre="Diámetro de la visera: satélite frente a Google Earth", piezas=["visera"], eje="X", en={"Y": round(Y_VIS, 2), "Z": round((Z_VIS_ABA + Z_VIS_ARR) / 2, 2)},
         otra=round(2 * SAT_VISERA_R * M_PX, 2), de="satélite (borde ajustado)"),
    dict(nombre="Diámetro del tambor de arriba: F70 frente al satélite", piezas=["tambor_alto"], eje="X", en={"Y": 0.0, "Z": round(Z_TAMBOR - 1.0, 2)},
         otra=round(2 * SAT_TAMBOR_R * M_PX, 2), de="satélite (cubierta del tambor)"),
  ],
)
json.dump(doc, open(os.path.join(AQUI, "tres_vistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"F70 mira a {math.degrees(A70):.1f}° · visera corrida {X_VIS:.2f} m (X) y {Y_VIS:.2f} m (Y) · |e| {R_e:.2f} m hacia {math.degrees(math.atan2(e_m[0], -e_m[1])):.0f}°")
print(f"cámara de F70 a {D_EJE:.1f} m del eje, ojos a {Z_OJO:.2f} m · escala en el eje {s_eje:.5f} m/px (visera {s_vis:.5f})")
print(f"radios: fuste {R_FUSTE:.2f} · tambor bajo {R_TINF:.2f} · pavés {R_BLOQUES:.2f} · balcones {R_BALC:.2f} (aletas {R_ALETA:.2f}) · ojos {R_OJOS:.2f} · vidrio {R_VIDRIO:.2f} · visera {VISERA/2:.3f} · tambor {R_TAMBOR:.2f}")
print(f"alturas: tambor bajo {Z_TINF:.2f} · pavés {Z_BLOQUES:.2f} · balcones {Z_BALC:.2f}-{Z_BALC_ARR:.2f} · ojos hasta {Z_OJOS:.2f} · visera {Z_VIS_ABA:.2f}-{Z_VIS_ARR:.2f} · tambor hasta {Z_TAMBOR:.2f} · cúpula {Z_CUPULA:.2f}")
print(f"pie del eje en el satélite: ({PIE[0]:.1f}, {PIE[1]:.1f})")
