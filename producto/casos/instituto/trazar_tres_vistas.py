"""Escribe casos/instituto/tres_vistas.json: el Instituto por la orden «un alzado y unas medidas → volumen».
El alzado es el plano acotado A–Б (imagen aportada por Pablo; no está en el repositorio): de él salen anchos y alturas. Las medidas de
fondo son las de Pablo en Google Earth (11,44 m el bloque bajo) y las que el tablero ya tiene (la torre, el disco).
Escribe el formato 2 (proceso/esquema.py): la escala y el cero dicen de qué plano salen y cada pieza dice su parte. Los detalles (huecos
leídos de la fachada) no son de este guion: van en detalles.json.
Uso (desde producto/): python casos/instituto/trazar_tres_vistas.py [--salida RUTA]   (sin --salida, casos/instituto/tres_vistas.json)"""
import json, math, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); S = 165.9 / (1936 - 61)          # metros por píxel del alzado, de su cota total
X = lambda x: (x - 61) * S                                                          # el eje A del plano es x = 0
r1 = lambda P: [[round(float(a), 1), round(float(b), 1)] for a, b in P]
frontal = dict(tipo="frontal", fuente="plano_alzado_principal", archivo="alzado_principal.png", tamano=[2000, 902],
               escala=dict(de="plano:alzado_principal", puntos=[[61, 817], [1936, 817]], metros=165.9, nota="la cota total del plano, 165 900 mm (las siete cotas parciales cuadran con ella)"),
               eje=dict(de=[61, 624], a=[1936, 624]), ancla=dict(punto=[61, 624], vale=[0, 11.5]),
               cero=dict(de="plano:alzado_principal", nota="la marca de nivel +11,500 del plano"))
