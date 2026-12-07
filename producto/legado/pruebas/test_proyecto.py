"""Un comando por proyecto, una sola lista de fuentes y un comprobador de carpeta. Proyecto inventado, en una carpeta temporal."""
import json
from legado.proceso_antiguo.proyecto import ejecutar, comprobar, unificar_fuentes


def _carpeta(tmp_path):
    m = lambda k, v, f: dict(id=f"{f}:{k}", pieza="nave", variable=k, valor=v, margen=0.05, fuente=f, metodo="medida")
    json.dump(dict(formato=1, piezas=[dict(id="nave", nombre="Nave", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")],
                   medidas_declaradas=[m("W", 30, "F01"), m("H", 8, "F02"), m("D", 12, "plano_perdido")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(evidencias=[dict(id="F01", tipo="foto", fuente=None, en_bruto=dict(nave_ancho=[10, 300], torre_alto=[5, 90])), dict(id="F02", tipo="satelite", fuente="mapa", en_bruto=dict(nave_x=[1, 2]))]), open(tmp_path / "evidencias.json", "w"))
    json.dump({}, open(tmp_path / "apuntes_viejos.json", "w")); return str(tmp_path)


def test_las_fuentes_del_expediente_antiguo_entran_en_la_lista_unica_con_lo_que_se_puede_deducir(tmp_path):
    c = _carpeta(tmp_path); assert unificar_fuentes(c) == 2 and unificar_fuentes(c) == 0                # y no se repiten
    F = {im["id"]: im for im in json.load(open(tmp_path / "fuentes.json"))["imagenes"]}
    assert F["F01"]["partes"] == ["nave", "torre"] and F["F01"]["vista"] == "suelo" and F["F02"]["vista"] == "cenital" and "sin revisar" in F["F01"]["clasificada"]


def test_un_comando_lo_hace_todo_y_el_comprobador_dice_lo_que_no_cuadra(tmp_path):
    c = _carpeta(tmp_path); r = ejecutar(c); assert r["resumen"] and (tmp_path / "jugadas.json").exists() and (tmp_path / "encargos.json").exists() and (tmp_path / "planos_tablero.json").exists()
    P = " | ".join(comprobar(c))
    assert "plano_perdido" in P and "apuntes_viejos.json" in P and "no dice de qué época" in P and "no tienen niveles" in P and "sin revisar" in P
    J = json.load(open(tmp_path / "jugadas.json")); assert any(p["tipo"] == "leer" for p in J["peticiones"])       # ya hay entre qué elegir


def test_la_clasificacion_de_quien_mira_entra_solo_si_cabe_en_el_vocabulario_y_se_contrasta_con_lo_medido():
    from legado.proceso_antiguo.seleccion import aplicar_clasificacion, encargo_de_clasificar
    F = dict(partes=["nave", "torre"], imagenes=[dict(id="F01", es_el_edificio="si", vista="suelo", partes=["torre"], clasificada="deducido; sin revisar"), dict(id="F02", es_el_edificio="si", vista="suelo", partes=[]), dict(id="F03", es_el_edificio="si", vista="suelo", partes=[])])
    R = [dict(id="f01", es_el_edificio="si", vista="suelo", lado="esquina", partes=["nave"]), dict(id="F02", es_el_edificio="si", vista="desde un globo", lado=None, partes=["nave"]),
         dict(id="F03", es_el_edificio="si", vista="cenital", lado=None, partes=["nave", "piscina"]), dict(id="F99", es_el_edificio="si", vista="suelo", lado=None, partes=[])]
    ok, mal, dis = aplicar_clasificacion(F, R, "prueba"); assert ok == 1 and len(mal) == 3 and "torre" in dis[0]["texto"]
    assert F["imagenes"][0]["partes"] == ["nave", "torre"] and F["imagenes"][0]["lado"] == "esquina" and F["imagenes"][1]["partes"] == []      # lo medido no se pierde; lo rechazado no entra


def test_la_pasada_dice_que_toca_con_que_herramienta_y_donde_se_para(tmp_path):
    from legado.proceso_antiguo.proyecto import que_toca
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente=f, metodo="medida")
    P = [dict(id="nave", nombre="Nave", forma="prisma", nivel=1), dict(id="deposito", nombre="Depósito", forma="cilindro", variables={"radio": {"eje": "XY"}}, dentro_de="nave"), dict(id="puerta", nombre="Puerta", forma="prisma", nivel=3, dentro_de="deposito", cara="frente")]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("nave", "W", 30, "alzado"), m("nave", "x", 0, "alzado"), m("nave", "z", 0, "alzado"), m("nave", "zt", 8, "alzado")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["nave", "deposito", "puerta"], imagenes=[dict(id="alzado", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["nave"]),
                   dict(id="foto_esquina", es_el_edificio="si", vista="suelo", lado="esquina", partes=["nave", "deposito"])]), open(tmp_path / "fuentes.json", "w"))
    ejecutar(str(tmp_path)); Q = {q["pieza"]: q for q in que_toca(str(tmp_path))}
    assert Q["nave"]["herramienta"] == "leer_cajas" and Q["nave"]["fuente"] == "foto_esquina"          # falta el fondo: un alzado no lo da; la foto en esquina sí
    assert Q["deposito"]["falta"] == "una herramienta" and "solo está hecho para cajas" in Q["deposito"]["texto"]      # y aquí se para, diciendo por qué
    assert Q["puerta"]["espera_a"] == "deposito"


def test_el_buscaminas_propone_abatir_lo_encarga_lo_recoge_y_lo_apunta_en_el_diario(tmp_path):
    """Un bloque conocido por dos fuentes y una ventana declarada en su fachada, de la que no se sabe nada. La pasada propone abatir la
    fachada en la foto que enseña las dos; el encargo dice qué señalar y dónde contestar; con la respuesta (los píxeles que vería una
    cámara inventada), el comando del proyecto mete la ventana en el tablero y el diario cuenta qué ha cambiado."""
    import numpy as np
    from legado.proceso_antiguo.proyecto import que_toca
    pos, mira = np.array([95.0, -70.0, 9.0]), np.array([25.0, 0.0, 18.0]); z = mira - pos; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); R = np.vstack([x, np.cross(z, x), z])
    px = lambda h, v: (lambda q: [2600 * q[0] / q[2] + 2000, 2600 * q[1] / q[2] + 1500])((np.array([h, 0.0, v]) - pos) @ R.T)      # punto de la fachada (y = 0) → píxel
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="ventana", nombre="Ventana", forma="prisma", nivel=3, dentro_de="bloque", cara="frente")]
    M = [m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=M, reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["bloque", "ventana"], imagenes=[dict(id="plano", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["bloque"]), dict(id="satelite", es_el_edificio="si", vista="cenital", partes=["bloque"]),
                   dict(id="foto_7", es_el_edificio="si", vista="suelo", lado="esquina", partes=["bloque", "ventana"])]), open(tmp_path / "fuentes.json", "w"))
    c = str(tmp_path); ejecutar(c); Q = {q["pieza"]: q for q in que_toca(c) if q.get("pieza")}
    assert Q["ventana"]["herramienta"] == "abatir" and Q["ventana"]["referencia"] == "bloque" and Q["ventana"]["cara"] == "frente" and Q["ventana"]["fuente"] == "foto_7" and set(Q["ventana"]["mide"]) >= {"W", "H"}
    e = next(x for x in json.load(open(tmp_path / "encargos.json"))["encargos"] if x["herramienta"] == "abatir"); assert e["responde_en"] == "abatimientos.json" and "abajo a la izquierda" in e["marcar"][0]
    D = json.load(open(tmp_path / "diario.json")); assert D["vueltas"][-1]["frases"][0].startswith("Primera pasada")
    ejecutar(c); assert json.load(open(tmp_path / "diario.json"))["vueltas"][-1]["frases"] == ["Nada nuevo: el tablero sigue igual."]                 # sin nada nuevo, nada que contar
    marcas = [dict(pieza="ventana", que=q, px=px(*pt)) for q, pt in (("izquierda", (40, 4.5)), ("derecha", (44, 4.5)), ("abajo", (42, 3)), ("arriba", (42, 6)))]
    json.dump(dict(formato=1, abatimientos=[dict(foto="foto_7", pieza="bloque", cara_del_tablero="frente", referencia_px=[px(0, 0), px(60, 0), px(60, 8), px(0, 8)], marcas=marcas, error_al_senalar_px=1.0)]), open(tmp_path / "abatimientos.json", "w"))
    ejecutar(c); E = json.load(open(tmp_path / "tablero_estado.json")); V = {(v["pieza"], v["variable"]): v for v in E["variables"]}
    for k, verdad in dict(x=40, W=4, z=3, zt=6).items(): assert V[("ventana", k)]["estado"] == "acotada" and V[("ventana", k)]["min"] <= verdad <= V[("ventana", k)]["max"], (k, V[("ventana", k)])
    frases = " ".join(json.load(open(tmp_path / "diario.json"))["vueltas"][-1]["frases"]); assert "Ventana:" in frases and "de niebla a acotada" in frases and "de abatir" in frases


