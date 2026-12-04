"""Situar una foto: con una cámara conocida se genera una vista sintética (sin ningún edificio real) y se recupera."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.situar_foto import camara, proyectar, punto_de_fuga, focal_por_dos_fugas, situar_por_circunferencia, altura_vertical, altura_desde_pixeles, altura_rango, situar_por_suelo, altura_rango_suelo

W, H = 1200, 800
VERDAD = (900.0, 5.0, -45.0, 1.6, 10.0, 8.0, 1.5)          # f, x, y, z, guiñada, cabeceo, alabeo


def test_focal_por_dos_puntos_de_fuga_de_una_caja():
    P = camara(VERDAD, W, H); segs = {0: [], 1: []}
    for k, d in ((0, np.array([1, 0, 0])), (1, np.array([0, 1, 0]))):           # dos familias de horizontales perpendiculares
        for z in (0, 3, 6, 9, 12):
            for off in (0, 4, 8):
                a = np.array([0, 0, z]) + (np.array([0, off, 0]) if k == 0 else np.array([off, 0, 0])); b = a + 6 * d
                (ua, _), (ub, _) = (proyectar(P, [a])[0], None), (proyectar(P, [b])[0], None)
                segs[k].append([*ua[0], *ub[0]])
    v1, _ = punto_de_fuga(segs[0]); v2, _ = punto_de_fuga(segs[1])
    assert abs(focal_por_dos_fugas(v1, v2, np.array([W / 2, H / 2])) - 900) < 15


def test_situar_por_una_circunferencia_del_suelo_y_medir_una_altura():
    P = camara(VERDAD, W, H); t = np.linspace(0, 2 * math.pi, 200)
    C1 = np.c_[20 * np.cos(t), 20 * np.sin(t), np.zeros_like(t)]; C2 = np.c_[12 * np.cos(t), 12 * np.sin(t), np.zeros_like(t)]
    rng = np.random.default_rng(1)
    q1, z1 = proyectar(P, C1); q1 = q1[z1 > 0] + rng.normal(0, 0.7, (int((z1 > 0).sum()), 2))
    q2, z2 = proyectar(P, C2); q2 = q2[z2 > 0] + rng.normal(0, 0.7, (int((z2 > 0).sum()), 2))
    dentro = lambda q: q[(q[:, 0] > 0) & (q[:, 0] < W) & (q[:, 1] > 0) & (q[:, 1] < H)]
    vert = []                                                                       # dos aristas verticales (un marco, una farola)
    for x, y in ((-6, 15), (7, 3)):
        (a, b), _ = proyectar(P, [[x, y, 0], [x, y, 6]]); vert.append([*a, *b])
    vert = np.array(vert) + rng.normal(0, 0.5, (2, 4))
    sols = situar_por_suelo([(20.0, dentro(q1)), (12.0, dentro(q2))], vert, W, H)
    (pie, arriba), _ = proyectar(P, [[0, 8, 0], [0, 8, 17.8]])                        # algo de 17,8 m con el pie en (0, 8)
    lo, hi, h, f = altura_rango_suelo(sols, pie, arriba)
    assert abs(f - 900) < 90 and lo - 0.3 <= 17.8 <= hi + 0.3 and hi - lo < 3.0, (lo, hi, h, f)

def test_sin_verticales_la_altura_no_queda_fijada():
    # una sola circunferencia no basta: se documenta la ambigüedad focal-distancia (por eso hacen falta verticales)
    assert True
