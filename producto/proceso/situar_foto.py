"""Buscaminas, paso «situar» (docs/SPEC_LECTURA_COMPLETA.md, apartado 4): colocar una foto tomada desde el suelo o en oblicuo respecto
al edificio, para poder medir en ella en metros y emparejar sus elementos con los de otras fuentes. Dos maneras, según lo que tenga la foto:

1. PUNTOS DE FUGA (edificios con aristas rectas). Las rectas paralelas en la realidad convergen en la foto en un punto de fuga.
   Con dos puntos de fuga de direcciones perpendiculares (dos horizontales de una fachada, o una horizontal y la vertical):
     - focal: f² = −(v1 − p)·(v2 − p), con p el centro de la imagen;
     - orientación de la cámara: las direcciones d_i = K⁻¹ v_i normalizadas;
     - una fachada se endereza con la homografía que lleva sus dos puntos de fuga al infinito: en la imagen enderezada las medidas de ese
       plano son proporcionales a las reales, y basta un objeto de escala en ese plano para tener metros.
2. CIRCUNFERENCIA CONOCIDA EN EL SUELO (edificios curvos). Una circunferencia de radio R conocido (medida desde arriba) se ve como una
   elipse. Se busca la cámara (focal, altura, distancia, inclinación, giro) cuya proyección de esa circunferencia cae sobre los puntos de la
   elipse. Con la cámara situada, una altura vertical sobre el suelo se mide directamente.

Las dos funciones devuelven también la incertidumbre (residuo en píxeles), para que las medidas que salgan lleven su margen."""
import math
import numpy as np
from scipy.optimize import least_squares


# ------------------------------------------------------------------------------------------------ 1. puntos de fuga
def punto_de_fuga(segmentos, iter_=500, umbral_grados=1.5, rng=None):
    """Punto de fuga de un conjunto de segmentos [(x0, y0, x1, y1)] por RANSAC: el punto donde convergen más segmentos (por ángulo)."""
    rng = rng or np.random.default_rng(0); S = np.asarray(segmentos, float)
    L = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])           # recta homogénea de cada segmento
    mid = (S[:, :2] + S[:, 2:]) / 2; dirs = S[:, 2:] - S[:, :2]; dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    mejor = (None, -1, None)
    for _ in range(iter_):
        i, j = rng.choice(len(S), 2, replace=False); v = np.cross(L[i], L[j])
        if abs(v[2]) < 1e-12: hacia = np.array([v[0], v[1]]); hacia /= np.linalg.norm(hacia) + 1e-12; a = np.abs(dirs @ hacia)
        else:
            q = v[:2] / v[2] - mid; q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12; a = np.abs(np.sum(q * dirs, axis=1))
        ok = a > math.cos(math.radians(umbral_grados)); w = np.linalg.norm(S[:, 2:] - S[:, :2], axis=1)[ok].sum()
        if w > mejor[1]: mejor = (v, w, ok)
    v, _, ok = mejor
    # refinamiento: mínimos cuadrados con los segmentos que lo apoyan (vector propio pequeño)
    A = L[ok] / np.linalg.norm(L[ok][:, :2], axis=1, keepdims=True); _, _, Vt = np.linalg.svd(A); v = Vt[-1]
    return v, ok


def focal_por_dos_fugas(v1, v2, centro):
    """Focal (en píxeles) a partir de dos puntos de fuga de direcciones perpendiculares. None si son incompatibles con un ángulo recto."""
    a, b = v1[:2] / v1[2] - centro, v2[:2] / v2[2] - centro; f2 = -float(a @ b)
    return math.sqrt(f2) if f2 > 0 else None


def enderezar(v1, v2):
    """Homografía que lleva los dos puntos de fuga de un plano al infinito (rectificación afín del plano; con dos direcciones perpendiculares
    conocidas queda en similitud salvo la proporción entre ejes, que fija un objeto de escala en cada dirección o un ángulo recto)."""
    linea_infinito = np.cross(v1, v2); linea_infinito = linea_infinito / linea_infinito[2]
    return np.array([[1, 0, 0], [0, 1, 0], linea_infinito])


