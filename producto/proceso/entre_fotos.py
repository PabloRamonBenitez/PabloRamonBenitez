"""El mismo punto en varias fotos (idea de Pablo, 05/12/2026). Un punto señalado en una sola foto no es de fiar; lo es cuando se
reconoce en dos y lo confirma una tercera. Y los puntos se encuentran de uno en uno, apoyándose en los que ya se tienen:

  con 2 puntos comunes entre dos fotos se sabe, a grandes rasgos, giro, tamaño y desplazamiento de una respecto a otra (semejanza)
  con 3, también cuánto se aplasta y se inclina (afinidad)
  con 4 o más del mismo plano, la relación exacta entre las dos fotos para todo ese plano (homografía): ya se puede abatir

Cada punto nuevo se busca en la segunda foto solo dentro del círculo donde los anteriores dicen que tiene que estar, y el círculo se
encoge a medida que hay más puntos. Lo encontrado se comprueba en la tercera foto. Lo que no se reconoce, lo que se parece a más de un
sitio (ventanas repetidas) y lo que no cuadra en la tercera se rechaza y se dice.

Con el plano ya atado entre las fotos:
  - un punto que NO cumple la relación del plano está fuera de él (o mal casado): es la comprobación de «pertenece al plano»;
  - las cuatro esquinas conocidas de una cara, señaladas en UNA foto, valen para todas;
  - con una cara de medidas conocidas vista en dos fotos se sabe dónde estaba cada cámara, y cualquier punto casado en las dos, esté o no
    en el plano, sale en metros (ancho, alto y FONDO respecto a la cara).

Nada depende del edificio. Las fotos entran como matrices en gris; los puntos, en píxeles."""
import math
import numpy as np
import cv2


# ---------- de unos puntos comunes a dónde cae cualquier otro ----------
def modelo(pares):
    """pares: [((xa, ya), (xb, yb)), …]. La relación más rica que permiten los puntos que hay. Devuelve (matriz 3×3, nombre)."""
    A = np.array([p for p, _ in pares], float); B = np.array([q for _, q in pares], float); k = len(pares)
    if k == 1:
        M = np.eye(3); M[:2, 2] = B[0] - A[0]; return M, "traslacion"
    i, j = max(((i, j) for i in range(k) for j in range(i + 1, k)), key=lambda ij: np.linalg.norm(A[ij[0]] - A[ij[1]]))       # los dos más separados
    def semejanza():
        s = complex(*(B[j] - B[i])) / complex(*(A[j] - A[i])); M = np.array([[s.real, -s.imag, 0], [s.imag, s.real, 0], [0, 0, 1.0]]); M[:2, 2] = B[i] - M[:2, :2] @ A[i]; return M, "semejanza"
    if k == 2: return semejanza()
    alineados = np.linalg.matrix_rank(np.c_[A - A.mean(0)], tol=1e-3 * np.abs(A - A.mean(0)).max()) < 2
    if alineados: return semejanza()                               # puntos en línea: no dan más que una semejanza
    if k == 3:
        M = np.eye(3); M[:2] = cv2.getAffineTransform(A.astype(np.float32), B.astype(np.float32)); return M, "afinidad"
    def tres_en_linea():                                           # con cuatro puntos justos, tres en línea no fijan el plano
        if k != 4: return False
        return any(abs((A[b] - A[a])[0] * (A[c] - A[a])[1] - (A[b] - A[a])[1] * (A[c] - A[a])[0]) < 1e-3 * np.linalg.norm(A[b] - A[a]) * np.linalg.norm(A[c] - A[a]) for a in range(4) for b in range(a + 1, 4) for c in range(b + 1, 4))
    H = None if tres_en_linea() else cv2.findHomography(A, B, 0)[0]
    if H is None or not np.isfinite(H).all():
        M = np.eye(3); M[:2] = cv2.estimateAffine2D(A, B)[0]; return M, "afinidad"
    return H, "homografia"


