"""La cámara de una foto en perspectiva, para poner el volumen EXACTAMENTE donde lo ve la foto y comparar borde con borde.
Sirve para cualquier edificio.

Se saca de lo que hay en el suelo: circunferencias concéntricas de radio conocido (el borde de una plataforma redonda, los escalones de
una grada, medidos desde arriba en Google). Cada una se ve como una elipse; la cámara que lleva las circunferencias encima de los puntos
marcados en la foto es la de la foto (focal, sitio, altura e inclinación). Con dos circunferencias la focal queda fijada; con una sola,
la focal y la distancia se compensan y hace falta algo vertical. Lo único que unas circunferencias no pueden decir es el giro alrededor
de su centro (son iguales se giren como se giren): ese giro lo da el propio edificio (proceso/comparar_foto.py, `ajustar_giro`).

Con la cámara, una foto ya se puede «abatir» sobre cualquier plano conocido (`al_plano`): cada píxel se lleva al plano por su rayo.
Así un borde visto en la foto se convierte en metros sobre el plano en el que está (el de un arco inclinado, el del suelo).

Recuperado el 06/12/2026 de proceso/situar_foto.py (retirado ese mismo día por error en la auditoría: era justo lo que faltaba para
comparar el volumen con un fotograma de dron)."""
import math
import numpy as np
from scipy.optimize import least_squares


def camara(par, W, H):
    """Cámara a partir de (f, x, y, z, guiñada, cabeceo, alabeo[, cx, cy]): focal en píxeles, posición en metros y ángulos en grados.
    guiñada 0 = mirando hacia +y; cabeceo = hacia abajo; alabeo = girada sobre su eje. cx, cy: el centro óptico en la imagen (por
    defecto, el centro de la imagen; un vídeo vertical recortado de uno apaisado puede tenerlo desplazado). Devuelve P = K [R | −R c]."""
    f, x, y, z, gui, cab, ala = par[:7]; g, c_, a = (math.radians(t) for t in (gui, cab, ala))
    cx, cy = (par[7], par[8]) if len(par) > 7 else (W / 2, H / 2)
    adelante = np.array([math.sin(g) * math.cos(c_), math.cos(g) * math.cos(c_), -math.sin(c_)])
    derecha = np.array([math.cos(g), -math.sin(g), 0.0]); arriba = np.cross(derecha, adelante)
    derecha, arriba = derecha * math.cos(a) + arriba * math.sin(a), -derecha * math.sin(a) + arriba * math.cos(a)
    R = np.vstack([derecha, -arriba, adelante]); K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    return K @ np.c_[R, -R @ np.array([x, y, z])]


def proyectar(P, X):
    """Píxeles (N, 2) y profundidad (N,) de unos puntos en metros."""
    X = np.c_[np.asarray(X, float), np.ones(len(X))]; u = (P @ X.T).T; return u[:, :2] / u[:, 2:3], u[:, 2]


def centro_optico(P):
    M = P[:, :3]; return -np.linalg.solve(M, P[:, 3])


def girar(par, centro, grados):
    """La misma cámara girada `grados` alrededor de la vertical que pasa por `centro` (x, y): lo que unas circunferencias no fijan."""
    f, x, y, z, gui, cab, ala = par[:7]; a = math.radians(grados); dx, dy = x - centro[0], y - centro[1]
    # la guiñada se mide desde +y hacia +x (sentido horario visto desde arriba): un giro antihorario de `a` la reduce en `a`
    return (f, centro[0] + dx * math.cos(a) - dy * math.sin(a), centro[1] + dx * math.sin(a) + dy * math.cos(a), z, gui - grados, cab, ala, *par[7:])


def al_plano(P, pixeles, punto, normal):
    """ABATIR con cámara: cada píxel llevado por su rayo al plano que pasa por `punto` con esa `normal`. Devuelve (N, 3) en metros."""
    M = P[:, :3]; c = -np.linalg.solve(M, P[:, 3]); q = np.c_[np.asarray(pixeles, float), np.ones(len(pixeles))]
    d = np.linalg.solve(M, q.T).T; n = np.asarray(normal, float); t = ((np.asarray(punto, float) - c) @ n) / (d @ n)
    return c + t[:, None] * d


