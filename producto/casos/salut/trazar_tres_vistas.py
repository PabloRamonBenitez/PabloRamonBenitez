"""Genera casos/salut/tres_vistas.json: el Hotel Salut sacado solo de sus fuentes, por el método de tres vistas.

Fuentes (ninguna imagen se copia al repositorio: aquí solo van nombres de archivo y coordenadas en píxeles):
  - satélite salut_z19.png (1792 × 1792) con su escala, 0,19016 m por píxel (salut_z19.json);
  - F70 (postal en color, 918 × 1214, de frente y de lejos): el alzado del que sale el volumen;
  - F02 (foto en blanco y negro, 1794 × 1170, casi desde el mismo sitio): segunda lectura de los mismos bordes, para comprobar;
  - F01 y F23 (desde arriba): grueso del fuste frente al tambor de abajo;
  - una medida de Google Earth de Pablo: la visera mide 24,35 m de diámetro.
La escala sale de esa medida y del satélite; nunca de personas ni de tamaños supuestos.

Cómo se lee F70. La cámara no está inclinada (sus verticales son paralelas: el punto de fuga está a 135 000 px). Los anillos de los pisos
de balcones son elipses: cuanto más altos, más curvos, porque se ven desde abajo. La curvatura de cinco anillos crece en línea recta con la
altura en la foto, b/a = (Y_HORIZONTE − y) / FOCAL, y de ahí salen la línea del horizonte y la focal (F02 da lo mismo: su focal, pasada a la
escala de F70, sale 3 261 frente a 3 247). Con la visera (24,35 m) sale la distancia de la cámara. Cada borde se mide donde el cuerpo toca
el cielo (sus dos extremos, que están casi en el plano de su eje) o donde corta el eje, y se pasa a metros con la distancia de su plano.

Escribe el formato 2 (proceso/esquema.py): cada escala dice de dónde sale («google:visera», la medida de google_earth.json; «satelite:…»,
la escala propia del satélite), F14 dice de dónde toma su cero y con qué se sitúa su cámara, y el fondo de las alas es un supuesto
declarado con su rango.

Uso (desde producto/): python casos/salut/trazar_tres_vistas.py [--salida RUTA]   (sin --salida, casos/salut/tres_vistas.json)"""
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
GOOGLE = {m["id"]: m for m in json.load(open(os.path.join(AQUI, "google_earth.json"), encoding="utf-8"))["medidas"]}
VISERA = GOOGLE["visera"]["valor"]   # diámetro de la visera, Google Earth (Pablo): 24,35 m
R_VIS = VISERA / 2
M_PX = 0.19015645267558934           # metros por píxel del satélite (salut_z19.json)

# =====================================================================================================================
# 2. F70: la cámara
# =====================================================================================================================
F70 = dict(archivo="F70.webp", tamano=[918, 1214])
FOCAL, Y_HORIZONTE = 3247.0, 1099.5  # de la curvatura de los anillos de balcones (cinco anillos, 1,3 px de error medio; en F02, 0,4 px)
X_PRINCIPAL = 459.0                  # SUPUESTO: centro de la imagen (la postal no está recortada de lado)
X_EJE = 446.6                        # eje de la torre: centro de las elipses de los anillos (y del tambor alto y del de ojos)
# Píxeles medidos en F70 (extremo izquierdo y derecho de cada cuerpo, y fila del canto donde toca el cielo):
VIS_X = (86.5, 682.0)                # visera: sus dos puntas (silueta contra el cielo, filas 148-190)
VIS_YE = 156.8                       # visera: fila de las puntas del canto de arriba (elipse ajustada a 74 puntos del canto, con centro y ancho fijos)
VIS_CANTO_PX = 48.0                  # visera: alto del canto en el eje (filas 75-77 a 123-124, en x = 300 y 380-460)
TAMBOR_X, TAMBOR_YE = (324.5, 563.0), 34.4     # tambor de arriba: extremos (filas 36-48) y canto de arriba (elipse, 8 puntos)
OJOS_X, OJOS_YE = (129.0, 761.5), 269.8        # tambor de ojos de buey: extremos (filas 246-282) y canto de arriba (elipse, 14 puntos)
VIDRIO_X = (216.0, 628.0)            # banda de vidrio del restaurante: primer y último cristal claro bajo la visera (imagen realzada)
ALETAS_X = (74.0, 820.0)             # pisos de balcones: punta de las aletas a cada lado (silueta, filas 379-610)
BALC_X_DER = 798.6                   # pisos de balcones: frente de los forjados entre aletas (lado derecho)
BALC_YE = 376.0                      # pisos de balcones: arriba (esquina de la silueta a la derecha: 791→812 entre las filas 370 y 379)
PAVES_YE = 757.0                     # planta de pavés: abajo (final de las aletas, en los dos lados)
TINF_X = (241.4, 686.0)              # tambor de abajo: borde izquierdo (contra el ladrillo) y derecho (contra la sombra)
TINF_Y_EJE = 846.0                   # tambor de abajo: canto de abajo donde corta el eje (su punto más cercano a la cámara)
FUSTE_X_IZQ = 343.6                  # fuste: borde izquierdo, visible por encima del ala izquierda (filas 860-1000)
Y_SUELO_FRENTE = 1115.0              # pie de la fachada del ala izquierda (columna de ladrillo y acera)
Y_FRENTE = -5.0                      # SUPUESTO: plano de las fachadas del cuerpo bajo, 5 m por delante del eje

# =====================================================================================================================
# 3. Satélite: lo que se ve desde arriba
# =====================================================================================================================
SAT_VISERA_C, SAT_VISERA_R = (743.4, 1154.5), 65.9      # borde de la visera (circunferencia ajustada: 25,06 m, algo más que los 24,35 de Google)
SAT_TAMBOR_C, SAT_TAMBOR_R = (764.3, 1143.5), 25.3      # cubierta del tambor de arriba (9,62 m de diámetro)
# La foto de satélite no está tomada desde la vertical: lo alto sale corrido hacia el sureste (se ve la fachada noroeste de la torre y la de
# los rascacielos del norte). Las franjas de los pisos de balcones están a 8,5 px una de otra, más separadas hacia N38°O; cada piso mide
# 2,63 m (F70): lo alto se corre 8,5 / 2,63 = 3,2 px por metro de altura, hacia S38°E.
CORRE = 3.2 * np.array([math.sin(math.radians(38)), math.cos(math.radians(38))])     # px por metro de altura (x a la derecha, y abajo)
# El bloque largo, visto desde arriba: su cubierta entre el borde noroeste y el sureste (perfiles de brillo cada 60 px a lo largo de él)
BLOQUE_DIR, BLOQUE_N, BLOQUE_O = np.array([0.840, -0.542]), np.array([0.542, 0.840]), np.array([735.0, 1005.0])
BLOQUE_TRAMOS = [(0, -41, 40), (345, -61, 9)]           # (a lo largo, borde noroeste, borde sureste) en px, al principio y al final