def llevar(M, p):
    v = M @ np.array([p[0], p[1], 1.0]); return v[:2] / v[2]


def radio(pares, p, minimo=3.0):
    """Radio del círculo donde hay que buscar `p` en la otra foto. Sale de quitar cada punto conocido, predecirlo con los demás y ver cuánto
    se falla por cada píxel de distancia; no de una fórmula optimista. Con dos puntos no hay con qué comprobar: un tercio de la distancia."""
    k = len(pares)
    if k < 2: return None
    cerca = min(math.dist(p, a) for a, _ in pares)
    if k == 2: return max(minimo, 0.35 * cerca)
    peor = 0.0
    for i in range(k):
        resto = pares[:i] + pares[i + 1:]; M, _ = modelo(resto); d = min(math.dist(pares[i][0], a) for a, _ in resto)
        peor = max(peor, float(np.linalg.norm(llevar(M, pares[i][0]) - np.array(pares[i][1]))) / max(d, 1.0))
    return max(minimo, 2.0 * peor * cerca)


# ---------- buscar el punto en la otra foto, dentro del círculo ----------
def buscar(A, B, pa, M, r, medio=12):
    """Lleva el entorno del punto de la foto A a como lo vería la foto B (según M) y lo busca en B dentro del círculo. Devuelve el sitio,
    cuánto se parece (−1 a 1) y cuánto se parece el segundo mejor sitio, o None si no hay textura que reconocer o cae fuera."""
    pb = llevar(M, pa); h, w = B.shape[:2]; x, y = int(round(pb[0])), int(round(pb[1])); R = int(math.ceil(r))
    if not (medio <= x < w - medio and medio <= y < h - medio): return None
    T = cv2.warpPerspective(A, M, (w, h))[y - medio:y + medio + 1, x - medio:x + medio + 1]
    if T.std() < 8: return None
    x0, x1, y0, y1 = max(0, x - R - medio), min(w, x + R + medio + 1), max(0, y - R - medio), min(h, y + R + medio + 1)
    C = cv2.matchTemplate(B[y0:y1, x0:x1], T, cv2.TM_CCOEFF_NORMED); _, s, _, (cx, cy) = cv2.minMaxLoc(C)
    C2 = C.copy(); cv2.circle(C2, (cx, cy), 5, -1.0, -1)
    return dict(punto=(float(x0 + cx + medio), float(y0 + cy + medio)), parecido=float(s), segundo=float(C2.max()))