def test_los_encargos_salen_de_la_pasada_y_una_clasificacion_contestada_entra_en_la_vuelta_siguiente(tmp_path):
    """Los encargos son los pasos de la pasada que necesitan que alguien mire una imagen, y nada más: una ventana en la fachada se mide
    abatiendo la fachada y no se pide situarla. Una fuente sin clasificar da un encargo de clasificar; la respuesta, en
    clasificacion.json, entra en la lista de fuentes en la vuelta siguiente (lo que no cabe en el vocabulario, no), queda en el diario
    y no se vuelve a aplicar."""
    from legado.proceso_antiguo.proyecto import que_toca
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="ventana", nombre="Ventana", forma="prisma", nivel=3, dentro_de="bloque", cara="frente"), dict(id="torre", nombre="Torre", forma="prisma", nivel=1)]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["bloque", "ventana", "torre"], imagenes=[dict(id="plano", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["bloque"]), dict(id="satelite", es_el_edificio="si", vista="cenital", partes=["bloque"]),
                   dict(id="foto_7", es_el_edificio="si", vista="suelo", lado="esquina", partes=["bloque", "ventana"]), dict(id="foto_8", es_el_edificio="si", vista="suelo", partes=[], clasificada="deducido; sin revisar")]), open(tmp_path / "fuentes.json", "w"))
    c = str(tmp_path); ejecutar(c); Q = que_toca(c); enc = json.load(open(tmp_path / "encargos.json"))["encargos"]
    toca = {(q.get("pieza"), q["herramienta"]) for q in Q if q.get("herramienta")}
    assert {(e.get("pieza"), e["herramienta"]) for e in enc if e["herramienta"] != "medir_en_google_earth"} <= toca          # nada que la pasada no pida
    assert {e["pieza"] for e in enc if e["herramienta"] == "medir_en_google_earth"} <= {q.get("pieza") for q in Q if q.get("google_earth")}   # y lo parado, en Google Earth
    assert not any(e["pieza"] == "ventana" and e["herramienta"] == "situar" for e in enc if e.get("pieza"))  # la ventana está en la fachada: no se sitúa
    ab = next(e for e in enc if e["herramienta"] == "abatir"); assert ab["pieza"] == "ventana" and ab["foto"] == "foto_7" and ab["respuesta"]["cara_del_tablero"] == "frente"
    cl = next(e for e in enc if e["herramienta"] == "clasificar"); assert cl["fuentes"] == ["foto_8"] and cl["responde_en"] == "clasificacion.json" and {p["id"] for p in cl["piezas"]} == {"bloque", "ventana", "torre"}
    assert all(e.get("responde_en") and e.get("marcar") and e.get("respuesta") for e in enc)                  # cada encargo dice qué señalar, dónde contestar y cómo
    json.dump(dict(quien="una persona", respuestas=[dict(id="foto_8", es_el_edificio="si", vista="aerea_oblicua", lado="esquina", partes=["bloque", "torre"]),
                                                    dict(id="foto_99", es_el_edificio="si", vista="suelo", lado=None, partes=["bloque"])]), open(tmp_path / "clasificacion.json", "w"))
    ejecutar(c); F = {im["id"]: im for im in json.load(open(tmp_path / "fuentes.json"))["imagenes"]}
    assert F["foto_8"]["vista"] == "aerea_oblicua" and set(F["foto_8"]["partes"]) == {"bloque", "torre"} and F["foto_8"]["clasificada"] == "por una persona"
    C = json.load(open(tmp_path / "clasificacion.json")); assert C["aplicada"]["aceptadas"] == 1 and C["aplicada"]["rechazadas"][0]["id"] == "foto_99"
    frases = " ".join(json.load(open(tmp_path / "diario.json"))["vueltas"][-1]["frases"]); assert "Clasificación de una persona: 1 fuente clasificada; 1 rechazada" in frases
    assert not any(q.get("herramienta") == "clasificar" for q in que_toca(c))                                # ya no queda nada sin clasificar
    ejecutar(c); assert json.load(open(tmp_path / "clasificacion.json"))["aplicada"]["fecha"] == C["aplicada"]["fecha"]          # no se vuelve a aplicar


