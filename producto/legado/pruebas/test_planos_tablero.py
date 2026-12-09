"""Planos y volumen desde el tablero, con un edificio inventado: un bloque medido del todo, una torre de la que no se sabe el fondo,
un depósito redondo que solo se apoya en supuestos y una pieza de forma desconocida."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.tablero import resolver
from legado.proceso_antiguo.planos_tablero import dibujables, volumen, dibujar


def _m(pieza, var, valor, fuente, metodo, margen=0.05, **k): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=valor, margen=margen, fuente=fuente, metodo=metodo, **k)


def _caso():
    M = []
    for var, val in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items():                      # bloque: cada variable por dos mecanismos
        M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val + 0.02, "satelite", "escala_de_teselas")]
    for var, val in dict(x=10, W=20, zt=48).items(): M.append(_m("torre", var, val, "plano", "cota_escrita"))      # torre: un alzado y nada del fondo
    for var, val in dict(xc=80, yc=7, radio=5, z=0, zt=12).items(): M.append(_m("deposito", var, val, None, "oficio", margen=1.0, supuesto=True))
    for var, val in dict(x=30, y=30, semiancho=4, largo=10, z=0, zt=5).items(): M.append(_m("rara", var, val, "foto", "objeto_de_escala"))
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma"),
                                dict(id="deposito", nombre="Depósito", forma="cilindro", variables={"radio": {"eje": "XY"}}),
                                dict(id="rara", nombre="Pieza rara", forma="concha_doble", variables={"semiancho": {"eje": "XY"}, "largo": {"eje": "XY"}})],
             medidas=M, reglas=[dict(tipo="apoya_sobre", pieza="torre", sobre="bloque")])
    return T, resolver(T).informe()


def test_cada_linea_lleva_el_trazo_del_peor_dato_del_que_depende():
    T, E = _caso(); P = dibujables(T, E); V = P["vistas"]
    tr = lambda vista, pieza: {t["trazo"] for t in V[vista]["tramos"] if t["pieza"] == pieza}
    assert tr("planta", "bloque") == {"continua"} and tr("alzado", "bloque") == {"continua"} and tr("seccion", "bloque") == {"continua"}
    assert tr("alzado", "torre") == {"discontinua"}                                    # una sola fuente
    assert tr("planta", "deposito") == {"punteada"} and tr("alzado", "deposito") == {"punteada"}
    assert tr("planta", "rara") == {"discontinua"} and any("no está entre las que" in a for a in P["avisos"])


def test_lo_que_no_se_sabe_no_se_inventa_y_se_dice_que_falta():
    T, E = _caso(); V = dibujables(T, E)["vistas"]
    assert not [t for t in V["planta"]["tramos"] if t["pieza"] == "torre"] and not [t for t in V["seccion"]["tramos"] if t["pieza"] == "torre"]
    f = next(x for x in V["planta"]["no_se_puede"] if x["pieza"] == "torre"); assert set(f["falta"]) == {"posición en fondo", "fondo"}
    m, fuera = volumen(T, E); assert fuera == ["Torre"]                                # sin fondo, la torre no entra en el volumen


def test_planos_y_volumen_cuentan_lo_mismo():
    T, E = _caso(); V = dibujables(T, E)["vistas"]; m, _ = volumen(T, E)
    pts = np.vstack([np.array(t["puntos"]) for t in V["alzado"]["tramos"] if t["pieza"] != "torre"])
    assert abs(pts[:, 0].min() - m.bounds[0][0]) < 0.05 and abs(pts[:, 0].max() - m.bounds[1][0]) < 0.05 and abs(pts[:, 1].max() - m.bounds[1][2]) < 0.05
    pl = np.vstack([np.array(t["puntos"]) for t in V["planta"]["tramos"]])
    assert abs(pl[:, 1].min() - m.bounds[0][1]) < 0.05 and abs(pl[:, 1].max() - m.bounds[1][1]) < 0.05


def test_la_torre_en_alzado_arranca_donde_acaba_el_bloque(tmp_path):
    T, E = _caso(); V = dibujables(T, E)["vistas"]
    ys = np.vstack([np.array(t["puntos"]) for t in V["alzado"]["tramos"] if t["pieza"] == "torre"])[:, 1]
    assert abs(ys.min() - 8.0) < 0.1 and abs(ys.max() - 48.0) < 0.1                    # la base sale de la regla de apoyo, no de una medida
    dibujar(dibujables(T, E), str(tmp_path / "l.png")); assert os.path.getsize(tmp_path / "l.png") > 5000


def test_cada_lado_lleva_el_trazo_de_la_coordenada_que_lo_situa():
    M = [_m("p", "zt", 20, "plano", "nivel_escrito"), _m("p", "zt", 20.02, "foto", "objeto_de_escala"), _m("p", "z", 0, "plano", "nivel_escrito"), _m("p", "z", 0.01, "foto", "objeto_de_escala"),
         _m("p", "x", 5, None, "oficio", margen=1.0, supuesto=True), _m("p", "W", 30, "plano", "cota_escrita")]
    T = dict(formato=1, piezas=[dict(id="p", nombre="P", forma="prisma")], medidas=M, reglas=[]); V = dibujables(T, resolver(T).informe())["vistas"]["alzado"]["tramos"]
    por = {tuple(t["depende_de"]): t["trazo"] for t in V}
    assert por[("zt",)] == "continua" and por[("z",)] == "continua" and por[("x",)] == "punteada" and por[("x", "W")] == "punteada"


def test_el_origen_y_lo_de_otra_epoca_no_se_dibujan_como_confirmados():
    M = [dict(_m("p", "x", 0, None, "origen_de_coordenadas", margen=0.0), convenio=True), dict(_m("p", "y", 0, None, "origen_de_coordenadas", margen=0.0), convenio=True),
         _m("p", "W", 30, "plano", "cota_escrita"), _m("p", "W", 30.02, "foto", "abatimiento"),
         dict(_m("p", "D", 12, "satelite", "escala_de_teselas"), epoca="hoy"), dict(_m("p", "D", 12.05, "foto_hoy", "objeto_de_escala"), epoca="hoy")]
    T = dict(formato=1, epoca="1970", piezas=[dict(id="p", nombre="P", forma="prisma")], medidas=M, reglas=[]); V = dibujables(T, resolver(T).informe())["vistas"]["planta"]["tramos"]
    por = {tuple(t["depende_de"]): t["trazo"] for t in V}
    assert por[("x",)] == "convenio" and por[("y",)] == "convenio"                     # los dos lados que pasan por el origen
    assert por[("x", "W")] == "continua" and por[("y", "D")] == "otra_epoca"           # el ancho, confirmado; el fondo, solo por fuentes de hoy
