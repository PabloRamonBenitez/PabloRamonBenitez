"""La cámara por circunferencias del suelo: con una cámara conocida se genera una vista sintética (sin ningún edificio real) y se recupera."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.camara import camara, proyectar, situar_por_circunferencias, girar, al_plano, altura_desde_pixeles

W, H = 540, 960
VERDAD = (620.0, 10.0, -55.0, 38.0, 12.0, 34.0, 1.0)          # f, x, y, z, guiñada, cabeceo, alabeo: un dron alto y lejos


def _anillo(P, r, z=0.0, ruido=0.6, rng=np.random.default_rng(3)):
    t = np.linspace(-0.6 * math.pi, 0.4 * math.pi, 160); q, d = proyectar(P, np.c_[r * np.cos(t), r * np.sin(t), np.full_like(t, z)])
    q = q[d > 0]; q = q[(q[:, 0] > 0) & (q[:, 0] < W) & (q[:, 1] > 0) & (q[:, 1] < H)]; return q + rng.normal(0, ruido, q.shape)


def test_dos_anillos_dan_la_camara_salvo_el_giro_y_se_mide_una_altura():
    P = camara(VERDAD, W, H)
    par, rms = situar_por_circunferencias([(23.5, 0.0, _anillo(P, 23.5)), (21.0, 0.0, _anillo(P, 21.0))], (0.0, 0.0), W, H)
    assert rms < 1.5 and abs(par[0] - 620) < 60, (par, rms)
    # el giro alrededor del centro no lo fijan los anillos: se busca el que lleva un punto del edificio a su sitio
    X = np.array([[6.0, 4.0, 0.0]]); (u0,), _ = proyectar(P, X)
    err = lambda g: np.linalg.norm(proyectar(camara(girar(par, (0, 0), g), W, H), X)[0][0] - u0)
    g = min(np.arange(-180, 180, 0.5), key=err); Q = camara(girar(par, (0, 0), g), W, H)
    (pie, arriba), _ = proyectar(P, [[3.0, -2.0, 0.0], [3.0, -2.0, 18.5]])
    h, base, e = altura_desde_pixeles(Q, pie, arriba)
    assert abs(h - 18.5) < 1.0 and e < 1.0, (h, base, e)


def test_abatir_con_camara_devuelve_el_punto_del_plano():
    P = camara(VERDAD, W, H); punto, normal = np.array([0.0, 7.4, 0.0]), np.array([0.0, 1.0, -0.28])   # un plano inclinado (un arco)
    X = np.array([[4.0, 7.4 + 0.28 * 9.0, 9.0], [-3.0, 7.4 + 0.28 * 15.0, 15.0]]); u, _ = proyectar(P, X)
    assert np.allclose(al_plano(P, u, punto, normal), X, atol=1e-6)
