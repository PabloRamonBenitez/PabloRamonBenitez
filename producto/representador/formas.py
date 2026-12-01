"""Catálogo de formas matemáticas de la arquitectura: el programa sabe qué es cada una (ecuación, parámetros, rasgos), la construye como
sólido y la reconoce en una nube de puntos.

Rasgos que distinguen las formas (geometría diferencial):
  - curvatura de Gauss K: K > 0 en esferas y paraboloides elípticos (cúpulas), K < 0 en paraboloides hiperbólicos e hiperboloides
    (sillas de montar: cubiertas de Candela, torres de refrigeración), K = 0 en las desarrollables (cilindros, conos, planos: se hacen
    con una chapa sin estirarla).
  - rectas contenidas: el plano tiene infinitas, el paraboloide hiperbólico y el hiperboloide de una hoja tienen DOS familias (doblemente
    reglados: se encofran con tablas rectas), cilindros, conos y conoides tienen UNA, esfera y toro ninguna.
Cada forma se describe con una función z = f(x, y) o r(u, v) y se convierte en sólido dándole espesor o cerrándola contra un plano base.
Reconocer = ajustar cada forma del catálogo a los puntos y quedarse con la de menor error (con un castigo por número de parámetros)."""
import math
import numpy as np
from scipy.optimize import least_squares

# ---------------------------------------------------------------------------------------------------------------------------------
# Catálogo: nombre → qué es, ecuación, parámetros, rasgos. «local» es la forma en su sistema propio (sin colocar en el espacio).
CATALOGO = {
    "plano": dict(que="Plano", ecuacion="z = a·x + b·y + c", K="0", rectas="infinitas", params=("a", "b", "c"),
                  ejemplos="forjados, muros, cubiertas planas e inclinadas"),
    "cilindro": dict(que="Cilindro circular", ecuacion="(x − x0)² + (y − y0)² = r²", K="0", rectas="una familia (generatrices)",
                     params=("x0", "y0", "r"), ejemplos="torres, tambores, bóvedas de cañón (tumbado)"),
    "cono": dict(que="Cono circular", ecuacion="√((x − x0)² + (y − y0)²) = r0 + (z − z0)·tan α", K="0", rectas="una familia (por el vértice)",
                 params=("x0", "y0", "r0", "tan_a"), ejemplos="chapiteles, embudos, aletas en punta"),
    "esfera": dict(que="Esfera", ecuacion="(x − x0)² + (y − y0)² + (z − z0)² = R²", K="> 0 (1/R²)", rectas="ninguna",
                   params=("x0", "y0", "z0", "R"), ejemplos="cúpulas, casquetes"),
    "paraboloide_eliptico": dict(que="Paraboloide elíptico", ecuacion="z = z0 − (x − x0)²/(2·a) − (y − y0)²/(2·b)", K="> 0", rectas="ninguna",
                                 params=("x0", "y0", "z0", "a", "b"), ejemplos="cúpulas rebajadas sobre planta rectangular"),
    "paraboloide_hiperbolico": dict(que="Paraboloide hiperbólico (hypar)", ecuacion="z = z0 + k·(x − x0)·(y − y0) (girado θ en planta)",
                                    K="< 0", rectas="dos familias", params=("x0", "y0", "z0", "k", "theta"),
                                    ejemplos="cubiertas de Candela, paraguas, sillas de montar, puentes"),
    "conoide": dict(que="Conoide (recto)", ecuacion="z = h(y) · x / L : rectas que van de una directriz recta a una curva",
                    K="≤ 0", rectas="una familia (paralelas a un plano director)", params=("z0", "h", "L"),
                    ejemplos="lucernarios en diente de sierra, cubiertas de fábrica"),
    "hiperboloide": dict(que="Hiperboloide de una hoja", ecuacion="(x² + y²)/a² − (z − z0)²/c² = 1", K="< 0", rectas="dos familias",
                         params=("x0", "y0", "a", "c", "z0"), ejemplos="torres de refrigeración, torres de Shújov"),
    "toro": dict(que="Toro", ecuacion="(√(x² + y²) − R)² + (z − z0)² = r²", K="cambia de signo", rectas="ninguna",
                 params=("x0", "y0", "R", "r", "z0"), ejemplos="anillos, bordes redondeados"),
}


# ---------------------------------------------------------------------------------------------------------------------------------
# Construcción: cada forma → puntos de su superficie (para dibujar y para pruebas) y sólido (para el STL).

