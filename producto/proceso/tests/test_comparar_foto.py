"""Comparar con una foto: la silueta del volumen con una cámara, y el giro alrededor de un centro que la hace coincidir (sintético)."""
import numpy as np
from proceso import camara as cm, comparar_foto as cf


def _caja(x0, y0, x1, y1, h):
    V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (0, h)], float)
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return V, F


def test_el_giro_que_hace_coincidir_la_silueta():
    W, H = 320, 480; par = (420.0, 0.0, -60.0, 30.0, 0.0, 26.0, 0.0)
    V1, F1 = _caja(4, -3, 14, 3, 12); V2, F2 = _caja(-6, 6, -2, 10, 5); V = np.r_[V1, V2]; F = np.r_[F1, F2 + len(V1)]   # dos piezas: asimétrico
    foto = cf.silueta(V, F, cm.camara(cm.girar(par, (0, 0), 37.0), W, H), W, H)                                         # «la foto»: la misma cámara girada 37°
    g, iou = cf.ajustar_giro(V, F, par, (0, 0), W, H, foto, paso=4.0)
    assert abs(g - 37.0) < 0.6 and iou > 0.6, (g, iou)
