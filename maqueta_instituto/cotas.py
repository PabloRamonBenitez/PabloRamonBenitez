"""Cotas del Instituto de Información Científica (UkrINTEI), Kyiv. En metros.

Ejes: x a lo largo de la fachada principal, de A (extremo de la torre) a Б (el pico); y hacia dentro desde la
fachada principal (y = 0, una sola recta en todo el edificio: fotos 109, 113, 114); z hacia arriba desde ±0,000.

La planta sale de las medidas de Pablo en Google, todas desde la esquina exterior del pico:
s = distancia desde esa esquina a lo largo de la fachada; x = LARGO − s.
Método (Pablo, 09/12): la vista de Google enderezada sobre una cuadrícula de metros (8 px/m) y el alzado puesto
encima a la misma escala. Con el alzado × 0,94 coinciden la torre (Google 103–141, alzado 103–140), el ovni (Google
36–70, alzado 36–71) y el testero A; el alzado queda 3 m corrido respecto a la esquina de Google.
comprobar.py vuelve a medir todo esto sobre el volumen.
"""

K_ALZADO = 0.94        # alzado × 0,94 = real (ver arriba)

# --- Planta (Google, desde la esquina del pico) -------------------------------------------
S_BASE = 98.5          # Google enderezado: borde NO de la base, recto (Pablo: 97,27 / 97,42 / 98,75)
LARGO = 152.0          # testero A: torre + 12,1 m (alzado × 0,94: 12,84 × 0,94); Google, borde exterior: 156
BASE_FONDO = 23.0      # sección de la torre: 5 + 5 + 3 + 5 + 5. Base rectangular, en ángulo recto (Pablo)
FONDO_MEDIO = 11.58    # Google, Pablo: 11,44 / 11,60 / 11,71 (media): tramo entre la base y el ovni; sigue bajo el disco
                       # (corte del ovni: cuerpo de 11,6 m centrado bajo el disco)
# El paso de 11,44 a 7,04 m de fondo va justo en el borde NO del disco (S_CAMBIO, abajo): Google ve la franja
# estrecha hasta s = 31–36 y el corte ve 11,6 m bajo el centro del disco
# Pico, con las medidas de Pablo en Google (09/12), situando cada esquina por distancias:
#   testero 13,5 / 13,68; esquina → fin de la diagonal 13,27; diagonal 12,87 → fin de la diagonal a 11,15 y 7,19;
#   testero trasero → segunda esquina 20,69 → a 19,67 de la esquina; junto al disco, 6,77 de fondo.
#   Dos anchos: 7,19 hasta s = 19,67 y 6,77 de ahí al disco; luego el ángulo.
PICO_FONDO = 13.6      # testero (13,5 y 13,68), perpendicular a la fachada
PICO_LARGO = 11.15     # fin de la diagonal (13,27 desde la esquina, 12,87 desde el testero trasero)
FONDO_PICO = 7.19      # primer ancho, del fin de la diagonal a la segunda esquina
S_PASO = (20.69 ** 2 - (PICO_FONDO - FONDO_PICO) ** 2) ** 0.5   # segunda esquina: 19,67
FONDO_CALLE = 6.77     # segundo ancho, de la segunda esquina al disco (Pablo, junto al disco)
H_BLOQUE = 11.5        # alzado: +11,500
PRETIL = (0.25, 0.35)  # Pablo: pollete perimetral de 30-40 cm (grueso, alto), en el bloque y en la torre
DESNIVEL_A = 1.07      # alzado: el terreno baja 1,07 m en los primeros 22,37 × 0,94 m desde A

# Fachada del bloque (foto 109 de cerca y alzado, coinciden a 0,3 m)
# Bandas de la fachada, medidas en el alzado (124: ±0,000 en la fila 560, +11,500 en la 470 → 7,83 px/m) y
# cruzadas con la foto 113 (imposta ≈ 0,8 × ventana): zócalo 0–1,4; ventanas 1,4–4,6; granito 4,6–7,3;
# ventanas 7,3–9,8; imposta 9,8–11,5
VENT_BAJA = (1.4, 4.6)   # planta baja acristalada
VENT_ALTA = (7.3, 9.8)   # banda de ventanas de arriba; entre medias, el granito; encima, la imposta
MODULO = 3.26 * K_ALZADO
VENTANAL_PASO = (3.0, 1.5)  # foto de detrás: ventanal bajo el disco, paños de unos 3 × 1,5 m
VIDRIO_HONDO = 0.06      # Pablo: el vidrio está al borde de los montantes, casi enrasado
MONTANTE = 0.12          # montantes finos (fotos)

# --- Torre -------------------------------------------------------------------------------
S_TORRE = (101.6, 139.9)  # alzado × 0,94: 38,3 m de largo (Google enderezado: 103–141, 38 m); a 12,1 m del
                          # testero A. La base sigue 3,1 m más allá de la torre hacia el ovni (Pablo: «2 o 3 metros»)
TORRE_Y = (5.0, 18.0)     # sección torre y planta tipo: 13,0 m, centrada en la base (5 + 3 + 5)
H_TORRE = 60.0            # sección torre: +60,0 m
TORRE_MACIZO = 6.0        # planta tipo: núcleo de 6,0 m; hormigón con las letras (fotos de hoy)
TORRE_BANDA_ABAJO = 2.3
TORRE_BANDA_ARRIBA = 3.55
TORRE_COLUMNAS = 10       # alzado y foto de frente (114): 10 paños
TORRE_FILAS = 28          # foto 114: dos filas por planta, 14 plantas
TORRE_BORDE = 0.8
TORRE_COLUMNAS_TESTERO = 4
LETRAS = "УКРІНТЕІ"
LETRA_ALTO = 1.8
LETRA_SALIENTE = 0.4

# --- Ovni (sala de conferencias y cine) --------------------------------------------------
D_OVNI = 34.28           # corte, planta y texto. Google (cúpula, con la regla de 97,27 m de Pablo): 33,6–34,1
OVNI_S = 51.7            # Google enderezado: disco de s = 36 a 70; Pablo: 35,56 por la fachada → 51,8
OVNI_Y = FONDO_MEDIO / 2 # corte: el disco centrado sobre el cuerpo de debajo
R_LENTE = 32.0           # corte
Z_ANILLO = (11.5, 13.3)  # fotos 109, 111, 113 y la de detrás: el borde de la lente a la altura de la cornisa (+11,5),
                         # que acaba justo en el borde del disco; el anillo de vidrio arranca ahí; 1,8 m (corte)
Z_TOPE = Z_ANILLO[1] + 7.36  # corte: la cúpula sube 7,36 m sobre el anillo (19,66 − 12,3)
R_ANILLO_COLUMNAS = 15.7 # planta del ovni: el círculo de 15,7 m es el de las 12 columnas, no el del vidrio
VIDRIO_ANILLO_DENTRO = 0.5  # fotos 109, 111, 113: el vidrio casi al borde, 0,5 m bajo el vuelo de la cúpula
ANILLO_MONTANTES = 32    # foto 109: paños de unos 3,4 m en el frente
S_CAMBIO = OVNI_S - ((D_OVNI / 2) ** 2 - (FONDO_MEDIO - OVNI_Y) ** 2) ** 0.5
