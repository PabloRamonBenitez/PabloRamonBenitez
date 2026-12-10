"""Del vídeo a las cámaras: unir trozos por puntos comunes, cortar en tomas y preparar las fotos. Todo con datos inventados."""
import numpy as np


def test_paso_por_puntos_con_emparejamientos_falsos():
    import numpy as np, cv2
    from legado.proceso_antiguo import fotogrametria as F
    rng = np.random.default_rng(1); A = rng.normal(size=(300, 3)) * [4, 3, 1]; G, _ = cv2.Rodrigues(np.array([0.4, -1.1, 0.7])); B = 3.7 * A @ G.T + [10, -5, 2] + rng.normal(size=A.shape) * 0.01
    B[:120] = rng.normal(size=(120, 3)) * 12                                   # 40 % de emparejamientos falsos
    r = F.paso_por_puntos(A, B); assert r["fiable"] and abs(r["s"] - 3.7) < 0.02 and 170 <= r["buenos"] <= 200 and np.allclose(r["R"], G, atol=0.01)
    r = F.paso_por_puntos(rng.normal(size=(300, 3)), rng.normal(size=(300, 3)) * 5); assert not r["fiable"] and r["buenos"] < 12       # nada en común, aunque haya muchos emparejamientos
    linea = np.c_[np.linspace(0, 10, 60), np.zeros(60), np.zeros(60)] + rng.normal(size=(60, 3)) * 0.003                # todos los buenos sobre una arista: el giro alrededor de ella queda libre
    r = F.paso_por_puntos(linea, 3.7 * linea @ G.T + [10, -5, 2]); assert r["buenos"] >= 50 and not r["fiable"]
    juntos = A[120:140] * 0.01; r = F.paso_por_puntos(np.vstack([juntos, A[:100]]), np.vstack([3.7 * juntos @ G.T + [10, -5, 2], B[:100]])); assert not r["fiable"]   # todo en un rincón


def test_tomas_de_un_video():
    """Tres tomas inventadas (una imagen que se desliza despacio), con un corte brusco entre ellas; la segunda repite fotogramas."""
    import numpy as np, cv2
    from legado.proceso_antiguo import fotogrametria as F
    rng = np.random.default_rng(2); fr = []
    for k, n in enumerate((20, 30, 5, 25)):
        base = cv2.GaussianBlur((rng.random((300, 500, 3)) * 255).astype(np.uint8), (0, 0), 6); base = cv2.normalize(base, None, 0, 255, cv2.NORM_MINMAX)
        for i in range(n): fr.append(base[:, (i // 2 if k == 1 else i) * 2:(i // 2 if k == 1 else i) * 2 + 400].copy())
    t = F.tomas(fr); assert [(x["primero"], x["ultimo"]) for x in t] == [(0, 19), (20, 49), (55, 79)]          # la de 5 fotogramas es demasiado corta
    assert t[0]["repetidos"] < 0.1 and 0.35 < t[1]["repetidos"] < 0.6
    rot = [f.copy() for f in fr]; [cv2.rectangle(f, (0, 0), (399, 40), (255, 255, 255), -1) for f in rot]      # un rótulo fijo no cambia los cortes
    assert [(x["primero"], x["ultimo"]) for x in F.tomas(rot, zona=(0, 50, 400, 300))] == [(0, 19), (20, 49), (55, 79)]
    oscuro = [(f * 0.2).astype(np.uint8) for f in fr]; assert [(x["primero"], x["ultimo"]) for x in F.tomas(oscuro)] == [(0, 19), (20, 49), (55, 79)]      # el mismo vídeo, muy oscuro


def test_preparar_las_fotos_de_cada_toma(tmp_path):
    import numpy as np, cv2, os
    from legado.proceso_antiguo import fotogrametria as F
    fr = [np.full((120, 200, 3), i, np.uint8) for i in range(60)]; tomas = [dict(primero=0, ultimo=29), dict(primero=30, ultimo=59)]
    c = F.preparar(fr, tomas, tmp_path, "v", cada=5, margen=3, util=(20, 10, 180, 110), tapar=[(0, 0, 160, 15)])
    assert c == {"v_0": 5, "v_1": 5} and sorted(os.listdir(tmp_path / "img" / "v_0"))[0] == "f00003.jpg"
    im = cv2.imread(str(tmp_path / "img" / "v_1" / "f00033.jpg")); m = cv2.imread(str(tmp_path / "mask" / "v_1" / "f00033.jpg.png"), 0)
    assert im.shape == (100, 160, 3) and abs(int(im[50, 50, 0]) - 33) <= 1 and m.shape == (100, 160) and m[5, 5] == 0 and m[50, 50] == 255