def crecer(fotos, semillas, max_radio=60.0, parecido_min=0.75, unico=0.08, max_candidatos=300, vueltas=6, vecinos=10, dentro=None):
    """dentro: polígono en la primera foto (las esquinas de una cara ya atada); solo se buscan puntos dentro de él: los de ESA cara.
    fotos: tres imágenes en gris. semillas: puntos ya casados en las tres, [(p1, p2, p3), …], al menos dos. Añade puntos de uno en uno,
    de cerca a lejos de los conocidos. Devuelve los puntos casados, el registro de cada intento y cuántos quedaron sin probar."""
    A, B, C = fotos; K = [tuple(tuple(map(float, p)) for p in s) for s in semillas]; registro = []
    mascara = None
    if dentro is not None: mascara = np.zeros(A.shape[:2], np.uint8); cv2.fillPoly(mascara, [np.round(np.array(dentro)).astype(np.int32)], 255)
    esq = cv2.goodFeaturesToTrack(A, max_candidatos, 0.01, 12, mask=mascara); pend = [tuple(map(float, e.ravel())) for e in (esq if esq is not None else [])]
    for _ in range(vueltas):
        nuevos, luego = 0, []
        pend.sort(key=lambda c: min(math.dist(c, k[0]) for k in K))
        for c in pend:
            if min(math.dist(c, k[0]) for k in K) < 6: continue
            halla, motivo, lejos = [], None, False
            V = sorted(K, key=lambda k: math.dist(c, k[0]))[:vecinos]   # solo los conocidos más cercanos: son los que mejor dicen dónde cae este
            for j, F in ((1, B), (2, C)):
                pares = [(k[0], k[j]) for k in V]; M, nombre = modelo(pares); r = radio(pares, c)
                if r is None or r > max_radio: lejos = True; break
                f = buscar(A, F, c, M, r)
                if f is None: motivo = "sin textura que reconocer, o cae fuera de la foto"
                elif f["parecido"] < parecido_min: motivo = "no se reconoce en otra foto"
                elif f["parecido"] - f["segundo"] < unico: motivo = "se parece a más de un sitio dentro del círculo"
                if motivo: break
                halla.append((f["punto"], r, nombre))
            if lejos: luego.append(c); continue
            if not motivo:                                         # el trío: lo hallado en la segunda tiene que llevar a lo hallado en la tercera
                p23 = [(k[1], k[2]) for k in V]; M23, _ = modelo(p23); r23 = radio(p23, halla[0][0])
                if np.linalg.norm(llevar(M23, halla[0][0]) - np.array(halla[1][0])) > r23: motivo = "no cuadra en la tercera foto"
            if motivo: registro.append(dict(punto=c, aceptado=False, motivo=motivo)); continue
            K.append((c, halla[0][0], halla[1][0])); nuevos += 1
            registro.append(dict(punto=c, aceptado=True, con=len(K) - 1, relacion=halla[0][2], radio=round(max(halla[0][1], halla[1][1]), 1)))
        pend = luego
        if not nuevos: break
    return dict(puntos=K, registro=registro, sin_probar=len(pend))


# ---------- el plano entre dos fotos: quién está en él y quién no ----------
def fuera_del_plano(pares_del_plano, par, error_px=1.5):
    """¿El punto casado `par` cumple la relación que fijan los puntos del plano (al menos 4)? Devuelve (True si está fuera, píxeles que se
    aparta). Un punto que se aparta está delante o detrás del plano, o está mal casado: en los dos casos no se puede medir abatiendo."""
    H, _ = modelo(pares_del_plano); d = float(np.linalg.norm(llevar(H, par[0]) - np.array(par[1])))
    ajuste = math.sqrt(float(np.mean([np.sum((llevar(H, a) - np.array(b)) ** 2) for a, b in pares_del_plano])))      # lo que fallan los propios puntos del plano
    return d > 3.0 * max(error_px, ajuste), round(d, 1)


# ---------- con una cara de medidas conocidas en dos fotos: cualquier punto, en metros ----------
def camara_de_cara(esquinas_px, esquinas_m, tamano):
    """Dónde estaba la cámara respecto a una cara de la que se conocen cuatro o más puntos en metros sobre su plano (a lo ancho, en alto).
    Supone que la foto no está recortada (centro óptico en el centro) y píxeles cuadrados. Devuelve la matriz 3×4 que lleva
    (a lo ancho, en alto, hacia delante de la cara) a píxeles, y la distancia focal; o (None, motivo) si la cara se ve tan de frente que
    la focal no se puede sacar de ella."""
    c = np.array([tamano[0] / 2.0, tamano[1] / 2.0]); H, _ = cv2.findHomography(np.array(esquinas_m, float), np.array(esquinas_px, float) - c, 0)
    h1, h2 = H[:, 0], H[:, 1]; f2 = []
    if abs(h1[2] * h2[2]) > 1e-12: f2.append(-(h1[0] * h2[0] + h1[1] * h2[1]) / (h1[2] * h2[2]))
    if abs(h1[2] ** 2 - h2[2] ** 2) > 1e-12: f2.append((h2[0] ** 2 + h2[1] ** 2 - h1[0] ** 2 - h1[1] ** 2) / (h1[2] ** 2 - h2[2] ** 2))
    f2 = [v for v in f2 if v > 0]
    if not f2: return None, "la cara se ve demasiado de frente: de ella sola no sale la distancia focal"
    f = math.sqrt(float(np.median(f2))); Ki = np.diag([1 / f, 1 / f, 1.0]); a, b, t = Ki @ h1, Ki @ h2, Ki @ H[:, 2]
    s = 2.0 / (np.linalg.norm(a) + np.linalg.norm(b)); a, b, t = a * s, b * s, t * s
    if t[2] < 0: a, b, t = -a, -b, -t                               # la cara está delante de la cámara
    U, _, Vt = np.linalg.svd(np.c_[a, b, np.cross(a, b)]); R = U @ Vt
    Kc = np.array([[f, 0, c[0]], [0, f, c[1]], [0, 0, 1.0]])
    return Kc @ np.c_[R, t], f


