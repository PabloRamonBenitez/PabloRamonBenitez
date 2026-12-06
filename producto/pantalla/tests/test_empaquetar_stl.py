"""El empaquetador del visor STL (pantalla/empaquetar_stl.py), con un proyecto inventado y un STL de prueba: el formato del visor
original (una pieza o varias partes, en base64) con su unidad, la lista del desplegable y la página copiada junto a los datos."""
import base64, json, os
import trimesh
from pantalla.empaquetar_stl import modelo_de_stl, modelo_de_tablero, escribir, _argumentos


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def test_stl_sueltos_y_volumen_del_tablero_en_el_formato_del_visor(tmp_path):
    a, b = str(tmp_path / "a.stl"), str(tmp_path / "b.stl")
    trimesh.creation.box(extents=[10, 5, 3]).export(a); trimesh.creation.box(extents=[4, 4, 8]).export(b)
    una = modelo_de_stl("Maqueta", [a]); assert una["unidad"] == "mm" and "stl" in una and "partes" not in una
    dos = modelo_de_stl("Maqueta en dos", [a, b], "mm", "", ["A base", "B torre"])
    assert [p["nombre"] for p in dos["partes"]] == ["A base", "B torre"] and base64.b64decode(dos["partes"][0]["stl"])[:5] != b""
    caso = tmp_path / "torre"; os.makedirs(caso)
    bien = [m for var, val in dict(x=0, W=10, y=0, D=5, z=0, zt=3).items() for m in (_m("nave", var, val, "plano", "cota"), _m("nave", var, val, "satelite", "teselas"))]
    json.dump(dict(formato=1, piezas=[dict(id="nave", nombre="Nave", forma="prisma")], medidas=bien, reglas=[]), open(caso / "tablero.json", "w"))
    json.dump(dict(nombre="Edificio de prueba"), open(caso / "edificio.json", "w")); json.dump(dict(imagenes=[]), open(caso / "fuentes.json", "w"))
    t = modelo_de_tablero(str(caso))
    assert t["unidad"] == "m" and t["nombre"].startswith("Edificio de prueba") and [p["nombre"] for p in t["partes"]] == ["Nave"] and "confirmadas" in t["nota"]
    malla = trimesh.load(trimesh.util.wrap_as_stream(base64.b64decode(t["partes"][0]["stl"])), file_type="stl")
    assert abs(malla.bounds[1][0] - malla.bounds[0][0] - 10) < 0.05                     # la nave mide sus 10 m de ancho
    salida = tmp_path / "paquete"
    lista = escribir(str(salida), [("maqueta", dos), ("torre", t)])
    assert [m["clave"] for m in lista] == ["maqueta", "torre"] and lista[0]["nombre"].endswith("2 partes") and lista[1]["unidad"] == "m"
    assert json.load(open(salida / "modelos.json"))[1]["archivo"] == "torre.json" and os.path.exists(salida / "visor_stl.html")
    args = ["--tablero", str(caso), "--stl", "maq", "Maqueta", "mm", "hecha a mano", a, b, "--partes", "A base,B torre"]
    M = _argumentos(args); assert [c for c, _ in M] == ["torre", "maq"] and M[1][1]["partes"][1]["nombre"] == "B torre"


def test_la_pagina_del_visor_es_la_original_con_la_lista_y_la_unidad_en_los_datos():
    s = open(os.path.join(os.path.dirname(__file__), "..", "visor_stl.html"), encoding="utf-8").read()
    for trozo in ("three@0.160.0", "Separar las partes", "Medir", "Corte", "checkClosed", "fetch('modelos.json')", "UNIDADES"): assert trozo in s
    assert "<!doctype" not in s.lower() and "<body" not in s.lower()                    # se publica como contenido, sin esqueleto
