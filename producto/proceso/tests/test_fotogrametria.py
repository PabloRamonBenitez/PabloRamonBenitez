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


def test_dos_trozos_que_comparten_fotos_se_unen_y_uno_que_no_casa_se_deja_suelto():
    from proceso.fotogrametria import unir
    rng = np.random.default_rng(1); mundo = rng.uniform(-20, 20, (300, 3))
    def giro(v):
        v = np.asarray(v, float); a = np.linalg.norm(v); k = v / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    cams = {f"f{i}": (giro(rng.normal(0, 0.5, 3)), rng.uniform(-30, 30, 3)) for i in range(8)}        # cámaras verdaderas: x = R·X + t
    def en_otro_sistema(nombres, s, G, d, idx):                         # el mismo mundo medido con otra escala, otro giro y otro origen: X' = s·G·X + d
        poses = {n: (cams[n][0] @ G.T, s * cams[n][1] - cams[n][0] @ G.T @ d) for n in nombres}; return dict(poses=poses, puntos=s * (mundo[idx] @ G.T) + d)
    A = en_otro_sistema(["f0", "f1", "f2", "f3", "f4"], 1.0, np.eye(3), np.zeros(3), slice(0, 150)); B = en_otro_sistema(["f3", "f4", "f5", "f6"], 2.5, giro([0.3, -0.8, 0.5]), np.array([5.0, -3, 9]), slice(150, 300))
    mal = en_otro_sistema(["f0", "f1", "f7"], 1.7, giro([0.1, 0.2, 0.3]), np.ones(3), slice(0, 10)); mal["poses"]["f1"] = (mal["poses"]["f1"][0], mal["poses"]["f1"][1] + 40.0)      # una cámara mal colocada
    U = unir([A, B, mal]); assert U["unidos"] == [0, 1] and U["sueltos"][0][0] == 2 and "no casan" in U["sueltos"][0][1]
    assert np.abs(U["puntos"][150:] - mundo[150:]).max() < 1e-6 and abs(U["pasos"][0]["escala"] - 0.4) < 1e-3     # el segundo trozo vuelve a su sitio, a su escala


def test_la_vertical_sale_del_suelo_aunque_las_camaras_miren_hacia_abajo():
    from proceso.fotogrametria import vertical_por_suelo
    rng = np.random.default_rng(2); suelo = np.c_[rng.uniform(-40, 40, (1500, 2)), rng.normal(0, 0.05, 1500)]; cosa = rng.uniform([-8, -8, 0], [8, 8, 15], (700, 3)); P = np.vstack([suelo, cosa])
    a = 0.9; G = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); arriba = G @ np.array([0, 0, 1.0])
    u, frac = vertical_por_suelo(P @ G.T, (np.array([[0, -60, 50.0], [30, 40, 70.0]])) @ G.T); assert u @ arriba > 0.999 and frac > 0.6


def test_paso_por_puntos_con_emparejamientos_falsos():
    import numpy as np, cv2
    from proceso import fotogrametria as F
    rng = np.random.default_rng(1); A = rng.normal(size=(300, 3)) * [4, 3, 1]; G, _ = cv2.Rodrigues(np.array([0.4, -1.1, 0.7])); B = 3.7 * A @ G.T + [10, -5, 2] + rng.normal(size=A.shape) * 0.01
    B[:120] = rng.normal(size=(120, 3)) * 12                                   # 40 % de emparejamientos falsos
    r = F.paso_por_puntos(A, B); assert r["fiable"] and abs(r["s"] - 3.7) < 0.02 and 170 <= r["buenos"] <= 200 and np.allclose(r["R"], G, atol=0.01)
    r = F.paso_por_puntos(A[:8], rng.normal(size=(8, 3))); assert not r["fiable"]                                   # nada en común
    juntos = A[120:140] * 0.01; r = F.paso_por_puntos(np.vstack([juntos, A[:100]]), np.vstack([3.7 * juntos @ G.T + [10, -5, 2], B[:100]])); assert not r["fiable"]   # todo en un rincón


def test_tomas_de_un_video():
    """Tres tomas inventadas (una imagen que se desliza despacio), con un corte brusco entre ellas; la segunda repite fotogramas."""
    import numpy as np, cv2
    from proceso import fotogrametria as F
    rng = np.random.default_rng(2); fr = []
    for k, n in enumerate((20, 30, 5, 25)):
        base = cv2.GaussianBlur((rng.random((300, 500, 3)) * 255).astype(np.uint8), (0, 0), 6); base = cv2.normalize(base, None, 0, 255, cv2.NORM_MINMAX)
        for i in range(n): fr.append(base[:, (i // 2 if k == 1 else i) * 2:(i // 2 if k == 1 else i) * 2 + 400].copy())
    t = F.tomas(fr); assert [(x["primero"], x["ultimo"]) for x in t] == [(0, 19), (20, 49), (55, 79)]          # la de 5 fotogramas es demasiado corta
    assert t[0]["repetidos"] < 0.1 and 0.35 < t[1]["repetidos"] < 0.6
    rot = [f.copy() for f in fr]; [cv2.rectangle(f, (0, 0), (399, 40), (255, 255, 255), -1) for f in rot]      # un rótulo fijo no cambia los cortes
    assert [(x["primero"], x["ultimo"]) for x in F.tomas(rot, zona=(0, 50, 400, 300))] == [(0, 19), (20, 49), (55, 79)]


def test_preparar_las_fotos_de_cada_toma(tmp_path):
    import numpy as np, cv2, os
    from proceso import fotogrametria as F
    fr = [np.full((120, 200, 3), i, np.uint8) for i in range(60)]; tomas = [dict(primero=0, ultimo=29), dict(primero=30, ultimo=59)]
    c = F.preparar(fr, tomas, tmp_path, "v", cada=5, margen=3, util=(20, 10, 180, 110), tapar=[(0, 0, 160, 15)])
    assert c == {"v_0": 5, "v_1": 5} and sorted(os.listdir(tmp_path / "img" / "v_0"))[0] == "f00003.jpg"
    im = cv2.imread(str(tmp_path / "img" / "v_1" / "f00033.jpg")); m = cv2.imread(str(tmp_path / "mask" / "v_1" / "f00033.jpg.png"), 0)
    assert im.shape == (100, 160, 3) and abs(int(im[50, 50, 0]) - 33) <= 1 and m.shape == (100, 160) and m[5, 5] == 0 and m[50, 50] == 255
