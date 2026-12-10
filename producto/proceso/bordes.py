"""Leer bordes: si un borde es RECTO o CURVO, hacia dónde se curva, y dónde hay ESQUINAS. Sirve para cualquier edificio.

Un borde es una línea de puntos: un trazo marcado sobre una foto (por Pablo, por el lector o por el medidor), el contorno de una pieza
en una vista, o una arista del volumen dibujada en la misma cámara que la foto. Mirando una imagen entera se ve «una concha» y no se ve
que uno de sus bordes es recto y el otro curvo; aquí cada borde se parte en tramos y cada tramo se mide:
    flecha   lo más que se separa el tramo de la recta que une sus extremos, dividido por el largo de esa recta.
             Por debajo de TOL_RECTA (2,5 %) el tramo es RECTO; por encima, CURVO (y se dice hacia qué lado se curva).
    esquina  un cambio brusco de dirección (más de ESQUINA grados en poco espacio): una punta, un quiebro.
Y dos bordes que tendrían que ser el mismo (el de la foto y el del volumen) se comparan tramo a tramo: si uno es recto y el otro curvo,
si se curvan hacia lados distintos, si uno tiene una esquina que el otro no tiene, y cuánto se separan (en píxeles).

Uso (desde producto/): python -m proceso.bordes TRAZOS.json   (un {nombre: [[x, y], …]} → la lectura de cada borde)"""
import json, math, sys
import numpy as np

TOL_RECTA = 0.025                                   # flecha / largo por debajo de la cual un tramo es recto
ESQUINA = 35.0                                      # grados de giro en poco espacio que hacen una esquina


def remuestrear(P, n=None, paso=None):
    """La misma línea con puntos repartidos a igual distancia (n puntos, o uno cada `paso`)."""
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if d[-1] <= 0: return P[:1].repeat(n or 2, 0)
    n = n or max(2, int(math.ceil(d[-1] / paso)) + 1); t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def flecha(P):
    """(flecha relativa con signo, largo de la cuerda). Signo + = el tramo se sale hacia la izquierda yendo del primer punto al último
    (en una imagen, con y hacia abajo, «izquierda» es la izquierda en pantalla)."""
    P = np.asarray(P, float); a, b = P[0], P[-1]; c = np.linalg.norm(b - a)
    if c < 1e-9: return 0.0, 0.0
    u = (b - a) / c; n = np.array([u[1], -u[0]])                     # izquierda en pantalla, con y hacia abajo
    s = (P - a) @ n; k = int(np.argmax(np.abs(s))); return float(s[k] / c), float(c)


def _giros(P, ventana):
    """Giro de la dirección (grados) en cada punto, mirando `ventana` puntos hacia atrás y hacia delante."""
    n = len(P); g = np.zeros(n)
    for i in range(ventana, n - ventana):
        a = P[i] - P[i - ventana]; b = P[i + ventana] - P[i]
        g[i] = math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))
    return g


