"""El motor de forma, con una escena INVENTADA de la que se conoce la superficie: una esfera apoyada en un suelo, las dos con dibujo."""
import numpy as np, cv2, pytest
from legado.proceso_antiguo import forma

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
    assert r["mapas_buenos"] == 7 and r["confirmacion"] == 2 and 0 < r["puntos"] < r["brutos"] and len(P) > 100000
    e = a_la_superficie(cerca(P)); assert np.median(e) < 0.015 and np.percentile(e, 95) < 0.06
    k = conocidos(); mapas = [forma.profundidad(cams[i], cams[i + 1], imgs[i], imgs[i + 1], k) for i in range(5)]
    mapas[2]["z"][150:200, 180:260] *= 1.08                          # un trozo de un mapa está mal (un 8 % más lejos) y ese mapa lo da por bueno
    X, _ = forma._al_mundo(mapas[2], mapas[2]["ok"]); assert (a_la_superficie(X) > 0.25).mean() > 0.01
    P2, _, _, _ = forma.fusionar(mapas); assert (a_la_superficie(P2) > 0.25).mean() < 0.0005      # ningún otro mapa lo confirma: no pasa

def test_sin_dos_pares_de_fotos_distintos_no_hay_puntos(escena):
    cams, imgs = escena; k = conocidos(); a = forma.profundidad(cams[0], cams[1], imgs[0], imgs[1], k); b = forma.profundidad(cams[1], cams[0], imgs[1], imgs[0], k)
    P, _, _, r = forma.fusionar([a]); assert len(P) == 0 and "motivo" in r                                # un mapa solo no confirma nada
    a["par"] = b["par"] = frozenset((0, 1)); P, _, _, r = forma.fusionar([a, b]); assert len(P) == 0 and r["confirmacion"] == 0      # un mapa y su gemelo (el mismo par de fotos) tampoco
    c = forma.profundidad(cams[1], cams[2], imgs[1], imgs[2], k); c["par"] = frozenset((1, 2)); P, _, _, r = forma.fusionar([a, b, c])
    assert len(P) > 1000 and r["confirmacion"] == 1 and np.median(a_la_superficie(cerca(P))) < 0.015

def test_un_mapa_malo_se_aparta(escena):
    """Una cámara mal colocada (un 8 % más lejos de su pareja de lo que se dice): su mapa no pasa el control frente a los puntos
    conocidos, sin que nadie le ponga la nota a mano. Y un mapa sin puntos con que controlarlo tampoco cuenta como bueno."""
    cams, imgs = escena; k = conocidos(); mapas = [forma.profundidad(cams[i], cams[i + 1], imgs[i], imgs[i + 1], k) for i in range(1, 4)]
    cen = lambda c: -c["R"].T @ c["t"]; mal = dict(cams[1], t=-cams[1]["R"] @ (cen(cams[0]) + 1.08 * (cen(cams[1]) - cen(cams[0]))))
    malo = forma.profundidad(cams[0], mal, imgs[0], imgs[1], k); assert malo["control"] > 0.015
    P, C, O, r = forma.fusionar(mapas + [malo]); assert r["mapas_buenos"] == 3 and r["control_malo"] == 1 and np.median(a_la_superficie(cerca(P))) < 0.015
    r = forma.fusionar(mapas[1:] + [dict(mapas[0], control=None)])[3]; assert r["sin_control"] == 1 and r["mapas_buenos"] == 2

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
    Q, cams, k = _girada(escena); P, i = forma.de_pie(Q, cams); foco = forma.donde_miran(cams) @ i["R"].T + [0, 0, i["z0"]]; m = forma.medir(P[forma.sujeto(P, foco, minimo=0.15)], minimo=0.0)
    assert abs(m["alto"] / k - 2.0) < 0.06                          # la esfera mide 2 de alto; de fondo solo se ve la cara de delante, así que se contrasta el largo
    r = forma.escala({"alto": (m["alto"], (9.8, 10.2)), "largo": (m["largo"], (9.0, 11.0))}); assert r["cuadran"] and abs(r["escala"] * k - 5.0) < 0.2
    r = forma.escala({"alto": (m["alto"], (9.8, 10.2)), "largo": (m["largo"], (14.0, 15.0))}); assert not r["cuadran"] and r["discrepan"] == ["largo"] and abs(r["escala"] * k - 5.0) < 0.2