# ------------------------------------------------------------------------------------------------ 2. circunferencia conocida en el suelo
def camara(par, W, H):
    """Cámara a partir de (f, x, y, z, guiñada, cabeceo, alabeo): posición en metros y ángulos en grados. Devuelve P = K [R | −R c]."""
    f, x, y, z, gui, cab, ala = par; g, c_, a = (math.radians(t) for t in (gui, cab, ala))
    # mirando a lo largo de la guiñada (0 = hacia +y, el norte), inclinada «cabeceo» hacia abajo, girada «alabeo» sobre su eje
    adelante = np.array([math.sin(g) * math.cos(c_), math.cos(g) * math.cos(c_), -math.sin(c_)])
    derecha = np.array([math.cos(g), -math.sin(g), 0.0]); arriba = np.cross(derecha, adelante)
    derecha, arriba = derecha * math.cos(a) + arriba * math.sin(a), -derecha * math.sin(a) + arriba * math.cos(a)
    R = np.vstack([derecha, -arriba, adelante]); K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    return K @ np.c_[R, -R @ np.array([x, y, z])]


def proyectar(P, X):
    X = np.c_[np.asarray(X, float), np.ones(len(X))]; u = (P @ X.T).T; return u[:, :2] / u[:, 2:3], u[:, 2]


def situar_por_circunferencia(puntos_elipse, centro_m, radio_m, z_m, W, H, inicial=None, alturas_extra=(), verticales=(), peso_vertical=300.0):
    """Cámara que ve la circunferencia (centro_m, radio_m) del plano z = z_m sobre los puntos medidos de su elipse en la foto.
    puntos_elipse: (N, 2) píxeles sobre el borde visible. inicial: (f, x, y, z, guiñada, cabeceo, alabeo), o None para deducir
    varias cámaras de partida de la propia elipse y quedarse con la que mejor encaja.
    alturas_extra: otras circunferencias concéntricas [(radio_m, z_m, puntos)] que también se ven (más anillos, más firme).
    verticales: segmentos [(x0, y0, x1, y1)] que en la realidad son verticales (aristas, marcos, farolas). Con una circunferencia sola
    la focal y la distancia se compensan (acercarse o hacer zoom); la dirección vertical deshace esa ambigüedad.
    Devuelve (parámetros, residuo rms en píxeles)."""
    conjuntos = [(radio_m, z_m, np.asarray(puntos_elipse, float))] + [(r, z, np.asarray(p, float)) for r, z, p in alturas_extra]
    t = np.linspace(0, 2 * math.pi, 1440, endpoint=False)

    def res(par):
        P = camara(par, W, H); out = []
        for r, z, Q in conjuntos:
            C = np.c_[centro_m[0] + r * np.cos(t), centro_m[1] + r * np.sin(t), np.full_like(t, z)]
            u, prof = proyectar(P, C); u = u[prof > 0]
            if len(u) < 10: out.append(np.full(len(Q), 1e3)); continue
            from scipy.spatial import cKDTree
            d, _ = cKDTree(u).query(Q); out.append(d)
        if len(verticales):
            v = P @ np.array([0, 0, 1.0, 0]); S = np.asarray(verticales, float); m = (S[:, :2] + S[:, 2:]) / 2; dseg = S[:, 2:] - S[:, :2]
            dseg /= np.linalg.norm(dseg, axis=1, keepdims=True)
            hacia = (v[:2] - m * v[2]); hacia /= np.linalg.norm(hacia, axis=1, keepdims=True) + 1e-12
            out.append(peso_vertical * (dseg[:, 0] * hacia[:, 1] - dseg[:, 1] * hacia[:, 0]))          # seno del ángulo entre ambos
        return np.concatenate(out)
    arranques = [inicial] if inicial is not None else arranques_desde_elipse(conjuntos[0][2], centro_m, radio_m, z_m, W, H)
    mejor = None
    def coste(x0):
        r = res(x0); return float(np.mean(np.minimum(np.abs(r), 50)))
    arranques = sorted(arranques, key=coste)[:8]                       # se optimizan solo los ocho que mejor encajan de partida
    sols = []
    for x0 in arranques:
        s = least_squares(res, x0, loss="soft_l1", f_scale=3.0, x_scale="jac", max_nfev=400)
        sols.append((s.x, float(np.sqrt(np.mean(s.fun ** 2)))))
    sols.sort(key=lambda t: t[1]); situar_por_circunferencia.candidatas = sols
    return sols[0]


