"""Genera casos/crematorio/tres_vistas.json: los trazos de un pabellón sobre la captura de arriba, la foto de frente y la de lado.
Escribe el formato 2 (proceso/esquema.py): cada escala dice de dónde sale (la medida de Google por su id en google_earth.json, u otra
vista), el lateral dice de dónde toma su cero, cada pieza dice su parte y el alto de los escalones es un supuesto declarado con su rango.

Uso (desde producto/): python casos/crematorio/trazar_tres_vistas.py [--salida RUTA]   (sin --salida, casos/crematorio/tres_vistas.json)"""
import json, math, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", ".."))
from proceso import tres_vistas as tv

GOOGLE = {m["id"]: m for m in json.load(open(os.path.join(AQUI, "google_earth.json"), encoding="utf-8"))["medidas"]}
GE = GOOGLE["aleta_sureste"]["valor"]                       # la medida de Pablo en la captura de Google Earth: 27,55 m

r1 = lambda P: [[round(float(x), 1), round(float(y), 1)] for x, y in P]
# ---------- vistas ----------
planta = dict(tipo="planta", fuente="captura de Google Earth hecha por Pablo, con su medida de 27,55 m (imagen del 28/9/2023)", archivo="crem_ge_5.png", tamano=[1346, 1240],
              escala=dict(de="google:aleta_sureste", puntos=[[985, 430], [793, 990]], metros=GE, nota="medida de Pablo en Google Earth", mecanismo="google_earth"),
              eje=dict(de=[236, 795], a=[472, 1048], nota="el frente recto de la sala: la línea roja de Pablo"), ancla=dict(punto=[354, 921.5], vale=[0, 0]))
frente_m = math.dist([236, 795], [472, 1048]) * GE / math.dist([985, 430], [793, 990])
EJE_X, BASE_Y = 524.5, 618.5
frontal = dict(tipo="frontal", fuente="6aa35df01b134b", archivo="6aa35df01b134b.jpg", tamano=[1024, 682],
               escala=dict(de="vista:planta", puntos=[[EJE_X - 228, 450], [EJE_X + 228, 450]], metros=round(frente_m, 2), nota="el ancho de la boca es el frente recto medido en la planta"),
               eje=dict(de=[EJE_X, BASE_Y], a=[EJE_X + 228, BASE_Y]), ancla=dict(punto=[EJE_X, BASE_Y], vale=[0, 0]),
               distancia=39.0, ojo=[-2.3, 0.5], nota_distancia="la foto está hecha desde cerca: lo que queda detrás de la boca sale más pequeño (solo para dibujar el volumen encima de la foto)")
s_f = frente_m / 456.0; alto_boca = 400.8 * s_f
FONDO = 20.2                                                # del frente a la punta de atrás, en la planta
lateral = dict(tipo="lateral", fuente="7fd6101bd77b2e", archivo="7fd6101bd77b2e.jpg", tamano=[1024, 768],
               escala=dict(de="vista:planta", puntos=[[151, 343], [483.3, 343]], metros=FONDO, nota="el fondo, del frente a la punta de atrás, medido en la planta"),
               eje=dict(de=[151, 343], a=[483.3, 343]), ancla=dict(punto=[151, 343], vale=[0, round(alto_boca, 2)]),
               cero=dict(de="vista:frontal", nota="el punto más alto de la boca, que da el alzado frontal"))
s_l = FONDO / 332.3; suelo = 343 + alto_boca / s_l
import numpy as _np
n2 = _np.array([80.0, 375.0]); n2 /= _np.linalg.norm(n2); d2 = _np.array([-n2[1], n2[0]]) * -1      # la otra sala: hacia dentro va de su frente a la punta común
punta = _np.array([676.0, 622.0]); frente2 = punta - FONDO / (GE / math.dist([985, 430], [793, 990])) * n2
d2 = _np.array([n2[1], -n2[0]]) * -1 if False else _np.array([-n2[1], n2[0]])
planta_norte = dict(tipo="planta", fuente=planta["fuente"], archivo="crem_ge_5.png", tamano=[1346, 1240], escala=planta["escala"],
                    eje=dict(de=[round(float(frente2[0]), 1), round(float(frente2[1]), 1)], a=[round(float(frente2[0] + 100 * d2[0]), 1), round(float(frente2[1] + 100 * d2[1]), 1)],
                             nota="la otra sala: su eje va de la punta común de las dos velas al centro de su cubierta, que se ve en la captura"),
                    ancla=dict(punto=[round(float(frente2[0]), 1), round(float(frente2[1]), 1)], vale=[0, 0]))
