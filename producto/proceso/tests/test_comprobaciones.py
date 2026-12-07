"""Comprobaciones: un volumen que devuelve sus alzados no da ningún fallo; si un trazo dice más de lo que da el volumen, falla y dice cuánto."""
import copy
from proceso import comprobaciones as cp


def _doc():
    return {"vistas": {"planta": {"tipo": "planta", "en_metros": True}, "frontal": {"tipo": "frontal", "en_metros": True}},
            "trazos": {"huella": {"vista": "planta", "puntos": [[0, 0], [10, 0], [10, 6], [0, 6]]},
                       "fachada": {"vista": "frontal", "puntos": [[0, 0], [10, 0], [10, 8], [0, 8]]}},
            "piezas": [{"id": "caja", "modo": "interseccion", "recortes": ["huella", "fachada"]}]}


def test_un_volumen_que_devuelve_sus_alzados_pasa_y_uno_que_no_dice_cuanto_falta():
    h, medido = cp.alzados_devueltos(_doc())
    assert not h and len(medido) == 2 and all(m["solape"] > 0.97 for m in medido)
    d = _doc(); d["piezas"][0]["contornos"] = ["torre"]                       # una foto dice que la caja sube a 9,5 m por la izquierda
    d["trazos"]["torre"] = {"vista": "frontal", "puntos": [[0, 0], [10, 0], [10, 8], [3, 8], [3, 9.5], [0, 9.5]]}
    h, _ = cp.alzados_devueltos(d)
    assert len(h) == 1 and h[0]["vista"] == "frontal" and 1.3 < h[0]["numero"] < 1.7, h


def test_barrido_entre_formas_distintas_avisa():
    d = {"piezas": [{"id": "vela", "modo": "barrido", "seccion": [{"en": 0, "trazo": "a"}, {"en": 5, "trazo": "b"}]}]}
    assert cp.barrido_entre_formas(d) and not cp.barrido_entre_formas({"piezas": [{"id": "x", "modo": "barrido", "seccion": "a"}]})
