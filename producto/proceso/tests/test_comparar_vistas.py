"""Comparar formas entre dos vistas desde arriba, con imágenes inventadas: una mancha baja que no se mueve, una alta que se desplaza,
y un trazado con un lado que solo existe en una de las vistas."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.comparar_vistas import emparejar_mancha, juicio_mancha, bordes, apoyo_tramos, desfase_suelo

ZM = [-20, -20, 20, 20]


def _cuadro(cx, cy, l=6): return [[cx - l, cy - l], [cx + l, cy - l], [cx + l, cy + l], [cx - l, cy + l]]


def test_mancha_que_no_se_mueve_es_planta_y_la_que_se_mueve_es_alta():
    otra = [dict(id="quieta", m=_cuadro(-8, -8)), dict(id="movida", m=_cuadro(8 + 4, 8 - 1))]
    p, i0, i1, d = emparejar_mancha(_cuadro(-8, -8), otra, ZM); assert p == "quieta" and juicio_mancha(i0, i1, d)[0] == "planta"
    p, i0, i1, d = emparejar_mancha(_cuadro(8, 8), otra, ZM)
    assert p == "movida" and abs(d[0] - 4) <= 0.5 and abs(d[1] + 1) <= 0.5 and juicio_mancha(i0, i1, d)[0] == "alto"
    assert juicio_mancha(0.1, 0.2, [0, 0])[0] == "distinta"


def test_un_tramo_solo_es_firme_si_hay_borde_en_su_direccion():
    a = np.full((200, 200, 3), 90, np.uint8); cv2.rectangle(a, (50, 50), (150, 150), (220, 220, 220), -1)
    b = np.full((200, 200, 3), 90, np.uint8); cv2.rectangle(b, (50, 50), (150, 100), (220, 220, 220), -1)      # en la otra vista falta la mitad de abajo
    px = [[50, 50], [150, 50], [150, 150], [50, 150]]
    A = apoyo_tramos(px, True, bordes(a, 0.2)); B = apoyo_tramos(px, True, bordes(b, 0.2))
    assert min(A) > 0.9 and B[0] > 0.9 and B[2] < 0.1 and 0.3 < B[1] < 0.7
    cruzado = apoyo_tramos([[100, 20], [100, 180]], False, bordes(a, 0.2))           # una línea que cruza los bordes en perpendicular no tiene apoyo
    assert cruzado[0] < 0.2


def test_desfase_del_suelo_por_anillos():
    f = lambda c, rs: dict(geom_px=dict(centro=c, anillos=rs))
    d = desfase_suelo([f([100, 100], [50, 80])], [f([103, 96], [50.5, 80]), f([300, 300], [50])], 0.2)
    assert d["anillos_comunes"] == 2 and d["vector_m"] == [0.6, 0.8]