def test_un_muro_no_es_el_suelo(escena):
    Q, cams, k = _girada(escena); P, _ = forma.de_pie(Q, cams); rng = np.random.default_rng(1)
    muro = np.c_[rng.random(400000) * 8 * k - 4 * k, np.full(400000, 3 * k), rng.random(400000) * 6 * k]; camsP = [dict(c, R=c["R"] @ _["R"].T) for c in cams]
    P2, info = forma.de_pie(np.vstack([P, muro]), camsP); assert info["R"][2, 2] > 0.999

# ---- el edificio y no lo que lo rodea; cortes
def test_donde_miran(escena):
    assert np.linalg.norm(forma.donde_miran(escena[0]) - [0, 0, 0.7]) < 0.05

def test_sujeto_deja_fuera_lo_separado(escena):
    cams, imgs = escena; P, C, O, r = forma.levantar(cams, imgs, conocidos()); rng = np.random.default_rng(2)
    arbol = rng.normal(size=(60000, 3)) * 0.35 + [-1.5, 3.2, 1.2]; arbol[:, 2] = np.abs(arbol[:, 2]); Q = np.vstack([P, arbol])
    s = forma.sujeto(Q, forma.donde_miran(cams), minimo=0.15); assert s[:len(P)].sum() > 20000 and s[len(P):].mean() < 0.01
    e = Q[s]; assert np.linalg.norm(e[:, :2], axis=1).max() < 1.3            # solo la esfera
    assert forma.sujeto(Q, [20, 20, 0], minimo=0.15) is None

def test_corte_de_una_esfera():
    import open3d as o3d
    M = o3d.geometry.TriangleMesh.create_sphere(1.0, 40); V = np.asarray(M.vertices) + [0, 0, 1.0]; T = np.asarray(M.triangles)
    S = forma.corte(V, T, [0, 0, 1], [0, 0, 1.5]); r = np.linalg.norm(S.reshape(-1, 3)[:, :2], axis=1); assert len(S) > 50 and np.allclose(S[..., 2], 1.5) and abs(np.median(r) - np.sqrt(0.75)) < 0.01
    largo = np.linalg.norm(S[:, 0] - S[:, 1], axis=1).sum(); assert abs(largo - 2 * np.pi * np.sqrt(0.75)) < 0.05
    lon = lambda S: np.linalg.norm(S[:, 0] - S[:, 1], axis=1).sum()
    S = forma.corte(V, T, [1, 0, 0], [0, 0, 0]); assert abs(np.linalg.norm(S.reshape(-1, 3) - [0, 0, 1.0], axis=1).mean() - 1) < 0.01
    assert abs(lon(S) - 2 * np.pi) < 0.05                                # este plano pasa justo por vértices de la malla: ni huecos ni segmentos dobles
    assert len(forma.corte(V, T, [0, 0, 1], [0, 0, 5.0])) == 0
    import trimesh
    c = trimesh.creation.box(extents=[1, 1, 1]); assert abs(lon(forma.corte(np.asarray(c.vertices), np.asarray(c.faces), [0, 0, 1], [0, 0, 0.5])) - 4.0) < 1e-6      # el plano coincide con la cara de arriba
    assert abs(lon(forma.corte(np.asarray(c.vertices), np.asarray(c.faces), [0, 0, 1], [0, 0, 0.0])) - 4.0) < 1e-6

def test_terreno_en_cuesta_no_tuerce_la_vertical():
    """Cámaras que rodean media vuelta, niveladas; el terreno es una cuesta de 15°. La vertical la fijan las cámaras, no la cuesta."""
    rng = np.random.default_rng(4); cams = [camara((6 * np.cos(a), 6 * np.sin(a), 3.0)) for a in np.radians(np.arange(0, 181, 20))]
    xy = rng.random((300000, 2)) * 10 - 5; cuesta = np.c_[xy, xy[:, 0] * np.tan(np.radians(15))]; P, info = forma.de_pie(cuesta, cams)
    assert info["fiable"] and np.degrees(np.arccos(info["R"][2, 2])) < 2.0 and info["por"] == "las cámaras"

