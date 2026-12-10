"""El CONTADOR: un segundo paso entrenado, pequeño, que lee los mapas de probabilidad del segmentador (proceso/algoritmo.py, mapa) y
cuenta: una densidad de centros de ventana (su suma es el número de ventanas) y una densidad de centros de fila a lo largo del alto (su
suma es el número de filas de ventanas, que es el de plantas con huecos). Contar por densidad no depende de que cada ventana salga como
una mancha separada, que es donde fallaban las reglas sobre manchas.

Qué es una ventana y qué es una fila (ventanas_verdad, filas_verdad) es lo mismo que mide el examen (evaluaciones/examen_algoritmo.py):
cada mancha de ventana de la etiqueta y las filas de dos ventanas o más que se solapan en alto.
Se entrena con entrenamiento/entrenar_contador.py; sus pesos van dentro del archivo del modelo registrado (prefijo «contador.»)."""
import hashlib, json, os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); MODELOS = os.path.join(AQUI, "..", "modelos")
_CACHE = {}


def ventanas_verdad(lb, V=2):
    """Las ventanas de una etiqueta: cajas [x0, y0, x1, y1] de cada mancha (8 vecinos), sin las motas (menos del 10 % del área mediana)."""
    from scipy import ndimage as ndi
    L, n = ndi.label(lb == V, structure=np.ones((3, 3)))
    if not n: return []
    areas = ndi.sum(np.ones_like(L), L, index=np.arange(1, n + 1)); minimo = max(12.0, 0.1 * float(np.median(areas)))
    return [[s[1].start, s[0].start, s[1].stop, s[0].stop] for s, a in zip(ndi.find_objects(L), areas) if a >= minimo]


def filas_verdad(cajas):
    """Filas de ventanas: una ventana entra en una fila si se solapa en alto con ella al menos la mitad de la menor de las dos alturas.
    Cuentan las filas de dos ventanas o más. Devuelve [(y_centro, n_ventanas)] de arriba abajo."""
    filas = []
    for x0, y0, x1, y1 in sorted(cajas, key=lambda c: (c[1] + c[3]) / 2):
        for f in filas:
            a, b = float(np.median(f["y0"])), float(np.median(f["y1"]))
            if min(y1, b) - max(y0, a) >= 0.5 * min(y1 - y0, b - a): f["y0"].append(y0); f["y1"].append(y1); break
        else: filas.append(dict(y0=[y0], y1=[y1]))
    return sorted(((float(np.median(f["y0"])) + float(np.median(f["y1"]))) / 2, len(f["y0"])) for f in filas if len(f["y0"]) >= 2)


def red(c=32):
    """La red: unas convoluciones con huecos crecientes sobre las 12 probabilidades; una cabeza da la densidad de ventanas (alto × ancho)
    y otra, sobre la media y el máximo de cada fila de píxeles, la densidad de filas (alto)."""
    import torch, torch.nn as nn

    class Contador(nn.Module):
        def __init__(s):
            super().__init__()
            capa = lambda i, o, d: nn.Sequential(nn.Conv2d(i, o, 3, padding=d, dilation=d), nn.GroupNorm(8, o), nn.ReLU())
            s.cuerpo = nn.Sequential(capa(12, c, 1), capa(c, c, 2), capa(c, c, 4), capa(c, c, 8), capa(c, c, 1))
            s.ventanas = nn.Conv2d(c, 1, 1)
            capa1 = lambda i, o, d: nn.Sequential(nn.Conv1d(i, o, 5, padding=2 * d, dilation=d), nn.GroupNorm(8, o), nn.ReLU())
            s.filas = nn.Sequential(capa1(2 * c, c, 1), capa1(c, c, 2), capa1(c, c, 4), capa1(c, c, 8), nn.Conv1d(c, 1, 1))
            nn.init.constant_(s.ventanas.bias, -9.0); nn.init.constant_(s.filas[-1].bias, -5.0)          # empieza contando casi nada

        def forward(s, P):
            f = s.cuerpo(P)
            d = nn.functional.softplus(s.ventanas(f))[:, 0]
            g = torch.cat([f.mean(3), f.amax(3)], 1)
            r = nn.functional.softplus(s.filas(g))[:, 0]
            return d, r
    return Contador()


def cargar():
    """El contador registrado o None. Sus pesos van en el MISMO archivo que el segmentador (modelos/registro.json, una sola huella),
    con el prefijo «contador.»: es un solo modelo en dos pasos."""
    if "red" not in _CACHE:
        import torch
        from safetensors.torch import load_file
        R = json.load(open(os.path.join(MODELOS, "registro.json"), encoding="utf-8")); archivo = os.path.join(MODELOS, R["archivo"])
        h = hashlib.sha256(open(archivo, "rb").read()).hexdigest()
        if h != R["sha256"]: raise RuntimeError(f"el archivo del modelo ({R['archivo']}) no tiene la huella del registro")
        W = {k[len("contador."):]: v.float() for k, v in load_file(archivo).items() if k.startswith("contador.")}
        if not W: _CACHE["red"] = None
        else:
            m = red(R.get("contador", {}).get("canales", 32)); m.load_state_dict(W); m.eval(); _CACHE["red"] = (m, h)
    return _CACHE["red"]