def test_si_quien_mira_contesta_que_no_se_puede_el_buscaminas_pasa_a_la_siguiente_fuente(tmp_path):
    """Un encargo puede contestarse «aquí no se puede», con su motivo (no_se_puede.json). En la vuelta siguiente esa fuente queda
    apuntada como que no sirve para eso, el buscaminas propone la siguiente, el diario lo cuenta y no se vuelve a aplicar. Sin motivo,
    o con una fuente que no existe, no entra."""
    from legado.proceso_antiguo.proyecto import que_toca
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="torre", nombre="Torre", forma="prisma", nivel=1)]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["bloque", "torre"], imagenes=[dict(id="orto_a", es_el_edificio="si", vista="cenital", partes=["bloque", "torre"]), dict(id="orto_b", es_el_edificio="si", vista="cenital", partes=["bloque", "torre"])]), open(tmp_path / "fuentes.json", "w"))
    c = str(tmp_path); ejecutar(c)
    paso = next(q for q in que_toca(c) if q.get("pieza") == "torre"); primera = paso["fuente"]; otra = {"orto_a": "orto_b", "orto_b": "orto_a"}[primera]
    enc = next(e for e in json.load(open(tmp_path / "encargos.json"))["encargos"] if e.get("pieza") == "torre"); assert enc["si_no_se_puede"]["responde_en"] == "no_se_puede.json"
    json.dump(dict(quien="un modelo", respuestas=[dict(fuente=primera, pieza="torre", variables=paso["variables"], motivo="la torre sale tapada por su sombra"),
                                                 dict(fuente="no_existe", pieza="torre", motivo="x"), dict(fuente=otra, pieza="torre", motivo="  ")]), open(tmp_path / "no_se_puede.json", "w"))
    ejecutar(c); F = {im["id"]: im for im in json.load(open(tmp_path / "fuentes.json"))["imagenes"]}
    assert F[primera]["no_sirve"][0]["motivo"] == "la torre sale tapada por su sombra" and not F[otra].get("no_sirve")
    paso2 = next(q for q in que_toca(c) if q.get("pieza") == "torre"); assert paso2["fuente"] == otra                     # pasa a la siguiente
    C = json.load(open(tmp_path / "no_se_puede.json")); assert C["aplicada"]["aceptadas"] == 1 and len(C["aplicada"]["rechazadas"]) == 2
    frases = " ".join(json.load(open(tmp_path / "diario.json"))["vueltas"][-1]["frases"]); assert "No se puede, según un modelo: torre en «" + primera + "» (la torre sale tapada por su sombra)" in frases
    ejecutar(c); assert json.load(open(tmp_path / "no_se_puede.json"))["aplicada"]["fecha"] == C["aplicada"]["fecha"]       # no se vuelve a aplicar


