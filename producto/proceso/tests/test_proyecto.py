"""Un comando por proyecto, una sola lista de fuentes y un comprobador de carpeta. Proyecto inventado, en una carpeta temporal."""
import json
from proceso.proyecto import ejecutar, comprobar, unificar_fuentes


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
    from proceso.seleccion import aplicar_clasificacion, encargo_de_clasificar
    F = dict(partes=["nave", "torre"], imagenes=[dict(id="F01", es_el_edificio="si", vista="suelo", partes=["torre"], clasificada="deducido; sin revisar"), dict(id="F02", es_el_edificio="si", vista="suelo", partes=[]), dict(id="F03", es_el_edificio="si", vista="suelo", partes=[])])
    R = [dict(id="f01", es_el_edificio="si", vista="suelo", lado="esquina", partes=["nave"]), dict(id="F02", es_el_edificio="si", vista="desde un globo", lado=None, partes=["nave"]),
         dict(id="F03", es_el_edificio="si", vista="cenital", lado=None, partes=["nave", "piscina"]), dict(id="F99", es_el_edificio="si", vista="suelo", lado=None, partes=[])]
    ok, mal, dis = aplicar_clasificacion(F, R, "prueba"); assert ok == 1 and len(mal) == 3 and "torre" in dis[0]["texto"]
    assert F["imagenes"][0]["partes"] == ["nave", "torre"] and F["imagenes"][0]["lado"] == "esquina" and F["imagenes"][1]["partes"] == []      # lo medido no se pierde; lo rechazado no entra


def test_la_pasada_dice_que_toca_con_que_herramienta_y_donde_se_para(tmp_path):
    from proceso.proyecto import que_toca
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente=f, metodo="medida")
    P = [dict(id="nave", nombre="Nave", forma="prisma", nivel=1), dict(id="deposito", nombre="Depósito", forma="cilindro", variables={"radio": {"eje": "XY"}}, dentro_de="nave"), dict(id="puerta", nombre="Puerta", forma="prisma", nivel=3, dentro_de="deposito", cara="frente")]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("nave", "W", 30, "alzado"), m("nave", "x", 0, "alzado"), m("nave", "z", 0, "alzado"), m("nave", "zt", 8, "alzado")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["nave", "deposito", "puerta"], imagenes=[dict(id="alzado", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["nave"]),
                   dict(id="foto_esquina", es_el_edificio="si", vista="suelo", lado="esquina", partes=["nave", "deposito"])]), open(tmp_path / "fuentes.json", "w"))
    ejecutar(str(tmp_path)); Q = {q["pieza"]: q for q in que_toca(str(tmp_path))}
    assert Q["nave"]["herramienta"] == "leer_cajas" and Q["nave"]["fuente"] == "foto_esquina"          # falta el fondo: un alzado no lo da; la foto en esquina sí
    assert Q["deposito"]["falta"] == "una herramienta" and "solo está hecho para cajas" in Q["deposito"]["texto"]      # y aquí se para, diciendo por qué
    assert Q["puerta"]["espera_a"] == "deposito"