# =====================================================================================================================
# 4. Distancias, sitio de la visera y hacia dónde mira F70 (se resuelven juntos: se repite hasta que no cambian)
# =====================================================================================================================
a_vis = (VIS_X[1] - VIS_X[0]) / 2
D_VIS = math.hypot(FOCAL * R_VIS / a_vis, R_VIS)          # distancia de la cámara al centro de la visera (sus puntas son tangentes)
Z_TAMBOR = Z_VIS = 0.0; Y_VIS = -5.0
for _ in range(6):
    D_EJE = D_VIS - Y_VIS                                 # la visera está |Y_VIS| m más cerca de la cámara que el eje
    X_CAMARA = (X_PRINCIPAL - X_EJE) * D_EJE / FOCAL
    Z_OJO = (Y_SUELO_FRENTE - Y_HORIZONTE) * (D_EJE + Y_FRENTE) / FOCAL
    def k_ext(R, Y=0.0):
        d = D_EJE + Y; return (d * d - R * R) / (FOCAL * d)    # metros por píxel, en vertical, en las puntas de un cuerpo redondo de radio R
    def radio(a_px, Y=0.0):
        d = D_EJE + Y; return a_px * d / math.hypot(FOCAL, a_px)
    def z_canto(ye, R, Y=0.0): return Z_OJO + (Y_HORIZONTE - ye) * k_ext(R, Y)
    Z_VIS = z_canto(VIS_YE, R_VIS, Y_VIS); Z_TAMBOR = z_canto(TAMBOR_YE, radio((TAMBOR_X[1] - TAMBOR_X[0]) / 2))
    # satélite: lo que hay de la visera al tambor, quitando lo que corre la altura que los separa
    e_px = np.subtract(SAT_VISERA_C, SAT_TAMBOR_C) + CORRE * (Z_TAMBOR - Z_VIS)
    e_m = e_px * M_PX                                     # (este, sur) en metros
    X_VIS = X_CAMARA + ((VIS_X[0] + VIS_X[1]) / 2 - X_PRINCIPAL) * D_VIS / FOCAL
    R_e = math.hypot(*e_m); fi = math.atan2(-e_m[0], e_m[1])
    A70 = fi + math.asin(max(-1.0, min(1.0, X_VIS / R_e)))
    DER = np.array([math.cos(A70), math.sin(A70)])        # la derecha de F70 en el satélite (x a la derecha, y abajo): eje X
    DENTRO = np.array([math.sin(A70), -math.cos(A70)])    # hacia dentro de F70: eje Y
    Y_VIS = float(e_m @ DENTRO)
s_eje = D_EJE / FOCAL
x_px = lambda X, Y=0.0: X_PRINCIPAL + (X - X_CAMARA) * FOCAL / (D_EJE + Y)
X_de = lambda x, Y=0.0: X_CAMARA + (x - X_PRINCIPAL) * (D_EJE + Y) / FOCAL
Z_de = lambda y, Y=0.0: Z_OJO + (Y_HORIZONTE - y) * (D_EJE + Y) / FOCAL

# =====================================================================================================================
# 5. Medidas de cada cuerpo (m)
# =====================================================================================================================
R_TAMBOR = radio((TAMBOR_X[1] - TAMBOR_X[0]) / 2)
R_OJOS = radio((OJOS_X[1] - OJOS_X[0]) / 2)
R_ALETA = radio((ALETAS_X[1] - ALETAS_X[0]) / 2)
R_BALC = radio(BALC_X_DER - X_EJE)
R_TINF = radio((TINF_X[1] - TINF_X[0]) / 2)
X_TINF = X_de((TINF_X[0] + TINF_X[1]) / 2)                # el tambor de abajo no está centrado en el eje: su centro cae a la derecha (F02 dice lo mismo)
R_FUSTE_F70 = radio(X_EJE - FUSTE_X_IZQ)
R_FUSTE_ARRIBA = 0.43 * R_TINF                            # F01: 92 / 212,5 px; F23: 67,5 / 157,5 px (fuste frente al tambor de abajo)
R_FUSTE = (R_FUSTE_F70 + R_FUSTE_ARRIBA) / 2
Z_VIS_ABA = Z_VIS - VIS_CANTO_PX * (D_VIS - R_VIS) / FOCAL
Z_OJOS = z_canto(OJOS_YE, R_OJOS)
Z_BALC = z_canto(BALC_YE, R_ALETA)
Z_PAVES = z_canto(PAVES_YE, R_ALETA)
Z_TINF_ABA = Z_OJO + (Y_HORIZONTE - TINF_Y_EJE) * (D_EJE - R_TINF) / FOCAL   # en el eje, el canto está a R_TINF por delante de él
# Banda de vidrio: entre el tambor de ojos y la visera. Está corrida hacia la izquierda, menos que la visera (su centro, en x = 422).
X_VIDRIO = X_de((VIDRIO_X[0] + VIDRIO_X[1]) / 2, -2.0)
R_VIDRIO = radio((VIDRIO_X[1] - VIDRIO_X[0]) / 2, -2.0)
Y_VIDRIO = Y_VIS * X_VIDRIO / X_VIS                       # SUPUESTO: corrida en la misma dirección que la visera, en proporción
# Aletas: 20 alrededor, una cada 18°. En F70 las del frente están a −31,6°, −13,7°, 5,6°, 23°, 39° y 54° (separación media 17-18°; F02 da
# 17,4°), y con una a 5,6° a la derecha del frente las de los extremos caen en x = 74 y 817, donde la foto tiene la punta de las aletas
# (con 16 aletas el extremo derecho caía en 811). 0,4 m de grueso (8-10 px en el frente).
N_ALETAS, FASE_ALETAS, GRUESO_ALETA = 20, 5.6, 0.4

# =====================================================================================================================
# 6. El sitio: el pie del eje en el satélite y los ejes del edificio
# =====================================================================================================================
PIE = np.asarray(SAT_TAMBOR_C) - CORRE * Z_TAMBOR         # la cubierta del tambor está a Z_TAMBOR: su pie, corrido hacia atrás
escala_sat = dict(de="satelite:salut_z19", puntos=[[100, 1700], [1100, 1700]], metros=round(1000 * M_PX, 3), nota="escala del satélite: 0,19016 m por píxel (salut_z19.json)", mecanismo="satelite")
planta = dict(tipo="planta", fuente="satélite salut_z19 (0,19016 m/px)", archivo="../../sat/salut_z19.png", tamano=[1792, 1792], escala=escala_sat,
              eje=dict(de=r1([PIE])[0], a=r1([PIE + 100 * DER])[0], nota=f"X: la derecha de F70, rumbo {math.degrees(A70) + 90:.1f}° (F70 mira a {math.degrees(A70):.1f}°)"),
              ancla=dict(punto=r1([PIE])[0], vale=[0, 0], nota=f"el pie del eje: el centro de la cubierta del tambor de arriba ({SAT_TAMBOR_C[0]}, {SAT_TAMBOR_C[1]}) corrido hacia "
                                                              f"atrás lo que el satélite corre {Z_TAMBOR:.2f} m de altura"))
# F70 en el plano del eje: escala, eje y ancla; con "distancia" y "ojo" el volumen se dibuja encima en perspectiva
Y_SUELO_EJE = Y_HORIZONTE + Z_OJO * FOCAL / D_EJE
frontal = dict(tipo="frontal", fuente="F70 (postal en color, de frente y de lejos)", **F70,
               escala=dict(de="google:visera", puntos=[[VIS_X[0], 170], [VIS_X[1], 170]], metros=round((VIS_X[1] - VIS_X[0]) * s_eje, 3),
                           nota=f"los 24,35 m de la visera (Google Earth), de punta a punta, llevados al plano del eje: la visera está {-Y_VIS:.2f} m más cerca de la "
                                    f"cámara que el eje y la cámara a {D_EJE:.1f} m del eje", mecanismo="google_earth"),
               eje=dict(de=[X_EJE, round(Y_SUELO_EJE, 2)], a=[X_EJE + 100, round(Y_SUELO_EJE, 2)]),
               ancla=dict(punto=[X_EJE, round(Y_SUELO_EJE, 2)], vale=[0, 0], nota="el eje de la torre al nivel del suelo"),
               distancia=round(D_EJE, 2), ojo=[round(X_CAMARA, 3), round(Z_OJO, 3)],
               nota_distancia="de la curvatura de los anillos de balcones y del ancho de la visera: la cámara está a esa distancia del eje, sin inclinar")