def test_la_vuelta_se_lanza_sola_cuando_llega_una_respuesta(tmp_path):
    """Sin nada nuevo, no se lanza la vuelta. Cuando llega una respuesta a un encargo (aquí, una clasificación), se lanza sola, y el
    diario dice qué la ha lanzado. Lo que escribe el propio comando no cuenta como algo que llega."""
    from legado.proceso_antiguo.proyecto import si_hay_cambios, que_ha_llegado, vigilar
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    json.dump(dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1)], medidas_declaradas=[m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["bloque"], imagenes=[dict(id="foto_8", es_el_edificio="si", vista="suelo", partes=[], clasificada="deducido; sin revisar")]), open(tmp_path / "fuentes.json", "w"))
    c = str(tmp_path); assert que_ha_llegado(c) == ["(primera vuelta)"]
    assert si_hay_cambios(c)["disparador"] == "llega: (primera vuelta)"
    assert que_ha_llegado(c) == [] and si_hay_cambios(c) is None                                           # nada nuevo: no se lanza
    json.dump(dict(quien="una persona", respuestas=[dict(id="foto_8", es_el_edificio="si", vista="aerea_oblicua", lado="esquina", partes=["bloque"])]), open(tmp_path / "clasificacion.json", "w"))
    assert que_ha_llegado(c) == ["clasificacion.json"]
    avisos = []; vigilar(c, cada=0.01, veces=2, avisa=avisos.append)                                        # el vigilante la lanza una vez, y la segunda mirada ya no
    assert len(avisos) == 1 and "llega: clasificacion.json" in avisos[0]
    V = json.load(open(tmp_path / "diario.json"))["vueltas"][-1]; assert V["disparador"] == "llega: clasificacion.json" and any("Clasificación de una persona" in f for f in V["frases"])
    assert que_ha_llegado(c) == []


