"""Cotas del Instituto de Información Científica (UkrINTEI), Kyiv. En metros.

Ejes: x a lo largo de la fachada principal, de A (extremo de la torre) a Б (el pico); y hacia dentro desde la
fachada principal (y = 0); z hacia arriba desde ±0,000.

La planta sale de Google (medidas de Pablo y la vista de 8,0 px/m), en un marco con origen en la esquina
exterior del pico: s = distancia desde esa esquina a lo largo de la fachada; x = LARGO − s.
El alzado A-Б está dibujado más grande que lo real: su ovni mide 37,44 frente a 34,28 (sección) y 34,1 (Google),
y su largo 165,9 frente a 150,9 (Google). Lo que solo da él se usa con el factor K_ALZADO.
"""

K_ALZADO = 0.91        # Google / alzado: largo 150,9/165,9 = 0,910; ovni 34,28/37,44 = 0,916; torre 60/65,4 = 0,917 ✓

# --- Planta (Google) ---------------------------------------------------------------------
LARGO = 150.9          # Google: de la esquina del pico al testero A (vista 120)
BASE = [(0.0, 0.0), (47.7, 0.0), (55.8, 25.3), (0.7, 24.1)]
                       # Base de la torre (Google): esquina delantera a s = 103,2; trasera a s = 95,1 y 25,3 m
                       # de fondo; testero A recto, 24,1 m (sección de la torre: 23 m). El lado hacia el ovni va
                       # en sesgo: la base sigue 2,3 m más allá de la torre por delante y 6 m por detrás
                       # (Pablo, foto antigua: «2 o 3 metros») ✓
FONDO_A_OVNI = 11.44   # Google (google_earth.json del caso): tramo entre la base y el ovni. La sección del ovni
                       # da 12,1 m bajo el disco ✓. El paso a 7,1 m queda bajo el disco (no se ve en Google): en su centro
FONDO_PICO = 7.1       # Google: franja de 6,45–7,19 m pegada a la calle (google_earth.json); el punto de 13,27 a 7,1 ✓
PICO_FONDO = 13.5      # Google: 13,5 m de la esquina al otro extremo del testero (13,41 en google_earth.json) ✓
PICO_LARGO = 11.2      # Google: el punto de 13,27 m cae a 11,2 m a lo largo y 7,1 m hacia dentro
H_BLOQUE = 11.5        # alzado: +11,500. Sección torre: 11,5 sobre el suelo ✓
PRETIL = (0.25, 0.35)  # Pablo: pollete perimetral de 30-40 cm (grueso, alto), en el bloque y en la torre
DESNIVEL_A = 1.07      # alzado: el terreno baja 1,07 m en los primeros 22,37 × 0,91 m desde A

# Bandas de la fachada (alzado, en proporción a la cornisa de 11,5 m)
VENT_ALTA = (6.9, 9.7)
VENT_BAJA = (1.1, 4.2)
MODULO = 3.26 * K_ALZADO   # alzado: paso de montantes

# --- Torre -------------------------------------------------------------------------------
TORRE_X = (11.4, 47.0)   # planta tipo: 35,6 m (escala por sus cotas de 6,0); alzado × 0,91: 36,7 ✓
TORRE_Y = (5.0, 18.0)    # sección torre y planta tipo: 13,0 m, centrada sobre 5+3+5
H_TORRE = 60.0           # sección torre: +60,0 m. Alzado × 0,91: 59,8 ✓
TORRE_MACIZO = 6.0       # planta tipo: núcleo de 6,0 m; hormigón con las letras (fotos de hoy)
TORRE_BANDA_ABAJO = 2.3  # alzado (22 de 464 px de torre)
TORRE_BANDA_ARRIBA = 3.55  # alzado (34 de 464 px)
TORRE_COLUMNAS = 10      # alzado y foto de frente: 10 paños
TORRE_FILAS = 28         # foto de la esquina: 14 plantas, dos filas por planta; la sección dibuja 14 ✓
TORRE_BORDE = 0.8        # alzado: marco de hormigón a los lados del muro cortina
TORRE_COLUMNAS_TESTERO = 4  # foto de la esquina: el testero A también es muro cortina
LETRAS = "УКРІНТЕІ"      # fotos de hoy: en vertical, en la franja de hormigón de la cara de la calle
LETRA_ALTO = 1.8         # foto de frente: 40 px de letra en 787 px de torre
LETRA_SALIENTE = 0.4

# --- Ovni (sala de conferencias y cine) --------------------------------------------------
D_OVNI = 34.28           # sección, planta y texto: 34,28 m. Google: 34,1 ✓
OVNI_S = 52.4            # Google: centro a 52,4 m de la esquina; borde a 35,3 (Pablo: 34,87 y 35,56) ✓
OVNI_Y = 6.05            # sección: el cuerpo de debajo (12,1 m) centrado en el disco. Google: 5,6 ✓
Z_LENTE_ABAJO = 5.5      # sección ovni (17,3 px/m) y radio R = 32: 10,48 − 4,98
R_LENTE = 32.0           # sección ovni
Z_ANILLO = (10.5, 12.3)  # sección ovni: banda acristalada entre la lente y la cúpula
Z_TOPE = 19.66           # sección ovni: +19,66
R_ANILLO_VIDRIO = 15.7   # planta del ovni: radio 15,7
