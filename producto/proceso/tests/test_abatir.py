"""Abatir una cara con puntos conocidos y medir sobre ella, con un edificio inventado y una cámara de la que el programa no sabe nada.
Bloque de 60 × 14 × 8 m, conocido. Torre en el mismo plano de fachada: de x = 10 a 30 m, de 8 a 48 m de altura. Un portal de 4 × 3 m."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.abatir import abatir, a_plano, medir_en_cara, esquinas_de_cara, medidas_para_el_tablero
from proceso.tablero import resolver


def _camara(pos, mira, f=2600.0, c=(2000.0, 1500.0)):
    """Cámara de agujero. Devuelve una función: puntos 3D → píxeles."""
    pos, mira = np.array(pos, float), np.array(mira, float); z = mira - pos; z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.vstack([x, y, z])
    def p(P):
        q = (np.atleast_2d(P) - pos) @ R.T; return np.c_[f * q[:, 0] / q[:, 2] + c[0], f * q[:, 1] / q[:, 2] + c[1]]
    return p


def _fachada(h, v): return [h, 0.0, v]                      # el plano de fachada es y = 0: (a lo ancho, altura)
CAM = _camara([95.0, -70.0, 9.0], [25.0, 0.0, 18.0])       # en escorzo, desde la derecha y algo alta
REF_M = [[0, 0], [60, 0], [60, 8], [0, 8]]


def _px(pts, ruido=0.0, semilla=1):
    q = CAM(np.array([_fachada(*p) for p in pts])); return q + np.random.default_rng(semilla).normal(0, ruido, q.shape)


def test_abatir_devuelve_la_verdadera_magnitud_sin_saber_nada_de_la_camara():
    H, err = abatir(_px(REF_M), REF_M); assert err < 1e-4
    portal = a_plano(H, _px([[40, 0], [44, 0], [44, 3], [40, 3]]))
    assert np.abs(portal - np.array([[40, 0], [44, 0], [44, 3], [40, 3]])).max() < 1e-4          # el portal, en metros
    torre = a_plano(H, _px([[10, 20], [30, 20], [20, 48]])); assert abs(torre[1, 0] - torre[0, 0] - 20) < 1e-4 and abs(torre[2, 1] - 48) < 1e-4


def test_el_margen_cubre_el_error_de_senalar_y_crece_al_alejarse_de_la_referencia():
    R = medir_en_cara(_px(REF_M, 1.0), REF_M, _px([[42, 1.5], [20, 48]], 1.0, semilla=2), ruido_px=1.0)
    (lo_p, lo_t), (hi_p, hi_t) = np.array(R["min"]), np.array(R["max"])
    assert lo_p[0] <= 42 <= hi_p[0] and lo_t[1] <= 48 <= hi_t[1]                                  # la verdad cae dentro del margen
    assert (hi_t[1] - lo_t[1]) > 3 * (hi_p[1] - lo_p[1])                                          # 40 m por encima de una referencia de 8 m: mucho más margen


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def test_lo_abatido_entra_en_el_tablero_y_cierra_con_otra_fuente():
    M = []
    for var, val in dict(x=0, W=60, z=0, zt=8).items(): M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val, "satelite", "escala_de_teselas")]
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], medidas=M, reglas=[])
    E = resolver(T).informe(); assert esquinas_de_cara(E["variables"], "torre", "frente") is None                # la torre aún no sirve de referencia
    marcas = [dict(pieza="torre", que="izquierda", px=_px([[10, 20]])[0].tolist()), dict(pieza="torre", que="derecha", px=_px([[30, 20]])[0].tolist()),
              dict(pieza="torre", que="arriba", px=_px([[20, 48]])[0].tolist()), dict(pieza="torre", que="abajo", px=_px([[20, 8]])[0].tolist())]
    nuevas, nota = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), marcas)
    v = {m["variable"]: m for m in nuevas}; assert set(v) == {"x", "W", "z", "zt"}
    assert v["x"]["min"] <= 10 <= v["x"]["max"] and v["W"]["min"] <= 20 <= v["W"]["max"] and v["zt"]["min"] <= 48 <= v["zt"]["max"]
    assert all(m["mecanismo"] == "abatimiento@foto_7:bloque.frente" for m in nuevas)
    T["medidas"] += nuevas; t = resolver(T); assert t.vars[("torre", "W")]["estado"] == "acotada" and t.vars[("torre", "H")]["estado"] == "acotada"   # H sale en cascada
    T["medidas"].append(_m("torre", "W", 20.0, "planta_antigua", "cota_escrita")); assert resolver(T).vars[("torre", "W")]["estado"] == "cerrada"