def en_metros(P1, P2, p1, p2):
    """Un punto casado en dos fotos de cámaras conocidas → (a lo ancho, en alto, hacia delante de la cara). El fondo detrás de la cara es
    el tercer número cambiado de signo."""
    X = cv2.triangulatePoints(P1, P2, np.array(p1, float).reshape(2, 1), np.array(p2, float).reshape(2, 1)).ravel(); return X[:3] / X[3]


def medir_fuera_del_plano(esq1, esq2, esquinas_m, tam1, tam2, p1, p2, error_px=1.0, n=300, semilla=0):
    """Lo mismo, con margen: se repite moviendo cada punto señalado dentro de su error. Devuelve mínimo y máximo (del 5 al 95 %) de cada
    coordenada, o None y el motivo."""
    rng = np.random.default_rng(semilla); S = []
    for i in range(n):
        g = (lambda q: np.array(q, float) + (rng.normal(0, error_px / 2, np.shape(q)) if i else 0))
        (P1, f1), (P2, f2) = camara_de_cara(g(esq1), esquinas_m, tam1), camara_de_cara(g(esq2), esquinas_m, tam2)
        if P1 is None or P2 is None:
            if i == 0: return None, (f1 if P1 is None else f2)
            continue
        S.append(en_metros(P1, P2, g(p1), g(p2)))
    S = np.array(S); return dict(valor=S[0].round(2).tolist(), min=np.percentile(S, 5, 0).round(2).tolist(), max=np.percentile(S, 95, 0).round(2).tolist(), validas=len(S)), None


# ---------- por dónde se empieza y cómo se sigue: de lo grande a lo pequeño ----------
ESQUINAS = (("abajo a la izquierda", 0, 0), ("abajo a la derecha", 1, 0), ("arriba a la derecha", 1, 1), ("arriba a la izquierda", 0, 1))
CARA_DICHA = {"frente": "la fachada de frente", "lado": "el costado", "cubierta": "la cubierta"}


def orden_de_puntos(estado):
    """Qué puntos hay que tener casados entre fotos, y en qué orden. Sale de los niveles del tablero, no de dónde hay contraste en la foto:
    primero las cuatro esquinas de cada cara del volumen fundamental (son pocas, se ven en casi todas las fotos y fijan los planos); con
    una cara atada, lo que está en ella (dentro de su contorno y con su relación exacta); y así hacia abajo. Lo que espera a su marco se
    lista aparte. Cada entrada dice si hay que SEÑALAR el punto (no hay aún con qué buscarlo) o se puede BUSCAR solo."""
    pasos, espera = [], []
    for n in estado.get("niveles", []):
        for p in n["piezas"]:
            if p["espera_a"]: espera.append(dict(pieza=p["id"], nivel=n["nivel"], espera_a=p["espera_a"])); continue
            en_cara = p.get("cara") if p.get("dentro_de") else None
            caras = [en_cara] if en_cara else [c for c in ("frente", "lado", "cubierta") if c not in p["caras_atadas"]]
            for c in caras:
                como = "buscar" if en_cara else "señalar"          # dentro de una cara atada el sistema ya sabe dónde mirar; las esquinas de un volumen hay que darlas
                donde = (f"en {CARA_DICHA[c]} de su marco" if en_cara else f"de {CARA_DICHA[c]}").replace("de el ", "del ")
                pasos.append(dict(nivel=n["nivel"], pieza=p["id"], nombre=p["nombre"], cara=c, como=como, puntos=[e[0] for e in ESQUINAS],
                                  texto=f"{n['nombre'].capitalize()} · {p['nombre']}: las cuatro esquinas {donde}" + (" (se buscan dentro de ella)" if en_cara else " (hay que señalarlas en dos o tres fotos)")))
    return dict(pasos=sorted(pasos, key=lambda x: x["nivel"]), en_espera=espera)


