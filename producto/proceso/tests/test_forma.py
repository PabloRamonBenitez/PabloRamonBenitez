"""El motor de forma, con una escena INVENTADA de la que se conoce la superficie: una esfera apoyada en un suelo, las dos con dibujo."""
import numpy as np, cv2, pytest
from proceso import forma

W, H, F = 480, 360, 520.0
K = np.array([[F, 0, W / 2], [0, F, H / 2], [0, 0, 1.0]])
_rng = np.random.default_rng(3)
def _textura(n=1024):
    t = sum(cv2.resize(_rng.random((n // s, n // s)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) / (i + 1) for i, s in enumerate((2, 6, 20, 64)))
    t = (t - t.min()) / (t.max() - t.min()); return (np.dstack([t, np.roll(t, 37, 0), np.roll(t, 91, 1)]) * 255).astype(np.uint8)
TS, TE = _textura(), _textura()

def camara(c, hacia=(0, 0, 0.7)):
    c = np.array(c, float); z = np.array(hacia, float) - c; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x)
    R = np.vstack([x, y, z]); return dict(K=K, dist=None, R=R, t=-R @ c)

def pintar(cam):
    """Lanza un rayo por cada píxel contra la esfera (radio 1, centro (0,0,1)) y el suelo (z=0)."""
    u, v = np.meshgrid(np.arange(W), np.arange(H)); d = np.dstack([(u - W / 2) / F, (v - H / 2) / F, np.ones_like(u, float)]).reshape(-1, 3) @ cam["R"]; o = -cam["R"].T @ cam["t"]
    ts = np.where(d[:, 2] < -1e-9, -o[2] / np.minimum(d[:, 2], -1e-9), np.inf); oc = o - np.array([0, 0, 1.0]); a = (d * d).sum(1); b = 2 * d @ oc; c = oc @ oc - 1; disc = b * b - 4 * a * c
    te = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf); esf = te < ts; t = np.minimum(ts, te); X = o + d * t[:, None]; n = len(TS)
    xs = np.where(esf, (np.arctan2(X[:, 1], X[:, 0]) / (2 * np.pi) + 0.5) * (n - 1), (X[:, 0] / 12 + 0.5) * (n - 1)); ys = np.where(esf, np.arccos(np.clip(X[:, 2] - 1, -1, 1)) / np.pi * (n - 1), (X[:, 1] / 12 + 0.5) * (n - 1))
    ok = np.isfinite(t) & (xs >= 0) & (xs < n - 1) & (ys >= 0) & (ys < n - 1); mx, my = xs.astype(np.float32).reshape(H, W), ys.astype(np.float32).reshape(H, W)
    img = np.where(esf.reshape(H, W, 1), cv2.remap(TE, mx, my, cv2.INTER_LINEAR), cv2.remap(TS, mx, my, cv2.INTER_LINEAR)); img[~ok.reshape(H, W)] = 0; return img

def cerca(P, r=3.0): return P[np.linalg.norm(P[:, :2], axis=1) < r]      # lejos el suelo se ve rasante y mide peor: se evalúa junto al objeto

def a_la_superficie(P):
    """Distancia de cada punto a la superficie verdadera (la más cercana de esfera y suelo)."""
    return np.minimum(np.abs(np.linalg.norm(P - np.array([0, 0, 1.0]), axis=1) - 1), np.abs(P[:, 2]))

def conocidos(n=400):
    a = _rng.random(n) * 2 * np.pi; r = 1.2 + _rng.random(n) * 2; s = _rng.normal(size=(n, 3)); s /= np.linalg.norm(s, axis=1, keepdims=True); s[:, 2] = np.abs(s[:, 2])
    return np.vstack([np.c_[r * np.cos(a), r * np.sin(a), np.zeros(n)], s + [0, 0, 1.0]])

def arco(n=7, paso=4.0, radio=6.0, alto=3.0):
    cams = [camara((radio * np.cos(np.radians(g)), radio * np.sin(np.radians(g)), alto)) for g in np.arange(n) * paso]; return cams, [pintar(c) for c in cams]

@pytest.fixture(scope="module")
def escena(): return arco()

def test_profundidad_de_un_par(escena):
    cams, imgs = escena; m = forma.profundidad(cams[0], cams[1], imgs[0], imgs[1], conocidos())
    assert m["validos"] > 0.5 and m["control"] < 0.01
    e = a_la_superficie(cerca(forma._al_mundo(m, m["ok"])[0])); assert np.median(e) < 0.02 and np.percentile(e, 90) < 0.08

def test_da_igual_el_orden_y_la_direccion(escena):
    cams, imgs = escena; m = forma.profundidad(cams[1], cams[0], imgs[1], imgs[0], conocidos()); X = cerca(forma._al_mundo(m, m["ok"])[0])
    assert m["validos"] > 0.5 and np.median(a_la_superficie(X)) < 0.02
    arriba = dict(cams[0], t=cams[0]["t"] + np.array([0, 0.45, 0])); ia = pintar(arriba)   # la misma cámara desplazada hacia arriba, sin girar
    for A, B, a, b in ((cams[0], arriba, imgs[0], ia), (arriba, cams[0], ia, imgs[0])):
        m = forma.profundidad(A, B, a, b, conocidos()); X = cerca(forma._al_mundo(m, m["ok"])[0]); assert m["validos"] > 0.4 and np.median(a_la_superficie(X)) < 0.02

def test_camaras_pegadas_no_miden(escena):
    cams, imgs = escena; c2 = camara((6.0, 0.01, 3.0)); assert forma.profundidad(cams[0], c2, imgs[0], pintar(c2), conocidos()) is None

def test_fusion_quita_lo_que_solo_ve_un_mapa(escena):
    cams, imgs = escena; P, C, O, r = forma.levantar(cams, imgs, conocidos())
    assert r["mapas_buenos"] == 6 and 0 < r["puntos"] < r["brutos"] and len(P) > 100000
    e = a_la_superficie(cerca(P)); assert np.median(e) < 0.015 and np.percentile(e, 95) < 0.06

def test_un_mapa_malo_se_aparta(escena):
    cams, imgs = escena; k = conocidos(); mapas = [forma.profundidad(cams[i], cams[i + 1], imgs[i], imgs[i + 1], k) for i in range(4)]
    malo = dict(mapas[0]); malo["z"] = malo["z"] * 1.2; malo["control"] = 0.2; P, C, O, r = forma.fusionar(mapas[1:] + [malo]); assert r["mapas_buenos"] == 3 and np.median(a_la_superficie(cerca(P))) < 0.015

def test_malla_sobre_la_superficie(escena):
    cams, imgs = escena; P, C, O, r = forma.levantar(cams, imgs, conocidos()); V, T, col = forma.malla(P, C, O, detalle=7)
    Vc = cerca(V, 2.5); e = a_la_superficie(Vc); assert len(T) > 2000 and np.median(e) < 0.02 and np.percentile(e, 90) < 0.08
    assert (np.linalg.norm(Vc - [0, 0, 1.0], axis=1) < 1.05).sum() > 200            # la esfera está en la malla, no solo el suelo

def test_un_par_que_avanza_no_se_usa(escena):
    cams, imgs = escena; delante = dict(cams[0], t=cams[0]["t"] + np.array([0.05, 0, -0.8])); assert forma.profundidad(cams[0], delante, imgs[0], pintar(delante), conocidos()) is None

def test_el_fondo_liso_no_da_puntos(escena):
    cams, imgs = escena; m = forma.profundidad(cams[0], cams[1], imgs[0], imgs[1], conocidos()); assert not m["ok"][:30].any()      # arriba de la imagen no hay más que fondo negro

# ---- unir con el tablero: de pie y en metros. La escena se gira y se cambia de tamaño; hay que recuperar las dos cosas.
def _girada(escena, k=0.37):
    cams, imgs = escena; P, C, O, r = forma.levantar(cams, imgs, conocidos()); G, _ = cv2.Rodrigues(np.array([0.9, -0.5, 0.3]))
    return P @ G.T * k, [dict(c, R=c["R"] @ G.T) for c in cams], k

def test_de_pie(escena):
    Q, cams, k = _girada(escena); P, info = forma.de_pie(Q, cams); G, _ = cv2.Rodrigues(np.array([0.9, -0.5, 0.3]))
    arriba = info["R"] @ G @ [0, 0, 1.0]; assert np.degrees(np.arccos(arriba[2])) < 1.0 and info["apoyo"] > 0.3
    assert abs(np.median(P[P[:, 2] < 0.1 * k, 2])) < 0.01 * k

def test_medir_y_escala(escena):
    Q, cams, k = _girada(escena); P, _ = forma.de_pie(Q, cams); m = forma.medir(P, minimo=0.15)
    assert abs(m["alto"] / k - 2.0) < 0.06                          # la esfera mide 2 de alto; de fondo solo se ve la cara de delante, así que se contrasta el largo
    r = forma.escala({"alto": (m["alto"], (9.8, 10.2)), "largo": (m["largo"], (9.0, 11.0))}); assert r["cuadran"] and abs(r["escala"] * k - 5.0) < 0.2
    r = forma.escala({"alto": (m["alto"], (9.8, 10.2)), "largo": (m["largo"], (14.0, 15.0))}); assert not r["cuadran"] and r["discrepan"] == ["largo"] and abs(r["escala"] * k - 5.0) < 0.2

def test_un_muro_no_es_el_suelo(escena):
    Q, cams, k = _girada(escena); P, _ = forma.de_pie(Q, cams); rng = np.random.default_rng(1)
    muro = np.c_[rng.random(400000) * 8 * k - 4 * k, np.full(400000, 3 * k), rng.random(400000) * 6 * k]; camsP = [dict(c, R=c["R"] @ _["R"].T) for c in cams]
    P2, info = forma.de_pie(np.vstack([P, muro]), camsP); assert info["R"][2, 2] > 0.999