def superficie(nombre, p, n=40, extension=1.0):
    """Puntos (n×n, 3) de la forma con parámetros p (dict). «extension» = semilado del parche para las formas abiertas."""
    u = np.linspace(-1, 1, n); U, V = np.meshgrid(u, u, indexing="ij"); e = extension
    if nombre == "plano":
        X, Y = U * e, V * e; Z = p["a"] * X + p["b"] * Y + p["c"]
    elif nombre == "paraboloide_hiperbolico":
        X, Y = U * e, V * e; c, s = math.cos(p["theta"]), math.sin(p["theta"])
        xr, yr = c * X + s * Y, -s * X + c * Y; Z = p["z0"] + p["k"] * xr * yr; X, Y = X + p["x0"], Y + p["y0"]
    elif nombre == "paraboloide_eliptico":
        X, Y = U * e + p["x0"], V * e + p["y0"]; Z = p["z0"] - (X - p["x0"]) ** 2 / (2 * p["a"]) - (Y - p["y0"]) ** 2 / (2 * p["b"])
    elif nombre == "conoide":
        X, Y = (U + 1) / 2 * p["L"], V * e; Z = p["z0"] + p["h"] * np.cos(Y / e * math.pi / 2) * X / p["L"]
    elif nombre == "cilindro":
        t = U * math.pi; X, Y, Z = p["x0"] + p["r"] * np.cos(t), p["y0"] + p["r"] * np.sin(t), (V + 1) / 2 * e
    elif nombre == "cono":
        t = U * math.pi; z = (V + 1) / 2 * e; r = p["r0"] + z * p["tan_a"]; X, Y, Z = p["x0"] + r * np.cos(t), p["y0"] + r * np.sin(t), z
    elif nombre == "esfera":
        t, f = U * math.pi, (V + 1) / 2 * math.pi / 2                       # casquete superior
        X, Y, Z = p["x0"] + p["R"] * np.cos(f) * np.cos(t), p["y0"] + p["R"] * np.cos(f) * np.sin(t), p["z0"] + p["R"] * np.sin(f)
    elif nombre == "hiperboloide":
        t, z = U * math.pi, V * e; r = p["a"] * np.sqrt(1 + (z / p["c"]) ** 2)
        X, Y, Z = p["x0"] + r * np.cos(t), p["y0"] + r * np.sin(t), p["z0"] + z
    elif nombre == "toro":
        t, f = U * math.pi, V * math.pi; rr = p["R"] + p["r"] * np.cos(f)
        X, Y, Z = p["x0"] + rr * np.cos(t), p["y0"] + rr * np.sin(t), p["z0"] + p["r"] * np.sin(f)
    else:
        raise ValueError(f"forma desconocida {nombre!r}")
    return np.stack([X, Y, Z], -1)


def solido_lamina(P, espesor):
    """Sólido cerrado a partir de una rejilla de puntos P (n×m×3) dándole espesor según la normal: una lámina de hormigón."""
    import trimesh
    n, m, _ = P.shape
    du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
    A, B = P + N * espesor / 2, P - N * espesor / 2; V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); o = n * m
    idx = lambda i, j: i * m + j; F = []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [(a, b, c), (a, c, d), (o + a, o + c, o + b), (o + a, o + d, o + c)]
    for i in range(n - 1):                              # bordes
        for j0 in (0, m - 1):
            a, b = idx(i, j0), idx(i + 1, j0); F += [(a, o + a, b), (b, o + a, o + b)] if j0 == 0 else [(a, b, o + a), (b, o + b, o + a)]
    for j in range(m - 1):
        for i0 in (0, n - 1):
            a, b = idx(i0, j), idx(i0, j + 1); F += [(a, b, o + a), (b, o + b, o + a)] if i0 == 0 else [(a, o + a, b), (b, o + a, o + b)]
    t = trimesh.Trimesh(V, np.array(F), process=True); trimesh.repair.fix_normals(t); return t


# ---------------------------------------------------------------------------------------------------------------------------------
ORDEN = ("plano", "cilindro", "esfera", "cono", "conoide", "paraboloide_eliptico", "paraboloide_hiperbolico", "hiperboloide", "toro")


# ---------------------------------------------------------------------------------------------------------------------------------
# Rasgos medidos en una nube de puntos: curvatura de Gauss media (por ajuste cuadrático local) y residuo de cada forma.

def curvatura_gauss(P, k=20):
    """Curvatura de Gauss en cada punto: ajuste local z = a x² + b xy + c y² en el plano tangente (PCA de los k vecinos)."""
    from scipy.spatial import cKDTree
    T = cKDTree(P); K = np.zeros(len(P))
    for i, q in enumerate(P):
        _, j = T.query(q, k); Q = P[j] - P[j].mean(0); w, E = np.linalg.eigh(Q.T @ Q); L = Q @ E      # E[:,0] = normal
        x, y, z = L[:, 1], L[:, 2], L[:, 0]; A = np.c_[x * x, x * y, y * y, x, y, np.ones_like(x)]
        a, b, c, *_ = np.linalg.lstsq(A, z, rcond=None)[0]; K[i] = 4 * a * c - b * b
    return K