def test_la_clasificacion_puede_decir_que_dos_fuentes_son_la_misma_imagen_y_un_texto_no_tiene_que_decir_que_piezas_ensena():
    from legado.proceso_antiguo.seleccion import aplicar_clasificacion, pendiente
    F = dict(partes=["bloque"], imagenes=[dict(id="F1", es_el_edificio="si", vista="suelo", partes=[], clasificada="deducido; sin revisar"), dict(id="f1_bus", es_el_edificio="si", vista="suelo", partes=["bloque"]),
                                          dict(id="nota", es_el_edificio="si", vista="suelo", partes=[], clasificada="deducido; sin revisar")])
    ok, mal, dis = aplicar_clasificacion(F, [dict(id="F1", es_el_edificio="si", vista="suelo", lado="esquina", partes=["bloque"], misma_que="f1_bus"),
                                             dict(id="nota", es_el_edificio="si", vista="texto", lado=None, partes=[]), dict(id="f1_bus", es_el_edificio="si", vista="suelo", lado=None, partes=["bloque"], misma_que="no_existe")], "una persona")
    im = {x["id"]: x for x in F["imagenes"]}
    assert ok == 2 and im["F1"]["misma_que"] == "f1_bus" and mal[0]["id"] == "f1_bus" and "no es otra fuente" in mal[0]["motivo"]
    assert not pendiente(im["nota"]) and not pendiente(im["F1"])                                            # el texto no tiene que decir qué piezas enseña


def test_la_clasificacion_acepta_una_de_dos_piezas_sin_saber_cual():
    """«sala_a|sala_b» quiere decir que se ve una de las dos y no se sabe cuál: es una respuesta válida, y si después alguien ve las
    dos, no es una discrepancia."""
    from legado.proceso_antiguo.seleccion import aplicar_clasificacion
    F = dict(partes=["sala_a", "sala_b"], imagenes=[dict(id="f1", es_el_edificio="si", vista="suelo", partes=[], clasificada="deducido; sin revisar"), dict(id="f2", es_el_edificio="si", vista="suelo", partes=["sala_a|sala_b"])])
    ok, mal, dis = aplicar_clasificacion(F, [dict(id="f1", es_el_edificio="si", vista="suelo", lado="frente", partes=["sala_a|sala_b"]), dict(id="f2", es_el_edificio="si", vista="suelo", lado="esquina", partes=["sala_a", "sala_b"])], "una persona")
    im = {x["id"]: x for x in F["imagenes"]}
    assert ok == 2 and not mal and not dis and im["f1"]["partes"] == ["sala_a|sala_b"] and im["f2"]["partes"] == ["sala_a", "sala_b"]


def test_lo_medido_con_objetos_conocidos_y_en_google_earth_entra_al_tablero():
    """Con una persona de 40 píxeles (1,70 m) y una furgoneta de techo alto de 66 (2,70 m) a su lado, una sala de 470 píxeles mide unos
    19–20 m, con el margen del objeto, el de señalar y el de no estar justo en el mismo plano. Lo medido en Google Earth entra como una
    fuente más, del edificio de hoy."""
    from legado.proceso_antiguo.al_tablero import desde_objetos, desde_google_earth
    M = desde_objetos(dict(lecturas=[dict(foto="f.jpg", pieza="sala", que="H", pieza_px=[[200, 600], [200, 130]], profundidad="delante",
                                          objetos=[dict(objeto="persona_adulta", px=[[300, 656], [300, 616]]), dict(objeto="furgoneta_techo_alto", px=[[400, 651], [400, 585]])])]))
    assert len(M) == 1 and M[0]["variable"] == "H" and M[0]["mecanismo"] == "objeto@f" and 18.5 < M[0]["valor"] < 20.5 and 0.8 < M[0]["margen"] < 2.0
    assert desde_objetos(dict(lecturas=[dict(foto="f.jpg", pieza="sala", que="x", pieza_px=[[0, 0], [0, 10]], objetos=[dict(objeto="persona_adulta", px=[[0, 0], [0, 40]])])])) == []      # una posición no
    G = desde_google_earth(dict(quien="Pablo", medidas=[dict(pieza="plaza", variable="W", valor=78.0, margen=1.0, como="regla de borde a borde")]))
    assert G[0]["fuente"] == "google_earth" and G[0]["epoca"] == "hoy" and G[0]["valor"] == 78.0