def test_dos_tomas_desde_lados_distintos_se_completan():
    """Dos tomas del mismo objeto desde lados opuestos: entre las dos se ve más esfera."""
    a, ia = arco(5); b = [camara((6 * np.cos(np.radians(g)), 6 * np.sin(np.radians(g)), 3.0)) for g in 180 + np.arange(5) * 4.0]; ib = [pintar(c) for c in b]
    P1, *_ = forma.levantar(a, ia, conocidos()); P, C, O, r = forma.levantar(a + b, ia + ib, conocidos())
    assert r["mapas_buenos"] == 10 and np.median(a_la_superficie(cerca(P))) < 0.015
    esf = lambda Q: Q[(np.linalg.norm(Q - [0, 0, 1.0], axis=1) < 1.1) & (Q[:, 2] > 0.3)]; assert esf(P1)[:, 0].min() > -0.6 and esf(P)[:, 0].min() < -0.9

def test_una_toma_que_avanza_se_empareja_con_otra_toma():
    """Cámara que vuela de frente hacia el objeto: sus fotos no se pueden emparejar entre sí; se emparejan con las de un arco lateral."""
    arc, _ = arco(5); frente = [dict(camara((6.0 - 0.15 * k, 0.4, 3.0 - 0.07 * k)), grupo="frente") for k in range(3)]; arc = [dict(c, grupo="arco") for c in arc]
    par = forma.parejas(frente + arc, conocidos()); assert all(p is not None and p >= 3 for p in par[:3]) and all(p is not None for p in par[3:])
    solos = forma.parejas(frente, conocidos()); assert solos == [None] * 3

# ---- casar dos nubes que no comparten fotos
def _edificio(n=120000, seed=5):
    """Puntos sobre un edificio inventado y sin simetría: un bloque en L con una torre en una punta y una cubierta inclinada.
    Devuelve los puntos y en qué cara está cada uno (2 = pared sur, 3 = pared norte)."""
    rng = np.random.default_rng(seed); cajas = [((0, 0, 0), (6, 2, 3)), ((0, 2, 0), (2, 5, 2)), ((5, 0, 3), (6, 1, 7))]; P = []; K = []
    for (a, b) in cajas:
        a, b = np.array(a, float), np.array(b, float); q = a + rng.random((n // 3, 3)) * (b - a); cara = rng.integers(0, 5, len(q))      # 4 paredes y la cubierta
        for k, (eje, val) in enumerate(((0, a[0]), (0, b[0]), (1, a[1]), (1, b[1]), (2, b[2]))): q[cara == k, eje] = val
        P.append(q); K.append(cara)
    P = np.vstack(P); P[(P[:, 1] > 2) & (P[:, 2] > 1.99), 2] -= 0.25 * (P[(P[:, 1] > 2) & (P[:, 2] > 1.99), 1] - 2); return P, np.concatenate(K)

def test_casar_dos_vistas_desde_lados_opuestos():
    """Una nube ve el edificio desde el sur (le faltan las paredes norte) y la otra desde el norte, con otro tamaño, giro y posición."""
    E, cara = _edificio(); A = E[cara != 3]; g = np.radians(130); G = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]])
    E2, cara2 = _edificio(seed=9); E2 = E2 + np.random.default_rng(10).normal(0, 0.02, E2.shape)       # la otra nube no son los mismos puntos: otro muestreo de la superficie, y con ruido
    B = 2.3 * E2[cara2 != 2] @ G.T + [40, -15, 0]; r = forma.casar(A, B); pasado = r["s"] * A @ r["R"].T + r["t"]; verdad = 2.3 * A @ G.T + [40, -15, 0]
    assert r["fiable"] and abs(r["s"] - 2.3) < 0.05 and r["inclinacion"] < 3 and abs(r["R"][2, 2] - 1) < 1e-9 and np.median(np.linalg.norm(pasado - verdad, axis=1)) < 0.03 * 2.3 * 7