# F02, para comprobar. Está hecha casi desde el mismo sitio que F70 (unos 5° más a la izquierda), así que NO es una foto independiente
# ("mismo_sitio_que"), pero tiene su propia cámara y su propia escala: su horizonte y su focal salen de sus anillos (cinco, 0,4 px de error
# medio) y su distancia de su visera, de punta a punta (x = 772 a 1253), con los 24,35 m de Google Earth. Hacia dónde mira sale del
# corrimiento de su visera, como en F70.
F02_FOCAL, F02_YH, F02_EJE, F02_X0 = 2552.0, 1039.2, 1068.0, 897.0
F02_VIS = (772.0, 1253.0)
F02_Y_SUELO_FRENTE = 1062.0                               # pie del ala izquierda, junto al pretil de la fuente (±5 px)
a02 = (F02_VIS[1] - F02_VIS[0]) / 2
F02_D_VIS = math.hypot(F02_FOCAL * R_VIS / a02, R_VIS)
Y_VIS02 = Y_VIS
for _ in range(6):
    F02_D = F02_D_VIS - Y_VIS02
    X_CAM02 = (F02_X0 - F02_EJE) * F02_D / F02_FOCAL
    X_VIS02 = X_CAM02 + ((F02_VIS[0] + F02_VIS[1]) / 2 - F02_X0) * F02_D_VIS / F02_FOCAL
    A02 = fi + math.asin(max(-1.0, min(1.0, X_VIS02 / R_e)))
    DER02 = np.array([math.cos(A02), math.sin(A02)]); DENTRO02 = np.array([math.sin(A02), -math.cos(A02)])
    Y_VIS02 = float(e_m @ DENTRO02)
F02_ZO = (F02_Y_SUELO_FRENTE - F02_YH) * (F02_D + Y_FRENTE) / F02_FOCAL
f02_s = F02_D / F02_FOCAL
F02_Y_SUELO = F02_YH + F02_ZO / f02_s
planta_f02 = dict(tipo="planta", fuente="satélite salut_z19 (0,19016 m/px)", archivo="../../sat/salut_z19.png", tamano=[1792, 1792], escala=escala_sat,
                  eje=dict(de=r1([PIE])[0], a=r1([PIE + 100 * DER02])[0], nota=f"X: la derecha de F02 (F02 mira a {math.degrees(A02):.1f}°)"),
                  ancla=dict(punto=r1([PIE])[0], vale=[0, 0], nota="el pie del eje, como en la planta"))
frontal_f02 = dict(tipo="frontal", fuente="F02 (blanco y negro), hecha casi desde el mismo sitio que la del alzado: solo comprueba, no da forma a ninguna pieza",
                   archivo="F02.webp", tamano=[1794, 1170], marco="planta_f02", mismo_sitio_que="frontal",
                   escala=dict(de="google:visera", puntos=[[F02_EJE - 200, 600], [F02_EJE + 200, 600]], metros=round(400 * f02_s, 3),
                               nota=f"su visera de punta a punta (x = {F02_VIS[0]:.0f} a {F02_VIS[1]:.0f}), 24,35 m de Google Earth, con su focal y su horizonte sacados de sus anillos",
                               mecanismo="google_earth"),
                   eje=dict(de=[F02_EJE, round(F02_Y_SUELO, 2)], a=[F02_EJE + 100, round(F02_Y_SUELO, 2)]), ancla=dict(punto=[F02_EJE, round(F02_Y_SUELO, 2)], vale=[0, 0]),
                   distancia=round(F02_D, 2), ojo=[round(X_CAM02, 3), round(F02_ZO, 3)])
