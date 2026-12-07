"""Un cuerpo redondo como referencia (cilindros, tambores, plazas circulares): lo que una caja no cubre.

De un cuerpo de eje vertical del que se sabe el radio y dos cotas (su base y su coronación) sale la cámara de una foto, igual que de una
caja, pero señalando otra cosa: no tiene esquinas, tiene CONTORNO. Lo que se señala son los cuatro puntos donde su contorno aparente toca
sus dos bordes (izquierda y derecha, abajo y arriba) y, si se ven, el punto más cercano de cada borde. Esos puntos no son fijos en el
edificio: dependen de dónde esté la cámara (son puntos de tangencia). Por eso la cámara no se despeja: se AJUSTA, buscando la posición,
la inclinación y la focal con las que el cuerpo, visto así, cae donde se señaló.

Lo que un cuerpo redondo NO puede dar: desde qué lado se le mira. Es igual por todos lados. Con él solo salen bien las alturas y los
radios de todo lo que comparte su eje, y la distancia al eje de cualquier punto; no en qué dirección está. Para eso hace falta una segunda
referencia que no esté en el eje, o declarar el lado.

Con la cámara ajustada, de cualquier otro anillo del mismo eje (el borde de un tambor, de una visera, de una plaza) bastan sus dos puntos
de contorno para sacar a la vez su radio y su cota. Nada depende del edificio.
Convenio: el eje del cuerpo se toma como origen (0, 0); la cámara se coloca en el semiplano y < 0, mirando hacia +y."""
import math
import numpy as np
from scipy.optimize import least_squares


def _K(f, tam): return np.array([[f, 0, tam[0] / 2.0], [0, f, tam[1] / 2.0], [0, 0, 1.0]])


def _R(cabeceo, balanceo, guinada):
    """Cámara que mira hacia +y, con x de la imagen a la derecha e y de la imagen hacia abajo; después se cabecea, se gira y se ladea."""
    base = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
    cx, sx, cy, sy, cz, sz = math.cos(cabeceo), math.sin(cabeceo), math.cos(guinada), math.sin(guinada), math.cos(balanceo), math.sin(balanceo)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ base


def punto_de_contorno(C, r, z, cual):
    """El punto del anillo de radio r y cota z que una cámara en C ve como contorno: «izq» y «der» son los de tangencia; «cerca», el más
    próximo a la cámara. Mirando desde la cámara hacia el eje, «der» queda a la derecha."""
    d = math.hypot(C[0], C[1]); fi = math.atan2(C[1], C[0])       # dirección del eje a la cámara
    if cual == "cerca": a = fi
    elif cual == "lejos": a = fi + math.pi                          # el punto de atrás: solo se ve en un anillo plano mirado desde arriba
    else:
        al = math.acos(min(1.0, r / max(d, r + 1e-9))); a = fi + al if cual == "der" else fi - al
    return np.array([r * math.cos(a), r * math.sin(a), z])


def _proyecta(p, tam, X):
    C = np.array([0.0, -abs(p[0]), p[1]]); R = _R(p[2], p[3], p[4]); x = _K(abs(p[5]), tam) @ (R @ (np.asarray(X, float) - C)); return x[:2] / x[2], C


def ajustar_camara(marcas, tam, radio, z0, z1, desde=None):
    """marcas: {"abajo_izq": [x, y], "abajo_der": …, "arriba_izq": …, "arriba_der": …, y opcionalmente "abajo_cerca", "arriba_cerca"} del
    cuerpo de referencia (radio y cotas conocidos). Devuelve dict(p, error_px, distancia, altura_de_camara, focal) o lanza ValueError."""
    claves = [k for k in ("abajo_izq", "abajo_der", "arriba_izq", "arriba_der", "abajo_cerca", "arriba_cerca") if k in marcas]
    if len(claves) < 5: raise ValueError("hacen falta los cuatro puntos del contorno y al menos uno de los dos puntos más cercanos de sus bordes")
    def res(p):
        C = np.array([0.0, -abs(p[0]), p[1]]); out = []
        for k in claves:
            nivel, cual = k.split("_"); q, _ = _proyecta(p, tam, punto_de_contorno(C, radio, z0 if nivel == "abajo" else z1, cual)); out += list(q - np.asarray(marcas[k], float))
        return out
    if desde is not None:                                            # ya hay una cámara cercana (al repetir para el margen): se parte de ella
        s = least_squares(res, desde, x_scale=[abs(desde[0]), 10.0, 0.2, 0.05, 0.2, abs(desde[5])]); return dict(p=s.x.tolist(), error_px=round(float(np.sqrt(np.mean(np.square(s.fun)) * 2)), 2), distancia=abs(s.x[0]), altura_de_camara=s.x[1], focal=abs(s.x[5]))
    mejor = None; ancho_px = abs(marcas["abajo_der"][0] - marcas["abajo_izq"][0]); alto_px = abs(marcas["abajo_izq"][1] - marcas["arriba_izq"][1])
    for f0 in (0.7 * max(tam), 1.2 * max(tam), 2.5 * max(tam)):     # varios arranques: la focal y la distancia se confunden si se empieza lejos
        d0 = f0 * 2 * radio / max(ancho_px, 1.0)
        for h0 in (z0 + 1.6, (z0 + z1) / 2, z1 + 10):
            s = least_squares(res, [d0, h0, 0.0, 0.0, 0.0, f0], x_scale=[d0, 10.0, 0.2, 0.05, 0.2, f0])
            e = float(np.sqrt(np.mean(np.square(s.fun)) * 2))
            if mejor is None or e < mejor[0]: mejor = (e, s.x)
    e, p = mejor
    return dict(p=p.tolist(), error_px=round(e, 2), distancia=abs(p[0]), altura_de_camara=p[1], focal=abs(p[5]))


