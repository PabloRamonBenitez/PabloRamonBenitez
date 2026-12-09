"""Cotas del Instituto de Información Científica (UkrINTEI), Kyiv. En metros.

Ejes: x a lo largo de la fachada principal, de A (extremo de la torre) a Б; y hacia dentro desde la
fachada principal (y = 0); z hacia arriba desde ±0,000 (cota del alzado, en el extremo Б).

Cada cota dice de dónde sale. «alzado» = alzado principal A-Б a 1:450 (cadena de cotas que suma 165,9 m;
escala horizontal 8,427 px/m, leída entre A y Б). «sección torre» y «planta tipo» = lámina de la torre.
«sección ovni» = corte y planta de la sala. «Google» = medidas de Pablo desde la esquina exterior.
"""

# --- Cuerpo bajo -------------------------------------------------------------------------
LARGO = 165.9          # alzado: A-Б (cadena 22,371+26,976+27,423+10,393+37,440+13,548+27,776)
H_BLOQUE = 11.5        # alzado: cota +11,500 (cornisa). Sección torre: 132 px sobre el suelo derecho = 11,5 ✓
FONDO_TORRE = 23.0     # sección torre: 5+5+3+5+5 bajo la torre
FONDO_NO = 13.5        # Google: 13,5 m desde la esquina; 13,41 m (google_earth.json del caso) ✓
FONDO_SE = 11.44       # Google (google_earth.json del caso): tramo al sureste del disco
DESNIVEL_A = 1.07      # alzado: el terreno baja 1,07 m de x = 22,37 a A

# Bandas de la fachada principal (alzado, en proporción a la cornisa de 11,5 m)
CORNISA = (9.7, 11.5)
VENT_ALTA = (6.9, 9.7)
VENT_BAJA = (1.1, 4.2)
MODULO = 3.26          # alzado: paso de montantes de la fachada del cuerpo bajo

# --- Torre -------------------------------------------------------------------------------
TORRE_X = (13.3, 53.6)   # alzado: px 157-497. Extremo SE = esquina de Google (35 m al disco) ✓
TORRE_Y = (5.0, 18.0)    # sección torre y planta tipo: 13,0 m, centrada sobre 5+3+5
H_TORRE = 60.0           # sección torre: rótulo «+60,0 m» (la cota que señaló Pablo). Dudas en LEEME:
                         # medida en píxeles la sección da 55,2; el alzado, unos 66; la foto de hoy, más de 60
TORRE_MACIZO = 7.1       # alzado y foto de hoy: franja de hormigón del extremo SE (17 % del largo)
TORRE_BANDA_ABAJO = 2.3  # alzado (22 de 464 px de torre): hormigón bajo el muro cortina
TORRE_BANDA_ARRIBA = 3.55 # alzado (34 de 464 px): hormigón sobre el muro cortina
TORRE_COLUMNAS = 10      # alzado y foto de hoy: 10 paños
TORRE_FILAS = 28         # foto de la esquina (la 4.ª que pasó Pablo): 14 plantas, dos filas por planta; la sección dibuja 14 plantas ✓
TORRE_BORDE = 0.8        # alzado: marco de hormigón a los lados del muro cortina
TORRE_COLUMNAS_TESTERO = 4  # foto de la esquina: el testero NO también es muro cortina

# --- Ovni (sala de conferencias y cine) --------------------------------------------------
D_OVNI = 34.28           # sección ovni, planta y texto: 34,28 m. Google: 34,1 m ✓ (el alzado lo dibuja de 37,44)
OVNI_X = 105.88          # alzado: centro del dibujo del disco. Google: 53,6 + 52,7 = 106,3 ✓
OVNI_Y = 2.2             # Google: el centro queda 2,0 m (vista 119) y 2,4 m (vista 120) detrás de la fachada.
                         # La sección dibuja el cuerpo de debajo centrado en el disco (6,5): ver LEEME
Z_LENTE_ABAJO = 5.5      # sección ovni (17,3 px/m) y radio R = 32: 10,48 − 4,98
R_LENTE = 32.0           # sección ovni
Z_ANILLO = (10.5, 12.3)  # sección ovni: banda acristalada entre la lente y la cúpula
Z_TOPE = 19.66           # sección ovni: +19,66
R_ANILLO_VIDRIO = 15.7   # planta del ovni: radio 15,7 (el «1.7» de la sección es el mismo 15,7 desde el eje)

# --- Zapato (final Б) --------------------------------------------------------------------
ZAPATO_X0 = 151.0        # Google: 97,27 / 97,42 / 98,75 m desde la esquina (53,6) ≈ 151
ZAPATO_FONDO = 24.0      # Google (vista de 8,0 px/m): 192 px
ZAPATO_SESGO = 5.9       # Google: el lado NO se abre 5,9 m hacia A en esos 24 m
