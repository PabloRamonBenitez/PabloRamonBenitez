"""Fuentes del Instituto de Información Científica y Técnica de Kyiv (F. Yuryev, L. Novikov, 1971). Tercer edificio de desarrollo desde
el 04/12/2026, a propuesta de Pablo; deja de ser edificio de prueba (casos/PRUEBA.md). Primera tanda: las 11 imágenes de
socialistmodernism.com/the-institute-of-information-kiev (© BACU; solo análisis, no se copian). Lectura visual de Claude.
Uso (desde producto/): python -m expediente.fuentes_instituto"""
import json, os

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "casos", "instituto", "fuentes.json")
PARTES = ["torre", "platillo", "bloque_bajo"]
URL = "https://socialistmodernism.com/the-institute-of-information-kiev/"
# lo que se ve entre piezas se escribe como relación, con el vocabulario de proceso/fuentes.py, para que pueda entrar en el tablero
SOBRE = dict(tipo="relacion", rel="apoya_sobre", entre=["platillo", "bloque_bajo"])
VUELA = dict(tipo="relacion", rel="sobresale", entre=["platillo", "bloque_bajo"], eje="Y")       # volado hacia la calle y hacia atrás
CIRC = dict(tipo="existe", parte="platillo", que="el platillo es redondo en planta (cuerpo de revolución)")
PAR = dict(tipo="relacion", rel="paralelo", entre=["torre", "bloque_bajo"])
DETRAS = dict(tipo="relacion", rel="detras_de", entre=["torre", "bloque_bajo"])
FOTO, ARCH = "fotógrafo de BACU (fotos actuales)", "archivo (fotos y maqueta de época)"
L = [  # (id, autor, es_el_edificio, vista, partes, hechos, nota)
    ("inst", FOTO, "si", "suelo", PARTES, [SOBRE, VUELA, DETRAS], "desde la calle, en escorzo"),
    ("inst1", FOTO, "si", "suelo", ["torre"], [], "torre detrás de una valla; el platillo asoma"),
    ("inst2", FOTO, "si", "suelo", ["platillo", "bloque_bajo"], [SOBRE, VUELA, CIRC], "de frente desde la calle"),
    ("inst3", FOTO, "si", "aerea_oblicua", ["platillo", "bloque_bajo"], [CIRC], "dron casi desde arriba: la cubierta del platillo con nervios radiales"),
    ("inst4", FOTO, "si", "aerea_oblicua", PARTES, [SOBRE, VUELA, PAR, DETRAS], "desde lejos y alto"),
    ("inst5", FOTO, "si", "suelo", ["torre", "bloque_bajo"], [PAR, DETRAS], "torre sobre el bloque bajo"),
    ("inst6", ARCH, "no", "interior", [], [], "concierto de música de color de Yuryev (1966): no es el edificio"),
    ("inst7", ARCH, "si", "maqueta", PARTES, [SOBRE, VUELA, PAR, DETRAS], "maqueta de proyecto"),
    ("inst8", ARCH, "no", "maqueta", [], [], "maqueta de otro proyecto de Yuryev (Palacio de Cultura)"),
    ("inst9", ARCH, "no", "maqueta", [], [], "maqueta de otro conjunto"),
    ("inst10", ARCH, "si", "suelo", PARTES, [SOBRE, VUELA], "foto de época desde la calle"),
]

# Lo que aportó Pablo el 04/12/2026 (del artículo de hypeandhyper.com). Estaban fuera de esta lista y por eso la selección no las veía.
PROPIAS = [dict(id="alzado_principal", autor="proyecto (alzado principal acotado)", vista="dibujo", acotado=True, ejes=["X", "Z"], epoca="1971", partes=PARTES, hechos=[SOBRE],
                nota="alzado principal a escala 1:450, con cotas y niveles; enseña el despiece de la fachada de la torre"),
           dict(id="aerea_epoca", autor="archivo (foto aérea de época)", vista="aerea_oblicua", epoca="1971", partes=PARTES, hechos=[SOBRE, VUELA, DETRAS],
                nota="conjunto entero desde arriba; reproducida en espejo (el rótulo de la cubierta se lee al revés) y ampliada con poca nitidez"),
           dict(id="color_trasera", autor="foto actual en color", vista="suelo", epoca="hoy", partes=PARTES, hechos=[], nota="desde el aparcamiento de atrás")]

if __name__ == "__main__":
    ims = [dict(id=i, autor=a, fuente=URL, url=URL, año=None, es_el_edificio=es, vista=v, partes=p, hechos=h, nota=n, epoca="1971" if a == ARCH else "hoy") for i, a, es, v, p, h, n in L]
    ims += [dict(dict(fuente="hypeandhyper.com", url="https://hypeandhyper.com/soc-mod-part-2-the-institute-of-information-kyiv/", año=None, es_el_edificio="si"), **x) for x in PROPIAS]
    json.dump(dict(formato=1, partes=PARTES, lector="lectura visual de Claude, 04/12/2026", imagenes=ims), open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(SALIDA, len(ims))