def test_no_se_pide_medir_en_google_earth_lo_que_esta_en_una_fachada():
    """Un elemento de fachada (una entrada, una banda entre plantas) no se ve desde arriba: si se para, no se pide medirlo en Google
    Earth; el volumen, sí."""
    import tempfile, os
    from legado.proceso_antiguo.proyecto import que_toca
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    with tempfile.TemporaryDirectory() as c:
        P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="banda", nombre="Banda", forma="prisma", nivel=3, dentro_de="bloque", cara="frente"), dict(id="sala", nombre="Sala", forma="tronco_arcos", nivel=1)]
        json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")] + [m("banda", "z", 4, "plano"), m("banda", "zt", 5, "plano")], reglas=[]), open(os.path.join(c, "tablero_base.json"), "w"))
        json.dump(dict(formato=1, partes=["bloque", "banda", "sala"], imagenes=[dict(id="foto", es_el_edificio="si", vista="suelo", lado="frente", partes=["bloque", "banda", "sala"])]), open(os.path.join(c, "fuentes.json"), "w"))
        ejecutar(c); enc = json.load(open(os.path.join(c, "encargos.json")))["encargos"]
        ge = {e["pieza"] for e in enc if e["herramienta"] == "medir_en_google_earth"}
        assert "banda" not in ge and "sala" in ge
        assert not any("Google Earth" in q["texto"] for q in que_toca(c) if q.get("pieza") == "banda")


def test_google_earth_pide_cada_medida_como_la_toma_quien_mide():
    """Una pieza redonda se mide por su diámetro, una vez; de lado a lado se mide el ancho entero y el tablero guarda la mitad; lo que va
    sobre otra pieza empieza donde acaba la de debajo, así que se pide el alto de esa (y no se repite)."""
    from legado.proceso_antiguo.proyecto import pasos_google_earth
    T = dict(piezas=[dict(id="podio", nombre="Podio", forma="cilindro"), dict(id="sala", nombre="Sala", forma="tronco_arcos")],
             reglas=[dict(tipo="apoya_sobre", pieza="sala", sobre="podio")])
    P = pasos_google_earth(T, "podio", ["W", "D", "radio", "H"])
    assert [(x["pieza"], x["variable"]) for x in P] == [("podio", "W"), ("podio", "H")] and "diámetro" in P[0]["pide"]
    P = pasos_google_earth(T, "sala", ["z", "semiancho", "largo"])
    assert [(x["pieza"], x["variable"], x["factor"]) for x in P] == [("podio", "H", 1.0), ("sala", "semiancho", 0.5), ("sala", "largo", 1.0)]
    assert "de ahí arranca Sala" in P[0]["como"] and P[0]["id"] == "podio.H"


def test_una_respuesta_no_se_puede_no_se_repite_aunque_cambie_quien_la_firma(tmp_path):
    from legado.proceso_antiguo.proyecto import aplicar_no_se_puede
    json.dump(dict(formato=1, piezas=[dict(id="nave", nombre="Nave", forma="prisma")]), open(tmp_path / "tablero.json", "w"))
    json.dump(dict(formato=1, partes=["nave"], imagenes=[dict(id="f1", vista="suelo")]), open(tmp_path / "fuentes.json", "w"))
    r = [dict(fuente="f1", pieza="nave", variables=["H"], herramienta="leer_alzado", motivo="no se ven los pies")]
    json.dump(dict(formato=1, quien="uno", respuestas=r), open(tmp_path / "no_se_puede.json", "w"))
    assert aplicar_no_se_puede(str(tmp_path))
    N = json.load(open(tmp_path / "no_se_puede.json")); N["quien"] = "otro"; N["respuestas"].append(dict(r[0], fuente="f1", pieza="nave", motivo="otra cosa"))
    json.dump(N, open(tmp_path / "no_se_puede.json", "w")); aplicar_no_se_puede(str(tmp_path))
    ns = json.load(open(tmp_path / "fuentes.json"))["imagenes"][0]["no_sirve"]
    assert [x["motivo"] for x in ns] == ["no se ven los pies", "otra cosa"]
