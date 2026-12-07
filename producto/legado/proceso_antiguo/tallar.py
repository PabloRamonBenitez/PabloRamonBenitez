"""Tallar el volumen con las siluetas: la capa 2 del tablero (docs/DOCUMENTACION_PRODUCTO.md, 9.3).

El espacio que puede ocupar el edificio se divide en celdas. Cada foto de cámara conocida dice de cada celda una sola cosa: si cae dentro
o fuera de la silueta del edificio en esa foto. Una celda que varias fotos ven FUERA de la silueta no es edificio, y se quita. Lo que
queda sin quitar después de mirar desde todos los lados es el volumen. No necesita que la superficie tenga textura (al revés que casar
puntos): le basta con que el edificio se distinga de su fondo. Por eso sirve para hormigón blanco y liso, vidrio o chapa.

Lo que este método puede y no puede dar, para no prometer de más:
  - da la envolvente que ven las fotos: lo que ninguna foto ve vaciado (un patio hundido, el interior de una concha) queda lleno;
  - es tan fino como las celdas y como lo bien colocadas que estén las cámaras;
  - una silueta mal recortada quita edificio de verdad; por eso una celda no se quita por lo que diga UNA foto, sino varias, y se guarda
    de cada celda cuántas fotos la ven dentro y cuántas fuera: es su estado, como el de cualquier dato del tablero.

Nada depende del edificio. Cámaras: K (3×3), R (3×3) y t (3) con x = K·(R·X + t). Siluetas: imágenes de unos y ceros."""
import numpy as np


def rejilla(minimo, maximo, lado):
    """Centros de las celdas de una caja alineada con los ejes. lado: tamaño de la celda. Devuelve (centros N×3, forma (nx, ny, nz))."""
    ejes = [np.arange(a + lado / 2, b, lado) for a, b in zip(minimo, maximo)]
    if any(len(e) == 0 for e in ejes): raise ValueError("la caja es más pequeña que una celda")
    X, Y, Z = np.meshgrid(*ejes, indexing="ij"); return np.c_[X.ravel(), Y.ravel(), Z.ravel()], tuple(len(e) for e in ejes)


