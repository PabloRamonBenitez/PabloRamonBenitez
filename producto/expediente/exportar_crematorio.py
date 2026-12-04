"""Expediente del crematorio de Kyiv (paso 6, primera pasada, 01/12/2026). Cada número lleva aquí cómo se leyó; las fotos no se guardan
en el repositorio (son de terceros): solo su dirección y su autor.

Medidas tomadas por Claude:
  - Ortofoto Esri World Imagery, zoom 19 (0,1903 m/px), centrada en 50.41518, 30.50227 (mosaico de 5 × 5 teselas). La mancha negra al
    norte de cada sala es su sombra, no cubierta. Sala sur: contorno de la cubierta nervada de x 447 a 550 y de y 700 a 805 px.
    Centro de la sala norte (cubierta gris): (536, 616) px; sala sur (498, 752) px. Plaza: de x 349 a 759 y de y 527 a 917 px.
  - Foto 6aa35d (Commons, «Київський крематорій 1», frontal de la sala con el portón): ancho de la concha en el suelo 682 px
    (x 140–822), altura 390 px (y 605 → 215): alto = 0,572 × ancho.
  - Foto 33f8f2 (Commons, «Київський крематорій 5», trasera): puerta de servicio 64 px de alto (y 528–592), coronación de la concha
    282 px por encima del pie de la puerta; con la puerta de 2,20 m (SUPUESTO) da 9,7 m.
Uso (desde producto/): python -m expediente.exportar_crematorio"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from expediente.formato import Expediente, guardar, validar

AQUI = os.path.dirname(os.path.abspath(__file__)); SALIDA = os.path.join(AQUI, "..", "casos", "crematorio")
MPX = 0.1903          # m por píxel de la ortofoto
C = "https://commons.wikimedia.org/wiki/File:"

EVIDENCIAS = [
    dict(id="ortofoto", tipo="satelite", fuente="Esri World Imagery, zoom 19, 0,1903 m/px", fecha=None,
         en_bruto=dict(sala_sur_x=[447, 550], sala_sur_y=[700, 805], centro_sala_norte=[536, 616], centro_sala_sur=[498, 752],
                       plaza_x=[349, 759], plaza_y=[527, 917], m_px=MPX, origen_modelo_px=[498, 752])),
    dict(id="F6aa35d", tipo="foto", fuente=C + "Київський_крематорій_1.jpg (Antonina Vyshnevska, CC BY-SA 4.0, 2022)", fecha="2022",
         en_bruto=dict(concha_x=[140, 822], suelo_y=605, coronacion_y=215)),
    dict(id="ortofoto_bing", tipo="satelite", fuente="Bing Maps aérea, zoom 19, 0,1903 m/px (otra toma, distinta de la de Esri; misma rejilla de teselas)", fecha=None,
         en_bruto=dict(m_px=MPX, origen_modelo_px=[498, 752])),
    dict(id="Fa37b6c", tipo="foto", fuente=C + "Зали_прощання,_Київ,_вул._Байкова,_16_03.jpg (Kiyanka, CC BY-SA 4.0, 2013)", fecha="2013",
         en_bruto=dict(personas_y=[455.6, 481.9], arco_exterior_y=[184, 460], arco_exterior_x=[335, 687], porton_x=[445, 545], porton_y=[350, 460], marco_x=[365, 642], escala="persona_adulta")),
    dict(id="F0c6c71", tipo="foto", fuente=C + "Зали_прощання,_Київ,_вул._Байкова,_16_01.jpg (Kiyanka, CC BY-SA 4.0, 2013)", fecha="2013",
         en_bruto=dict(base_y=663, coronacion_delante_y=185, coronacion_detras_y=285)),
    dict(id="F33f8f2", tipo="foto", fuente=C + "Київський_крематорій_5.jpg (Antonina Vyshnevska, CC BY-SA 4.0, 2022)", fecha="2022",
         en_bruto=dict(puerta_y=[528, 592], coronacion_sobre_pie_puerta_px=282)),
    dict(id="wikipedia_uk", tipo="documento", fuente="https://uk.wikipedia.org/wiki/Київський_крематорій", fecha=None, en_bruto=None),
    dict(id="istpravda", tipo="documento", fuente="istpravda.com.ua (Muro de la Memoria)", fecha=None, en_bruto=None),
    dict(id="prozorro_2026", tipo="documento", fuente="https://prozorro.gov.ua/tender/UA-2026-11-12-007018-a (pliego de diseño)", fecha="2026-11",
         en_bruto=dict(superficie_salas_m2=444.2, plantas=1, parcela_ha=0.419)),
]

ancho_ew = (550 - 447) * MPX; ancho_ns = (805 - 700) * MPX; d_salas = ((536 - 498) ** 2 + (616 - 752) ** 2) ** 0.5 * MPX
COTAS = [  # (id, parte, nombre, valor, unidad, tolerancia, nota, [(etiqueta, valor, evidencias, base)])
    ("C01", "Salas", "Ancho de la cubierta de la sala sur, vista desde arriba", round((ancho_ew + ancho_ns) / 2, 2), "m", 0.6,
     "las dos lecturas son de la misma ortofoto: una sola referencia",
     [("ortofoto E–O", ancho_ew, ["ortofoto"], "literal"), ("ortofoto N–S", ancho_ns, ["ortofoto"], "literal")]),
    ("C02", "Salas", "Distancia entre las dos salas", round(d_salas, 2), "m", 1.0, "",
     [("ortofoto", d_salas, ["ortofoto"], "literal")]),
    ("C03", "Plaza", "Diámetro de la plaza", round(((759 - 349) + (917 - 527)) / 2 * MPX, 1), "m", 2.0,
     "E–O 78,0 y N–S 74,2: no es un círculo perfecto, se toma la media",
     [("ortofoto E–O", (759 - 349) * MPX, ["ortofoto"], "literal"), ("ortofoto N–S", (917 - 527) * MPX, ["ortofoto"], "literal")]),
    ("C04", "Salas", "Alto de la fachada de la sala", 17.8, "m", 1.5,
     "01/12, segunda corrección: base en el pie de la fachada (y 460 px), no en el suelo de delante. Escala: dos personas junto al portón "
     "(26,3 px = 1,70 m); están unos metros por delante de la fachada, así que las medidas pueden quedar algo cortas",
     [("Fa37b6c (personas; arco 184 → 460 px)", (460 - 184) / 26.3 * 1.70, ["Fa37b6c"], "literal")]),
    ("C07", "Salas", "Ancho de la fachada de la sala", 22.8, "m", 2.0,
     "antes 32,4: incluía las aletas laterales. Misma foto y escala que la cota 4",
     [("Fa37b6c (personas; x 335 → 687 px)", (687 - 335) / 26.3 * 1.70, ["Fa37b6c"], "literal")]),
    ("C08", "Salas", "Alto del portón", 7.1, "m", 0.7, "", [("Fa37b6c (personas)", (460 - 350) / 26.3 * 1.70, ["Fa37b6c"], "literal")]),
    ("C09", "Salas", "Ancho del portón", 6.5, "m", 0.7, "", [("Fa37b6c (personas)", (545 - 445) / 26.3 * 1.70, ["Fa37b6c"], "literal")]),
    ("C10", "Salas", "Ancho del marco del portón", 17.9, "m", 1.5, "", [("Fa37b6c (personas)", (642 - 365) / 26.3 * 1.70, ["Fa37b6c"], "literal")]),
    ("C11", "Salas", "Cuánto baja la sala hacia atrás", 0.80, "cociente", 0.1,
     "de perfil; sin corregir el escorzo", [("F0c6c71 (perfil: coronación 185 y 285 px sobre la base 663)", (663 - 285) / (663 - 185), ["F0c6c71"], "literal")]),
    ("C05", "Entorno", "Largo del Muro de la Memoria", 213.0, "m", 1.0, "no está en el volumen",
     [("Wikipedia", 213.0, ["wikipedia_uk"], "literal"), ("istpravda", 213.0, ["istpravda"], "literal")]),
    ("C06", "Plaza", "Altura del podio", 1.0, "m", 0.5, "SUPUESTO: ninguna fuente la da", []),
    ("C12", "Plataforma", "Radio de la plataforma circular de las salas", 22.6, "m", 0.6,
     "leído por el inventario automático de la vista de satélite (proceso/inventario_planta.py): anillo exterior de la familia principal",
     [("ortofoto (inventario automático, borde de 110° de arco)", 22.625, ["ortofoto"], "literal")]),
    ("C13", "Plataforma", "Altura de la plataforma sobre la plaza", 0.45, "m", 0.3, "SUPUESTO: tres escalones de 15 cm", []),
]


MAGNITUD = {"C03": "diametro", "C12": "radio"}          # medidas que son el radio o el diámetro de algo circular


def construir():
    cotas, lecturas = [], []
    for n, (cid, parte, nombre, valor, unidad, tol, nota, ls) in enumerate(COTAS, 1):
        cotas.append(dict(id=cid, n=n, parte=parte, nombre=nombre, valor=float(valor), unidad=unidad, tolerancia=tol, nota=nota,
                          **({"magnitud": MAGNITUD[cid]} if cid in MAGNITUD else {})))
        for i, (et, v, evs, base) in enumerate(ls, 1):
            lecturas.append(dict(id=f"{cid}-L{i}", cota=cid, valor=round(float(v), 3), evidencias=evs, etiqueta=et, metodo=None, base=base))
    ordenes = [
        dict(id="T0", grupo="Pendiente (Claude)", texto="Las salas son conchas: reconocer su forma con representador/formas.py (Pablo, 01/12: «que el programa entienda de formas»)", control="M"),
        dict(id="T1", grupo="Pendiente (Claude)", texto="Medir la sala norte y el podio en fotos con objetos de escala", control="M"),
    ]
    return Expediente(carpeta=SALIDA, edificio=dict(id="crematorio_kyiv", nombre="Crematorio de Kyiv (Київський крематорій)", ciudad="Kyiv",
                      version="salas de despedida, 1975 (A. Miletsky; Rybachuk y Melnychenko)", unidad_longitud="m",
                      origen="Generado por producto/expediente/exportar_crematorio.py (paso 6, primera pasada)"),
                      evidencias=EVIDENCIAS, cotas=cotas, lecturas=lecturas, ordenes=ordenes, magnitudes=[], decisiones=[], camaras=[])


if __name__ == "__main__":
    ex = construir(); err = validar(ex)
    if err: raise SystemExit("\n".join(err))
    os.makedirs(SALIDA, exist_ok=True); guardar(ex, SALIDA)
    print(SALIDA, len(ex.cotas), "cotas", len(ex.lecturas), "lecturas", len(ex.evidencias), "evidencias")