def picos(r, umbral=0.5, sep=3):
    """Centros de fila: máximos locales de la densidad de filas cuya masa alrededor (±sep) pasa del umbral."""
    out = []
    for i in range(len(r)):
        a, b = max(0, i - sep), min(len(r), i + sep + 1)
        if r[i] == r[a:b].max() and r[a:b].sum() >= umbral and (not out or i - out[-1] > sep): out.append(i)
    return out


def picos_2d(d, k, radio=2):
    """Los k centros de ventana: máximos locales de la densidad (en ±radio px), los de más masa alrededor primero. Devuelve [(y, x)]."""
    from scipy import ndimage as ndi
    masa = ndi.uniform_filter(d, 2 * radio + 1) * (2 * radio + 1) ** 2
    pico = (d == ndi.maximum_filter(d, 2 * radio + 1)) & (d > 0)
    ys, xs = np.nonzero(pico); orden = np.argsort(-masa[ys, xs])
    return [(int(ys[i]), int(xs[i])) for i in orden[:k]]


def contar_mapa(P, m=None):
    """Lo que cuenta la red en un mapa P (12, alto, ancho) a la escala de entrada: {ventanas, filas, densidad, densidad_filas}."""
    import torch
    m = m or cargar()[0]
    with torch.no_grad(): d, r = m(torch.from_numpy(np.ascontiguousarray(P, np.float32))[None])
    d, r = d[0].numpy(), r[0].numpy()
    return dict(ventanas=float(d.sum()), filas=float(r.sum()), densidad=d, densidad_filas=r)


# ---------------------------------------------------------------------------------------------------------------------------------
# Contar desde la imagen (D33): una cabeza sobre el codificador del segmentador, con la foto entera de la fachada enderezada
# ---------------------------------------------------------------------------------------------------------------------------------
S_CABEZA, L_PERFIL, PLANTAS_MAX = 384, 24, 15


def perfil_imagen(enc, img, MEAN, STD):
    """Rasgos de la foto entera para la cabeza: aplastada a 384 × 384; de las etapas 3 y 4 del codificador, la media y el máximo de cada
    fila (perfil a lo alto, llevado a L_PERFIL puntos). Devuelve (canales, L_PERFIL) float32."""
    import cv2, torch
    x = cv2.resize(np.ascontiguousarray(img), (S_CABEZA, S_CABEZA), interpolation=cv2.INTER_AREA)
    t = torch.from_numpy(((x.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1).copy())[None]
    with torch.no_grad(): hs = enc(pixel_values=t, output_hidden_states=True).hidden_states
    perf = []
    for h in hs[2:4]:
        h = h[0]; a = torch.cat([h.mean(2), h.amax(2)], 0)[None]
        perf.append(torch.nn.functional.interpolate(a, size=L_PERFIL, mode="linear", align_corners=False)[0].numpy())
    return np.concatenate(perf, 0).astype(np.float32)


def red_cabeza(c_in, c=128):
    """La cabeza: convoluciones a lo alto sobre el perfil y una clase por número de plantas (0..PLANTAS_MAX) más el logaritmo de las
    ventanas."""
    import torch.nn as nn
    return nn.Sequential(nn.Conv1d(c_in, c, 3, padding=1), nn.GroupNorm(8, c), nn.ReLU(), nn.Dropout(0.2),
                         nn.Conv1d(c, c, 3, padding=2, dilation=2), nn.GroupNorm(8, c), nn.ReLU(),
                         nn.Conv1d(c, c, 3, padding=4, dilation=4), nn.GroupNorm(8, c), nn.ReLU(),
                         nn.AdaptiveAvgPool1d(1), nn.Flatten(), nn.Linear(c, PLANTAS_MAX + 2))


def cargar_cabeza():
    """La cabeza registrada (pesos «plantas.*» en el archivo del modelo, con su media y su desviación) o None."""
    if "cabeza" not in _CACHE:
        import torch
        from safetensors.torch import load_file
        R = json.load(open(os.path.join(MODELOS, "registro.json"), encoding="utf-8")); archivo = os.path.join(MODELOS, R["archivo"])
        W = {k[len("plantas."):]: v.float() for k, v in load_file(archivo).items() if k.startswith("plantas.")}
        if not W: _CACHE["cabeza"] = None
        else:
            mu, sd = W.pop("mu"), W.pop("sd"); m = red_cabeza(mu.shape[1]); m.load_state_dict(W); m.eval(); _CACHE["cabeza"] = (m, mu, sd)
    return _CACHE["cabeza"]


def plantas_imagen(enc, img, MEAN, STD, cabeza=None):
    """(plantas, ventanas) que da la cabeza para la foto entera de una fachada enderezada; None si no hay cabeza registrada."""
    import torch
    c = cabeza or cargar_cabeza()
    if c is None: return None
    m, mu, sd = c; x = (torch.from_numpy(perfil_imagen(enc, img, MEAN, STD))[None] - mu) / sd
    with torch.no_grad(): o = m(x)[0]
    return int(o[:PLANTAS_MAX + 1].argmax()), float(torch.expm1(o[-1]))
