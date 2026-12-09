"""ENDEREZAR una foto de fachada en perspectiva antes de leerla (specs/A3; D24, línea 2): los segmentos de recta de la foto (LSD de
OpenCV) se agrupan en casi verticales y casi horizontales; de cada grupo sale su punto de fuga (RANSAC sobre los cruces, pesando por
longitud), y la homografía que lleva los dos puntos de fuga al infinito deja las verticales verticales y las horizontales horizontales.
Solo endereza si la corrección es clara (bastantes segmentos que apoyan cada punto de fuga) y no deforma de más; si no, devuelve la foto
como está y dice por qué. Sirve para cualquier foto: no sabe de edificios.
Uso: enderezar(img) -> (img2, H, info); H lleva píxeles de img a img2 (cv2.warpPerspective)."""
import math
import numpy as np

LARGO_MIN = 0.03        # segmentos de al menos esta parte de la diagonal
ANGULO_GRUPO = 25.0     # grados: casi vertical / casi horizontal
TOL = 1.5               # grados: un segmento apoya un punto de fuga si apunta a él con menos de esto
APOYO_MIN = 0.35        # parte de la longitud del grupo que tiene que apoyar el punto de fuga
CORRECCION_MIN = 1.0    # grados: por debajo, no se toca la foto
SOLO_VERTICALES = True  # solo las verticales: en una foto de calle hay varias fachadas y sus horizontales fugan a sitios distintos
ESTIRAR_MAX = 2.5       # la foto enderezada no puede medir más de esto veces la original (de lado o de área)


def segmentos(img):
    import cv2
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    L = cv2.createLineSegmentDetector().detect(g)[0]
    if L is None: return np.zeros((0, 4))
    L = L.reshape(-1, 4); d = math.hypot(*g.shape[:2])
    return L[np.hypot(L[:, 2] - L[:, 0], L[:, 3] - L[:, 1]) >= LARGO_MIN * d]


def _apoyo(S, v):
    """Longitud de los segmentos que apuntan a v (homogéneo) con menos de TOL grados."""
    m = (S[:, :2] + S[:, 2:]) / 2; d = S[:, 2:] - S[:, :2]; largo = np.hypot(d[:, 0], d[:, 1])
    if abs(v[2]) < 1e-9: hacia = np.tile(v[:2], (len(S), 1))
    else: hacia = v[:2] / v[2] - m
    c = np.abs((d * hacia).sum(1)) / (largo * np.maximum(np.hypot(hacia[:, 0], hacia[:, 1]), 1e-9))
    ok = c >= math.cos(math.radians(TOL)); return ok, largo


def fuga(S, rng, vueltas=400):
    """El punto de fuga de un grupo de segmentos: (v homogéneo, parte de la longitud que lo apoya) o (None, 0)."""
    if len(S) < 4: return None, 0.0
    lineas = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    largo = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]); p = largo / largo.sum(); mejor, mv = 0.0, None
    for _ in range(vueltas):
        i, j = rng.choice(len(S), 2, replace=False, p=p); v = np.cross(lineas[i], lineas[j])
        if not np.any(v): continue
        v = v / np.linalg.norm(v); ok, _ = _apoyo(S, v); a = largo[ok].sum()
        if a > mejor: mejor, mv, mok = a, v, ok
    if mv is None: return None, 0.0
    # afina con todos los que lo apoyan: el punto más cerca (mínimos cuadrados) de sus rectas
    A = lineas[mok] / np.linalg.norm(lineas[mok][:, :2], axis=1, keepdims=True); W = largo[mok]
    _, _, vt = np.linalg.svd(A * W[:, None]); v = vt[-1]
    return v / np.linalg.norm(v), float(mejor / largo.sum())


def enderezar(img):
    import cv2
    h, w = img.shape[:2]; S = segmentos(img); info = dict(enderezada=False, por_que=None)
    if len(S) < 8: info["por_que"] = f"pocos segmentos de recta ({len(S)})"; return img, np.eye(3), info
    ang = np.degrees(np.arctan2(S[:, 3] - S[:, 1], S[:, 2] - S[:, 0])) % 180
    ver = S[np.abs(ang - 90) < ANGULO_GRUPO]; hor = S[(ang < ANGULO_GRUPO) | (ang > 180 - ANGULO_GRUPO)]
    rng = np.random.default_rng(0); vv, av = fuga(ver, rng); vh, ah = fuga(hor, rng)
    info.update(segmentos=dict(verticales=len(ver), horizontales=len(hor)), apoyo=dict(vertical=round(av, 2), horizontal=round(ah, 2)))
    if vv is None or av < APOYO_MIN: info["por_que"] = "las verticales no dan un punto de fuga claro"; return img, np.eye(3), info
    if SOLO_VERTICALES or vh is None or ah < APOYO_MIN: vh = np.array([1.0, 0.0, 0.0])  # las horizontales se dejan como están
    # 1) la recta que une los dos puntos de fuga pasa al infinito
    l = np.cross(vv, vh)
    if abs(l[2]) < 1e-12: Hp = np.eye(3)
    else:
        l = l / l[2]; Hp = np.array([[1, 0, 0], [0, 1, 0], [l[0], l[1], 1.0]])
    # 2) las dos direcciones quedan vertical y horizontal (afín), sin espejo
    dv = Hp @ vv; dh = Hp @ vh; dv, dh = dv[:2], dh[:2]
    dv = dv / np.linalg.norm(dv) * (1 if dv[1] > 0 else -1); dh = dh / np.linalg.norm(dh) * (1 if dh[0] > 0 else -1)
    B = np.linalg.inv(np.c_[dh, dv]); Ha = np.eye(3); Ha[:2, :2] = B
    H = Ha @ Hp
    # cuánto cambia: ángulo de las verticales antes y después en los bordes de la foto
    esq = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], float).T; q = H @ esq
    if np.any(q[2] <= 0): info["por_que"] = "el horizonte cruza la foto: no se puede enderezar entera"; return img, np.eye(3), info
    q = q[:2] / q[2]; x0, y0 = q.min(1); x1, y1 = q.max(1)
    s = math.sqrt(w * h / max((x1 - x0) * (y1 - y0), 1e-9)); T = np.array([[s, 0, -s * x0], [0, s, -s * y0], [0, 0, 1]]); H = T @ H
    W2, H2 = int(math.ceil((x1 - x0) * s)), int(math.ceil((y1 - y0) * s))
    if max(W2 / w, H2 / h, w / max(W2, 1), h / max(H2, 1)) > ESTIRAR_MAX:
        info["por_que"] = f"enderezarla la deformaría de más ({W2}×{H2} desde {w}×{h})"; return img, np.eye(3), info
    giro = []
    for x in (0.1 * w, 0.5 * w, 0.9 * w):                                              # una vertical de la foto enderezada, vista en la original
        a, b = np.linalg.inv(H) @ [x * W2 / w, 0, 1], np.linalg.inv(H) @ [x * W2 / w, H2, 1]; a, b = a[:2] / a[2], b[:2] / b[2]
        giro.append(abs(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))))
    info["correccion_grados"] = round(max(giro), 2)
    if max(giro) < CORRECCION_MIN: info["por_que"] = "ya está derecha"; return img, np.eye(3), info
    out = cv2.warpPerspective(img, H, (W2, H2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    info.update(enderezada=True, tamano=[W2, H2]); return out, H, info