# límites razonables: focal positiva, cámara por encima del suelo y mirando hacia abajo o poco hacia arriba, alabeo pequeño
LIMITES = (np.array([50.0, -np.inf, -np.inf, 0.5, -np.inf, -15.0, -35.0]), np.array([20000.0, np.inf, np.inf, 2000.0, np.inf, 89.9, 35.0]))


def situar_por_circunferencias(anillos, centro_m, W, H, inicial=None, verticales=(), peso_vertical=300.0, sin_alabeo=False, centro_libre=False, focal=None):
    """Cámara que ve las circunferencias concéntricas `anillos` = [(radio_m, z_m, puntos (N, 2))] sobre los puntos marcados.
    centro_m: (x, y) del centro común en metros. sin_alabeo: la cámara no está girada sobre su eje (un dron con estabilizador).
    centro_libre: el centro óptico se busca en horizontal (un vídeo vertical recortado de uno apaisado). focal: fijarla (en píxeles), cuando
    las circunferencias se ven solo por un lado y no la fijan; se prueban varias y decide la silueta del edificio. verticales: segmentos [(x0, y0, x1, y1)] que en la realidad son verticales (con una sola
    circunferencia, la focal y la distancia se compensan: la vertical lo deshace). Devuelve (parámetros, residuo rms en píxeles); la
    lista de las mejores soluciones queda en situar_por_circunferencias.candidatas."""
    conjuntos = [(float(r), float(z), np.asarray(p, float)) for r, z, p in anillos]
    t = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
    from scipy.spatial import cKDTree

    def res(par):
        P = camara(par, W, H); out = []
        for r, z, Q in conjuntos:
            C = np.c_[centro_m[0] + r * np.cos(t), centro_m[1] + r * np.sin(t), np.full_like(t, z)]
            u, prof = proyectar(P, C); u = u[prof > 0]
            if len(u) < 10: out.append(np.full(len(Q), 1e3)); continue
            d, _ = cKDTree(u).query(Q); out.append(d)
        if len(verticales):
            v = P @ np.array([0, 0, 1.0, 0]); S = np.asarray(verticales, float); m = (S[:, :2] + S[:, 2:]) / 2; dseg = S[:, 2:] - S[:, :2]
            dseg /= np.linalg.norm(dseg, axis=1, keepdims=True)
            hacia = (v[:2] - m * v[2]); hacia /= np.linalg.norm(hacia, axis=1, keepdims=True) + 1e-12
            out.append(peso_vertical * (dseg[:, 0] * hacia[:, 1] - dseg[:, 1] * hacia[:, 0]))
        return np.concatenate(out)
    arranques = [inicial] if inicial is not None else arranques_desde_elipse(conjuntos[0][2], centro_m, conjuntos[0][0], conjuntos[0][1], W, H)
    lo, hi = LIMITES[0].copy(), LIMITES[1].copy()
    if sin_alabeo: lo[6], hi[6] = -1e-3, 1e-3
    if focal: lo[0], hi[0] = focal * 0.999, focal * 1.001; arranques = [(focal,) + tuple(a[1:]) for a in arranques]
    if centro_libre: lo, hi = np.r_[lo, 0.15 * W, H / 2 - 1e-3], np.r_[hi, 0.85 * W, H / 2 + 1e-3]; arranques = [tuple(a[:7]) + (W / 2, H / 2) for a in arranques]
    coste = lambda x0: float(np.mean(np.minimum(np.abs(res(x0)), 50)))
    sols = []
    for x0 in sorted(arranques, key=coste)[:8]:
        x0 = np.clip(np.asarray(x0, float), lo + 1e-6, hi - 1e-6)
        s = least_squares(res, x0, loss="soft_l1", f_scale=3.0, x_scale="jac", max_nfev=800, bounds=(lo, hi))
        sols.append((tuple(float(v) for v in s.x), float(np.sqrt(np.mean(s.fun ** 2)))))
    sols.sort(key=lambda s: s[1]); situar_por_circunferencias.candidatas = sols
    return sols[0]


