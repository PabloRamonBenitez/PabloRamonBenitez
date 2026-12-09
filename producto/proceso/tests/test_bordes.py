"""Leer bordes: recto o curvo, esquinas, trazos pintados encima de una captura, y un borde de la foto contra las aristas del volumen."""
import math
import numpy as np
from proceso import bordes as bd

rng = np.random.default_rng(7)


def test_recta_con_temblor_es_recta_y_un_arco_es_curva_hacia_su_lado():
    t = np.linspace(0, 1, 60)[:, None]
    recta = np.array([10, 20]) + t * np.array([90, 160]) + rng.normal(0, 0.8, (60, 2))
    assert [x["tipo"] for x in bd.tramos(recta)["tramos"]] == ["recta"]
    a = np.linspace(math.pi, 1.5 * math.pi, 80); arco = np.c_[100 + 150 * np.cos(a), 300 + 150 * np.sin(a)]   # de (−150, 0) a (0, −150): se sale hacia arriba-izquierda
    L = bd.tramos(arco); assert [x["tipo"] for x in L["tramos"]] == ["curva"] and L["tramos"][0]["flecha"] != 0


def test_una_punta_es_una_esquina():
    P = np.r_[np.c_[np.linspace(0, 100, 50), np.linspace(200, 0, 50)], np.c_[np.linspace(100, 200, 50), np.linspace(0, 200, 50)]]
    L = bd.tramos(P); assert len(L["esquinas"]) == 1 and [x["tipo"] for x in L["tramos"]] == ["recta", "recta"]
    assert abs(L["esquinas"][0]["punto"][0] - 100) < 8


def test_trazo_pintado_grueso_se_lee_por_su_centro():
    import cv2
    img = np.zeros((300, 300, 3), np.uint8); cv2.line(img, (40, 260), (200, 30), (40, 40, 255), 14)          # rojo, en BGR
    a = np.linspace(0.2, 1.3, 40); cv2.polylines(img, [np.c_[150 + 120 * np.cos(a), 150 + 120 * np.sin(a)].astype(np.int32)], False, (255, 160, 0), 12)   # azul
    T = bd.trazos_pintados(img)
    assert [x["tipo"] for x in bd.tramos(T["rojo"][0])["tramos"]] == ["recta"]
    assert [x["tipo"] for x in bd.tramos(T["azul"][0])["tramos"]] == ["curva"]


def test_recto_en_la_foto_contra_curvo_en_el_volumen():
    import cv2
    borde = np.zeros((300, 300), np.uint8); a = np.linspace(-0.5, 0.5, 60)
    cv2.polylines(borde, [np.c_[60 + 200 * np.cos(a) - 140, 150 + 200 * np.sin(a)].astype(np.int32)], False, 1, 1)    # arista curva del volumen
    trazo = np.c_[np.full(30, 118.0), np.linspace(60, 240, 30)]                                                 # borde recto de la foto, al lado
    r = bd.comparar_trazo(trazo, borde.astype(bool), buscar=20)
    assert any("RECTO" in d and "CURVO" in d for d in r["diferencias"]), r["diferencias"]
    recto = np.zeros((300, 300), np.uint8); cv2.line(recto, (122, 60), (122, 240), 1, 1)
    r2 = bd.comparar_trazo(trazo, recto.astype(bool), buscar=20)
    assert not any("CURVO" in d for d in r2["diferencias"]) and r2["desvio_medio"] <= 4.5