def anillo(cam, tam, izq_px, der_px, radio=None, cota=None):
    """Radio y cota de otro anillo del mismo eje a partir de sus dos puntos de contorno. Si uno de los dos ya se sabe, se fija y sale el otro
    con más finura. Devuelve (radio, cota, error_px)."""
    p = cam["p"]
    def res(u):
        r = radio if radio is not None else abs(u[0]); z = cota if cota is not None else u[-1]; C = np.array([0.0, -abs(p[0]), p[1]]); out = []
        for cual, m in (("izq", izq_px), ("der", der_px)): out += list(_proyecta(p, tam, punto_de_contorno(C, r, z, cual))[0] - np.asarray(m, float))
        return out
    u0 = [v for v in ((10.0 if radio is None else None), ((cam["altura_de_camara"]) if cota is None else None)) if v is not None]
    if not u0: return radio, cota, float(np.sqrt(np.mean(np.square(res([])))))
    s = least_squares(res, u0); r = radio if radio is not None else abs(s.x[0]); z = cota if cota is not None else s.x[-1]
    return float(r), float(z), float(np.sqrt(np.mean(np.square(s.fun)) * 2))


def medir_anillos(marcas_ref, tam, radio, z0, z1, anillos, error_px=1.5, n=120, semilla=0, encaje_max=3.0):
    """Todo junto y con margen: ajusta la cámara con la referencia y mide cada anillo ({"nombre", "izq", "der", "radio"?, "cota"?}),
    repitiendo con las marcas y las medidas de la referencia movidas dentro de su error. radio, z0, z1: (mín, máx) de la referencia."""
    rng = np.random.default_rng(semilla); medio = lambda v: (v[0] + v[1]) / 2; cam0 = ajustar_camara(marcas_ref, tam, medio(radio), medio(z0), medio(z1))
    if cam0["error_px"] > encaje_max: return dict(aceptado=False, encaje_px=cam0["error_px"], motivo=f"el contorno señalado no encaja con el radio y las cotas que se tienen de la referencia (se aparta {cam0['error_px']:.0f} px)")
    out = []
    for a in anillos:
        r0, z_0, _ = anillo(cam0, tam, a["izq"], a["der"], a.get("radio"), a.get("cota")); S = []
        for _ in range(n):
            mr = {k: (np.asarray(v, float) + rng.normal(0, error_px / 2, 2)).tolist() for k, v in marcas_ref.items()}
            try: cam = ajustar_camara(mr, tam, rng.uniform(*radio), rng.uniform(*z0), rng.uniform(*z1), desde=cam0["p"])
            except ValueError: continue
            r, z, _ = anillo(cam, tam, np.asarray(a["izq"], float) + rng.normal(0, error_px / 2, 2), np.asarray(a["der"], float) + rng.normal(0, error_px / 2, 2), a.get("radio"), a.get("cota")); S.append((r, z))
        S = np.array(S); q = lambda k, c: float(np.percentile(S[:, k], c))
        out.append(dict(nombre=a.get("nombre"), radio=dict(valor=r0, min=q(0, 2.5), max=q(0, 97.5)), cota=dict(valor=z_0, min=q(1, 2.5), max=q(1, 97.5))))
    return dict(aceptado=True, encaje_px=cam0["error_px"], camara=dict(distancia=round(cam0["distancia"], 1), altura=round(cam0["altura_de_camara"], 1), focal_px=round(cam0["focal"])), anillos=out)


# ---------- varios anillos a la vez: también círculos planos (una plaza, una plataforma) ----------
def _de_lado(C, c, r, z, cual):
    """punto_de_contorno de un anillo cuyo centro está en c = (x, y), no en el eje."""
    return punto_de_contorno(np.asarray(C, float) - [c[0], c[1], 0.0], r, z, cual) + [c[0], c[1], 0.0]


LIMITES = dict(altura_min=-0.5, alabeo_max=30.0, cabeceo_max=80.0, focal=(0.3, 10.0))
"""Lo que una cámara de verdad puede ser (specs/E2, punto 3): por encima de medio metro bajo el suelo, ladeada 30° como mucho, inclinada
80° como mucho y con una focal entre 0,3 y 10 veces el ancho de la imagen."""


def _proyecta_v(p, tam, X, aspecto=1.0, centro=(0.0, 0.0)):
    """_proyecta para muchos puntos a la vez (N × 3 → N × 2). Lo que queda detrás de la cámara se aplasta delante de ella.
    aspecto: cuánto está estirada la imagen en vertical (1,05 = un 5 % más alta); centro: cuánto está corrido el centro óptico respecto
    del centro de la imagen, en píxeles (una foto recortada)."""
    C = np.array([0.0, -abs(p[0]), p[1]]); x = (np.asarray(X, float) - C) @ _R(p[2], p[3], p[4]).T; f = abs(p[5])
    w = np.where(x[:, 2] > 1e-6, x[:, 2], 1e-6)
    return np.c_[tam[0] / 2.0 + centro[0] + f * x[:, 0] / w, tam[1] / 2.0 + centro[1] + aspecto * f * x[:, 1] / w]


