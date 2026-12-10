"""El cerebro del buscaminas (proceso/buscaminas.py) con edificios inventados: qué jugada propone para cada hueco y, sobre todo, qué NO
pide. Una puerta en una fachada no pide su fondo; el ancho de una pieza redonda sale de su radio; la segunda fuente que cierra un dato
tiene que ser independiente (ni la misma foto, ni una de otra época si ya se sabe que el dato cambió); una pieza redonda no se sitúa
por una esquina. Y la pasada (`--que-toca`) y las peticiones dicen lo mismo, porque salen del mismo sitio."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.tablero import resolver
from legado.proceso_antiguo.buscaminas import jugadas, por_pieza
from legado.proceso_antiguo.jugadas import peticiones


def _m(pieza, var, val, fuente, metodo, **k): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo, **k)
def _im(i, vista, partes, **k): return dict(id=i, vista=vista, partes=partes, es_el_edificio="si", **k)
def _bien(pieza, **vals):                                               # dos fuentes independientes por variable: queda cerrada
    return [m for var, val in vals.items() for m in (_m(pieza, var, val, "plano", "cota_escrita"), _m(pieza, var, val, "satelite", "escala_de_teselas"))]
def _decide(T, F): E = resolver(T).informe(); D, c = jugadas(T, E, F); return D, c, E
RD = {"radio": {"eje": "XY"}}


def test_una_puerta_en_la_fachada_no_pide_su_fondo_y_se_mide_abatiendo_la_fachada():
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="puerta", nombre="Puerta", forma="prisma", dentro_de="bloque", cara="frente")],
             medidas=_bien("bloque", x=0, W=60, y=0, D=14, z=0, zt=8), reglas=[])
    F = dict(imagenes=[_im("f1", "suelo", ["bloque", "puerta"], lado="frente")])
    D, c, E = _decide(T, F)
    y = [d for d in D if d.get("pieza") == "puerta" and d["eje"] == "Y"]
    assert y and all(d["tipo"] == "en_su_cara" for d in y) and "fachada de frente de Bloque" in y[0]["texto"]
    P = peticiones(T, E, F); assert not [p for p in P if p.get("pieza") == "puerta" and p["eje"] == "Y"]          # no se pide
    paso = next(p for p in por_pieza(D, c) if p["pieza"] == "puerta")
    assert paso["herramienta"] == "abatir" and paso["referencia"] == "bloque" and paso["cara"] == "frente" and paso["en_el_plano"] == "si"
    assert set(paso["mide"]) <= {"x", "W", "z", "zt", "H"} and "y" not in paso["mide"] and "D" not in paso["mide"]
    assert any(p.get("pieza") == "puerta" and p.get("fuente") == paso["fuente"] and p.get("herramienta") == "abatir" for p in P)      # la pasada y las peticiones dicen lo mismo


def test_lo_redondo_se_pide_por_su_radio_y_la_segunda_fuente_no_es_la_misma_foto():
    T = dict(formato=1, piezas=[dict(id="fuste", nombre="Fuste", forma="cilindro", variables=RD), dict(id="tambor", nombre="Tambor", forma="cilindro", variables=RD)],
             medidas=_bien("fuste", x=0, y=0, radio=8, z=10, zt=34) + [_m("tambor", k, v, "f1", "anillos") for k, v in dict(radio=11, z=34, zt=40).items()], reglas=[])
    F = dict(imagenes=[_im("f1", "suelo", ["fuste", "tambor"]), _im("f2", "suelo", ["fuste", "tambor"])])
    D, c, E = _decide(T, F)
    tam = {(d["eje"], tuple(d["falta"])): d for d in D if d.get("pieza") == "tambor"}
    anchos = [d for (eje, vs), d in tam.items() if set(vs) <= {"W", "D"}]
    assert anchos and all(d["tipo"] == "sale_de" and d["de"] == "radio" for d in anchos)                    # el ancho y el fondo salen del radio
    assert not [p for p in peticiones(T, E, F) if p.get("pieza") == "tambor" and set(p.get("falta", [])) <= {"W", "D"}]
    radio = next(d for (eje, vs), d in tam.items() if "radio" in vs)
    assert radio["tipo"] == "leer" and radio["fuente"] == "f2" and radio["herramienta"] == "medir_anillos" and radio["referencia"] == "fuste"
    alto = [d for (eje, vs), d in tam.items() if eje == "Z" and d["estado"] == "acotada"]
    assert alto and all(d.get("fuente") != "f1" for d in alto)                                              # el alto sale de lo leído en f1: volver a f1 no es independiente


def test_si_ya_se_sabe_que_el_dato_cambio_entre_epocas_no_se_confirma_con_una_foto_de_hoy():
    M = _bien("bloque", x=0, y=0, D=14, z=0, zt=8) + [_m("bloque", "W", 60, "plano_71", "cota_escrita", epoca=1971), _m("bloque", "W", 40, "satelite_hoy", "escala_de_teselas", epoca="hoy")]
    T = dict(formato=1, epoca=1971, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma")], medidas=M, reglas=[])
    F = dict(imagenes=[_im("orto_hoy", "cenital", ["bloque"], epoca="hoy"), _im("aerea_71", "aerea_oblicua", ["bloque"], epoca=1971)])
    D, c, E = _decide(T, F)
    assert ("bloque", "W") in c.cambio                                                                      # el tablero ha anotado el cambio
    x = next(d for d in D if d.get("pieza") == "bloque" and "W" in d.get("falta", []))
    assert x["estado"] == "acotada" and x["fuente"] == "aerea_71"                                           # la de hoy sería más fina, pero no confirmaría nada
    assert x["herramienta"] is None                                                                         # y en una foto, el ancho de una caja no se mide: es su escala
    T["medidas"] = [m for m in M if m["fuente"] != "satelite_hoy"]; D, c, E = _decide(T, F)                 # sin cambio anotado, una de hoy sí puede apoyar
    x = next(d for d in D if d.get("pieza") == "bloque" and "W" in d.get("falta", [])); assert x["fuente"] == "orto_hoy"


def test_una_pieza_redonda_no_se_situa_por_una_esquina():
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="disco", nombre="Disco", forma="cilindro", variables=RD),
                                dict(id="caseta", nombre="Caseta", forma="prisma")],
             medidas=_bien("bloque", x=0, W=60, y=0, D=14, z=0, zt=8) + _bien("disco", radio=10, z=8, zt=12) + _bien("caseta", W=4, D=4, z=0, zt=3), reglas=[])
    F = dict(imagenes=[_im("f1", "aerea_oblicua", ["bloque", "disco", "caseta"])])
    D, c, E = _decide(T, F)
    disco = [d for d in D if d.get("pieza") == "disco" and set(d.get("falta", [])) & {"x", "y"}]
    assert disco and all(d.get("herramienta") != "situar" for d in disco) and any("redonda" in (d.get("causa") or "") for d in disco)
    caseta = [d for d in D if d.get("pieza") == "caseta" and set(d.get("falta", [])) & {"x", "y"}]
    assert caseta and all(d.get("herramienta") == "situar" and d["referencia"] == "bloque" for d in caseta)  # una caja sí
    paso = next(p for p in por_pieza(D, c) if p["pieza"] == "disco"); assert not paso.get("herramienta") and "redonda" in paso["texto"]


def test_de_una_pieza_girada_no_se_pide_su_huella_en_los_ejes_del_tablero():
    """El tablero no gira piezas: de una sala girada 150° no se pide su ancho ni su fondo en los ejes del tablero (no son los suyos), sí
    sus medidas propias (su largo)."""
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="sala", nombre="Sala", forma="tronco_arcos", girada=150.0, variables={"largo": {"eje": "XY"}})],
             medidas=_bien("bloque", x=0, W=60, y=0, D=14, z=0, zt=8), reglas=[])
    F = dict(imagenes=[_im("orto", "cenital", ["bloque", "sala"])])
    D, c, E = _decide(T, F)
    huella = [d for d in D if d.get("pieza") == "sala" and set(d.get("falta", [])) <= {"x", "W", "y", "D"}]
    assert huella and all(d["tipo"] == "girada" and "150°" in d["texto"] for d in huella)
    assert not [p for p in peticiones(T, E, F) if p.get("pieza") == "sala" and set(p.get("falta", [])) <= {"x", "W", "y", "D"}]
    largo = next(d for d in D if d.get("pieza") == "sala" and "largo" in d.get("falta", [])); assert largo["herramienta"] == "vista_arriba" and largo["fuente"] == "orto"


def test_si_el_ancho_de_una_pieza_redonda_cambio_entre_epocas_tampoco_se_confirma_su_fondo_con_una_foto_de_hoy():
    """En una pieza redonda el ancho, el fondo y el radio son la misma medida: si el tablero anotó que el ancho cambió entre la época
    del proyecto y hoy, una vista de hoy tampoco sirve para confirmar su fondo."""
    M = _bien("bloque", x=0, W=60, y=0, D=14, z=0, zt=8) + [_m("disco", "W", 37.4, "alzado_71", "cota_escrita", epoca=1971), _m("disco", "W", 34.0, "orto_hoy_1", "escala_de_teselas", epoca="hoy"),
                                                          _m("disco", "D", 37.4, "planta_71", "cota_escrita", epoca=1971)]
    T = dict(formato=1, epoca=1971, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="disco", nombre="Disco", forma="cilindro")], medidas=M, reglas=[])
    F = dict(imagenes=[_im("orto_hoy_2", "cenital", ["disco", "bloque"], epoca="hoy")])
    D, c, E = _decide(T, F)
    assert ("disco", "W") in c.cambio and ("disco", "D") in c.cambio
    fondo = next(d for d in D if d.get("pieza") == "disco" and "D" in d.get("falta", [])); assert fondo["tipo"] == "buscar"      # la vista de hoy no confirma nada


def test_la_misma_imagen_con_dos_nombres_es_una_sola_fuente():
    """Una foto que llegó dos veces con nombres distintos (del expediente antiguo y del buscador) es una sola fuente: si de una salió
    el dato, la otra no es su segunda fuente independiente; y lo que se dijo que no sirve de una, tampoco sirve de la otra."""
    M = _bien("bloque", x=0, W=60, y=0, z=0, zt=8) + [_m("bloque", "D", 14, "F1", "caja_en_esquina")]
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma")], medidas=M, reglas=[])
    F = dict(imagenes=[_im("F1", "aerea_oblicua", ["bloque"], misma_que="f1_del_buscador"), _im("f1_del_buscador", "aerea_oblicua", ["bloque"]), _im("otra", "suelo", ["bloque"])])
    D, c, E = _decide(T, F)
    fondo = next(d for d in D if d.get("pieza") == "bloque" and "D" in d.get("falta", [])); assert fondo["estado"] == "acotada" and fondo["fuente"] == "otra"
    F["imagenes"] = F["imagenes"][:2]; D, c, E = _decide(T, F)
    fondo = next(d for d in D if d.get("pieza") == "bloque" and "D" in d.get("falta", [])); assert fondo["tipo"] == "buscar"      # sin otra, hay que buscarla
    T2 = dict(T, medidas=_bien("bloque", x=0, W=60, y=0, z=0, zt=8)); F2 = dict(imagenes=[_im("F1", "aerea_oblicua", ["bloque"], misma_que="f1_del_buscador", no_sirve=[dict(pieza="bloque", motivo="tapada")]), _im("f1_del_buscador", "aerea_oblicua", ["bloque"])])
    D, c, E = _decide(T2, F2); fondo = next(d for d in D if d.get("pieza") == "bloque" and "D" in d.get("falta", [])); assert fondo["tipo"] == "buscar"


def test_una_pieza_sin_herramienta_geometrica_se_mide_con_una_persona_o_un_coche_al_lado():
    """Una sala de forma rara (ni caja ni redonda) no se mide en esquina ni por su contorno; pero si en la foto sale una furgoneta o
    una persona a su lado, su alto sale de ellas. Y si no hay nada, se para diciendo que se puede medir así o en Google Earth, sin pedir
    planos."""
    T = dict(formato=1, piezas=[dict(id="sala", nombre="Sala", forma="tronco_arcos")], medidas=[_m("sala", "H", 18.0, "otra", "lectura")], reglas=[])
    F = dict(imagenes=[_im("con_gente", "aerea_oblicua", ["sala"], objetos=["furgoneta_techo_alto", "persona_adulta"])])
    D, c, E = _decide(T, F)
    alto = next(d for d in D if d.get("pieza") == "sala" and "H" in d.get("falta", []))
    assert alto["herramienta"] == "objeto_de_escala" and "furgoneta" in alto["como"] and "persona" in alto["como"]
    F = dict(imagenes=[_im("sin_gente", "aerea_oblicua", ["sala"])]); D, c, E = _decide(T, F)
    paso = next(p for p in por_pieza(D, c) if p["pieza"] == "sala")
    assert not paso.get("herramienta") and "Google Earth" in paso["texto"] and "persona" in paso["texto"] and "dibujo" not in paso["texto"] and paso.get("google_earth")