# la tercera pieza: la de las dos aletas, larga y estrecha, entre la vela de la primera sala y el borde de la plataforma (los 27,55 m de Pablo)
na = _np.array([145.0, -535.0]); na /= _np.linalg.norm(na); da = _np.array([-na[1], na[0]])
planta_aletas = dict(tipo="planta", fuente=planta["fuente"], archivo="crem_ge_5.png", tamano=[1346, 1240], escala=planta["escala"],
                     eje=dict(de=[785, 975], a=[round(785 + 100 * float(da[0]), 1), round(975 + 100 * float(da[1]), 1)], nota="su eje va a lo largo de la pieza, desde su punta sur"),
                     ancla=dict(punto=[785, 975], vale=[0, 0]))
ANCHO_ALETAS = (885 - 760) * GE / math.dist([985, 430], [793, 990])            # su ancho mayor en la captura
frontal_aletas = dict(tipo="frontal", fuente="0c6c71222ef914", archivo="0c6c71222ef914.jpg", tamano=[1024, 768], marco="planta_aletas",
                      escala=dict(de="vista:planta_aletas", puntos=[[688, 603], [848, 603]], metros=round(ANCHO_ALETAS, 2), nota="el ancho mayor de la pieza en la captura de arriba"),
                      eje=dict(de=[768, 603], a=[868, 603]), ancla=dict(punto=[768, 603], vale=[0, 0]))
ESCALA_PLANTA = GE / math.dist([985, 430], [793, 990])
GRADAS = [21.0, 19.3, 17.5, 15.9, 14.1, 12.1]                                       # radios de los escalones que bajan hacia el centro (captura de Google)
CONTRAHUELLA = 0.16                                                                 # alto de cada escalón: SUPUESTO (ninguna foto lo mide todavía)
V = dict(planta=planta, planta_norte=planta_norte, planta_aletas=planta_aletas, frontal=frontal, lateral=lateral, frontal_aletas=frontal_aletas)
px = lambda vista, U: r1(tv.a_pixeles(V[vista], U, V[vista]["tipo"]))
lat = lambda Y, Z: [round(151 + Y / s_l, 1), round(suelo - Z / s_l, 1)]

# ---------- alzado frontal: lo que está en el plano de la fachada ----------
boca = [(214.5, 0), (218, 28), (222, 55), (224.5, 71), (228, 118.5), (228, 168.5), (224.5, 216), (221.5, 230.5), (216.5, 246.5), (209.5, 263.5), (203, 273.5), (193.8, 286.8), (185.5, 300.2), (175.5, 315.2),
        (165.5, 327.7), (155.5, 337.7), (135.5, 355.2), (115.5, 368.8), (95.5, 377.7), (75.5, 386.8), (65.5, 390.3), (45.5, 395.5), (25.5, 399.2), (0, 400.8)]