def _circulo_de_frente(p, u, tam, centro, normal, giro):
    """Un círculo conocido en un plano vertical (u: aspecto, x e y de su centro en la imagen, radio en m), como función del ángulo → puntos
    en los ejes del ajuste. Su centro se pone en el rayo de su centro en la imagen, a la distancia del eje (la forma que se ve no depende de
    lo lejos que esté, solo de cómo se la mira). normal: "hacia_la_camara" (el plano mira a la cámara en planta) o [nx, ny] en los ejes del
    lugar (de la planta), que se giran con `giro` (radianes) a los del ajuste."""
    asp, uc, vc, r = u; f = abs(p[5]); C = np.array([0.0, -abs(p[0]), p[1]])
    d = _R(p[2], p[3], p[4]).T @ np.array([(uc - tam[0] / 2.0 - centro[0]) / f, (vc - tam[1] / 2.0 - centro[1]) / (asp * f), 1.0])
    c3 = C + d * abs(p[0]) / max(math.hypot(d[0], d[1]), 1e-9)
    if isinstance(normal, (list, tuple)):
        c, s = math.cos(giro), math.sin(giro); n = np.array([c * normal[0] - s * normal[1], s * normal[0] + c * normal[1]])
    else: n = (C - c3)[:2]
    n = n / max(np.linalg.norm(n), 1e-12); e1 = np.array([-n[1], n[0], 0.0]); e2 = np.array([0.0, 0.0, 1.0])
    return lambda t: c3 + abs(r) * (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2)


def _a_la_curva(proy, curva, M, muestras, limites):
    """Distancia con signo de cada marca M (L × 2) a una curva del espacio vista desde la cámara (curva: ángulos (L,) → puntos L × 3):
    la muestra más cercana y unos pasos de Gauss-Newton sobre el ángulo. limites: (lo, hi) del ángulo, o None si la curva es cerrada."""
    L = len(M); K = len(muestras)
    U = proy(curva(np.tile(muestras, L))).reshape(L, K, 2); t = muestras[np.argmin(np.sum((U - M[:, None, :]) ** 2, axis=2), axis=1)].astype(float); h = 1e-4
    for _ in range(5):
        Q = proy(curva(np.r_[t, t + h, t - h])); u0, d1 = Q[:L], (Q[L:2 * L] - Q[2 * L:]) / (2 * h)
        t = t - np.sum((u0 - M) * d1, axis=1) / np.maximum(np.sum(d1 * d1, axis=1), 1e-12)
        if limites is not None: t = np.clip(t, *limites)
    Q = proy(curva(np.r_[t, t + h, t - h])); u0, d1 = Q[:L], (Q[L:2 * L] - Q[2 * L:]) / (2 * h)
    nr = np.c_[-d1[:, 1], d1[:, 0]] / np.maximum(np.linalg.norm(d1, axis=1), 1e-12)[:, None]; return np.sum((M - u0) * nr, axis=1)


def _angulos_canonicos(cab, bal, gui):
    """Los mismos tres giros (cabeceo, alabeo, guiñada), escritos con el cabeceo entre −90° y 90° y los otros dos entre −180° y 180°."""
    v = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
    cab, bal, gui = v(cab), v(bal), v(gui)
    if abs(cab) > math.pi / 2: cab, bal, gui = v(math.pi - cab), v(bal + math.pi), v(gui + math.pi)
    return cab, bal, gui


def camara_posible(q, tam, z0=0.0, limites=LIMITES):
    """None si la cámara (q: distancia, altura, cabeceo, alabeo, guiñada, focal) cabe en los límites físicos; si no, por qué no."""
    cab, bal, gui = _angulos_canonicos(q[2], q[3], q[4]); h = float(q[1]) + float(z0); f = abs(float(q[5])); W = float(tam[0]); no = []
    if h < limites["altura_min"]: no.append(f"está {-h:.1f} m bajo el suelo")
    if abs(math.degrees(bal)) > limites["alabeo_max"]: no.append(f"está ladeada {abs(math.degrees(bal)):.0f}° (alabeo; el límite es {limites['alabeo_max']:.0f}°)")
    if abs(math.degrees(cab)) > limites["cabeceo_max"]: no.append(f"está inclinada {abs(math.degrees(cab)):.0f}° (cabeceo; el límite es {limites['cabeceo_max']:.0f}°)")
    if not limites["focal"][0] * W <= f <= limites["focal"][1] * W: no.append(f"tiene una focal de {f / W:.2f} veces el ancho de la imagen (fuera de {limites['focal'][0]}–{limites['focal'][1]})")
    return "cámara imposible: " + "; ".join(no) if no else None


def _marcas_de(a):
    """Las marcas de un anillo, por tipo: tangentes {"izq", "der"}, fijas {"lejos"} y sueltas (lista de puntos del arco: "cerca" y "puntos")."""
    m = a["marcas"]; tg = {k: np.asarray(m[k], float) for k in ("izq", "der") if m.get(k) is not None}
    fj = {k: np.asarray(m[k], float) for k in ("lejos",) if m.get(k) is not None}
    su = ([m["cerca"]] if m.get("cerca") is not None else []) + list(m.get("puntos") or [])
    return tg, fj, np.asarray(su, float).reshape(-1, 2)


def _todas_las_marcas(a):
    tg, fj, su = _marcas_de(a); return np.vstack([*tg.values(), *fj.values(), su]) if (tg or fj or len(su)) else np.zeros((0, 2))