V = dict(planta=planta, planta_f02=planta_f02, frontal=frontal, frontal_f02=frontal_f02, lateral=dict(tipo="lateral", en_metros=True))
px = lambda vista, U: r1(tv.a_pixeles(V[vista], np.asarray(U, float), V[vista]["tipo"]))
def rect_m(x0, x1, z0, z1): return px("frontal", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
def puntos_f02(texto): return [[float(a), float(b)] for a, b in (p.split(":") for p in texto.split())]

# =====================================================================================================================
# 7. Medidas de F02, para las comprobaciones (sus píxeles; su escala, la de sus anillos)
# =====================================================================================================================
def f02_radio(a): return a * F02_D / math.hypot(F02_FOCAL, a)
def f02_z(ye, R): return F02_ZO + (F02_YH - ye) * (F02_D ** 2 - R * R) / (F02_FOCAL * F02_D)
F02_R_OJOS = f02_radio((1321 - 815) / 2)
F02_R_TAMBOR = f02_radio((1163 - 974) / 2)
F02_R_ALETA = f02_radio((1370 - 775) / 2)
F02_R_TINF = f02_radio((1254 - 899.4) / 2)
F02_R_FUSTE = f02_radio(F02_EJE - 984.0)
F02_PISO = (722.8 - 521.2) / 4 * (F02_D ** 2 - R_BALC ** 2) / (F02_FOCAL * F02_D)
F70_PISO = (694.3 - 444.3) / 4 * k_ext(R_BALC)
F02_Z_TINF_ABA = f02_z(858.0, F02_R_TINF)
def f02_z_plano(y, Y): return F02_ZO + (F02_YH - y) * (F02_D + Y) / F02_FOCAL        # altura de un punto de F02 en un plano de frente, Y m detrás del eje
F02_Z_ALA_IZQ = f02_z_plano(902.5, Y_FRENTE)              # F02: canto de arriba del ala izquierda (perfiles en x = 770-950)
F02_Z_ALA_DER = f02_z_plano(892.0, Y_FRENTE)              # F02: canto de arriba del ala derecha (perfiles en x = 1120, 1180, 1240: filas 894, 892, 889)
F02_Z_CAJA = f02_z_plano(844.0, Y_FRENTE + 3.0)           # F02: canto de arriba de la caja alta (848 a la izquierda, 840 a la derecha)
F02_Z_BLOQUE = f02_z_plano(885.0, 1.5)                    # F02: canto de arriba del muro ciego (perfiles en x = 1450 y 1550; encima, la barandilla)

# =====================================================================================================================
# 8. Trazos
# =====================================================================================================================
estrella = []
for k in range(N_ALETAS):
    t0 = math.radians(FASE_ALETAS + 360.0 * k / N_ALETAS); t1 = math.radians(FASE_ALETAS + 360.0 * (k + 1) / N_ALETAS)
    d = np.array([math.sin(t0), -math.cos(t0)]); n = np.array([math.cos(t0), math.sin(t0)]); g = GRUESO_ALETA / 2
    estrella += [R_BALC * d - g * n, R_ALETA * d - g * n, R_ALETA * d + g * n, R_BALC * d + g * n]
    for a in np.linspace(t0, t1, 7)[1:-1]: estrella.append(R_BALC * np.array([math.sin(a), -math.cos(a)]))
C_VIS = (X_VIS, Y_VIS); C_VID = (X_VIDRIO, Y_VIDRIO)

# bloque largo: cubierta vista desde arriba y su huella (la cubierta corrida hacia atrás lo que el satélite corre su altura)
H_BLOQUE = Z_de(887.0, 1.5)                               # F70: canto de arriba del muro ciego que empieza a la derecha del ala derecha (es su fachada sureste);
                                                          # encima hay una barandilla (fila 872-874), que no es volumen
def bloque_px(t, s): return BLOQUE_O + t * BLOQUE_DIR + s * BLOQUE_N
(t0, n0, s0), (t1, n1, s1) = BLOQUE_TRAMOS
cubierta = [bloque_px(t0, n0), bloque_px(t1, n1), bloque_px(t1, s1), bloque_px(t0, s0)]
huella = [p - CORRE * H_BLOQUE for p in cubierta]
esq = (huella[3] - PIE) * M_PX; X_ESQ = float(esq @ DER); Y_ESQ = float(esq @ DENTRO)     # esquina sur del bloque, en los ejes del edificio
X_MURO_F70 = X_de(735.0, Y_ESQ)                           # F70: donde empieza el muro ciego (x = 735)

# Las franjas oscuras de la fachada noroeste en el satélite (un piso cada una), medidas por un rayo que sale de (712, 1110) hacia 230°
# (perfil de brillo, mínimos): son una comprobación independiente del sitio del pie, de la inclinación, del radio y de las alturas de los pisos.
FRANJAS_RAYO = dict(origen=[712.0, 1110.0], grados=230.0, px=[64.0, 70.5, 79.5, 88.0, 96.5, 105.5])
def anillo_en_rayo(z, R):
    """A cuántos px del origen corta el rayo el anillo de radio R a la altura z, visto como lo ve el satélite (corrido por la altura)."""
    o = np.array(FRANJAS_RAYO["origen"]); u = np.array([math.cos(math.radians(FRANJAS_RAYO["grados"])), math.sin(math.radians(FRANJAS_RAYO["grados"]))])
    c = PIE + CORRE * z - o; r = R / M_PX; b = u @ c; return float(b + math.sqrt(max(b * b - c @ c + r * r, 0.0)))
ANILLOS_RAYO = [anillo_en_rayo(Z_PAVES + (Z_BALC - Z_PAVES) * k / 6.0, R_BALC) for k in range(7)]
DIF_FRANJAS = [min(abs(f - a) for a in ANILLOS_RAYO) for f in FRANJAS_RAYO["px"]]

T = {
 # --- satélite: lo que se ve (corrido por la altura). Solo se dibuja ---
 "visera_vista": dict(vista="planta", puntos=r1(circulo(SAT_VISERA_C, SAT_VISERA_R)), nota="satélite: borde de la visera tal como se ve (corrido hacia el sureste por su altura)"),
 "tambor_vista": dict(vista="planta", puntos=r1(circulo(SAT_TAMBOR_C, SAT_TAMBOR_R, 48)), nota="satélite: cubierta del tambor de arriba tal como se ve (corrida por su altura)"),
 "bloque_cubierta_vista": dict(vista="planta", puntos=r1(cubierta + cubierta[:1]),
                               nota="satélite: cubierta del bloque largo tal como se ve, entre su borde noroeste y su borde sureste (perfiles de brillo cada 60 px)"),
 # --- planta: lo que hay en el suelo (construido con el sitio que da el satélite y los radios que dan F70 y F02) ---
 "visera_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo(C_VIS, R_VIS)),
                       nota=f"CONSTRUIDO: la visera en planta, 24,35 m (Google Earth), con su centro donde la deja el satélite quitando lo que corre la altura: "
                            f"{-X_VIS:.2f} m a la izquierda (F70) y {-Y_VIS:.2f} m hacia la cámara de F70"),
 "vidrio_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo(C_VID, R_VIDRIO)),
                       nota="CONSTRUIDO: la banda de vidrio: radio y corrimiento a la izquierda de F70; hacia la cámara, SUPUESTO en proporción al de la visera"),
 "tambor_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_TAMBOR, 48)), nota="CONSTRUIDO: tambor de arriba en el eje, diámetro de F70"),
 "ojos_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_OJOS)), nota="CONSTRUIDO: tambor de ojos de buey en el eje, diámetro de F70"),
 "balcones_planta": dict(construido=True, vista="planta", puntos=px("planta", estrella),
                         nota=f"CONSTRUIDO: pisos de balcones y planta de pavés: el frente de los forjados (F70) y las {N_ALETAS} aletas que sobresalen (F70: hasta dónde llegan a cada lado y cada cuántos grados)"),
 "tinf_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((X_TINF, 0), R_TINF)),
                     nota="CONSTRUIDO: tambor de abajo: diámetro y corrimiento a la derecha de F70 (sus dos bordes); hacia la cámara, SUPUESTO que nada"),
 "fuste_planta": dict(construido=True, vista="planta", puntos=px("planta", circulo((0, 0), R_FUSTE, 48)),
                      nota="CONSTRUIDO: fuste en el eje; radio, media de F70 (borde izquierdo sobre el ala) y de F01/F23 (0,43 veces el tambor de abajo)"),
 "bloque_planta": dict(construido=True, vista="planta", puntos=r1(huella),
                       nota=f"CONSTRUIDO: huella del bloque largo: su cubierta vista en el satélite, corrida hacia atrás lo que el satélite corre sus {H_BLOQUE:.1f} m de alto"),
 # --- F70, plano del eje (rectángulos en metros pasados a sus píxeles: cada uno sale de los bordes que dice su nota) ---
 "tambor_frente": dict(construido=True, vista="frontal", puntos=rect_m(-R_TAMBOR, R_TAMBOR, Z_VIS, Z_TAMBOR),
                       nota=f"F70: tambor de arriba, de x = {TAMBOR_X[0]} a {TAMBOR_X[1]}; arriba, el canto de sus puntas (fila {TAMBOR_YE}); abajo, la cara de arriba de la visera"),
 "visera_frente": dict(construido=True, vista="frontal", puntos=rect_m(X_VIS - R_VIS, X_VIS + R_VIS, Z_VIS_ABA, Z_VIS),
                       nota=f"F70: la visera de punta a punta (x = {VIS_X[0]} a {VIS_X[1]}, en su plano); arriba, el canto de sus puntas (fila {VIS_YE}); su canto mide {VIS_CANTO_PX:.0f} px en el eje"),
 "vidrio_frente": dict(construido=True, vista="frontal", puntos=rect_m(X_VIDRIO - R_VIDRIO, X_VIDRIO + R_VIDRIO, Z_OJOS, Z_VIS_ABA),
                       nota=f"F70: banda de vidrio, del primer al último cristal claro (x = {VIDRIO_X[0]} a {VIDRIO_X[1]}), de la cubierta del tambor de ojos a la visera"),
 "ojos_frente": dict(construido=True, vista="frontal", puntos=rect_m(-R_OJOS, R_OJOS, Z_BALC, Z_OJOS),
                     nota=f"F70: tambor de ojos de buey, de x = {OJOS_X[0]} a {OJOS_X[1]}; arriba, el canto de sus puntas (fila {OJOS_YE}); abajo, la cubierta de los balcones"),
 "balcones_frente": dict(construido=True, vista="frontal", puntos=rect_m(-R_ALETA, R_ALETA, Z_PAVES, Z_BALC),
                         nota=f"F70: pisos de balcones y planta de pavés, de punta a punta de las aletas (x = {ALETAS_X[0]} a {ALETAS_X[1]}), de su final abajo (fila {PAVES_YE}) a la esquina de arriba (fila {BALC_YE})"),
 "tinf_frente": dict(construido=True, vista="frontal", puntos=rect_m(X_TINF - R_TINF, X_TINF + R_TINF, Z_TINF_ABA, Z_PAVES),
                     nota=f"F70: tambor de abajo, de x = {TINF_X[0]} a {TINF_X[1]}, de su canto de abajo en el eje (fila {TINF_Y_EJE}) al forjado de la planta de pavés"),
 "fuste_frente": dict(construido=True, vista="frontal", puntos=rect_m(-R_FUSTE, R_FUSTE, 0.0, Z_TINF_ABA), nota="F70: fuste, del suelo al tambor de abajo (su borde izquierdo, en x = 343,6)"),
}
# --- bordes medidos tal cual en F70 y en F02. No dan forma: se dibujan encima de la foto (sobre_<vista>.jpg), donde el contorno de su pieza,
#     visto con la cámara de esa foto, tiene que pasar por ellos. "pieza": la pieza cuyo contorno o arista es ese borde. ---
BORDES = {
 "f70_visera_canto_izq": ("frontal", "visera", "F70: canto de arriba de la visera, lado izquierdo, donde toca el cielo",
                          "86:152 89:146 95:140 101:134 110:127 122:121 131:116 143:109 158:104 176:96 191:91 206:87 221:84 242:82 266:77 290:75 311:71"),
 "f70_visera_canto_der": ("frontal", "visera", "F70: canto de arriba de la visera, lado derecho", "622:103 631:107 640:111 649:115 658:121 667:126 676:132 682:144"),
 "f70_visera_punta_izq": ("frontal", "visera", "F70: punta izquierda de la visera (silueta vertical)", "86.5:150 86.5:200"),
 "f70_visera_punta_der": ("frontal", "visera", "F70: punta derecha de la visera (silueta vertical)", "682:147 682:196"),
 "f70_tambor_canto": ("frontal", "tambor_alto", "F70: canto de arriba del tambor alto, lado izquierdo (más arriba lo corta el borde de la postal)", "324:36 326:32 328:28 333:20 338:16 343:12 357:8"),
 "f70_tambor_lado_izq": ("frontal", "tambor_alto", "F70: lado izquierdo del tambor alto", "324.5:36 324.5:62"),
 "f70_tambor_lado_der": ("frontal", "tambor_alto", "F70: lado derecho del tambor alto (debajo empiezan las letras)", "563:36 563:50"),
 "f70_ojos_canto_der": ("frontal", "ojos", "F70: canto de arriba del tambor de ojos, lado derecho, donde toca el cielo", "686:217 695:220 702:223 711:226 717:229 725:232 732:235 739:240 748:246 755:252"),
 "f70_ojos_lado_der": ("frontal", "ojos", "F70: lado derecho del tambor de ojos (debajo, los ojos de buey sobresalen)", "761.5:262 761.5:282"),
 "f70_ojos_lado_izq": ("frontal", "ojos", "F70: lado izquierdo del tambor de ojos", "128:250 128:282"),
 "f70_aletas_izq": ("frontal", "balcones", "F70: punta de las aletas, lado izquierdo (silueta contra el cielo)", "74:390 74:530"),
 "f70_aletas_der": ("frontal", "balcones", "F70: punta de las aletas, lado derecho (silueta contra el cielo)", "820:460 820:610"),
 "f70_tinf_izq": ("frontal", "tambor_bajo", "F70: borde izquierdo del tambor de abajo (contra el ladrillo)", "241.4:770 241.4:840"),
 "f70_tinf_der": ("frontal", "tambor_bajo", "F70: borde derecho del tambor de abajo (contra la sombra)", "686:770 686:840"),
 "f70_tinf_canto": ("frontal", "tambor_bajo", "F70: canto de abajo del tambor de abajo (seguido con el brillo, cada 12 px)",
                    "262:853 286:850 310:848 334:846 358:846 382:845 406:844 430:844 454:843 478:843 502:844 526:845 550:845 574:846 598:846 622:849 646:852 670:855"),
 "f70_fuste_izq": ("frontal", "fuste", "F70: borde izquierdo del fuste, por encima del ala izquierda", "343.6:870 343.6:1000"),
 "f70_ala_izq_canto": ("frontal", "ala_izq", "F70: canto de arriba del ala izquierda", "60:925.5 330:925.5"),
 "f70_ala_der_canto": ("frontal", "ala_der", "F70: canto de arriba del ala derecha (perfiles en x = 520, 600 y 680: filas 904, 901 y 897)", "520:904 600:901 680:897"),
 "f70_caja_canto": ("frontal", "caja_izq", "F70: canto de arriba de la caja alta del ala izquierda", "25:840 200:840"),
 "f70_bloque_arranque": ("frontal", "bloque", "F70: arranque del muro ciego a la derecha del ala derecha (fachada del bloque largo)", "735:900 735:1030"),
 "f70_bloque_canto": ("frontal", "bloque", "F70: canto de arriba del muro ciego (perfiles en x = 780 y 860)", "780:886 860:889"),
 "f02_visera_canto_izq": ("frontal_f02", "visera", "F02: canto de arriba de la visera, lado izquierdo", "800:273 820:262 850:252 900:240 950:231 1000:228"),
 "f02_visera_canto_der": ("frontal_f02", "visera", "F02: canto de arriba de la visera, lado derecho", "1200:243 1230:258 1245:268"),
 "f02_visera_punta_izq": ("frontal_f02", "visera", "F02: punta izquierda de la visera", "772:300 772:318"),
 "f02_visera_punta_der": ("frontal_f02", "visera", "F02: punta derecha de la visera", "1253:280 1253:322"),
 "f02_tambor_canto": ("frontal_f02", "tambor_alto", "F02: canto de arriba del tambor alto, lado izquierdo", "980:186 989:174 998:170 1010:165 1022:164 1040:161"),
 "f02_ojos_canto_der": ("frontal_f02", "ojos", "F02: canto de arriba del tambor de ojos, lado derecho", "1260:336 1277:342 1292:348 1303:354 1310:360 1315:366 1319:372"),
 "f02_ojos_lado_der": ("frontal_f02", "ojos", "F02: lado derecho del tambor de ojos", "1321:378 1321:396"),
 "f02_aletas_izq": ("frontal_f02", "balcones", "F02: punta de las aletas, lado izquierdo", "775:480 775:700"),
 "f02_aletas_der": ("frontal_f02", "balcones", "F02: punta de las aletas, lado derecho", "1370:490 1370:700"),
 "f02_tinf_izq": ("frontal_f02", "tambor_bajo", "F02: borde izquierdo del tambor de abajo", "899.4:780 899.4:840"),
 "f02_tinf_der": ("frontal_f02", "tambor_bajo", "F02: borde derecho del tambor de abajo", "1254:780 1254:840"),
 "f02_tinf_canto": ("frontal_f02", "tambor_bajo", "F02: canto de abajo del tambor de abajo (seguido con el brillo, cada 12 px)",
                    "922:851 946:848 970:846 994:846 1018:846 1042:845 1066:845 1090:845 1114:846 1138:846 1162:847 1186:848 1210:850 1234:854"),
 "f02_fuste_izq": ("frontal_f02", "fuste", "F02: borde izquierdo del fuste", "984:880 984:1050"),
}
for nombre, (vista, pieza, nota, texto) in BORDES.items(): T[nombre] = dict(vista=vista, pieza=pieza, puntos=puntos_f02(texto), nota=nota)

