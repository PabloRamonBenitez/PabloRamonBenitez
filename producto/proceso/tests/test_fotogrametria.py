"""Poner una nube de puntos en metros con lo que el tablero sabe. Nube inventada: una caja de 30 × 12 × 9 m, girada, en otras unidades."""
import numpy as np
from proceso.fotogrametria import vertical_de_las_camaras, escalar_por_altura


def test_la_vertical_sale_de_las_camaras_y_la_escala_de_una_altura_conocida():
    rng = np.random.default_rng(0); P = rng.uniform([0, 0, 0], [30, 12, 9], (2000, 3)) / 4.0          # 1 unidad = 4 m
    a = 0.6; G = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); P = P @ G.T; arriba = G @ np.array([0, 0, 1.0])
    def cam(desvio):                                                   # cámara derecha (su «abajo» es −arriba), con un pequeño ladeo
        y = -(arriba + desvio); y /= np.linalg.norm(y); x = np.cross(y, [0.3, 0.2, 0.9]); x /= np.linalg.norm(x); return np.array([x, y, np.cross(x, y)])
    u, acuerdo = vertical_de_las_camaras([cam(rng.normal(0, 0.03, 3)) for _ in range(9)]); assert abs(u @ arriba) > 0.995 and acuerdo > 0.95
    E = escalar_por_altura(P, u, (8.8, 9.2)); assert E["m_por_unidad"][0] <= 4.0 * 1.03 and E["m_por_unidad"][1] >= 4.0 * 0.97
    assert abs(E["planta_m"][0] - 30) < 2.5 and abs(E["planta_m"][1] - 12) < 1.5                  # y la planta que sale sirve para contrastar