def ajustar_conjunto(anillos, tam, arranques=None, giro=None, z0=0.0, limites=LIMITES, aspecto=1.0, centro=(0.0, 0.0), forma=None):
    """La cámara y lo que falte de cada anillo (ver _ajustar_conjunto). Con `forma` (una forma conocida marcada en la propia foto,
    {"tipo": "circulo", "puntos": [[x, y], …], "normal": "hacia_la_camara" | [nx, ny] en los ejes del lugar}), además el estiramiento
    vertical de la foto («aspecto»): se busca la cámara sin él y después se afina con él libre. Si no, la foto se toma con el `aspecto` y el
    `centro` (centro óptico corrido, en píxeles) que se den."""
    if forma is None or arranques is not None:
        return _ajustar_conjunto(anillos, tam, arranques=arranques, giro=giro, z0=z0, limites=limites, aspecto=aspecto, centro=centro, forma=forma)
    if forma.get("tipo") != "circulo": raise ValueError(f"forma conocida «{forma.get('tipo')}»: de momento solo se mide con un círculo")
    R0 = _ajustar_conjunto(anillos, tam, giro=giro, z0=z0, limites=limites, aspecto=aspecto, centro=centro)
    P = np.asarray(forma["puntos"], float); w = max(float(np.ptp(P[:, 0])), 1.0); out = []
    for sol in R0["soluciones"]:
        q = sol["q"]; extra = [float(np.ptp(P[:, 1])) / w, float(P[:, 0].mean()), float(P[:, 1].mean()), w / 2 * abs(q[0]) / abs(q[5])]
        out.append(_ajustar_conjunto(anillos, tam, arranques=list(q) + extra, giro=giro, z0=z0, limites=limites, centro=centro, forma=forma))
    mejor = dict(min(out, key=lambda u: u["error_px"])); mejor["soluciones"] = [o["soluciones"][0] for o in out]; return mejor