def _resid(nombre, P):
    x, y, z = P.T; cx, cy = x.mean(), y.mean(); span = max(np.ptp(x), np.ptp(y), 1e-6)
    if nombre == "plano":
        A = np.c_[x, y, np.ones_like(x)]; s = np.linalg.lstsq(A, z, rcond=None); r = A @ s[0] - z; return r, dict(zip(("a", "b", "c"), s[0]))
    if nombre == "paraboloide_hiperbolico":                 # z = c0 + c1 x + c2 y + c3 xy + c4 x² + c5 y² con c4 + c5 = 0 tras girar
        A = np.c_[np.ones_like(x), x - cx, y - cy, (x - cx) * (y - cy), (x - cx) ** 2 - (y - cy) ** 2]
        s = np.linalg.lstsq(A, z, rcond=None)[0]; r = A @ s - z; k = math.hypot(s[3], 2 * s[4]); th = 0.5 * math.atan2(-2 * s[4], s[3])
        return r, dict(z0=s[0], k=k, theta=th, x0=cx, y0=cy)
    if nombre == "paraboloide_eliptico":
        A = np.c_[np.ones_like(x), x - cx, y - cy, (x - cx) ** 2, (y - cy) ** 2]; s = np.linalg.lstsq(A, z, rcond=None)[0]; r = A @ s - z
        if s[3] >= 0 or s[4] >= 0: r = r + np.sign(r + 1e-12) * span      # no es una cúpula: se descarta
        return r, dict(z0=s[0], a=-1 / (2 * s[3]) if s[3] else np.inf, b=-1 / (2 * s[4]) if s[4] else np.inf)
    if nombre in ("cilindro", "cono"):
        def f(q):
            d = np.hypot(x - q[0], y - q[1]); return d - (q[2] + (q[3] * (z - z.min()) if nombre == "cono" else 0))
        q0 = [cx, cy, np.hypot(x - cx, y - cy).mean()] + ([0.0] if nombre == "cono" else [])
        s = least_squares(f, q0, loss="soft_l1", f_scale=0.2); return s.fun, dict(zip(CATALOGO[nombre]["params"], s.x))
    if nombre == "esfera":
        A = np.c_[2 * x, 2 * y, 2 * z, np.ones_like(x)]; s = np.linalg.lstsq(A, x * x + y * y + z * z, rcond=None)[0]
        c = s[:3]; R = math.sqrt(max(s[3] + c @ c, 1e-12)); return np.linalg.norm(P - c, axis=1) - R, dict(x0=c[0], y0=c[1], z0=c[2], R=R)
    if nombre == "hiperboloide":
        def f(q):
            d = np.hypot(x - q[0], y - q[1]); return d - abs(q[2]) * np.sqrt(1 + ((z - q[4]) / q[3]) ** 2)
        d0 = np.hypot(x - cx, y - cy); s = least_squares(f, [cx, cy, d0.min(), np.ptp(z) / 2 + 1e-3, z[np.argmin(d0)]], loss="soft_l1", f_scale=0.2)
        return s.fun, dict(zip(CATALOGO[nombre]["params"], s.x))
    if nombre == "toro":
        def f(q):
            d = np.hypot(x - q[0], y - q[1]); return np.hypot(d - q[2], z - q[4]) - q[3]
        d0 = np.hypot(x - cx, y - cy); s = least_squares(f, [cx, cy, d0.mean(), max(np.ptp(z) / 2, 1e-3), z.mean()], loss="soft_l1", f_scale=0.2)
        return s.fun, dict(zip(CATALOGO[nombre]["params"], s.x))
    raise ValueError(nombre)