def arranques_desde_elipse(Q, centro_m, radio_m, z_m, W, H, focales=(0.5, 0.7, 0.9, 1.2, 1.6, 2.2, 3.0)):
    """Cámaras de partida deducidas de la elipse: su ancho da la distancia (para cada focal probada), la proporción entre sus ejes la
    inclinación de la mirada, y su centro la dirección."""
    Q = np.asarray(Q, float); c = Q.mean(0); A = np.cov((Q - c).T); ev, V = np.linalg.eigh(A); mayor = V[:, 1]
    ancho = np.ptp(Q @ mayor); alto = np.ptp(Q @ V[:, 0]); elev = math.asin(min(0.99, max(0.02, alto / max(ancho, 1e-6))))
    out = []
    for k in focales:
        f = k * W; D = f * 2 * radio_m / max(ancho, 1e-6); dh = D * math.cos(elev); h = z_m + max(1.6, D * math.sin(elev))
        for gui in range(0, 360, 45):
            g = math.radians(gui); x = centro_m[0] - dh * math.sin(g); y = centro_m[1] - dh * math.cos(g)
            cab = math.degrees(math.atan2(h - z_m, dh)) + math.degrees((c[1] - H / 2) / f)
            out.append((f, x, y, h, float(gui), cab, 0.0))
    return out


def altura_desde_pixeles(P, px_pie, px_arriba, z_suelo=0.0):
    """Altura de algo vertical: el pie (píxel sobre el suelo) se lleva al suelo por su rayo y se busca qué altura sobre ese punto cae en el
    píxel de arriba. Devuelve (altura, punto del pie en metros, error en píxeles)."""
    base = al_plano(P, [px_pie], [0, 0, z_suelo], [0, 0, 1])[0]
    def r(h):
        u, _ = proyectar(P, [base + [0, 0, h[0]]]); return u[0] - np.asarray(px_arriba, float)
    s = least_squares(r, [10.0]); return float(s.x[0]), base, float(np.linalg.norm(s.fun))


# ---------- la cámara única (A4): todas las maneras de describir una cámara llevan a la misma matriz P = K [R | −R c] ----------
def _K(f, tam): return np.array([[f, 0, tam[0] / 2.0], [0, f, tam[1] / 2.0], [0, 0, 1.0]])


def _R(cabeceo, balanceo, guinada):
    """Cámara que mira hacia +y, con x de la imagen a la derecha e y de la imagen hacia abajo; después se cabecea, se gira y se ladea."""
    base = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
    cx, sx, cy, sy, cz, sz = math.cos(cabeceo), math.sin(cabeceo), math.cos(guinada), math.sin(guinada), math.cos(balanceo), math.sin(balanceo)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ base


def _proyecta(p, tam, X):
    C = np.array([0.0, -abs(p[0]), p[1]]); R = _R(p[2], p[3], p[4]); x = _K(abs(p[5]), tam) @ (R @ (np.asarray(X, float) - C)); return x[:2] / x[2], C


class Camara:
    """La única cámara del programa. Se crea:
      - desde_P(P, tam): la matriz 3 × 4 que lleva un punto del lugar (metros) a sus píxeles;
      - desde_parametros(par, W, H): (f, x, y, z, guiñada, cabeceo, alabeo[, cx, cy]) como en `camara`;
      - desde_anillos(v): una vista «foto» situada por los anillos de un cuerpo redondo (proceso/revolucion.py);
      - desde_distancia(doc, vista): una foto hecha desde cerca que dice «distancia» y «ojo» (proceso/tres_vistas.py).
    Proyecta, da la profundidad y el centro óptico, y abate píxeles a un plano."""

    def __init__(self, P, tam=None):
        self.P = np.asarray(P, float).reshape(3, 4); self.tam = tuple(tam) if tam is not None else None

    @classmethod
    def desde_P(cls, P, tam=None): return cls(P, tam)

    @classmethod
    def desde_parametros(cls, par, W, H): return cls(camara(par, W, H), (W, H))

    @classmethod
    def desde_anillos(cls, v):
        from .tres_vistas import camara_de_foto
        return cls(camara_de_foto(v), v.get("tamano"))

    @classmethod
    def desde_distancia(cls, doc, vista):
        from .tres_vistas import camara_de_vista
        P = camara_de_vista(doc, vista)
        if P is None: raise ValueError(f"la vista «{vista}» no dice desde dónde está hecha la foto")
        return cls(P, doc["vistas"][vista].get("tamano"))

    def proyecta(self, X): return proyectar(self.P, X)[0]

    def profundidad(self, X): return proyectar(self.P, X)[1]

    def centro(self):
        M = self.P[:, :3]; return -np.linalg.solve(M, self.P[:, 3])

    def al_plano(self, pixeles, punto, normal): return al_plano(self.P, pixeles, punto, normal)
