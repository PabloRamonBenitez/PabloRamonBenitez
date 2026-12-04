"""Fuentes del crematorio (04/12/2026): las 91 imágenes que descargó el curador + 12 de socialistmodernism.com (solo para análisis,
© BACU; no se copian) + las dos vistas de satélite. Junta lo que dijo el curador de cada imagen con la lectura visual completa de Claude.
Uso (desde producto/): python -m expediente.fuentes_crematorio <estado.json del curador>"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__)); SALIDA = os.path.join(AQUI, "..", "casos", "crematorio", "fuentes.json")
PARTES = ["plaza", "plataforma", "sala_sur", "sala_norte", "centro"]
S, B = "sala_sur|sala_norte", ["sala_sur", "sala_norte"]
SIM = dict(tipo="relacion", rel="simetria", entre=B)
CEN = dict(tipo="existe", parte="centro", que="entre las dos salas hay un elemento bajo: una concha pequeña y aletas")
POZO = dict(tipo="existe", parte="centro", que="hueco circular en el suelo entre las salas")
GRA = dict(tipo="existe", parte="plataforma", que="gradas concéntricas alrededor de las salas")
TRES = dict(tipo="conteo", parte="cada sala", que="conchas escalonadas de delante a atrás", valor=3)
ALETA = dict(tipo="existe", parte="cada sala", que="aleta alta y puntiaguda en el lado que mira a la otra sala")
PORT = dict(tipo="existe", parte="cada sala", que="el portón está en el lado contrario a la otra sala (mira hacia fuera)")

# n de la hoja de contacto → (es_el_edificio, vista, partes, hechos, nota)
L = {
    0: ("si", "suelo", B, [SIM, ALETA], "las dos salas desde lejos; el curador la tomó por detalle"),
    1: ("entorno", "aerea_oblicua", [], [], "edificio principal del crematorio, no las salas"),
    2: ("si", "suelo", B + ["centro"], [CEN, ALETA], "la parte de en medio, entre las dos salas"),
    3: ("si", "suelo", B, [ALETA, PORT], "una sala de frente y la aleta de la otra"),
    4: ("entorno", "aerea_oblicua", [], [], "edificio de servicio"),
    5: ("si", "suelo", [S], [TRES], "perfil de una sala"),
    6: ("si", "aerea_oblicua", B, [SIM, ALETA, PORT], "las dos salas desde atrás y algo alto"),
    7: ("si", "aerea_oblicua", [S, "plataforma", "plaza"], [PORT], "sala de frente con su portón"),
    8: ("si", "aerea_oblicua", B + ["plataforma", "plaza"], [], "el conjunto lejos, en el paisaje"),
    9: ("si", "suelo", [S], [], "portón de frente"),
    10: ("si", "detalle", [S], [], "intradós del portón"), 11: ("si", "detalle", [S], [], "detalle del portón"),
    12: ("si", "detalle", [S], [], "detalle del portón"),
    13: ("si", "suelo", B, [], "muy lejos, detrás de tumbas"),
    14: ("si", "suelo", [S, "plataforma"], [], "portón de frente"),
    15: ("si", "suelo", B + ["centro"], [SIM, CEN, ALETA], "las dos salas desde atrás, por encima del cementerio"),
    16: ("si", "suelo", B, [SIM, ALETA], "las dos salas desde atrás"),
    17: ("si", "suelo", B + ["centro"], [CEN, ALETA], "atrás y en medio"),
    18: ("si", "suelo", [S], [ALETA, PORT], ""), 19: ("si", "suelo", [S], [ALETA, PORT], ""),
    20: ("si", "suelo", B, [SIM, ALETA, PORT], "nieve, las dos salas"),
    21: ("si", "detalle", [S], [], "nieve, trozo"),
    22: ("si", "suelo", [S, "plataforma"], [GRA, ALETA], "nieve; se ven las gradas"),
    23: ("si", "suelo", [S, "plataforma"], [GRA], "lejos, portón y gradas"),
    24: ("si", "suelo", B, [SIM], "silueta al atardecer"),
    25: ("entorno", "suelo", [], [], "puerta del edificio principal"),
    26: ("si", "aerea_oblicua", [S, "plataforma", "plaza"], [GRA, ALETA, PORT], "sala de frente desde alto, con las gradas"),
    27: ("no", "suelo", [], [], "atardecer sin edificio"), 28: ("no", "suelo", [], [], "atardecer sin edificio"),
    29: ("si", "suelo", [S], [], "lejos"), 30: ("si", "suelo", [S], [ALETA], "lejos"),
    **{n: ("no", "suelo", [], [], "tumbas") for n in range(31, 40)},
    40: ("no", "suelo", [], [], "árbol al atardecer"),
    41: ("si", "interior", [S], [], "portón desde dentro, 1982"), 42: ("si", "interior", [S], [], "1982"),
    43: ("si", "interior", [S], [], "1982"), 44: ("si", "interior", [S], [], "1982; el curador la descartó"),
    45: ("si", "interior", [S], [], "1982"),
    46: ("si", "suelo", [S], [], "portón de frente, 1982"),
    47: ("si", "obra", [S], [], "costillas de una concha en obra, 1974"),
    48: ("si", "suelo", ["centro"] + B, [CEN], "dos personas delante del centro, 1981; el curador la descartó"),
    49: ("si", "suelo", B + ["centro"], [SIM, CEN, ALETA], "1975, recién acabadas"),
    50: ("si", "obra", B + ["centro"], [CEN], "en obra, 1975"),
    51: ("entorno", "obra", [], [], "Muro de la Memoria en obra; las salas al fondo"),
    52: ("si", "suelo", B + ["centro", "plataforma"], [CEN, GRA], "desde abajo de las gradas, 1985"),
    **{n: ("entorno", "obra", [], [], "Muro de la Memoria") for n in (53, 54, 55, 56, 58, 59, 61, 63, 64, 65, 66, 67, 68, 69, 70)},
    57: ("entorno", "suelo", [], [], "retrato; gradas verdes detrás"),
    60: ("si", "suelo", B, [], "retrato con las salas detrás, nieve"),
    62: ("entorno", "suelo", [], [], "terreno, 1982"),
    71: ("si", "suelo", B + ["centro"], [CEN, ALETA], ""),
    72: ("si", "suelo", ["centro"], [CEN, POZO], "entre las salas"),
    73: ("si", "suelo", [S], [TRES, ALETA], "lado de una sala"),
    74: ("si", "detalle", [S], [], ""), 75: ("si", "detalle", [S], [], ""),
    76: ("si", "suelo", [S], [TRES, PORT], "lado y portón"),
    77: ("si", "detalle", [S], [], ""), 78: ("si", "detalle", [S], [], ""),
    79: ("si", "suelo", [S], [], "portón de frente"),
    80: ("si", "suelo", ["centro"] + B, [CEN, ALETA, GRA], "gran angular en el centro"),
    81: ("si", "suelo", ["centro"], [CEN, POZO], "gran angular entre las salas"),
    82: ("si", "detalle", [S], [], ""),
    83: ("si", "suelo", ["centro", "plataforma"] + B, [CEN, GRA, ALETA], "gran angular; gradas concéntricas"),
    84: ("si", "suelo", ["centro"], [CEN, POZO], "la concha pequeña y el hueco redondo"),
    85: ("si", "suelo", ["centro", S], [CEN], ""),
    86: ("si", "suelo", [S], [TRES, ALETA], "lado de una sala"), 87: ("si", "suelo", [S], [TRES, ALETA], "la misma toma que la anterior, en gris"),
    88: ("si", "detalle", ["plataforma"], [GRA], "gradas"),
    89: ("si", "detalle", [S], [], ""),
    90: ("si", "suelo", ["centro", S], [CEN], ""),
}
SM = "socialistmodernism.com/memory-park-kiev (© BACU, solo análisis)"
EXTRA = [  # (id, autor, vista, partes, hechos, nota)
    ("sm_mpk1", "proyecto original (archivo)", "maqueta", B + ["plataforma", "plaza", "centro"], [SIM], "maqueta del parque entero"),
    ("sm_mpk10", "proyecto original (archivo)", "dibujo", B + ["plataforma", "plaza"], [SIM, GRA, PORT], "perspectiva del proyecto"),
    ("sm_mpk4", "BACU (fotos)", "suelo", B, [SIM, ALETA], "niebla"), ("sm_mpk5", "BACU (fotos)", "suelo", B, [ALETA], "niebla"),
    ("sm_mpk7", "BACU (fotos)", "suelo", [S], [ALETA], ""), ("sm_mpk8", "BACU (fotos)", "suelo", B, [], "lejos, reflejo"),
    ("sm_mpk9", "BACU (fotos)", "aerea_oblicua", [S, "plataforma"], [GRA, ALETA, PORT], "sala y gradas desde algo alto"),
    ("sm_mpk11", "proyecto original (archivo)", "dibujo", [S], [], "geometría de las conchas"), ("sm_mpk13", "proyecto original (archivo)", "dibujo", [S], [], "geometría"),
]


def construir(estado):
    cands = {c["id"]: c for c in json.load(open(estado, encoding="utf-8"))["candidates"]}
    idx = json.load(open(os.path.join(os.path.dirname(estado), "..", "hojas_crem", "indice.json"), encoding="utf-8"))
    ims = []
    for r in idx:
        c = cands[r["id"]]; es, vista, partes, hs, nota = L[r["n"]]
        autor = c["author"] or ""
        if c["source"] == "pastvu": autor = "HartmannUA (pastvu)" if r["n"] in (50, 56, 62) else "archivo emil.architect (pastvu)"
        ims.append(dict(id=c["id"], autor=autor, fuente=c["source"], url=c["source_url"], año=c["year"],
                        curador=dict(rechazo=c["rejected"], parecido=c["is_target"], banda=c["elevation_band"], calidad=c["quality_score"]),
                        es_el_edificio=es, vista=vista, partes=partes, hechos=hs, nota=nota))
    for i, a, vista, partes, hs, nota in EXTRA:
        ims.append(dict(id=i, autor=a, fuente=SM, url=None, año=None, es_el_edificio="si", vista=vista, partes=partes, hechos=hs, nota=nota))
    for i, a, hs in (("ortofoto", "Esri", []), ("ortofoto_bing", "Bing", [GRA])):    # en la de Esri la sombra tapa las gradas
        ims.append(dict(id=i, autor=a, fuente=a, url=None, año=None, es_el_edificio="si", vista="cenital", partes=PARTES, hechos=hs, nota="vista de satélite"))
    return dict(formato=1, partes=PARTES, lector="curador (automático) + lectura visual de Claude, 04/12/2026", imagenes=ims)


if __name__ == "__main__":
    d = construir(sys.argv[1]); json.dump(d, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(SALIDA, len(d["imagenes"]), "imágenes")