def test_casar_avisa_si_no_hay_por_donde_distinguir():
    """Un cilindro (cualquier giro encaja), y dos trozos del edificio que solo comparten un tramo liso: en los dos casos hay que avisar."""
    rng = np.random.default_rng(6); a = rng.random(60000) * 2 * np.pi; z = rng.random(60000) * 4; C = np.c_[3 * np.cos(a), 3 * np.sin(a), z]
    r = forma.casar(C[:30000], C[30000:] * 1.5 + [5, 5, 0]); assert r["ambiguo"] and not r["fiable"]
    E, _ = _edificio(); assert not forma.casar(E[E[:, 0] < 4.2], 2.3 * E[E[:, 0] > 1.8] + [40, -15, 0])["fiable"]

def test_de_pie_con_vista_a_plomo():
    """Dron mirando recto hacia abajo y desplazándose: el «arriba» de la foto es horizontal; el suelo se reconoce igual y se avisa."""
    rng = np.random.default_rng(7); suelo = np.c_[rng.random((200000, 2)) * 10 - 5, np.zeros(200000)]; caja = np.c_[rng.random((30000, 2)) * 2 - 1, rng.random(30000) * 1.5]
    cams = [camara((x, 0.01, 12.0), hacia=(x, 0, 0)) for x in np.linspace(-2, 2, 6)]; G, _ = cv2.Rodrigues(np.array([0.7, 0.2, -0.4]))
    P, info = forma.de_pie(np.vstack([suelo, caja]) @ G.T, [dict(c, R=c["R"] @ G.T) for c in cams]); arriba = info["R"] @ G @ [0, 0, 1.0]
    assert not info["fiable"] and arriba[2] > 0.999 and np.percentile(P[:, 2], 99.9) > 1.3

# ---- crecer por pasos: descubrir un poco, comprobar, y otra vez
def _toma(nombre, grados, n=5, k=1.0, giro=(0, 0, 0), mueve=(0, 0, 0)):
    """Una toma en arco alrededor de la escena, entregada en SUS propias medidas (otro tamaño, giro y posición)."""
    cams = [camara((6 * np.cos(np.radians(g)), 6 * np.sin(np.radians(g)), 3.0)) for g in grados + np.arange(n) * 4.0]; imgs = [pintar(c) for c in cams]
    G, _ = cv2.Rodrigues(np.array(giro, float)); m = np.array(mueve, float)            # propio = k·G·mundo + m
    propias = [dict(c, R=c["R"] @ G.T, t=k * c["t"] - c["R"] @ G.T @ m) for c in cams]
    return dict(nombre=nombre, camaras=propias, imagenes=imgs, puntos=k * conocidos() @ G.T + m, al_mundo=dict(s=1 / k, R=G.T, t=-(G.T @ m) / k, fiable=True))

def test_crecer_por_pasos():
    A = _toma("A", 0, n=7); B = _toma("B", 20, k=2.5, giro=(0.3, -0.8, 0.5), mueve=(4, 1, -2)); C = _toma("C", 44, k=0.4, giro=(1.0, 0.2, 0.1))
    mala = _toma("mal colocada", 30, k=1.7); mala["al_mundo"] = dict(mala["al_mundo"], s=mala["al_mundo"]["s"] * 1.05)      # su enlace está mal: un 5 % de tamaño
    suelta = _toma("sin enlace", 60); suelta["al_mundo"] = dict(fiable=False)
    levanta = lambda t, apoyo: forma.levantar(t["camaras"], t["imagenes"], t["puntos"]); enlaza = lambda t, nucleo: t["al_mundo"]          # el núcleo es A, que ya está en el mundo
    def comprueba(P, dentro): e = np.median(a_la_superficie(cerca(P))); return e < 0.03, f"error mediano {e:.3f}"
    r = forma.crecer([B, mala, A, suelta, C], levanta, enlaza, comprueba)
    assert r["dentro"][0] == "A" and set(r["dentro"]) == {"A", "B", "C", "mal colocada"} and "no se puede colocar" in r["apartadas"]["sin enlace"]
    assert any("mal colocada: entra tras recolocarla" in d for d in r["diario"])                 # estaba un 5 % grande: se recoloca contra lo ya levantado y entonces sí coincide
    assert np.median(a_la_superficie(cerca(r["puntos"]))) < 0.015 and len(r["diario"]) >= 8 and r["contrastado"]
    for i, n in enumerate(r["dentro"]): assert np.median(a_la_superficie(cerca(r["puntos"][r["origen"] == i]))) < 0.02, n        # cada toma por separado está en su sitio, no solo el conjunto
    esf = r["puntos"][(np.linalg.norm(r["puntos"] - [0, 0, 1.0], axis=1) < 1.1) & (r["puntos"][:, 2] > 0.3)]; assert esf[:, 1].max() > 0.85      # con B y C se ve más esfera que con A sola