def tramos(P, tol=TOL_RECTA, esquina=ESQUINA, n=160):
    """Lectura de un borde: {"tramos": [{tipo, hacia, desde, hasta, largo, flecha}], "esquinas": [{punto, angulo}], "largo"}.
    tipo: "recta" o "curva"; hacia: "izquierda"/"derecha" (la curva se sale hacia ese lado, yendo de `desde` a `hasta`)."""
    Q = remuestrear(P, n); largo = float(np.sum(np.linalg.norm(np.diff(Q, axis=0), axis=1)))
    if largo <= 0: return dict(tramos=[], esquinas=[], largo=0.0)
    k = max(1, n // 60); Qs = np.array([Q[max(0, i - k):i + k + 1].mean(0) for i in range(n)]); Qs[0], Qs[-1] = Q[0], Q[-1]   # sin el temblor del pulso
    v = max(2, n // 20); g = _giros(Qs, v); cortes = []
    for i in np.argsort(-np.abs(g)):                                   # esquinas: los giros más fuertes, separados entre sí
        if abs(g[i]) < esquina: break
        if all(abs(i - j) > 3 * v for j in cortes) and 2 * v < i < n - 2 * v: cortes.append(int(i))
    cortes = sorted(cortes); esquinas = [dict(punto=Q[i].round(1).tolist(), angulo=round(float(abs(g[i])), 1)) for i in cortes]
    T = []
    for a, b in zip([0] + cortes, cortes + [n - 1]):
        T += _tramo_o_partir(Qs[a:b + 1], tol)
    return dict(tramos=T, esquinas=esquinas, largo=round(largo, 1))


def _tramo_o_partir(S, tol):
    """Un tramo sin esquinas: si es curvo y cambia de sentido (una S), se parte donde cambia."""
    f, c = flecha(S)
    if abs(f) >= tol and len(S) > 12:
        d = np.diff(S, axis=0); cruz = d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0]
        cs = np.convolve(np.sign(cruz), np.ones(7) / 7, mode="same"); k = np.nonzero(np.diff(np.sign(cs)))[0]
        k = [int(i) + 1 for i in k if 6 < i < len(S) - 7]
        if k:
            i = k[len(k) // 2]; a, b = flecha(S[:i + 1]), flecha(S[i:])
            if abs(a[0]) >= tol and abs(b[0]) >= tol and np.sign(a[0]) != np.sign(b[0]): return _tramo_o_partir(S[:i + 1], tol) + _tramo_o_partir(S[i:], tol)
    tipo = "recta" if abs(f) < tol else "curva"
    return [dict(tipo=tipo, hacia=None if tipo == "recta" else ("izquierda" if f > 0 else "derecha"), desde=S[0].round(1).tolist(), hasta=S[-1].round(1).tolist(),
                 largo=round(c, 1), flecha=round(f, 3))]


def describir(L):
    """La lectura en palabras: «recta de 214 px» / «curva de 180 px (se sale un 9 % hacia la izquierda)» / «… con una esquina de 60°»."""
    if not L["tramos"]: return "sin borde"
    partes = [f"recta de {t['largo']:.0f} px" if t["tipo"] == "recta" else f"curva de {t['largo']:.0f} px (se sale un {abs(t['flecha']) * 100:.0f} % hacia la {t['hacia']})" for t in L["tramos"]]
    s = " + ".join(partes)
    if L["esquinas"]: s += " · " + ", ".join(f"esquina de {e['angulo']:.0f}°" for e in L["esquinas"])
    return s


def seguir_arista(trazo, borde, buscar=14, paso=2.0, banda=4.0):
    """Para cada punto del trazo (de una foto), la arista del volumen dibujado en la misma cámara (`borde`: imagen de verdadero/falso)
    que va a su lado, buscando a lo largo de la perpendicular al trazo hasta `buscar` píxeles a cada lado. Dos pasadas: en la primera,
    la arista más cercana a cada punto; en la segunda, solo la que está a la separación típica (la mediana) ± `banda`: así se sigue la
    arista que va paralela al trazo aunque la cámara no sea perfecta, y no se salta a otra arista que pase cerca.
    Devuelve (puntos de la arista emparejados (M, 2), desvío con signo de cada uno (M,), qué puntos del trazo tienen pareja (N,))."""
    Q = remuestrear(trazo, paso=paso); H, W = borde.shape
    normales = []
    for i in range(len(Q)):
        a, b = Q[max(0, i - 2)], Q[min(len(Q) - 1, i + 2)]; t = b - a; t /= np.linalg.norm(t) + 1e-12; normales.append(np.array([t[1], -t[0]]))
    def buscar_en(i, desvios):
        for s in desvios:
            x, y = Q[i] + s * normales[i]; xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H and borde[yi, xi]: return s
        return None
    todos = sorted(np.arange(-buscar, buscar + 0.25, 0.5), key=abs)
    d1 = [buscar_en(i, todos) for i in range(len(Q))]; v = [d for d in d1 if d is not None]
    if not v: return np.zeros((0, 2)), np.zeros(0), np.zeros(len(Q), bool)
    med = float(np.median(v)); cerca = sorted(np.arange(med - banda, med + banda + 0.25, 0.5), key=lambda s: abs(s - med))
    out, dev, ok = [], [], np.zeros(len(Q), bool)
    for i in range(len(Q)):
        s = buscar_en(i, cerca)
        if s is not None: out.append(Q[i] + s * normales[i]); dev.append(s); ok[i] = True
    return np.array(out).reshape(-1, 2), np.array(dev), ok


def _principal(L, minimo=0.15):
    """Los tipos de los tramos que cuentan: los que miden por lo menos un 15 % del borde (un trocito de 5 px en una punta no cuenta)."""
    total = sum(t["largo"] for t in L["tramos"]) or 1.0
    return [t["tipo"] for t in L["tramos"] if t["largo"] >= minimo * total]


def _esquinas_de_dentro(L, margen=0.12):
    """Las esquinas que no están pegadas a un extremo del borde (donde el trazo empieza o acaba siempre hay un quiebro)."""
    if not L["tramos"]: return 0
    a, b = np.array(L["tramos"][0]["desde"]), np.array(L["tramos"][-1]["hasta"]); largo = L["largo"] or 1.0
    return sum(1 for e in L["esquinas"] if min(np.linalg.norm(np.array(e["punto"]) - a), np.linalg.norm(np.array(e["punto"]) - b)) > margen * largo)


def comparar_trazo(trazo, borde, buscar=14):
    """Un borde de la foto contra las aristas del volumen en la misma cámara. Devuelve la lectura de los dos, cuánto se separan y las
    diferencias en palabras (las que importan: recta contra curva, curvas hacia lados distintos, una esquina de más o de menos)."""
    F = tramos(trazo); A, dev, ok = seguir_arista(trazo, borde, buscar)
    cubierto = float(ok.mean()) if len(ok) else 0.0
    R = dict(foto=F, cubierto=round(cubierto, 2), modelo=None, desvio_medio=None, desvio_max=None, diferencias=[])
    if len(A) < 6 or cubierto < 0.4:
        R["diferencias"].append(f"el volumen no tiene ninguna arista a menos de {buscar} px de este borde en buena parte de su largo ({cubierto * 100:.0f} % cubierto)")
        return R
    # solo el trozo seguido sin cortes más largo (los huecos son sitios donde el volumen no tiene esa arista)
    i, j, mejor, k0 = 0, 0, (0, 0), None
    for k, o in enumerate(list(ok) + [False]):
        if o and k0 is None: k0 = k
        if not o and k0 is not None:
            if k - k0 > mejor[1] - mejor[0]: mejor = (k0, k)
            k0 = None
    a0 = int(ok[:mejor[0]].sum()); A, dev = A[a0:a0 + (mejor[1] - mejor[0])], dev[a0:a0 + (mejor[1] - mejor[0])]
    if len(A) < 6: R["diferencias"].append("el volumen no tiene una arista seguida a lo largo de este borde"); return R
    M = tramos(A); R.update(modelo=M, desvio_medio=round(float(np.mean(np.abs(dev))), 1), desvio_max=round(float(np.max(np.abs(dev))), 1),
                         tramo_seguido=round((mejor[1] - mejor[0]) / max(len(ok), 1), 2))
    tf, tm = _principal(F), _principal(M)
    if tf == ["recta"] and "curva" in tm: R["diferencias"].append("en la foto es RECTO y en el volumen sale CURVO (" + describir(M) + ")")
    elif "curva" in tf and tm == ["recta"]: R["diferencias"].append("en la foto es CURVO y en el volumen sale RECTO")
    elif tf == ["curva"] and tm == ["curva"]:
        hf, hm = F["tramos"][0]["hacia"], M["tramos"][0]["hacia"]; ff, fm = abs(F["tramos"][0]["flecha"]), abs(M["tramos"][0]["flecha"])
        if hf != hm: R["diferencias"].append(f"los dos son curvos pero se curvan hacia lados contrarios (foto: hacia la {hf}; volumen: hacia la {hm})")
        elif max(ff, fm) > 1.6 * min(ff, fm): R["diferencias"].append(f"los dos se curvan hacia el mismo lado, pero el volumen se curva {'más' if fm > ff else 'menos'} ({fm * 100:.0f} % contra {ff * 100:.0f} %)")
    ef, em = _esquinas_de_dentro(F), _esquinas_de_dentro(M)
    if ef != em: R["diferencias"].append(f"la foto tiene {ef} esquina(s) en este borde y el volumen {em}")
    if R["desvio_medio"] > 4: R["diferencias"].append(f"el borde del volumen está separado {R['desvio_medio']:.0f} px de media (hasta {R['desvio_max']:.0f})")
    if R["tramo_seguido"] < 0.8: R["diferencias"].append(f"el volumen solo tiene esa arista en el {R['tramo_seguido'] * 100:.0f} % del largo del borde de la foto (en el resto, el volumen no llega o va por otro sitio)")
    return R


# ---------- trazos pintados encima de una captura (Pablo marca con el dedo en rojo, azul…) ----------
COLORES = {"rojo": ((0, 8), (172, 180)), "azul": ((92, 112),), "verde": ((40, 85),), "amarillo": ((20, 35),)}


def pixeles_de_color(imagen_bgr, color, sat=150, brillo=170):
    """Máscara de los píxeles pintados de ese color (tono en grados de OpenCV, 0-180) muy saturados y claros."""
    import cv2
    hsv = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2HSV); h = hsv[..., 0]; m = np.zeros(h.shape, bool)
    for a, b in COLORES[color]: m |= (h >= a) & (h <= b)
    return m & (hsv[..., 1] > sat) & (hsv[..., 2] > brillo)


def linea_central(puntos, muestras=600, vueltas=6, rng=np.random.default_rng(0)):
    """La línea por el centro de un trazo grueso (una nube de píxeles), en orden de un extremo al otro. Sirve para trazos rectos y curvos:
    1) los dos extremos son los dos puntos más alejados por dentro del trazo (el camino más largo de un árbol que une píxeles vecinos);
    2) ese camino, muy suavizado, es la primera línea; 3) cada píxel se sitúa a lo largo de la línea y se promedian los que caen en el mismo
    tramo (del ancho del trazo): eso da la línea nueva, y se repite unas vueltas."""
    from scipy.sparse.csgraph import minimum_spanning_tree, shortest_path
    from scipy.spatial import cKDTree
    todos = np.asarray(puntos, float); P = todos[rng.choice(len(todos), muestras, replace=False)] if len(todos) > muestras else todos
    T = cKDTree(P); D = T.sparse_distance_matrix(T, max_distance=12.0).tocsr(); arbol = minimum_spanning_tree(D)
    d0 = shortest_path(arbol, directed=False, indices=0); a = int(np.argmax(np.where(np.isinf(d0), -1, d0)))
    da, pred = shortest_path(arbol, directed=False, indices=a, return_predecessors=True); b = int(np.argmax(np.where(np.isinf(da), -1, da)))
    camino = [b]
    while camino[-1] != a: camino.append(int(pred[camino[-1]]))
    C = P[camino]; w = max(3, len(C) // 6); C = np.array([C[max(0, i - w):i + w + 1].mean(0) for i in range(len(C))])
    C = np.vstack([P[b], C, P[a]])
    _, j = cKDTree(remuestrear(C, paso=1.0)).query(todos); ancho = max(3.0, 4 * float(np.median(_)))     # una banda de grueso w: la mitad de sus píxeles a menos de w/4 del centro
    for _ in range(vueltas):
        L = remuestrear(C, paso=ancho / 2); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
        _, j = cKDTree(L).query(todos); t = s[j]; nueva = []
        for lo in np.arange(0, s[-1] + 1e-9, ancho):
            k = (t >= lo) & (t < lo + ancho)
            if k.sum() >= 3: nueva.append(todos[k].mean(0))
        if len(nueva) < 2: break
        C = np.array(nueva)
    return C


def trazos_pintados(imagen_bgr, colores=("rojo", "azul"), minimo=150):
    """Los trazos de cada color de una captura pintada: {color: [línea central, …]} (de mayor a menor), en píxeles de la captura."""
    import cv2
    out = {}
    for c in colores:
        m = pixeles_de_color(imagen_bgr, c).astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        grupos = sorted((i for i in range(1, n) if st[i, 4] >= minimo), key=lambda i: -st[i, 4])
        out[c] = [linea_central(np.c_[np.nonzero(L == i)[1], np.nonzero(L == i)[0]]) for i in grupos]
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    for nombre, P in json.load(open(sys.argv[1], encoding="utf-8")).items():
        print(f"{nombre}: {describir(tramos(P))}")