# =====================================================================================================================
# 9. Cuerpo bajo: las dos alas, en el plano de sus fachadas (Y_FRENTE), y el bloque largo
# =====================================================================================================================
def ala(x0, x1, y_arr, Y=Y_FRENTE): return (X_de(x0, Y), X_de(x1, Y), Z_de(y_arr, Y))
ALA_IZQ = ala(45.0, 343.0, 925.5)                         # F70: ala izquierda (restaurante), de su esquina hasta el fuste, canto de arriba
CAJA_IZQ = ala(15.0, 208.0, 840.0, Y_FRENTE + 3.0)        # F70: caja alta sobre el ala izquierda (retranqueada: se ve la barandilla del ala por delante)
ALA_DER = ala(486.7, 731.0, 900.5)                        # F70: ala derecha (hotel), del fuste a su esquina, canto de arriba (media de tres perfiles; encima, el pasamanos)
FONDO_ALAS = 10.0                                         # SUPUESTO: fondo de las alas (en el satélite las tapa la torre, que se ve inclinada encima)
for nombre, (xa, xb, zt), Y0, nota in [("ala_izq_frente", ALA_IZQ, Y_FRENTE, "F70: ala izquierda (restaurante): x = 45 a 343, canto de arriba en la fila 925,5"),
                                        ("caja_izq_frente", CAJA_IZQ, Y_FRENTE + 3.0, "F70: caja alta sobre el ala izquierda: x = 15 a 208, canto en la fila 840"),
                                        ("ala_der_frente", ALA_DER, Y_FRENTE, "F70: ala derecha (hotel): x = 486,7 a 731, canto en la fila 900,5")]:
    T[nombre] = dict(construido=True, vista="frontal", puntos=rect_m(xa, xb, 0.0, zt), nota=nota + f" (pasado a metros en el plano de su fachada, {-Y0:.0f} m por delante del eje)")