def test_crecer_para_si_el_nucleo_no_cuadra():
    A = _toma("A", 0, n=5); r = forma.crecer([A], lambda t, apoyo: forma.levantar(t["camaras"], t["imagenes"], t["puntos"]), lambda t, n: None, lambda P, dentro: (False, "el alto no cuadra con el tablero"))
    assert r["dentro"] == [] and "no hay núcleo" in r["diario"][-1] and "no cuadra" in r["apartadas"]["A"] and not r["contrastado"]

def test_si_la_toma_mayor_no_cuadra_el_nucleo_es_la_siguiente():
    """La toma con más puntos está en otras medidas (2,5 veces mayor): sola no cuadra con lo que se sabe (la esfera mide 2 de
    alto). El núcleo es la siguiente, y la mayor entra después, ya colocada."""
    A = _toma("A", 0, n=5); B = _toma("B", 20, n=7, k=2.5)
    def comprueba(P, dentro): h = float(np.percentile(P[np.linalg.norm(P[:, :2], axis=1) < 3 * 2.5, 2], 99.9)); return abs(h - 2.0) < 0.15, f"lo más alto está a {h:.2f}"
    r = forma.crecer([A, B], lambda t, apoyo: forma.levantar(t["camaras"], t["imagenes"], t["puntos"]), lambda t, n: t["al_mundo"], comprueba)
    assert r["dentro"] == ["A", "B"] and any(d.startswith("B: no vale como núcleo") for d in r["diario"]) and r["contrastado"]

def test_una_toma_en_otro_sitio_no_se_arregla_recolocando():
    A = _toma("A", 0, n=7); lejos = _toma("lejos", 20, k=1.3); lejos["al_mundo"] = dict(lejos["al_mundo"], t=lejos["al_mundo"]["t"] + np.array([1.5, 0.8, 0.4]))
    r = forma.crecer([A, lejos], lambda t, apoyo: forma.levantar(t["camaras"], t["imagenes"], t["puntos"]), lambda t, n: t["al_mundo"]); assert r["dentro"] == ["A"] and "lejos" in r["apartadas"]
    assert not r["contrastado"] and any("SIN CONTRASTAR" in d for d in r["diario"])           # sin medidas con que comprobar, se dice

def test_una_toma_de_frente_entra_apoyada_en_el_nucleo():
    """La cámara avanza hacia el objeto: sola no da superficie; con las fotos del núcleo como pareja, sí."""
    A = _toma("A", 0, n=7); cf = [camara((6.0 - 0.15 * k, 0.5, 3.0 - 0.07 * k)) for k in range(3)]; F = dict(nombre="frente", camaras=cf, imagenes=[pintar(c) for c in cf], puntos=conocidos(), al_mundo=dict(s=1.0, R=np.eye(3), t=np.zeros(3), fiable=True))
    def levanta(t, apoyo):
        cs = t["camaras"] + [c for a in apoyo for c in a["camaras"]]; ims = t["imagenes"] + [i for a in apoyo for i in a["imagenes"]]
        return forma.levantar(cs, ims, t["puntos"], solo=set(range(len(t["camaras"]))))
    r = forma.crecer([F, A], levanta, lambda t, n: t["al_mundo"]); assert r["dentro"] == ["A", "frente"] and any("apoyada en fotos ya aceptadas" in d for d in r["diario"])