def _ajustar_conjunto(anillos, tam, arranques=None, giro=None, z0=0.0, limites=LIMITES, aspecto=1.0, centro=(0.0, 0.0), forma=None):
    """La cámara y lo que falte de cada anillo, todo a la vez. Cada anillo: {"radio": valor o None, "cota": valor o None, "marcas": {…}}.
    Las marcas pueden ser:
      "izq" y "der": donde el borde del anillo toca la silueta del cuerpo (a la izquierda y a la derecha en la imagen);
      "cerca": un punto cualquiera del arco que se ve (quien señala suele marcar el más alto o el más bajo);
      "puntos": puntos cualesquiera del arco que se ve (tres o más bastan para un anillo, sin decir cuál es cuál);
      "lejos": el punto de atrás de un círculo plano visto desde arriba.
    El ajuste mide la distancia de cada marca suelta al anillo visto desde la cámara (no a un punto fijo del anillo): así da igual dónde
    del arco esté la marca y que la torre esté fuera del centro de la foto.
    Sirve para un cilindro (dos anillos del mismo radio) y para círculos planos (una plaza de radio conocido y, sobre ella, una plataforma).
    Hace falta al menos un radio conocido (la escala) y una cota conocida (el cero), y más datos señalados que incógnitas.
    Un anillo que NO está en el eje (una visera corrida) lleva "centro": [dx, dy] en los ejes del lugar; entonces importa desde qué lado
    mira la cámara y ese giro (`giro`, en grados: lo que hay que girar los ejes del lugar para que la cámara quede en −y) sale del ajuste si
    no se da. Con "centro": "libre", lo corrido lo mide la foto.
    `arranques`: la cámara de la que partir (un solo ajuste, sin buscar). Si no, se busca desde varios arranques sacados de las propias
    marcas. Las cámaras fuera de los límites físicos (LIMITES) no se aceptan: si solo encaja una así, el resultado lleva "imposible" con el
    porqué. Devuelve dict(q, camara, anillos con su radio, cota y centro, giro, error_px, soluciones, ajuste: lo que hace falta para el
    margen: covarianza sin escalar, número de datos y de incógnitas, suma de cuadrados)."""
    if not any(a.get("radio") is not None for a in anillos) or not any(a.get("cota") is not None for a in anillos): raise ValueError("hace falta al menos un radio conocido y una cota conocida")
    n = len(anillos); inc = [(i, k) for i, a in enumerate(anillos) for k in ("radio", "cota") if a.get(k) is None]
    dados = [i for i, a in enumerate(anillos) if isinstance(a.get("centro"), (list, tuple)) and any(abs(float(x)) > 1e-9 for x in a["centro"])]
    libres = [i for i, a in enumerate(anillos) if a.get("centro") == "libre"]; con_giro = bool(dados) and giro is None
    M = [_marcas_de(a) for a in anillos]
    FP = np.asarray(forma["puntos"], float) if forma is not None else np.zeros((0, 2)); con_forma = forma is not None
    n_datos = sum(2 * len(tg) + 2 * len(fj) + len(su) for tg, fj, su in M) + len(FP); n_inc = 6 + len(inc) + (1 if con_giro else 0) + 2 * len(libres) + (4 if con_forma else 0)
    i_f = 6 + len(inc) + (1 if con_giro else 0) + 2 * len(libres)                  # dónde empiezan aspecto, centro (px) y radio (m) de la forma conocida
    if n_datos < n_inc + 1: raise ValueError("hay menos puntos señalados que incógnitas")
    # índices fijos de las marcas, para calcularlo todo de una vez
    tg_i = [(i, k, m) for i, (tg, _, _) in enumerate(M) for k, m in tg.items()]
    fj_i = [(i, m) for i, (_, fj, _) in enumerate(M) for m in fj.values()]
    su_ring = np.array([i for i, (_, _, su) in enumerate(M) for _ in su], int); su_m = np.vstack([su for _, _, su in M if len(su)]) if len(su_ring) else np.zeros((0, 2))
    S = np.linspace(-1.0, 1.0, 33)
    base = np.array([[float(a.get("radio") or 0.0), float(a.get("cota") or 0.0)] for a in anillos])
    centros_dados = np.zeros((n, 2))
    for i in dados: centros_dados[i] = list(map(float, anillos[i]["centro"]))

    def valores(u, g_ajuste=None):
        rz = base.copy()
        for (i, k), x in zip(inc, u): rz[i, 0 if k == "radio" else 1] = abs(x) if k == "radio" else x
        u = u[len(inc):]; lleva_g = con_giro and g_ajuste is None
        g = math.radians(giro) if giro is not None else g_ajuste if g_ajuste is not None else (u[0] if con_giro else 0.0)
        u = u[1:] if lleva_g else u; c, s = math.cos(g), math.sin(g)
        cen = np.c_[c * centros_dados[:, 0] - s * centros_dados[:, 1], s * centros_dados[:, 0] + c * centros_dados[:, 1]]    # en los ejes del ajuste
        for j, i in enumerate(libres): cen[i] = [u[2 * j], u[2 * j + 1]]
        return rz, cen, g

    def res(q, g_ajuste=None):
        p = q[:6]; rz, cen, g = valores(q[6:], g_ajuste); C = np.array([0.0, -abs(p[0]), p[1]])
        asp = q[i_f] if con_forma else aspecto; proy = lambda X: _proyecta_v(p, tam, X, asp, centro)
        rel = C[:2] - cen; D = np.maximum(np.hypot(rel[:, 0], rel[:, 1]), rz[:, 0] + 1e-9); fi = np.arctan2(rel[:, 1], rel[:, 0]); al = np.arccos(np.clip(rz[:, 0] / D, -1, 1))
        pt = lambda i, a: np.c_[cen[i, 0] + rz[i, 0] * np.cos(a), cen[i, 1] + rz[i, 0] * np.sin(a), rz[i, 1] + 0 * a]
        out = []
        if tg_i:                                                      # tangentes: la de menos x en la imagen es «izq»
            U = proy(np.vstack([pt(np.arange(n), fi - al), pt(np.arange(n), fi + al)])); A, B = U[:n], U[n:]
            izq = np.where((A[:, 0] <= B[:, 0])[:, None], A, B); der = np.where((A[:, 0] <= B[:, 0])[:, None], B, A)
            for i, k, m in tg_i: out.append((izq if k == "izq" else der)[i] - m)
        if fj_i:
            U = proy(pt(np.arange(n), fi + math.pi))
            for i, m in fj_i: out.append(U[i] - m)
        out = list(np.concatenate(out)) if out else []
        if len(su_ring):                                              # sueltas: distancia al arco visto, con signo
            r = su_ring; a = fi[r][:, None] + al[r][:, None] * S[None, :]; L = len(r); K = len(S)
            U = proy(np.c_[(cen[r, 0][:, None] + rz[r, 0][:, None] * np.cos(a)).ravel(), (cen[r, 1][:, None] + rz[r, 0][:, None] * np.sin(a)).ravel(),
                                          np.repeat(rz[r, 1], K)]).reshape(L, K, 2)
            t = a[np.arange(L), np.argmin(np.sum((U - su_m[:, None, :]) ** 2, axis=2), axis=1)]; lo, hi = fi[r] - al[r], fi[r] + al[r]; h = 1e-4
            for _ in range(4):                                        # Gauss-Newton sobre el ángulo del punto más cercano
                P3 = np.vstack([pt(r, t), pt(r, t + h), pt(r, t - h)]); Q = proy(P3); u0, up, um = Q[:L], Q[L:2 * L], Q[2 * L:]
                d1 = (up - um) / (2 * h); t = np.clip(t - np.sum((u0 - su_m) * d1, axis=1) / np.maximum(np.sum(d1 * d1, axis=1), 1e-12), lo, hi)
            P3 = np.vstack([pt(r, t), pt(r, t + h), pt(r, t - h)]); Q = proy(P3); u0, d1 = Q[:L], (Q[L:2 * L] - Q[2 * L:]) / (2 * h)
            nr = np.c_[-d1[:, 1], d1[:, 0]] / np.maximum(np.linalg.norm(d1, axis=1), 1e-12)[:, None]; e = su_m - u0
            dn = np.sum(e * nr, axis=1); dist = np.linalg.norm(e, axis=1)
            out += list(np.where(np.abs(dist - np.abs(dn)) < 1e-6 + 0.05 * dist, dn, np.sign(dn + 1e-12) * dist))
        if con_forma: out += list(_a_la_curva(proy, _circulo_de_frente(p, q[i_f:i_f + 4], tam, centro, forma.get("normal", "hacia_la_camara"), g), FP,
                                               np.linspace(0, 2 * math.pi, 48, endpoint=False), None))
        return np.asarray(out, float)

    n_marcas = sum(len(tg) + len(fj) + len(su) for tg, fj, su in M)
    err = lambda f: float(np.sqrt(np.sum(np.square(f)) / max(n_marcas, 1)))
    escala = lambda q0, g: [max(abs(q0[0]), 1.0), 10.0, 0.2, 0.2, 0.2, abs(q0[5])] + [5.0] * len(inc) + ([0.5] if g else []) + [2.0] * (2 * len(libres)) + ([0.05, 20.0, 20.0, 1.0] if con_forma else [])

    def resolver(q0, g_fijo=None, tope=None):
        f = (lambda q: res(q, g_fijo)) if g_fijo is not None else res
        try: r = least_squares(f, q0, x_scale=escala(q0, con_giro and g_fijo is None), method="lm", max_nfev=tope)
        except (ValueError, np.linalg.LinAlgError): return None
        return r

    def una(r):
        q = np.array(r.x, float); q[2], q[3], q[4] = _angulos_canonicos(q[2], q[3], q[4]); rz, cen, g = valores(q[6:]); J = r.jac
        try: cov = np.linalg.pinv(J.T @ J)
        except np.linalg.LinAlgError: cov = np.full((len(q), len(q)), np.nan)
        V = [dict(radio=float(x[0]), cota=float(x[1]), centro=[float(c[0]), float(c[1])]) for x, c in zip(rz, cen)]
        return dict(q=q.tolist(), error_px=round(err(r.fun), 3), camara=dict(distancia=abs(q[0]), altura=float(q[1]), focal=abs(q[5]), cabeceo=math.degrees(q[2]),
                                                                              alabeo=math.degrees(q[3]), guinada=math.degrees(q[4])),
                    anillos=V, giro=math.degrees(g) % 360, imposible=camara_posible(q, tam, z0, limites), aspecto=float(q[i_f]) if con_forma else float(aspecto), centro=list(map(float, centro)),
                    ajuste=dict(cov=cov.tolist(), datos=int(len(r.fun)), incognitas=int(len(q)), suma=float(np.sum(np.square(r.fun))), inc=[list(x) for x in inc],
                                giro_en=(6 + len(inc)) if con_giro else None, aspecto_en=i_f if con_forma else None, base=i_f))

    if arranques is not None:
        r = resolver(np.asarray(arranques, float))
        if r is None: raise ValueError("no se ha podido ajustar la cámara")
        out = una(r); out["soluciones"] = [dict(out)]; return out

    # ---- arranques sacados de las marcas ----
    W, H = tam; ic = next(i for i, a in enumerate(anillos) if a.get("cota") is not None); zc = float(anillos[ic]["cota"])
    ir = next(i for i, a in enumerate(anillos) if a.get("radio") is not None); rr = float(anillos[ir]["radio"])
    def forma(i):
        """Ancho (px), centro y achatamiento con signo (+: el arco se ve por arriba, la cámara está por encima del anillo) de un anillo."""
        P = _todas_las_marcas(anillos[i]); a, b = P[np.argmin(P[:, 0])], P[np.argmax(P[:, 0])]; w = max(float(b[0] - a[0]), 1.0); t = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        dv = (P - a) @ np.array([-t[1], t[0]]); k = int(np.argmax(np.abs(dv))); return w, (a + b) / 2, float(dv[k]) / (w / 2)
    wr, _, _ = forma(ir); _, mc, ac = forma(ic)

    def arranque(f0, h_rel):
        d0 = f0 * 2 * rr / wr; h0 = zc + h_rel * d0
        def apunta(x):                                                # cabeceo y guiñada con los que el pie del eje cae donde está su anillo
            return _proyecta_v([d0, h0, x[0], 0.0, x[1], f0], tam, [[0.0, 0.0, zc]])[0] - mc
        ang = least_squares(apunta, [0.0, 0.0]).x
        u0 = []
        for i, k in inc:
            w, cm, _ = forma(i)
            u0.append(w * d0 / (2 * f0) if k == "radio" else zc + (mc[1] - cm[1]) * d0 / f0)
        return [d0, h0, ang[0], 0.0, ang[1], f0] + u0

    ac = float(np.clip(ac, -1.5, 1.5)); h_rels = [ac] + ([0.01] if abs(ac - 0.01) > 0.05 else [0.4])      # la altura, del achatamiento del anillo del cero
    candidatos = []
    for f0, hr in [(f0, hr) for f0 in (1.0 * max(tam), 0.6 * max(tam), 2.0 * max(tam), 3.5 * max(tam)) for hr in h_rels]:
        r = resolver(np.array(arranque(f0, hr) + [0.0] * (2 * len(libres)), float), g_fijo=0.0 if con_giro else None, tope=400)
        if r is None: continue
        candidatos.append(r)
        posible = con_giro or not camara_posible(r.x, tam, z0, limites)
        if posible and err(r.fun) < 0.05: break                       # encaja del todo (y es posible): no hace falta buscar más
        if posible and sum(abs(err(x.fun) - err(r.fun)) <= 1e-4 * (1 + err(r.fun)) and np.allclose(x.x[:6], r.x[:6], rtol=1e-3, atol=1e-3) for x in candidatos) >= 2: break   # dos arranques en la misma cámara
    if not candidatos: raise ValueError("no se ha podido ajustar la cámara")
    todas = []
    if con_giro:                                                      # con un anillo corrido: el giro, desde ocho arranques y la mejor cámara sin él
        base_q = sorted(candidatos, key=lambda r: err(r.fun))[0].x; q6, resto = list(base_q[:6 + len(inc)]), list(base_q[6 + len(inc):])
        for g0 in [k * math.pi / 4 for k in range(8)]:
            r = resolver(np.array(q6 + [g0] + resto, float))
            if r is not None: todas.append(r)
    else: todas = candidatos
    if not todas: raise ValueError("no se ha podido ajustar la cámara")
    U = sorted((una(r) for r in todas), key=lambda u: u["error_px"]); mejor = U[0]
    if mejor["imposible"]:                                            # la que mejor encaja no puede ser: ¿hay otra posible que encaje casi igual?
        posibles = [u for u in U if not u["imposible"]]
        if posibles and posibles[0]["error_px"] <= mejor["error_px"] + max(1.0, mejor["error_px"]): mejor = posibles[0]
    sol = []
    if con_giro:          # con un anillo corrido puede haber dos cámaras que lo ven igual (el corrimiento hacia la cámara o hacia atrás)
        for u in U:
            if u["error_px"] > max(1.0, 1.5 * mejor["error_px"] + 0.3): break
            if u["imposible"] and not mejor["imposible"]: continue
            if all(abs((u["giro"] - x["giro"] + 180) % 360 - 180) > 10 for x in sol): sol.append(u)
    out = dict(mejor); out["soluciones"] = sol or [dict(mejor)]; return out