M = dict(en_metros=True)
FONDO_BLOQUE = 11.44                                                               # Pablo, Google Earth: el fondo del bloque al sureste del disco
FONDO_NO = 13.41                                                                   # Pablo, Google Earth: el fondo del bloque en su extremo noroeste
X_CAMBIO = 22.371 + 26.976 + 27.423 + 10.393                                       # dónde cambia de fondo: en las capturas de Pablo el tejado claro de atrás acaba donde empieza el disco
FRANJA_NO, FRANJA_DISCO = 7.19, 6.45                                               # la franja marrón pegada a la calle (Pablo): 7,19 m en el extremo noroeste, 6,45 m junto al disco
CX, CY, R = X(1257.5), 9.5, 37.44 / 2                                              # el disco: su centro en el alzado; su fondo, del tablero (entre 8 y 11)
lente = [(1046, 583), (1100, 545), (1180, 512), (1257, 500), (1335, 512), (1415, 545), (1469, 583), (1465, 607), (1400, 641), (1330, 661), (1257, 668), (1185, 661), (1115, 641), (1050, 607)]
def zf(y): return 11.5 + (624 - y) * S
lente_lat = [[CY + (X(x) - CX), zf(y)] for x, y in lente]                           # el disco es redondo: de lado, la misma lente
T = {
 "bloque": dict(vista="frontal", puntos=[[61, 752], [1936, 752], [1936, 631], [61, 631]], nota="el bloque bajo: de A a Б, del suelo (nivel 0,000) al peto"),
 "torre": dict(vista="frontal", puntos=[[213, 752], [667, 752], [667, 9], [213, 9]], nota="la torre, del suelo a la coronación"),
 "lente": dict(vista="frontal", puntos=lente, nota="el disco de frente: casquete de arriba, banda de vidrio y casquete de abajo"),
 "lente_lado": dict(vista="lateral", construido=True, puntos=r1(lente_lat), nota="CONSTRUIDO: el disco es redondo, así que de lado es la misma lente"),
 "disco": dict(vista="planta", construido=True, puntos=r1([[CX + R * math.cos(a), CY + R * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)]),
               nota="el disco en planta: un círculo de 37,44 m (la cota del plano); su centro, a 9,5 m de la fachada (tablero)"),
 "bloque_planta": dict(vista="planta", puntos=[[0, 0], [165.9, 0], [165.9, FONDO_BLOQUE], [round(X_CAMBIO, 2), FONDO_BLOQUE], [round(X_CAMBIO, 2), FONDO_NO], [0, FONDO_NO]],
                       nota="el bloque bajo en planta: 13,41 m de fondo al noroeste y 11,44 m al sureste (medidas de Pablo en Google Maps). Cambia donde empieza el disco, que es donde acaba el tejado claro en sus capturas"),
 "franja_calle": dict(vista="planta", puntos=[[0, FRANJA_NO], [round(X_CAMBIO, 2), FRANJA_DISCO]],
                      nota="el borde de la franja marrón del tejado, pegada a la calle: 7,19 m de ancho en el extremo noroeste y 6,45 m junto al disco (medidas de Pablo). Se dibuja; su altura no se ve desde arriba"),
 "banda": dict(vista="frontal", puntos=[[61, 700], [1936, 700]], nota="borde de arriba de la planta baja"),
 "ventanas": dict(vista="frontal", puntos=[[61, 681], [1936, 681]], nota="borde de abajo de las ventanas de arriba"),
}
doc = dict(formato=2, nombre="Instituto de Información · alzado del proyecto y medidas", nota="Sale del alzado acotado del proyecto (1971) y de las medidas de fondo de Google Maps: el bloque tiene 13,41 m al noroeste y 11,44 m al sureste, y cambia donde empieza el disco; en el tejado, una franja de 7,19 a 6,45 m pegada a la calle. El bloque bajo de hoy es más corto (102,57 m según Pablo). El retranqueo de la planta baja se ve en las fotos, pero aún no está medido: no entra en el volumen.",
  vistas=dict(frontal=frontal, planta=dict(tipo="planta", **M), lateral=dict(tipo="lateral", **M)), trazos=T,
  piezas=[dict(id="bloque", tablero="bloque_bajo", parte="bloque_bajo", nombre="Bloque bajo", modo="interseccion", recortes=["bloque_planta", "bloque"]),
          dict(id="torre", tablero="torre", parte="torre", nombre="Torre", modo="extrusion", trazo="torre", desde=0.0, hasta=17.0),
          dict(id="disco", tablero="platillo", parte="platillo", nombre="Disco", modo="barrido", eje="alto", seccion="disco", guias=["lente", "lente_lado"])],
  lineas=["banda", "ventanas", "franja_calle"],
  cotas=[dict(trazo="torre", que="ancho", fuera=-1.5, texto="torre"), dict(trazo="lente", que="ancho", fuera=1.2, texto="disco")],
  comprobaciones=[dict(nombre="Alto de la torre", piezas=["torre"], eje="Z", en={"X": X(440), "Y": 8.0}, otra=66.3, de="la torre en el tablero (de 66,0 a 66,7)"),
                  dict(nombre="Alto del disco", piezas=["disco"], eje="Z", en={"X": CX, "Y": CY}, otra=14.7, de="el alto del disco en el tablero (de 14,56 a 14,87)"),
                  dict(nombre="Fondo del bloque en su extremo noroeste", piezas=["bloque"], eje="Y", en={"X": 3.0, "Z": 5.0}, otra=13.41, de="Pablo en Google Earth (hoy)"),
                  dict(nombre="Fondo del bloque al sureste del disco", piezas=["bloque"], eje="Y", en={"X": 150.0, "Z": 5.0}, otra=11.44, de="Pablo en Google Earth (hoy)")],
  notas_de_trabajo=["La torre: 17 m de fondo (el tablero la tiene entre 15,4 y 18,5) y su frente, supuesto en línea con el del bloque.",
                    "Por medir: la altura de la franja del tejado pegada a la calle frente a la de atrás, el retranqueo de la planta baja (abatiendo una foto oblicua de la fachada) y dónde está la torre en planta (Google Earth)."])
SALIDA = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else os.path.join(AQUI, "tres_vistas.json")
json.dump(doc, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("escrito", SALIDA)