T["caja_izq_frente"]["final_visto"] = ("F70: la caja acaba en su esquina de ladrillo, que se ve entera entre x = 15 y 45 (a la izquierda ya no hay edificio, solo el borde blanco "
                                       "de la postal); F01, desde arriba, enseña ese mismo final de ladrillo del ala")
T["bloque_frente"] = dict(construido=True, vista="frontal", puntos=rect_m(X_MURO_F70, 120.0, 0.0, H_BLOQUE),
                          nota="F70: el bloque largo de frente: empieza donde arranca el muro ciego (x = 735) y su alto es el canto del muro (fila 887); por la derecha "
                               "llega más allá de la foto (lo limita la planta). Corta la testa del bloque: por encima del ala derecha no asoma nada del bloque",
                          sigue_fuera="la planta del satélite (bloque_planta): el bloque sigue unos 65 m hacia el nordeste, fuera de la foto")

# =====================================================================================================================
# 10. Fotos situadas por los anillos de la torre (vistas «foto»: la cámara sale de la propia foto, con su inclinación)
# =====================================================================================================================
# Cada anillo: los dos puntos donde su contorno toca el borde (izq, der) y su punto más cercano a la cámara (cerca), en píxeles de la foto.
# La escala es la visera (24,35 m de Google Earth, con su centro corrido como lo deja el satélite); el cero, la cota del canto de abajo del
# tambor de abajo que da el volumen (Z_TINF_ABA, la cota conocida más baja que la foto ve: el pie del fuste lo tapan la fuente y las alas).
# Lo que se comprueba son las DEMÁS cotas (la visera, el tambor alto) y los radios. Con el cero abajo, lo que la foto mida de más o de menos
# en vertical sale arriba, donde se compara en proporción a la altura, que es como se mide una cota.
# Los anillos de las losas de balcones (sin «pieza») solo sirven para que la cámara tenga perspectiva: sus cotas no se comparan con nada.
def _losa(nombre, xc, a, y_cerca, y_puntas):
    return dict(nombre=nombre, radio=None, cota=None, marcas=dict(izq=[round(xc - a, 1), y_puntas], der=[round(xc + a, 1), y_puntas], cerca=[xc, y_cerca]))
# F14: foto en blanco y negro desde la plaza (rumbo 273°, casi la dirección de F70 pero otra foto, otro momento, otra cámara y otra escala).
# Medido columna a columna: el canto de arriba de la visera es la línea oscura del borde (de la punta izquierda x = 369,5 a la derecha
# x = 715,5; su punto más alto, fila 92 en x = 546); las losas, la sombra fina bajo cada forjado (en el eje x = 584,3, filas 267, 350 y 432,5;
# en las columnas sin aleta, la elipse da sus puntas a ±204,8 px: el 94,5 % de la silueta de las aletas, x = 367,5 a 801); el tambor de abajo,
# su canto de abajo (filas 547,6 en el eje a 551,5 a los lados) entre sus bordes x = 457 y 727, corrido a la derecha 7,7 px (0,55 m); el
# tambor alto, su canto de arriba (fila 50,5) y su borde derecho (x = 649; el izquierdo, x = 511, se confunde con el cielo).
F14_ANILLOS = [
    dict(nombre="visera, canto de arriba", pieza="visera", borde="arriba", radio=R_VIS, cota=None, centro=[round(X_VIS, 3), round(Y_VIS, 3)],
         marcas=dict(izq=[369.5, 143.0], der=[715.5, 137.0], cerca=[546.0, 92.0])),
    dict(nombre="tambor alto, canto de arriba", pieza="tambor_alto", borde="arriba", radio=None, cota=None, marcas=dict(izq=[511.0, 66.0], der=[649.0, 66.0], cerca=[582.0, 50.5])),
    _losa("losa 1", 584.3, 204.8, 267.0, 304.8), _losa("losa 3", 584.3, 204.8, 350.0, 379.4), _losa("losa 5", 584.3, 204.8, 432.5, 456.6),
    dict(nombre="tambor de abajo, canto de abajo", pieza="tambor_bajo", borde="abajo", radio=None, cota=round(Z_TINF_ABA, 3), centro=[0.55, 0.0],
         marcas=dict(izq=[457.0, 556.0], der=[727.0, 554.0], cerca=[592.0, 547.6])),
]
V["foto_f14"] = dict(tipo="foto", fuente="F14 (foto en blanco y negro desde la plaza)", archivo="F14.webp", tamano=[880, 862],
                     escala=dict(de="google:visera", puntos=[[369.5, 143.0], [715.5, 137.0]], metros=VISERA, nota="la visera de punta a punta, 24,35 m de Google Earth: en esta foto la "
                                 "escala la lleva su cámara, ajustada a los anillos con ese radio", mecanismo="google_earth"),
                     cero=dict(de="vista:frontal", nota="la cota del canto de abajo del tambor de abajo, que da el volumen sacado de F70"),
                     camara=dict(anillos=F14_ANILLOS, eje=[0.0, 0.0], z0=0.0, error_px=1.5, rumbo_aprox=270.0,
                                 situada_con=["google:visera", "vista:planta", "vista:frontal"],
                                 escala_de="la visera: 24,35 m de Google Earth (su centro corrido, del satélite); el cero, la cota del canto de abajo del tambor de abajo en el volumen",
                                 rumbo_de="del corrimiento de la visera respecto de los anillos del eje; de los dos lados posibles, el de la plaza (la foto ve el frente)"))
F14_BORDES = {
 "f14_visera_canto": ("visera", "F14: canto de arriba de la visera (línea oscura del borde, columna a columna)",
                      "380:126 400:116 450:100 500:94 540:92 560:92 600:93 700:115.5 710:124"),
 "f14_aletas_izq": ("balcones", "F14: punta de las aletas, lado izquierdo (silueta contra el cielo)", "367.5:275 367.5:445"),
 "f14_aletas_der": ("balcones", "F14: punta de las aletas, lado derecho (silueta contra el cielo)", "800.5:322 800.5:452"),
 "f14_tinf_izq": ("tambor_bajo", "F14: borde izquierdo del tambor de abajo", "457:505 457:542"),
 "f14_tinf_der": ("tambor_bajo", "F14: borde derecho del tambor de abajo (contra la casa de detrás)", "727:520 727:535"),
 "f14_tinf_canto": ("tambor_bajo", "F14: canto de abajo del tambor de abajo", "490:550.5 520:549 550:548.3 587:547.6 620:548.5 650:549.2 680:551.5"),
 "f14_tambor_der": ("tambor_alto", "F14: borde derecho del tambor alto", "649:63 649:74"),
}
for nombre, (pieza, nota, texto) in F14_BORDES.items(): T[nombre] = dict(vista="foto_f14", pieza=pieza, puntos=puntos_f02(texto), nota=nota)