def proyectar(K, R, t, P):
    """Dónde cae cada punto en la foto. Devuelve (píxeles N×2, delante de la cámara N)."""
    x = (np.asarray(P, float) @ np.asarray(R, float).T + np.asarray(t, float)) @ np.asarray(K, float).T; z = x[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"): px = x[:, :2] / z[:, None]
    return px, z > 1e-9


def votos(centros, camaras, siluetas, margen_px=0):
    """De cada celda: en cuántas fotos se ve (cae dentro de la imagen y delante de la cámara), y en cuántas de esas cae dentro de la silueta.
    margen_px: la silueta se da por buena con ese margen hacia fuera (una silueta recortada de menos no debe quitar edificio).
    Devuelve (vistas N, dentro N)."""
    vistas = np.zeros(len(centros), int); dentro = np.zeros(len(centros), int)
    for (K, R, t), S in zip(camaras, siluetas):
        S = np.asarray(S) > 0
        if margen_px:
            from scipy.ndimage import binary_dilation
            S = binary_dilation(S, iterations=int(margen_px))
        px, delante = proyectar(K, R, t, centros); h, w = S.shape
        with np.errstate(invalid="ignore"): u, v = np.round(px[:, 0]), np.round(px[:, 1])
        ve = delante & np.isfinite(u) & np.isfinite(v) & (u >= 0) & (u < w) & (v >= 0) & (v < h); i = np.flatnonzero(ve)
        vistas[i] += 1; dentro[i] += S[v[i].astype(int), u[i].astype(int)]
    return vistas, dentro


def tallar(centros, camaras, siluetas, fuera_min=2, vistas_min=3, margen_px=0):
    """Qué celdas quedan. Una celda se QUITA si al menos `fuera_min` fotos la ven fuera de la silueta; se da por LLENA si la ven al menos
    `vistas_min` fotos y ninguna (o menos de `fuera_min`) la ve fuera; si la ven menos fotos, queda EN NIEBLA: no se sabe.
    Devuelve dict(llena N bool, niebla N bool, vistas, fuera)."""
    vistas, dentro = votos(centros, camaras, siluetas, margen_px); fuera = vistas - dentro
    quitada = fuera >= fuera_min; niebla = ~quitada & (vistas < vistas_min)
    return dict(llena=~quitada & ~niebla, niebla=niebla, vistas=vistas, fuera=fuera)


def malla(llena, forma, minimo, lado, suavizar=0):
    """La superficie de lo que queda, como malla de triángulos que encierra el volumen en las mismas unidades que la rejilla: las caras de las celdas llenas
    que dan a una celda vacía. No depende de ninguna biblioteca de imagen. suavizar: pasadas de alisado, para que no se vea el escalón de
    las celdas (cambia algo el volumen; 0 lo deja exacto)."""
    import trimesh
    V = np.pad(np.asarray(llena, bool).reshape(forma), 1)
    if not V.any(): raise ValueError("no ha quedado ninguna celda llena")
    esquinas = {(0, 1): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (0, -1): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], (1, 1): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
                (1, -1): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], (2, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (2, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}
    vs, fs = [], []
    for (eje, sentido), Q in esquinas.items():                     # una cara por cada celda llena cuya vecina en esa dirección está vacía
        I = np.argwhere(V & ~np.roll(V, -sentido, axis=eje)) - 1
        if not len(I): continue
        base = sum(len(v) for v in vs); v = (I[:, None, :] + np.array(Q)[None, :, :]).reshape(-1, 3); n = len(I); k = base + 4 * np.arange(n)
        vs.append(v); fs.append(np.c_[k, k + 1, k + 2]); fs.append(np.c_[k, k + 2, k + 3])
    m = trimesh.Trimesh(np.vstack(vs) * lado + np.asarray(minimo, float), np.vstack(fs), process=False); m.merge_vertices()      # las caras ya salen mirando hacia fuera: no se reorientan
    if suavizar: trimesh.smoothing.filter_taubin(m, iterations=int(suavizar))
    return m


def caja_comun(camaras, tamanos, alcance, n=40):
    """Cuando no se sabe dónde está el edificio: la zona del espacio que ven casi todas las cámaras. Se prueban puntos repartidos por
    delante de las cámaras hasta `alcance` y se devuelve la caja (mín, máx) de los que caen dentro de la imagen en al menos el 80 % de
    las fotos. Es un punto de partida, no una medida."""
    C = np.array([-np.asarray(R).T @ np.asarray(t) for _, R, t in camaras]); c0 = C.mean(0); g = np.linspace(-alcance, alcance, n)
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij"); P = c0 + np.c_[X.ravel(), Y.ravel(), Z.ravel()]; cuenta = np.zeros(len(P), int)
    for (K, R, t), (w, h) in zip(camaras, tamanos):
        px, d = proyectar(K, R, t, P)
        with np.errstate(invalid="ignore"): cuenta += d & (px[:, 0] >= 0) & (px[:, 0] < w) & (px[:, 1] >= 0) & (px[:, 1] < h)
    ok = cuenta >= 0.8 * len(camaras)
    if not ok.any(): raise ValueError("no hay ninguna zona que vean casi todas las cámaras")
    return P[ok].min(0), P[ok].max(0)


# ---------- la silueta de un cuerpo claro contra su fondo ----------
def silueta_por_color(imagen_bgr, claro_min=150, saturacion_max=45, area_min=0.01, pasadas=4):
    """Primera silueta, sin modelo entrenado: parte de lo claro y poco saturado (hormigón, piedra, encalado) y deja que un recorte por
    color (GrabCut) decida el borde, para que entren las manchas y los vidrios que quedan rodeados y salga el suelo claro de alrededor.
    Es una propuesta: su calidad hay que mirarla, y por eso el tallado nunca quita una celda por una sola foto. Devuelve unos y ceros."""
    import cv2
    from scipy.ndimage import binary_fill_holes
    hsv = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2HSV); semilla = ((hsv[..., 2] > claro_min) & (hsv[..., 1] < saturacion_max)).astype(np.uint8)
    semilla = cv2.morphologyEx(semilla, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(semilla); firme = np.zeros_like(semilla)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > area_min * semilla.size: firme[lab == i] = 1
    if not firme.any(): return firme
    cerca = cv2.dilate(firme, np.ones((41, 41), np.uint8)); M = np.full(firme.shape, cv2.GC_BGD, np.uint8); M[cerca > 0] = cv2.GC_PR_BGD; M[binary_fill_holes(firme)] = cv2.GC_PR_FGD; M[cv2.erode(firme, np.ones((9, 9), np.uint8)) > 0] = cv2.GC_FGD
    cv2.grabCut(imagen_bgr, M, None, np.zeros((1, 65)), np.zeros((1, 65)), pasadas, cv2.GC_INIT_WITH_MASK)
    out = binary_fill_holes(np.isin(M, (cv2.GC_FGD, cv2.GC_PR_FGD))).astype(np.uint8); return cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