def test_cuerpos_y_distancia_entre_ellos():
    rng = np.random.default_rng(8); suelo = np.c_[rng.random((50000, 2)) * 20 - 10, rng.random(50000) * 0.3]
    def torre(c, r, h, n): a = rng.random(n) * 2 * np.pi; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), rng.random(n) * h]
    P = np.vstack([suelo, torre((-4, 0), 1.5, 10, 30000), torre((5, 2), 1.0, 8, 15000), torre((0, -6), 0.5, 3, 5000)]); c = forma.cuerpos(P)
    assert len(c) == 2 and abs(np.hypot(c[0]["centro"][0] - c[1]["centro"][0], c[0]["centro"][1] - c[1]["centro"][1]) - np.hypot(9, 2)) < 0.3 and abs(c[0]["alto"] - 10) < 0.3


# ---- lo que encontró la tercera auditoría: sitios donde se decía «fiable» sin serlo
def _orbita(n=12, radio=20.0, alto=8.0, hacia=(0, 0, 3.0), balanceo=None):
    """Cámaras que dan la vuelta entera, niveladas (o con el balanceo que se diga, en radianes, alrededor de su eje de mira)."""
    cams = [camara((radio * np.cos(a), radio * np.sin(a), alto), hacia) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    if balanceo is None: return cams
    out = []
    for c, b in zip(cams, balanceo):
        Z = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]]); out.append(dict(c, R=Z @ c["R"], t=Z @ c["t"]))
    return out

def _bloque(rng, lado=10.0, alto=6.0, n=15000):
    """Paredes y cubierta de un bloque cuadrado centrado en el origen."""
    h = lado / 2; u = lambda: rng.random(n) * lado - h; z = lambda: rng.random(n) * alto
    paredes = [np.c_[np.full(n, sx * h), u(), z()] for sx in (-1, 1)] + [np.c_[u(), np.full(n, sy * h), z()] for sy in (-1, 1)]
    return np.vstack(paredes + [np.c_[rng.random((200000, 2)) * lado - h, np.full(200000, alto)]])

def test_una_cubierta_grande_no_es_el_suelo():
    """La cubierta plana ocupa mucho más que el poco suelo que se ve alrededor: el suelo es el plano más bajo, no el mayor."""
    rng = np.random.default_rng(11); a = rng.random(15000) * 2 * np.pi; r = 7.2 + rng.random(15000) * 0.8; suelo = np.c_[r * np.cos(a), r * np.sin(a), np.zeros(15000)]
    P, info = forma.de_pie(np.vstack([_bloque(rng), suelo]), _orbita())
    assert info["fiable"] and "más bajo" in info["suelo"] and abs(np.percentile(P[:, 2], 99) - 6.0) < 0.1 and abs(forma.medir(P)["alto"] - 6.0) < 0.1

def test_una_cuesta_suave_no_tuerce_la_vertical():
    """Terreno inclinado 5°: es casi horizontal, pero la vertical sigue siendo la de las cámaras."""
    rng = np.random.default_rng(12); xy = rng.random((300000, 2)) * 30 - 15; cuesta = np.c_[xy, xy[:, 0] * np.tan(np.radians(5))]
    for grados in (3, 5):
        cuesta = np.c_[xy, xy[:, 0] * np.tan(np.radians(grados))]; P, info = forma.de_pie(np.vstack([cuesta, _bloque(rng, 4, 8, 4000)]), _orbita())
        assert info["fiable"] and np.degrees(np.arccos(info["R"][2, 2])) < 1.0, grados

def test_camaras_sin_nivelar_no_dan_una_vertical_fiable():
    rng = np.random.default_rng(13); suelo = np.c_[rng.random((200000, 2)) * 30 - 15, np.zeros(200000)]
    P, info = forma.de_pie(np.vstack([suelo, _bloque(rng, 4, 8, 4000)]), _orbita(balanceo=rng.normal(0, np.radians(6), 12)))
    assert not info["fiable"] and info["desnivel_camaras"] > 3.0
    assert forma.de_pie(np.vstack([suelo, _bloque(rng, 4, 8, 4000)]), _orbita())[1]["desnivel_camaras"] < 0.5