# ---------- con una cara atada: verla de frente y leer su ritmo ----------
def cara_de_frente(foto, esquinas_px, ancho_m, alto_m, px_por_m=10.0):
    """La cara abatida como imagen: cada píxel, un trozo igual de fachada. esquinas_px: abajo-izq, abajo-der, arriba-der, arriba-izq."""
    w, h = int(round(ancho_m * px_por_m)), int(round(alto_m * px_por_m))
    H = cv2.getPerspectiveTransform(np.array(esquinas_px, np.float32), np.array([[0, h], [w, h], [w, 0], [0, 0]], np.float32))
    return cv2.warpPerspective(foto, H, (w, h))


def _periodo(senal, px_por_m, minimo_m=0.6, claridad_min=0.45):
    """Cada cuánto se repite una señal (autocorrelación). None si no se repite con claridad."""
    s = np.asarray(senal, float) - np.mean(senal); n = len(s)
    if n < 16 or s.std() < 1e-6: return None
    ac = np.correlate(s, s, "full")[n - 1:] / (np.arange(n, 0, -1) * s.var())      # normalizada por los pares que entran en cada desfase
    a, b = int(minimo_m * px_por_m), n // 2
    if b <= a + 2: return None
    picos = [i for i in range(a, b) if ac[i] > ac[i - 1] and ac[i] >= ac[i + 1] and ac[i] > 0.2]
    if not picos: return None
    # una fachada tiene ritmos dentro de ritmos (el despiece del vidrio dentro de la planta): vale el periodo corto que mejor se repite en sus múltiplos
    def armonia(t): return float(np.mean([ac[max(a, m * t - 2):m * t + 3].max() for m in (1, 2, 3) if m * t + 3 < n * 0.75]))
    notas = {t: armonia(t) for t in picos}; mejor = max(notas.values()); k = min(t for t in picos if notas[t] >= 0.93 * mejor)
    if ac[k] < claridad_min: return None
    entero = lambda q: abs(q - round(q)) < 0.08 and round(q) >= 1
    rivales = [t for t in picos if t != k and not entero(t / k) and not entero(k / t) and notas[t] >= 0.85 * notas[k]]      # otro periodo, que no es múltiplo ni divisor, casi igual de bueno
    fino = min(t for t in picos if ac[t] >= 0.6 * ac[k])           # el ritmo más menudo que se repite con claridad (el despiece): no tiene la duda de «¿es la planta o su mitad?»
    return dict(fino_m=round(fino / px_por_m, 4 if px_por_m > 50 else 2), ambiguo=bool(rivales), cada_m=round(k / px_por_m, 4 if px_por_m > 50 else 2), veces=int(round(n / k)), claridad=round(float(ac[k]), 2))


def ritmo(cara, px_por_m=10.0, minimo_m=0.6):
    """Con la cara ya de frente, las ventanas iguales dejan de ser una confusión y pasan a ser un dato: cuántas y cada cuánto, a lo ancho y
    en alto. Devuelve None en la dirección en la que no hay repetición clara."""
    g = cara.astype(float); gx = np.abs(np.diff(g, axis=1)).mean(axis=0); gz = np.abs(np.diff(g, axis=0)).mean(axis=1)
    return dict(a_lo_ancho=_periodo(gx, px_por_m, minimo_m), en_alto=_periodo(gz, px_por_m, minimo_m))