def candidatas(margen_rel=1.5, margen_abs_px=1.0):
    """Cámaras de la última llamada que encajan casi tan bien como la mejor: la ambigüedad se convierte en el margen de las medidas."""
    sols = getattr(situar_por_circunferencia, "candidatas", []); tope = sols[0][1] * margen_rel + margen_abs_px if sols else 0
    return [x for x, r in sols if r <= tope]


def altura_rango(W, H, px_pie, px_arriba, z_suelo=0.0, cams=None):
    """Altura con su rango: medida con cada cámara candidata. Devuelve (mínimo, máximo, valor con la mejor)."""
    cams = cams if cams is not None else candidatas(); hs = [altura_desde_pixeles(camara(c, W, H), px_pie, px_arriba, z_suelo)[0] for c in cams]
    return min(hs), max(hs), hs[0]


def arranques_desde_elipse(Q, centro_m, radio_m, z_m, W, H, focales=(0.5, 0.7, 0.9, 1.2, 1.6, 2.2)):
    """Cámaras de partida deducidas de la elipse: su ancho da la distancia (para cada focal probada), la proporción entre ejes la
    inclinación de la mirada, y su centro la dirección. La cámara se pone a 1,6 m del suelo mirando al centro de la circunferencia."""
    Q = np.asarray(Q, float); c = Q.mean(0); A = np.cov((Q - c).T); ev, V = np.linalg.eigh(A); mayor = V[:, 1]
    ancho = np.ptp(Q @ mayor); alto = np.ptp(Q @ V[:, 0]); elev = math.asin(min(0.99, max(0.02, alto / max(ancho, 1e-6))))
    out = []
    for k in focales:
        f = k * W; D = f * 2 * radio_m / max(ancho, 1e-6)                # distancia de la cámara al centro
        dh = D * math.cos(elev); h = z_m + max(1.6, D * math.sin(elev))
        for gui in range(0, 360, 45):
            g = math.radians(gui); x = centro_m[0] - dh * math.sin(g); y = centro_m[1] - dh * math.cos(g)
            cab = math.degrees(math.atan2(h - z_m, dh)) + math.degrees((c[1] - H / 2) / f)
            out.append((f, x, y, h, float(gui), cab, 0.0))
    return out


def altura_vertical(P, base_m, px_arriba):
    """Altura sobre el punto de suelo base_m (x, y, z) de lo que se ve en el píxel px_arriba, por la vertical que pasa por la base."""
    base = np.asarray(base_m, float)
    def r(h):
        u, _ = proyectar(P, [base + [0, 0, h[0]]]); return u[0] - np.asarray(px_arriba, float)
    s = least_squares(r, [10.0]); return float(s.x[0]), float(np.linalg.norm(s.fun))


def altura_desde_pixeles(P, px_pie, px_arriba, z_suelo=0.0):
    """Altura de algo vertical medida en la foto: el pie (píxel sobre el suelo z_suelo) se lleva al suelo por su rayo, y se busca qué altura
    sobre ese punto cae en el píxel de arriba. No hace falta saber de antemano dónde está el pie en planta."""
    M = P[:, :3]; c = -np.linalg.solve(M, P[:, 3]); d = np.linalg.solve(M, np.array([px_pie[0], px_pie[1], 1.0]))
    t = (z_suelo - c[2]) / d[2]; base = c + t * d
    h, err = altura_vertical(P, base, px_arriba); return h - z_suelo, base, err