def margen_de_ajuste(R, error_px=None, confianza=0.95, indices=None):
    """El margen de cada radio y cota que mide el ajuste, sacado del propio ajuste: del error que queda tras ajustar, contando las
    incógnitas (s² = suma de cuadrados / (datos − incógnitas)), y de cómo se mueve cada medida con las marcas (la covarianza). Si quien
    señala dice que se equivoca más de lo que queda (`error_px`), manda lo suyo: nunca se da un margen más estrecho que lo que él dice.
    Devuelve dict(aceptado, encaje_px, sigma_px, camara, anillos=[{"radio": {valor, min, max}, "cota": {…}}])."""
    from scipy.stats import t as student
    A = R["ajuste"]; libres = A["datos"] - A["incognitas"]; s = math.sqrt(A["suma"] / libres) if libres > 0 else 0.0
    s = max(s, float(error_px or 0.0)); k = float(student.ppf(0.5 + confianza / 2, max(libres, 1))); cov = np.asarray(A["cov"], float)
    if indices is not None:                                           # el margen de otras incógnitas del ajuste (p. ej. el estiramiento)
        return [dict(valor=float(R["q"][i]), min=float(R["q"][i] - k * s * math.sqrt(max(float(cov[i, i]), 0.0))), max=float(R["q"][i] + k * s * math.sqrt(max(float(cov[i, i]), 0.0))))
                for i in indices]
    sd = {tuple(x): math.sqrt(max(float(cov[6 + j, 6 + j]), 0.0)) * s for j, x in enumerate(A["inc"])}; out = []
    for i, v in enumerate(R["anillos"]):
        e = {}
        for c in ("radio", "cota"):
            d = k * sd.get((i, c), 0.0); e[c] = dict(valor=float(v[c]), min=float(v[c] - d), max=float(v[c] + d))
        out.append(e)
    return dict(aceptado=True, encaje_px=R["error_px"], sigma_px=round(s, 3), camara={k: round(float(x), 1) for k, x in R["camara"].items()}, anillos=out)