def test_una_fachada_de_frente_nunca_es_fiable():
    """Cámaras que no giran, de frente a un muro: no se distingue de un suelo visto a plomo. Puede salir tumbada; lo que no puede es decir que es fiable."""
    rng = np.random.default_rng(14); muro = np.c_[rng.random(200000) * 20 - 10, np.zeros(200000), rng.random(200000) * 8]
    P, info = forma.de_pie(muro, [camara((x, -12.0, 3.0), hacia=(x, 0, 3.0)) for x in np.linspace(-3, 3, 6)]); assert P is None or not info["fiable"]

def test_medir_no_depende_de_un_punto_suelto():
    rng = np.random.default_rng(15); caja = np.c_[rng.random((60000, 2)) * [30, 10], rng.random(60000) * 5]; m0 = forma.medir(caja); m1 = forma.medir(np.vstack([caja, [[200.0, 0, 4.0]]]))
    assert abs(m0["largo"] - 30) < 0.8 and abs(m0["ancho"] - 10) < 0.8 and abs(m1["largo"] - m0["largo"]) < 0.2
    s = forma.sujeto(np.vstack([caja, [[2000.0, 0, 4.0]]]), [15, 5, 0]); assert s is not None and s[:-1].mean() > 0.9 and not s[-1]      # ni agranda la rejilla ni entra

def test_coincide_aguanta_otra_exposicion():
    """La misma superficie grabada más oscura, o más clara, sigue coincidiendo; y una toma mal colocada sigue sin coincidir.
    Si la superficie es de un solo color no hay dibujo que comparar, y se dice."""
    A = _toma("A", 0, n=7); B = _toma("B", 20); lev = lambda t: forma.levantar(t["camaras"], t["imagenes"], t["puntos"]); PA, CA, _, _ = lev(A); PB, CB, _, _ = lev(B)
    oscura = np.clip(CB * 0.6, 0, 255); clara = np.clip(CB.astype(float) * 0.8 + 50, 0, 255)
    for c in (CB, oscura, clara): assert forma.coincide(PB, PA, colores_nuevos=c, colores_nucleo=CA)["dibujo"] > 0.5
    assert forma.coincide(PB * 1.05, PA, colores_nuevos=oscura, colores_nucleo=CA)["dibujo"] < 0.5
    liso = lambda P: np.full((len(P), 3), 128.0); k = forma.coincide(PB, PA, colores_nuevos=liso(PB), colores_nucleo=liso(PA)); assert k["dibujo"] is None and k["acuerdo"] > 0.6

def test_camaras_en_paralelo_no_apuntan_a_ningun_sitio():
    cams = [camara((x, -12.0, 3.0), hacia=(x, 0, 3.0)) for x in np.linspace(-3, 3, 6)]; assert forma.donde_miran(cams) is None and forma.sujeto(np.zeros((10, 3)), None) is None


def test_puntos_fuera_de_la_foto_o_demasiado_cerca_no_revientan_la_busqueda(escena):
    """Encontrado con el vídeo real: unos pocos puntos conocidos muy cerca de la cámara pedían buscar distancias enormes (37 GB de
    memoria). Los que caen fuera de la foto no cuentan; y si dentro de ella hay de todo, de muy cerca a muy lejos, el par no se mide."""
    cams, imgs = escena; k = conocidos(); c0 = -cams[0]["R"].T @ cams[0]["t"]
    al_lado = c0 + (np.random.default_rng(3).normal(size=(200, 3)) * 0.02) @ cams[0]["R"] + cams[0]["R"][0] * 0.3     # a un lado de la cámara, fuera de la foto
    m = forma.profundidad(cams[0], cams[1], imgs[0], imgs[1], np.vstack([k, al_lado])); assert m is not None and m["validos"] > 0.5 and m["control"] < 0.01
    d = np.c_[np.random.default_rng(4).uniform(-0.1, 0.1, (60, 2)), np.full(60, 0.6)]; pegados = c0 + d @ cams[0]["R"]          # dentro de la foto, a 0,6 de la cámara
    assert forma.profundidad(cams[0], cams[1], imgs[0], imgs[1], np.vstack([k, pegados])) is None