muro = [(197.5, 76), (197.5, 118.5), (197.5, 168.5), (197.2, 213.5), (194.7, 225.2), (189.7, 243.5), (182.2, 263.5), (172.2, 281.8), (158.8, 301.8), (145.5, 316.8), (125.5, 335.2), (105.5, 347.7), (85.5, 356.8), (65.5, 363.5), (25.5, 374), (0, 375.5)]
fr = lambda L: r1([(EJE_X + dx, BASE_Y - h) for dx, h in L])
banda = [(403.2, 542.3), (403.2, 512.7), (406.6, 483.2), (419.1, 455.9), (450.9, 419.5), (490, 396.5), (530.5, 388.9), (571, 396.5), (610, 421.8), (635, 455.9), (646.4, 483.2), (650.9, 512.7), (650.5, 544.5)]
marco = [(440.7, 618.5), (437.7, 569.5), (437.7, 512.7), (444, 474), (460, 440), (487.3, 419.5), (530.5, 410.5), (579.7, 419.5), (607, 440), (623, 474), (629.3, 512.7), (626, 569.5), (619, 618.5)]
vidrio = [(453.2, 618.5), (446.4, 512.7), (452, 476), (468, 446), (492, 428), (530.5, 420.7), (571, 428), (595, 446), (615, 476), (621.4, 512.7), (610, 618.5)]
mastil = [(524, 389), (524, 246), (537, 246), (537, 389)]
A_ARCO = 11.5                                               # medio ancho del arco inclinado, en la planta (borde de fuera de la banda blanca)
ALTO = None                                                 # se rellena con el lateral
# ---------- alzado lateral: el perfil sobre el plano del eje ----------
techo = [(151, 343), (171, 338.5), (231, 331), (292, 329), (304, 328)]                      # del borde de la boca hacia atrás
cima = (358, 271.5); cumbrera = [(361.5, 271.8), (369, 274.8), (373.6, 282.4), (397.9, 315.8), (428, 356.7), (458.5, 397.6), (482.7, 437), (483.3, 449)]
corte_atras = [(478, 482.4), (467.6, 527.9), (452.4, 567)]
z = lambda y: alto_boca - (y - 343) * s_l; Y = lambda x: (x - 151) * s_l
ALTO = z(cima[1]); PIE = 7.4; Y_CIMA = Y(cima[0]); pend = (Y_CIMA - PIE) / ALTO; GRUESO = 1.0
z_techo = z(328); y_encuentro = PIE + pend * z_techo
y_pie_atras = Y(452.4) + (Y(449) - Y(452.4))
perfil_cuerpo = techo + [(151 + 12.3 / s_l, 327.5), (151 + 12.3 / s_l, suelo), (151, suelo)]
corte_cuerpo = techo + [lat(y_encuentro, z_techo), lat(PIE, 0), (151, suelo)]
banda_arco = [lat(PIE, 0), list(cima), lat(Y_CIMA + GRUESO, ALTO), lat(PIE + GRUESO, 0)]
caja_arco = [lat(6.6, 0), lat(6.6, ALTO), lat(15.0, ALTO), lat(15.0, 0)]
pie_corte = [round(452.4 - (suelo - 567) * (452.4 - 467.6) / (567 - 527.9) * -1, 1), round(suelo, 1)]
pie_corte = [round(452.4 + (suelo - 567) * (452.4 - 467.6) / (567 - 527.9), 1), round(suelo, 1)]
perfil_vela = [lat(PIE, 0), list(cima)] + cumbrera + corte_atras + [pie_corte]
# la vela es un CONO: de la punta de atrás (donde acaba la cumbrera recta) al arco y a su huella en el suelo, todo son rectas. Lo dicen
# tres vistas: en la planta, su borde va recto de la esquina del pie a la punta; en el lateral, la cumbrera es recta; en el vídeo de dron,
# el borde que baja de la punta hacia el centro es recto (el trazo rojo de Pablo, 06/12). Antes era un barrido que pasaba de media elipse
# a triángulo: ese paso de una forma a otra doblaba las rectas, y en el dron la arista recta salía curva.
punta_atras = [0.0, round(FONDO, 2), round(z(449), 2)]                  # planta: la punta (Y = FONDO); lateral: el final de la cumbrera
plano_arco = [lat(PIE, 0), list(cima)]                                  # el plano del arco visto de canto (el borde de delante de la banda)
Y_PIE_ATRAS = Y(pie_corte[0])
guia_vela = [lat(7.0, 0), lat(7.0, ALTO), list(cima)] + cumbrera + corte_atras + [pie_corte]
# ---------- planta ----------
ANCHO_CUERPO = 10.5                                         # medio ancho del cuerpo, de costado a costado 21 m (Pablo midió 21,1 m en Google Earth)
planta_cuerpo = [(472, 1048), (506, 1055), (535, 1050)] + px("planta", [[ANCHO_CUERPO, 3.0], [ANCHO_CUERPO, 12.3], [0, 12.3]])
planta_vela = [(650, 1010), (658, 900), (665, 800), (672, 700), (680, 640)] + px("planta", [[0, FONDO]])
planta_arco = px("planta", [[A_ARCO, 6.6], [A_ARCO, 15.0], [0, 15.0]])
u_arco = [(628, 960), (628, 930), (620, 900), (605, 860), (585, 820), (560, 780), (530, 745), (500, 715), (460, 680), (420, 650), (380, 628), (340, 615), (300, 620), (270, 650), (250, 690), (235, 740)]
banda_costado = [(540, 1048), (575, 1035), (600, 1015), (618, 990), (628, 960)]
# formas construidas (no se ven enteras en la foto de frente): media elipse y triángulo, a la escala del alzado
t = np.linspace(0, math.pi / 2, 25); arco_forma = [(A_ARCO / s_f * math.cos(a), ALTO / s_f * math.sin(a)) for a in t]
triangulo = [(A_ARCO / s_f, 0), (0, ALTO / s_f)]