def medir_conjunto(anillos, tam, error_px=1.5, n=80, semilla=0, encaje_max=None, margenes=None, giro=None, arranques=None):
    """Lo mismo con margen: se repite moviendo las marcas (y lo conocido, dentro de `margenes`: lista paralela de {"radio": ±, "cota": ±}).
    `arranques`: la cámara de la que partir (la solución elegida cuando hay dos)."""
    rng = np.random.default_rng(semilla); R0 = ajustar_conjunto(anillos, tam, arranques=arranques, giro=giro)
    if encaje_max is None: encaje_max = max(3.0, 3.0 * error_px)    # lo que se tolera de desajuste va con lo fino que señala quien señala
    if R0["error_px"] > encaje_max: return dict(aceptado=False, encaje_px=R0["error_px"], motivo=f"los contornos señalados no encajan con lo que se sabe de esas piezas (se apartan {R0['error_px']:.0f} px)")
    S = []
    for _ in range(n):
        A = []
        for i, a in enumerate(anillos):
            g = (margenes or [{}] * len(anillos))[i]; b = dict(a, marcas={k: (np.asarray(v, float) + rng.normal(0, error_px / 2, 2)).tolist() for k, v in a["marcas"].items()})
            for k in ("radio", "cota"):
                if a.get(k) is not None and g.get(k): b[k] = a[k] + rng.uniform(-g[k], g[k])
            A.append(b)
        try: S.append([[v["radio"], v["cota"]] for v in ajustar_conjunto(A, tam, arranques=R0["q"], giro=giro)["anillos"]])
        except ValueError: continue
    S = np.array(S); out = []
    for i, v in enumerate(R0["anillos"]): out.append({k: dict(valor=float(v[k]), min=float(np.percentile(S[:, i, j], 2.5)), max=float(np.percentile(S[:, i, j], 97.5))) for j, k in enumerate(("radio", "cota"))})
    return dict(aceptado=True, encaje_px=R0["error_px"], camara={k: round(float(x), 1) for k, x in R0["camara"].items()}, anillos=out)