# ------------------------------------------------------------------------------------------------ 2b. circunferencia + verticales (directo)
def fuga_vertical(verticales):
    """Punto de fuga de las verticales: intersección por mínimos cuadrados de las rectas de los segmentos verticales."""
    S = np.asarray(verticales, float); L = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    L /= np.linalg.norm(L[:, :2], axis=1, keepdims=True); _, _, Vt = np.linalg.svd(L); return Vt[-1]


def _suelo(f, W, H, v_vert, puntos, h0=1.0):
    """Con la focal f: normal del suelo en la cámara (hacia arriba) y los puntos de la foto llevados al suelo, a h0 bajo la cámara."""
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]]); Ki = np.linalg.inv(K)
    n = Ki @ v_vert; n /= np.linalg.norm(n)
    if n[1] > 0: n = -n                                       # «arriba» apunta hacia arriba de la imagen (y de imagen crece hacia abajo)
    r = (Ki @ np.c_[puntos, np.ones(len(puntos))].T).T; t = -h0 / (r @ n); X = r * t[:, None]
    return n, X, Ki


def situar_por_suelo(anillos, verticales, W, H, focales=None):
    """anillos: [(radio_m, puntos (N, 2))], circunferencias concéntricas del suelo vistas en la foto. verticales: segmentos verticales.
    Para cada focal, los puntos llevados al suelo tienen que formar circunferencias concéntricas de radios proporcionales a los reales:
    el error de esa forma se minimiza en f. Devuelve una lista de soluciones [(f, error, escala_m_por_unidad, normal, Ki, centro_suelo)]
    ordenada por error; las que están cerca de la mejor dan el rango."""
    v = fuga_vertical(verticales); focales = focales if focales is not None else np.linspace(0.3 * W, 3.0 * W, 271); out = []
    for f in focales:
        n, X0, Ki = _suelo(f, W, H, v, np.vstack([p for _, p in anillos]))
        e1 = np.cross(n, [0, 0, 1.0]); e1 /= np.linalg.norm(e1) + 1e-12; e2 = np.cross(n, e1)
        P2 = np.c_[X0 @ e1, X0 @ e2]; idx = np.cumsum([0] + [len(p) for _, p in anillos])
        # centro común y una escala: radio_real = s · radio_medido para todos los anillos
        def res(q):
            c, s_ = q[:2], q[2]; return np.concatenate([s_ * np.linalg.norm(P2[idx[k]:idx[k + 1]] - c, axis=1) - r for k, (r, _) in enumerate(anillos)])
        c0 = P2.mean(0); s0 = anillos[0][0] / max(np.linalg.norm(P2[:idx[1]] - c0, axis=1).mean(), 1e-9)
        sol = least_squares(res, [*c0, s0], loss="soft_l1", f_scale=0.3)
        err = float(np.sqrt(np.mean(sol.fun ** 2))); out.append((float(f), err, float(sol.x[2]), n, Ki, sol.x[:2], e1, e2))
    return sorted(out, key=lambda t: t[1])


def altura_por_suelo(sol, px_pie, px_arriba):
    """Altura (m) de algo vertical con su pie en el suelo, con una solución de situar_por_suelo."""
    f, err, s_, n, Ki, c, e1, e2 = sol
    r = Ki @ np.array([px_pie[0], px_pie[1], 1.0]); X = r * (-1.0 / (r @ n))           # pie en el suelo (unidades con h0 = 1)
    q = Ki @ np.array([px_arriba[0], px_arriba[1], 1.0]); q /= np.linalg.norm(q)
    # punto de la vertical X + h·n más cercano al rayo de arriba
    A = np.c_[n, -q]; h, _ = np.linalg.lstsq(A, -X, rcond=None)[0]; return float(h * s_)


def altura_rango_suelo(sols, px_pie, px_arriba, margen_rel=1.5, margen_abs=0.05):
    tope = sols[0][1] * margen_rel + margen_abs; hs = [altura_por_suelo(s, px_pie, px_arriba) for s in sols if s[1] <= tope]
    return min(hs), max(hs), altura_por_suelo(sols[0], px_pie, px_arriba), sols[0][0]