T = {
 "boca": dict(vista="frontal", simetrico=True, puntos=fr(boca), nota="borde de fuera de la boca (el labio de la concha delantera), la mitad derecha; de la base a la clave"),
 "muro": dict(vista="frontal", simetrico=True, puntos=fr(muro), nota="borde del muro de fachada, por dentro de la banda de vidrio"),
 "puerta_banda": dict(vista="frontal", puntos=r1(banda), nota="borde de fuera de la banda oscura que rodea el portón"),
 "puerta_marco": dict(vista="frontal", puntos=r1(marco), nota="marco claro del portón"),
 "puerta_vidrio": dict(vista="frontal", puntos=r1(vidrio), nota="hueco acristalado del portón"),
 "mastil": dict(vista="frontal", puntos=r1(mastil), nota="nervio vertical del eje, de la clave del portón al borde del muro"),
 "arco_forma": dict(construido=True, vista="frontal", simetrico=True, puntos=fr(arco_forma), nota="CONSTRUIDO: media elipse con el ancho que da la planta y el alto que da el lateral. En la foto de frente el arco inclinado queda tapado por arriba; su forma sale de la U que dibuja en la planta"),
 "triangulo": dict(construido=True, vista="frontal", simetrico=True, puntos=fr(triangulo), nota="SUPUESTO por las fotos de detrás: al final la vela son dos caras casi planas que se juntan en la cumbrera"),
 "planta_cuerpo": dict(vista="planta", simetrico=True, puntos=r1(planta_cuerpo), nota="mitad derecha: del extremo del frente por el costado; los tres últimos puntos son CONSTRUIDOS: el cuerpo sigue con el mismo ancho hasta el arco inclinado"),
 "planta_vela": dict(vista="planta", simetrico=True, puntos=r1(planta_vela), nota="mitad derecha de la vela de atrás: de la esquina de la aleta a la punta"),
 "planta_arco": dict(construido=True, vista="planta", simetrico=True, puntos=r1(planta_arco), nota="CONSTRUIDO: la franja de planta que ocupa el arco inclinado, con el ancho de la banda blanca"),
 "u_arco": dict(vista="planta", puntos=r1(u_arco), nota="la banda blanca en U que se ve desde arriba (borde de fuera): es el arco inclinado visto en planta. Solo se dibuja, para compararlo con el arco del volumen"),
 "costado_visto": dict(vista="planta", puntos=r1(banda_costado), nota="costado derecho tal como se ve en la planta (borde de fuera de la banda clara). Solo se dibuja"),
 "aletas_planta": dict(vista="planta_aletas", puntos=[[780, 975], [760, 880], [752, 800], [760, 720], [775, 640], [805, 570], [850, 505], [905, 455], [950, 425], [965, 440], [935, 500],
                        [900, 560], [890, 650], [870, 740], [845, 800], [820, 860], [805, 920], [795, 970]], nota="la pieza de las aletas vista desde arriba: entre la sombra de la vela y la curva oscura de su borde de fuera"),
 "aletas_frente": dict(vista="frontal_aletas", puntos=[[688, 603], [848, 603], [835, 500], [820, 400], [806, 320], [790, 262], [778, 300], [765, 340], [756, 300], [748, 282], [735, 310],
                        [715, 360], [700, 410], [690, 470]], nota="las dos aletas vistas casi a lo largo de la pieza, desde el sur (foto 0c6c71222ef914)"),
 **{f"grada_{k}": dict(vista="planta", puntos=[[649.1, 635.5]] + [[round(649.1 + R / ESCALA_PLANTA * math.cos(math.radians(a)), 1), round(635.5 + R / ESCALA_PLANTA * math.sin(math.radians(a)), 1)] for a in range(-20, 111, 5)],
                     nota=f"escalón {k} de la grada que baja hacia el centro: anillo de {R} m de radio, leído en la captura de arriba (borde oscuro del escalón, en rayos desde el centro de la plataforma entre -20° y 110°)")
    for k, R in enumerate(GRADAS, 1)},
 "frente": dict(vista="planta", puntos=[[236, 795], [472, 1048]], nota="el frente recto: la línea roja de Pablo"),
 "plataforma": dict(vista="planta", puntos=[[round(649.1 + 504.1 * math.cos(a), 1), round(635.5 + 504.1 * math.sin(a), 1)] for a in _np.linspace(0, 2 * math.pi, 72, endpoint=False)],
                    nota="borde de fuera de la plataforma redonda, ajustado a tres puntos del borde en la captura (centro 649, 635; radio 504 px)"),
 "otra_vela": dict(vista="planta_norte", puntos=[[370, 405], [870, 298], [690, 618], [370, 405]], nota="la vela de la otra sala vista desde arriba (el triángulo claro). Solo se dibuja, para comprobar que la copia cae encima"),
 "otra_cubierta": dict(vista="planta_norte", puntos=[[410, 235], [440, 195], [560, 165], [700, 160], [770, 175], [790, 230], [760, 290], [600, 330], [450, 320], [410, 235]], nota="la cubierta del cuerpo de la otra sala (el óvalo claro). Solo se dibuja"),
 "perfil_cuerpo": dict(construido=True, vista="lateral", puntos=r1(perfil_cuerpo), nota="el cuerpo delantero de lado: borde de la boca y línea de arriba, vistos; el fondo y el suelo, CONSTRUIDOS (el suelo no se ve en el plano del eje: sale de la altura de la boca)"),
 "corte_cuerpo": dict(vista="lateral", puntos=r1(corte_cuerpo), nota="lo mismo, cortado por el plano inclinado del arco"),
 "banda_arco": dict(vista="lateral", puntos=r1(banda_arco), nota="el arco inclinado visto de canto: del pie a la cima; un metro de grueso"),
 "caja_arco": dict(construido=True, vista="lateral", puntos=r1(caja_arco), nota="CONSTRUIDO: la caja en la que se mueve el arco"),
 "perfil_vela": dict(vista="lateral", puntos=r1(perfil_vela), nota="la vela de lado: plano inclinado del arco, cima, cumbrera hasta la punta y borde de atrás"),
 "plano_arco": dict(vista="lateral", puntos=r1(plano_arco), nota="el plano inclinado del arco visto de canto: del pie a la cima (la base de la vela está en él)"),
 "huella_vela": dict(vista="planta", puntos=r1(px("planta", [[-A_ARCO, round(PIE, 2)], [A_ARCO, round(PIE, 2)], [0.0, round(Y_PIE_ATRAS, 2)]])),
                     nota="la huella de la vela en el suelo: los dos pies del arco y el punto de atrás donde llega al suelo (lateral, pie del corte de atrás)"),
 "guia_vela": dict(construido=True, vista="lateral", puntos=r1(guia_vela), nota="lo mismo, con la altura de la cima mantenida por delante: es la altura que tendría la sección entera antes de cortarla con el plano inclinado"),
}
doc = dict(formato=2, nombre="Las dos salas y la plataforma", nota="La vela es un cono: de la punta de atrás al arco, todo rectas, como la ven la planta, el lateral y el dron. El arco todavía es una forma inventada (media elipse): falta leerlo de una foto que lo vea. La otra sala es una copia de la primera girada sobre su eje (las fotos dicen que son iguales; su sitio sale de la captura). Las aletas y la capilla pequeña del centro todavía no están: lo que había de ellas no casaba con el vídeo y se quitó. La plataforma, con la grada de seis escalones que baja hacia el centro (radios leídos en la captura; el alto de cada escalón, 0,16 m, supuesto; la plataforma va de -1,3 a 0 para que quepa la grada). Faltan los vidrios, los nervios y la plaza.", vistas=V, trazos=T,
  supuestos=dict(contrahuella=dict(valor=CONTRAHUELLA, rango=[0.15, 0.19],
                                   por_que="el alto de cada escalón de la grada: ninguna foto lo mide todavía; el rango es el de una contrahuella bien hecha (Pablo, C44: entre 0,15 y 0,19 m)")),
  piezas=[
    dict(id="cuerpo", tablero="sala_sur", parte="sala_sur", nombre="Cuerpo delantero", modo="barrido", eje="fondo", seccion="boca", guias=["planta_cuerpo", "perfil_cuerpo"], recortes=["corte_cuerpo"]),
    dict(id="arco", tablero="sala_sur", parte="sala_sur", nombre="Arco inclinado", modo="barrido", eje="fondo", seccion="arco_forma", guias=["planta_arco", "caja_arco"], recortes=["banda_arco"]),
    dict(id="vela", tablero="sala_sur", parte="sala_sur", nombre="Vela de atrás", modo="cono", vertice=punta_atras,
         vertice_de="planta: la punta de la vela (Y = FONDO); lateral: donde acaba la cumbrera recta",
         bases=[{"frontal": "arco_forma", "lateral": "plano_arco"}, {"planta": "huella_vela", "z": 0.0}], recortes=["perfil_vela"], contornos=["planta_vela"]),
    dict(id="porton", tablero_hueco="sala_sur", parte="sala_sur", nombre="Portón", modo="hueco", trazo="puerta_vidrio", desde=-1.0, hasta=1.2, marco="planta"),
    dict(id="cuerpo_n", tablero="sala_norte", parte="sala_norte", nombre="Otra sala: cuerpo delantero", copia_de="cuerpo", marco="planta_norte"),
    dict(id="arco_n", tablero="sala_norte", parte="sala_norte", nombre="Otra sala: arco inclinado", copia_de="arco", marco="planta_norte"),
    dict(id="vela_n", tablero="sala_norte", parte="sala_norte", nombre="Otra sala: vela de atrás", copia_de="vela", marco="planta_norte"),
    dict(id="porton_n", tablero_hueco="sala_norte", parte="sala_norte", nombre="Otra sala: portón", copia_de="porton", marco="planta_norte"),
    # Las aletas, retiradas del volumen el 06/12: con solo dos vistas (desde arriba y casi a lo largo) salían como un muro macizo, y en el
    # vídeo de dron son dos láminas finas y curvas y una concha pequeña en medio. Sus trazos se quedan para rehacerlas con más vistas.
    dict(id="plataforma", tablero="plataforma", parte="plataforma", nombre="Plataforma", modo="extrusion", trazo="plataforma", desde=-1.3, hasta=0.0, marco="planta")]
   + [dict(id=f"grada_{k}", tablero_hueco="plataforma", parte="plataforma", nombre=f"Escalón {k}", modo="hueco", trazo=f"grada_{k}", desde=dict(supuesto="contrahuella", por=-k), hasta=0.5, marco="planta")
      for k in range(1, len(GRADAS) + 1)],
  lineas=[f"grada_{k}" for k in range(1, len(GRADAS) + 1)] + ["otra_vela", "otra_cubierta", "boca", "muro", "puerta_banda", "puerta_marco", "puerta_vidrio", "mastil", "u_arco", "costado_visto", "frente"],
  cotas=[
    dict(trazo="boca", que="ancho", fuera=-1.4, texto="boca"), dict(trazo="boca", que="alto", en=-round(frente_m / 2, 2), fuera=1.2, texto="boca"),
    dict(trazo="puerta_vidrio", que="ancho", en=0.0, fuera=1.0, texto="portón"), dict(trazo="puerta_vidrio", que="alto", fuera=0.9),
    dict(trazo="frente", que="ancho", en=0.0, fuera=-1.4, texto="frente"),
    dict(vista="planta", de=[-ANCHO_CUERPO, 4.0], a=[ANCHO_CUERPO, 4.0], fuera=0.0, texto="cuerpo"),
    dict(vista="planta", de=[0, 0], a=[0, round(PIE, 2)], fuera=11.4, texto="al pie del arco"),
    dict(vista="lateral", de=[0, 16.6], a=[round(Y_CIMA, 2), 16.6], fuera=3.0, texto="a la cima")],
  al_tablero=[dict(pieza="sala_sur", variable="H", piezas=["arco", "vela"], eje="Z", en={"X": 0.0, "Y": round(Y_CIMA + 0.5, 2)}, margen=0.8, apoyada_en=["google_earth"],
                   nota="altura de la cima del arco inclinado sobre el pie de la fachada: la boca mide 14,15 m con la escala de la planta, y la foto de lado dice cuánto sube la cima por encima de la boca")],
  comprobaciones=[
    dict(nombre="Ancho del cuerpo, de costado a costado", piezas=["cuerpo"], eje="X", en={"Y": 4.0, "Z": 5.9}, otra=21.1, de="Pablo en Google Earth"),
    dict(nombre="Del frente a la punta de atrás", piezas=["cuerpo", "arco", "vela"], eje="Y", en={"X": 0.0, "Z": 7.6}, otra=21.22, de="Pablo en Google Earth, desde el borde de fuera de la franja del frente (en torno a un metro por delante de la línea del frente)")])
SALIDA = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else os.path.join(AQUI, "tres_vistas.json")
json.dump(doc, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"frente {frente_m:.2f} m · escala frontal {s_f:.4f} m/px · alto de la boca {alto_boca:.2f} · escala lateral {s_l:.4f} · suelo en y={suelo:.1f} · cima {ALTO:.2f} m a {Y_CIMA:.2f} de fondo · pendiente del arco {math.degrees(math.atan(pend)):.1f}° · techo {z_techo:.2f}")