# ---------- en un proyecto: de lo señalado a medidas para el tablero ----------
def leer_proyecto(carpeta):
    """`anillos.json`: {"lecturas": [{"foto", "tamano": [ancho, alto], "epoca"?, "referencia": id, "marcas": {…seis puntos…}, "error_al_senalar_px"?,
    "anillos": [{"pieza": id, "borde": "arriba" | "abajo", "izq": [x, y], "der": [x, y]}]}]}. La referencia tiene que tener en el tablero radio,
    base y cota superior medidos. De cada anillo sale el radio de su pieza y la cota de ese borde; lo que el tablero ya sepa de él se fija.
    Escribe `anillos_lecturas.json`. No necesita la imagen: solo los puntos."""
    import json, os
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    A = (lee("anillos.json") or {}).get("lecturas", []); E = lee("tablero_estado.json"); L, M = [], []
    if not A or not E: return L, M
    V = {(v["pieza"], v["variable"]): v for v in E["variables"]}
    def sabido(p, k):
        v = V.get((p, k)); return v if v and v["min"] is not None and v["estado"] in ("acotada", "cerrada") else None
    ajeno_ = lambda v: v if v and not all(str(k).startswith("anillos@") for k in v["mecanismos"]) else None
    for a in [x for x in A if x.get("conjunto")]:                  # varios anillos a la vez (también círculos planos): {"conjunto": [{"pieza", "borde", "marcas", "cota_convenio"?}]}
        esp, mar, apoyo = [], [], set()
        for x in a["conjunto"]:
            var = "zt" if x["borde"] == "arriba" else "z"; r = ajeno_(sabido(x["pieza"], "radio")); c = ajeno_(sabido(x["pieza"], var)); medio = lambda v: (v["min"] + v["max"]) / 2
            cota = medio(c) if c else x.get("cota_convenio")          # «este borde está en el suelo»: el cero de alturas es un convenio que declara quien señala
            esp.append(dict(radio=medio(r) if r else None, cota=cota, marcas=x["marcas"])); mar.append(dict(radio=(r["max"] - r["min"]) / 2 if r else 0, cota=(c["max"] - c["min"]) / 2 if c else 0))
            for v in (r, c): apoyo |= set(v["mecanismos"]) if v else set()
        try: R = medir_conjunto(esp, tuple(a["tamano"]), a.get("error_al_senalar_px", 1.5), margenes=mar)
        except ValueError as e: R = dict(aceptado=False, motivo=str(e))
        L.append(dict(R, foto=a["foto"]))
        if not R.get("aceptado"): continue
        fu = os.path.splitext(a["foto"])[0]
        for x, e0, res in zip(a["conjunto"], esp, R["anillos"]):
            for var, clave in (("radio", "radio"), ("zt" if x["borde"] == "arriba" else "z", "cota")):
                if e0[clave] is not None: continue
                d = res[clave]; M.append(dict(id=f"{fu}:{x['pieza']}.{var}", pieza=x["pieza"], variable=var, min=round(d["min"], 2), max=round(d["max"], 2), valor=round(d["valor"], 2), fuente=fu,
                                              metodo="contorno_de_varios_anillos", lector="revolucion", mecanismo=f"anillos@{fu}", apoyada_en=sorted(apoyo - {"convenio"}), epoca=a.get("epoca")))
    for a in [x for x in A if not x.get("conjunto")]:
        ref = {k: sabido(a["referencia"], k) for k in ("radio", "z", "zt")}; faltan = [k for k, v in ref.items() if v is None]
        if faltan: L.append(dict(foto=a["foto"], aceptado=False, motivo="el tablero no sabe todavía de la referencia: " + ", ".join(faltan))); continue
        rango = lambda v: (v["min"], v["max"]); lista = []
        for x in a["anillos"]:
            ajeno = lambda v: v if v and not all(str(k).startswith("anillos@") for k in v["mecanismos"]) else None      # lo que solo se sabe por esta misma lectura no cuenta como sabido: si no, se pisa a sí misma
            r = ajeno(sabido(x["pieza"], "radio")); c = ajeno(sabido(x["pieza"], "zt" if x["borde"] == "arriba" else "z"))
            lista.append(dict(nombre=x["pieza"], izq=x["izq"], der=x["der"], radio=(r["min"] + r["max"]) / 2 if r else None, cota=(c["min"] + c["max"]) / 2 if c and r is None else None))
        try: R = medir_anillos(a["marcas"], tuple(a["tamano"]), rango(ref["radio"]), rango(ref["z"]), rango(ref["zt"]), lista, a.get("error_al_senalar_px", 1.5))
        except ValueError as e: R = dict(aceptado=False, motivo=str(e))
        L.append(dict(R, foto=a["foto"], referencia=a["referencia"]))
        if not R.get("aceptado"): continue
        apoyo = sorted({m for v in ref.values() for m in v["mecanismos"]} - {"convenio"}); fu = os.path.splitext(a["foto"])[0]
        for x, pedido, res in zip(a["anillos"], lista, R["anillos"]):
            for var, clave, fijo in (("radio", "radio", pedido["radio"]), ("zt" if x["borde"] == "arriba" else "z", "cota", pedido["cota"])):
                if fijo is not None: continue                       # lo que ya se sabía se usó para afinar lo otro: no se devuelve como medida nueva
                d = res[clave]; M.append(dict(id=f"{fu}:{x['pieza']}.{var}", pieza=x["pieza"], variable=var, min=round(d["min"], 2), max=round(d["max"], 2), valor=round(d["valor"], 2), fuente=fu,
                                              metodo="contorno_de_un_cuerpo_redondo", lector="revolucion", mecanismo=f"anillos@{fu}:{a['referencia']}", apoyada_en=apoyo, epoca=a.get("epoca")))
    json.dump(dict(formato=1, lecturas=L, medidas=M), open(os.path.join(carpeta, "anillos_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    return L, M