def reconocer(P, candidatas=None, ruido=None):
    """Ajusta cada forma del catálogo a los puntos P (N×3) y las ordena por error. Devuelve [(nombre, rms, parámetros, rasgos)].
    Se castiga cada parámetro de más (criterio de información) para que una forma con más grados de libertad no gane por poco."""
    P = np.asarray(P, float); N = len(P); out = []
    for nom in candidatas or ("plano", "paraboloide_hiperbolico", "paraboloide_eliptico", "cilindro", "cono", "esfera", "hiperboloide", "toro"):
        try:
            r, par = _resid(nom, P)
        except Exception:
            continue
        a2 = np.sort(r ** 2); rms = float(np.sqrt(np.mean(a2[: max(3, int(0.9 * len(a2)))])))     # robusto: sin el 10 % peor (ventanas, salientes)
        k = len(CATALOGO[nom]["params"])
        bic = N * math.log(rms ** 2 + (ruido or 1e-6) ** 2) + k * math.log(N)
        out.append((nom, rms, par, bic))
    out.sort(key=lambda t: t[3])
    # parsimonia: si una forma más sencilla explica los puntos casi igual (error ≤ 15 % más, o dentro del ruido), gana la sencilla.
    # Así un hiperboloide muy estirado o un toro gigante no se hacen pasar por un cilindro.
    mejor = out[0][1]; tope = mejor * 1.15 + (ruido or 0.0)
    sencillas = [t for t in out if t[1] <= tope]; elegida = min(sencillas, key=lambda t: (len(CATALOGO[t[0]]["params"]), ORDEN.index(t[0])))
    out.remove(elegida); out.insert(0, elegida)
    K = float(np.median(curvatura_gauss(P))) if N >= 30 else None
    return [(nom, rms, par, dict(K_mediana=K, K_catalogo=CATALOGO[nom]["K"], rectas=CATALOGO[nom]["rectas"])) for nom, rms, par, _ in out]


# ---------------------------------------------------------------------------------------------------------------------------------
# Superficies regladas generales (las de las conchas del crematorio de Kyiv, según la construcción geométrica de A. Podgorny publicada
# en socialistmodernism.com/memory-park-kiev): trozos de CONO (rectas que pasan por un vértice), de CILINDRO (rectas paralelas) o
# reglados entre dos arcos directrices. Son desarrollables (K = 0): se encofran con tablas rectas.
CATALOGO.update({
    "reglada": dict(que="Superficie reglada entre dos curvas", ecuacion="P(u, t) = (1 − t)·C1(u) + t·C2(u)", K="≤ 0 (0 si es desarrollable)",
                    rectas="una familia", params=("c1", "c2"), ejemplos="conchas, alas, bóvedas de transición"),
    "cono_general": dict(que="Cono de vértice cualquiera sobre una curva", ecuacion="P(u, t) = V + t·(C(u) − V)", K="0", rectas="una familia (por V)",
                         params=("V", "c", "t0", "t1"), ejemplos="los paños de las conchas del crematorio de Kyiv"),
    "cilindro_general": dict(que="Cilindro de dirección cualquiera sobre una curva", ecuacion="P(u, t) = C(u) + t·d", K="0",
                             rectas="una familia (paralelas a d)", params=("c", "d", "t0", "t1"), ejemplos="bóvedas, paños de concha"),
})


def arco(centro, eje_u, eje_v, a, b, ang0=0.0, ang1=math.pi, n=48):
    """Arco de elipse en el plano que forman eje_u (horizontal del arco) y eje_v (vertical del arco), con semiejes a (ancho/2) y b (alto)."""
    c, u, v = (np.asarray(x, float) for x in (centro, eje_u, eje_v)); u /= np.linalg.norm(u); v /= np.linalg.norm(v)
    t = np.linspace(ang0, ang1, n); return c + np.outer(a * np.cos(t), u) + np.outer(b * np.sin(t), v)


def reglada(C1, C2, n=24):
    """Rejilla (len(C1) × n × 3) de la superficie reglada que une cada punto de C1 con el correspondiente de C2."""
    t = np.linspace(0, 1, n)[None, :, None]; return (1 - t) * np.asarray(C1)[:, None, :] + t * np.asarray(C2)[:, None, :]


def cono_general(V, C, t0, t1, n=24):
    """Trozo de cono de vértice V sobre la curva C, entre las fracciones t0 y t1 del camino V → C (t = 1 es la curva)."""
    V = np.asarray(V, float); t = np.linspace(t0, t1, n)[None, :, None]; return V + t * (np.asarray(C)[:, None, :] - V)


def cilindro_general(C, d, t0, t1, n=24):
    """Trozo de cilindro sobre la curva C, con generatrices paralelas a d, entre t0·d y t1·d."""
    t = np.linspace(t0, t1, n)[None, :, None]; return np.asarray(C)[:, None, :] + t * np.asarray(d, float)


def desarrollable(P, k=20, tol=None):
    """¿Es desarrollable la nube de puntos? (curvatura de Gauss mediana ≈ 0 frente a la escala). Devuelve (sí/no, K mediana, K de referencia)."""
    K = curvatura_gauss(P, k); span = np.ptp(P, axis=0).max(); ref = 1 / span ** 2
    tol = tol or 0.05 * ref; return bool(abs(np.median(K)) < tol), float(np.median(K)), ref