doc = dict(
  formato=2,
  nombre="Hotel Salut (Kiev) · sacado de sus fuentes",
  nota=("Torre de cuerpos redondos sobre un fuste, con la visera descentrada, sobre un cuerpo bajo de dos alas, y el bloque largo que sale hacia el noreste. "
        "Escala: la visera (24,35 m, Google Earth) y el satélite (0,19016 m/px). La foto de alzado (F70) no está inclinada; de la curvatura de sus anillos salen la "
        "línea del horizonte y la focal, y con la visera, la distancia de la cámara y la escala de cada plano. F02 lee los mismos bordes en otra foto, para comprobar."),
  vistas=V, trazos=T,
  supuestos=dict(fondo_alas=dict(valor=FONDO_ALAS, rango=[FONDO_ALAS - 3.0, FONDO_ALAS + 3.0],
                                 por_que="en el satélite las tapa la torre, que se ve inclinada encima, y F01 no da una cámara con la que abatirlo con menos de ±3 m "
                                         "(notas de trabajo); vale para las dos alas y la caja alta")),
  piezas=[
    dict(id="fuste", nombre="Fuste", parte="columna", modo="interseccion", recortes=["fuste_planta", "fuste_frente"]),
    dict(id="tambor_bajo", nombre="Tambor de abajo", parte="cuello", modo="interseccion", recortes=["tinf_planta", "tinf_frente"],
         vuelo="F70 y F02: el tambor de abajo vuela sobre el fuste por los dos lados (F70: tambor de x = 241 a 686; fuste desde x = 344); F18 lo enseña desde abajo"),
    dict(id="balcones", nombre="Pisos de balcones y planta de pavés, con sus aletas", parte="barril", modo="interseccion", recortes=["balcones_planta", "balcones_frente"],
         vuelo="F70 y F02: los balcones vuelan sobre el tambor de abajo (F70: aletas de x = 74 a 820; tambor de x = 241 a 686); F18 y F72 enseñan su cara de abajo con las ménsulas"),
    dict(id="ojos", nombre="Tambor de ojos de buey", parte="tambor", modo="interseccion", recortes=["ojos_planta", "ojos_frente"]),
    dict(id="vidrio", nombre="Banda de vidrio (restaurante)", parte="banda", modo="interseccion", recortes=["vidrio_planta", "vidrio_frente"]),
    dict(id="visera", nombre="Visera", parte="visera", modo="interseccion", recortes=["visera_planta", "visera_frente"],
         vuelo="F70, F02, F71 y F18: la visera vuela sobre la banda de vidrio todo alrededor (F70: visera de x = 86 a 682; banda de x = 216 a 628)"),
    dict(id="tambor_alto", nombre="Tambor de arriba", parte="remate", modo="interseccion", recortes=["tambor_planta", "tambor_frente"]),
    dict(id="ala_izq", nombre="Ala izquierda (restaurante)", parte="base", modo="extrusion", trazo="ala_izq_frente", desde=Y_FRENTE, hasta=dict(supuesto="fondo_alas", mas=Y_FRENTE)),
    dict(id="caja_izq", nombre="Caja alta del ala izquierda", parte="base", modo="extrusion", trazo="caja_izq_frente", desde=Y_FRENTE + 3.0, hasta=dict(supuesto="fondo_alas", mas=Y_FRENTE + 3.0)),
    dict(id="ala_der", nombre="Ala derecha (hotel)", parte="base", modo="extrusion", trazo="ala_der_frente", desde=Y_FRENTE, hasta=dict(supuesto="fondo_alas", mas=Y_FRENTE)),
    dict(id="bloque", nombre="Bloque largo", parte="base", modo="interseccion", recortes=["bloque_planta", "bloque_frente"]),
  ],
  lineas=["visera_vista", "tambor_vista", "bloque_cubierta_vista"],
  corre_satelite=dict(px_por_m=[round(float(c), 4) for c in CORRE], nota="cuánto corre el satélite lo alto: píxeles por metro de altura (x a la derecha, y abajo); "
                      "sirve para dibujar el volumen sobre la captura tal como la ve el satélite"),
  comprobaciones=[
    dict(nombre="Visera, diámetro: Google Earth (volumen) / satélite", piezas=["visera"], eje="X",
         en={"Y": round(Y_VIS, 2), "Z": round((Z_VIS + Z_VIS_ABA) / 2, 2)}, otra=round(2 * SAT_VISERA_R * M_PX, 2), de="satélite"),
    dict(nombre="Tambor alto, diámetro: F70 / satélite", piezas=["tambor_alto"], eje="X", en={"Y": 0.0, "Z": round(Z_TAMBOR - 1.0, 2)},
         otra=round(2 * SAT_TAMBOR_R * M_PX, 2), de="satélite"),
    dict(nombre="Tambor de ojos, diámetro: F70 / F02", piezas=["ojos"], eje="X", en={"Y": 0.0, "Z": round(Z_OJOS - 1.0, 2)}, otra=round(2 * F02_R_OJOS, 2), de="F02"),
    dict(nombre="Aletas, de punta a punta: F70 / F02", piezas=["balcones"], eje="X", otra=round(2 * F02_R_ALETA, 2), de="F02"),
    dict(nombre="Tambor bajo, diámetro: F70 / F02", piezas=["tambor_bajo"], eje="X", en={"Y": 0.0, "Z": round(Z_PAVES - 1.0, 2)}, otra=round(2 * F02_R_TINF, 2), de="F02"),
    dict(nombre="Balcones y pavés, alto (seis pisos en F02): F70 / F02", piezas=["balcones"], eje="Z", en={"X": 0.0, "Y": 0.0}, otra=round(6 * F02_PISO, 2), de="F02"),
    dict(nombre="Fuste, diámetro: F70 y F01/F23 / F02", piezas=["fuste"], eje="X", en={"Y": 0.0, "Z": 5.0}, otra=round(2 * F02_R_FUSTE, 2), de="F02"),
    dict(nombre="Del suelo al tambor bajo: F70 / F02", piezas=["fuste"], eje="Z", en={"X": 0.0, "Y": 0.0}, otra=round(F02_Z_TINF_ABA, 2), de="F02"),
    dict(nombre="Ala izquierda, alto: F70 / F02", piezas=["ala_izq"], eje="Z", en={"X": -10.0, "Y": 0.0}, otra=round(F02_Z_ALA_IZQ, 2), de="F02"),
    dict(nombre="Ala derecha, alto: F70 / F02", piezas=["ala_der"], eje="Z", en={"X": 8.0, "Y": 0.0}, otra=round(F02_Z_ALA_DER, 2), de="F02"),
    dict(nombre="Bloque largo, alto: F70 / F02", piezas=["bloque"], eje="Z", en={"X": 19.7, "Y": 8.4}, otra=round(F02_Z_BLOQUE, 2), de="F02"),
  ],
  medidas_de_las_fuentes=dict(
    cámara_F70=dict(distancia_al_eje=round(D_EJE, 2), altura=round(Z_OJO, 2), a_la_derecha_del_eje=round(X_CAMARA, 2), mira_a_grados=round(math.degrees(A70), 1)),
    visera=dict(centro_X=round(X_VIS, 2), centro_Y=round(Y_VIS, 2), corrimiento_satelite_m=round(R_e, 2)),
    piso_de_balcones=dict(F70=round(F70_PISO, 3), F02=round(F02_PISO, 3)),
    tambor_alto_diametro=dict(F70=round(2 * R_TAMBOR, 2), F02=round(2 * F02_R_TAMBOR, 2), satelite=round(2 * SAT_TAMBOR_R * M_PX, 2)),
    caja_alta_alto=dict(F70=round(CAJA_IZQ[2], 2), F02=round(F02_Z_CAJA, 2)),
    fuste_radio=dict(F70=round(R_FUSTE_F70, 2), F01_F23=round(R_FUSTE_ARRIBA, 2), F02=round(F02_R_FUSTE, 2)),
    arranque_bloque=dict(satelite=dict(X=round(X_ESQ, 2), Y=round(Y_ESQ, 2)), F70_x735=round(X_MURO_F70, 2)),
    franjas_satelite=dict(vistas_px=FRANJAS_RAYO["px"], anillos_del_volumen_px=[round(a, 1) for a in ANILLOS_RAYO], diferencia_media_px=round(float(np.mean(DIF_FRANJAS)), 2),
                          nota="cada franja oscura de la fachada noroeste frente al anillo más cercano del volumen (frente de forjado a la altura de cada nivel), por el mismo rayo")),
  notas_de_trabajo=[
    "SUPUESTO: el plano de las fachadas del cuerpo bajo, 5 m por delante del eje, y el fondo de las alas, 10 m (en el satélite las tapa la torre, que se ve inclinada encima). La caja alta, 3 m más atrás.",
    "SUPUESTO: el centro de la imagen de F70 es el punto hacia el que mira la cámara (solo mueve la cámara 0,5 m de lado).",
    "Solo de una fuente: el corrimiento de la visera hacia la cámara de F70 (−4,97 m) sale del satélite (centros de la visera y del tambor, quitando lo que corre la altura). F01 lo apoya: allí la visera se ve corrida hacia su cámara, que está unos 43° a la derecha de la de F70.",
    "SUPUESTO: la banda de vidrio corrida hacia la cámara en proporción a la visera; el tambor de abajo, sin corrimiento hacia la cámara.",
    "La banda de vidrio se ve solo por arriba (el borde del tambor de ojos tapa su parte de abajo); va de la cubierta del tambor de ojos a la visera.",
    "Falta: la concha (la cubierta curva inclinada delante del bloque largo que se ve en F47, F01 y F23): no se ve de frente en F70 ni en F02 y en el satélite no se distingue su borde; no está en el volumen.",
    "Falta: la torre de lamas junto a la torre (F73, F78) y la parte más alta del final del bloque largo (F73): sin sitio en planta ni alto medibles con estas fuentes.",
    "El alto del bloque largo sale de F70 (canto del muro ciego, 9,78 m); F02 da 9,10 m. A la derecha del cuerpo bajo F02 da 0,5-0,7 m menos que F70; a la izquierda coinciden.",
    "ALAMY.png trae cifras dibujadas encima (alturas de la visera, de la banda de vidrio y del tambor de ojos) que no salen de estas fuentes: no se han usado.",
    # --- tercera lectura (07/12): fotos situadas por anillos ---
    "F14 situada por los anillos de la torre (vista «foto_f14»): 1,9 px de error, rumbo 272° (casi la dirección de F70: está hecha desde la misma plaza, a 150 m), "
    "cámara a 0,6 m del suelo. Con el cero en el canto de abajo del tambor de abajo (10,70 m), mide la visera a 39,57 m (el volumen, 39,02: +0,55 m, +1,4 %), el "
    "tambor alto a 46,42 m (45,94: +0,48 m), su radio 5,00 m (5,08) y el del tambor de abajo 9,54 m (9,45). Sus losas: 5,42 m cada dos pisos, 2,71 m por piso "
    "(el volumen, 16,02 / 6 = 2,67). F14 mide un 1,9 % más de alto que F70. Con el cero arriba, la diferencia sale abajo: el tambor de abajo a 10,15 m (−0,55 m).",
    "F09 situada por anillos (1,2 px; rumbo 266°, a 290-305 m), NO se usa: con el cero en la visera mide 2,87 m por piso (+7,5 % sobre F70), la cámara sale 13 m por "
    "debajo del suelo, y su señal de tráfico (un cuadrado girado 45°) mide 39 px de alto por 37 de ancho: la foto está estirada en vertical en torno a un 5 %.",
    "Alto de un piso de balcones en cada foto (periodo de las aletas en la silueta frente al ancho de la visera, corregido por la distancia): F70 2,62-2,65 m, "
    "F02 2,68, F71 2,70, F14 2,72-2,75, F09 2,83, F01 2,87. F70 es la que menos da; las que más, F09 (estirada) y F01 (desde muy lejos y borrosa). "
    "No hay forma, con el método, de corregir el alto de una foto sin romper sus propios trazos: el volumen sigue con los altos de F70.",
    "Banda de vidrio: en F01, desde arriba, se ven sus dos extremos (x = 241,7 y 518,3) frente a las puntas de la visera (219,5 y 534): radio 10,7 m. En F70 sus "
    "extremos los tapa el canto del tambor de ojos, así que los 8,63 m del volumen son lo que asoma, no el radio: dudoso, sin corregir (F01 no da cámara fiable).",
    "Centro de la visera: con el centro libre, F14 lo mide en (−2,7, −2,3) m, pero con el mismo error que con el del satélite (−2,54, −4,97): esta foto no distingue "
    "lo corrido hacia su cámara. El canto izquierdo de la visera en F02 queda 12 px por debajo del volumen: apunta a que la visera está menos corrida hacia el sur.",
    "F01 (y F23 y F47, que son la misma foto recortada) está tomada desde muy lejos, casi a ras: las cubiertas del cuerpo bajo se ven a unos 4-6° y la foto está "
    "borrosa (2-3 px): no da una cámara con la que abatir el fondo de las alas con menos de ±3 m. El fondo de las alas y de la caja alta sigue SUPUESTO.",
  ],
)
SALIDA = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else os.path.join(AQUI, "tres_vistas.json")
json.dump(doc, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"F70 mira a {math.degrees(A70):.1f}° · cámara a {D_EJE:.2f} m del eje (visera a {D_VIS:.2f}), {X_CAMARA:.2f} m a la derecha, ojos a {Z_OJO:.2f} m · escala en el eje {s_eje:.5f} m/px")
print(f"visera: centro X {X_VIS:.2f}, Y {Y_VIS:.2f} (|e| satélite {R_e:.2f} m) · vidrio: centro X {X_VIDRIO:.2f}, Y {Y_VIDRIO:.2f}")
print(f"radios: fuste {R_FUSTE:.2f} (F70 {R_FUSTE_F70:.2f}, F01/F23 {R_FUSTE_ARRIBA:.2f}, F02 {F02_R_FUSTE:.2f}) · tambor bajo {R_TINF:.2f} (F02 {F02_R_TINF:.2f}) · balcones {R_BALC:.2f}, aletas {R_ALETA:.2f} (F02 {F02_R_ALETA:.2f})")
print(f"        ojos {R_OJOS:.2f} (F02 {F02_R_OJOS:.2f}) · vidrio {R_VIDRIO:.2f} · visera {R_VIS:.3f} · tambor {R_TAMBOR:.2f} (F02 {F02_R_TAMBOR:.2f}, satélite {SAT_TAMBOR_R * M_PX:.2f})")
print(f"alturas: fuste 0-{Z_TINF_ABA:.2f} (F02 {F02_Z_TINF_ABA:.2f}) · tambor bajo {Z_TINF_ABA:.2f}-{Z_PAVES:.2f} · balcones y pavés {Z_PAVES:.2f}-{Z_BALC:.2f} · ojos {Z_BALC:.2f}-{Z_OJOS:.2f}")
print(f"         vidrio {Z_OJOS:.2f}-{Z_VIS_ABA:.2f} · visera {Z_VIS_ABA:.2f}-{Z_VIS:.2f} · tambor {Z_VIS:.2f}-{Z_TAMBOR:.2f}")
print(f"piso de balcones: F70 {F70_PISO:.3f} m, F02 {F02_PISO:.3f} m · F02: distancia {F02_D:.2f}, cámara a {F02_ZO:.2f} m")
print("franjas del satélite: vistas " + ", ".join(f"{f:.1f}" for f in FRANJAS_RAYO["px"]) + " px · anillos del volumen " + ", ".join(f"{x:.1f}" for x in ANILLOS_RAYO) + f" px · diferencia media {np.mean(DIF_FRANJAS):.2f} px")
print(f"alas: izq X {ALA_IZQ[0]:.2f}..{ALA_IZQ[1]:.2f} alto {ALA_IZQ[2]:.2f} · caja X {CAJA_IZQ[0]:.2f}..{CAJA_IZQ[1]:.2f} alto {CAJA_IZQ[2]:.2f} · der X {ALA_DER[0]:.2f}..{ALA_DER[1]:.2f} alto {ALA_DER[2]:.2f}")
print(f"bloque: alto {H_BLOQUE:.2f} · esquina sur X {X_ESQ:.2f}, Y {Y_ESQ:.2f} · F70 dice que el muro empieza en X {X_MURO_F70:.2f}")
print(f"pie del eje en el satélite: ({PIE[0]:.1f}, {PIE[1]:.1f})")
