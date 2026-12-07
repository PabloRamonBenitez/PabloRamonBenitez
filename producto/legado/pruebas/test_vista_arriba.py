"""Vistas desde arriba: escala de las teselas, ejes de un edificio girado y búsqueda de un círculo con una pista, en imágenes inventadas."""
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.vista_arriba import m_por_px, ejes_del_edificio, caja_en_sus_ejes, circulo_en_vista, a_metros


def test_escala_de_las_teselas_y_metros_entre_dos_puntos():
    assert abs(m_por_px(0, 0) - 156543.034) < 0.01 and abs(m_por_px(60, 19) - m_por_px(0, 19) / 2) < 1e-6
    e, n = a_metros(50.001, 30.001, 50.0, 30.0); assert abs(n - 111.3) < 0.3 and abs(e - 71.6) < 0.3


def test_ejes_y_caja_de_un_edificio_girado():
    t = math.radians(30); R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    rect = (np.array([[0, 0], [100, 0], [100, 20], [0, 20]]) @ R.T).tolist()
    assert abs(ejes_del_edificio(rect) - 30) < 0.5
    w, f, g = caja_en_sus_ejes(rect); assert abs(w - 100) < 0.1 and abs(f - 20) < 0.1


def _vista(radio_px, centro, sombra=True):
    im = np.full((600, 600, 3), 110, np.uint8)
    if sombra: cv2.circle(im, (centro[0] + 25, centro[1] + 30), radio_px, (30, 30, 30), -1)            # la sombra, corrida
    cv2.circle(im, centro, radio_px, (225, 225, 225), -1)
    return np.clip(im + np.random.default_rng(0).normal(0, 5, im.shape), 0, 255).astype(np.uint8)


def test_encuentra_el_circulo_con_una_pista_aproximada():
    mpx = 0.2; im = _vista(90, (300, 300), sombra=False)                                                # 18 m de radio, centrado en el punto
    r = circulo_en_vista(im, mpx, [300, 300], centro_m=[1.5, -1.0], radio_m=17.0)
    assert abs(r["radio_m"] - 18.0) < 0.3 and abs(r["centro_m"][0]) < 0.4 and abs(r["centro_m"][1]) < 0.4 and r["fiable"]


def test_con_la_sombra_pegada_dice_cuanto_contorno_ve_y_si_es_fiable():
    mpx = 0.2; r = circulo_en_vista(_vista(90, (300, 300)), mpx, [300, 300], centro_m=[0, 0], radio_m=18.0)
    assert r is not None and 0 < r["contorno_visto"] <= 1 and isinstance(r["fiable"], bool)
    if r["fiable"]: assert abs(r["radio_m"] - 18.0) < 0.6                                                # si se fía, tiene que acertar
