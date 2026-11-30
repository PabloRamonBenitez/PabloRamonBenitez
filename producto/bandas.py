"""Contador de plantas por BANDAS HORIZONTALES (forjados, balcones), no por ventanas.
Desarrollado SOLO con la mitad de desarrollo de las fotos nuevas del Salut (entrenamiento/reparto_bandas.json) y F09/F01/F02/F14.
v2 (tras ver la 1.ª versión en desarrollo): perfil de BRILLO (un ciclo por planta: banda blanca/hueco oscuro; los bordes daban dos
por forjado), y búsqueda de la FRANJA vertical con la periodicidad más fuerte (la franja central de todo el edificio caía en
vecinos cuando el barril es pequeño o está a un lado). plantas = bandas − 1 (las plantas son los huecos entre forjados).
VERSIÓN CONGELADA (30/11) antes de evaluar la prueba: plantas = round(ciclos − 2), ciclos = longitud de la zona que oscila con
periodo P (Gabor 1D, amplitud > 35 %) / P. Elegida en desarrollo: 7/20 exactas, 15/20 a ±1 (la cadena de picos: 6 y 10)."""
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import find_peaks


def _ac_pico(q, lo, hi):
    q = q - ndi.uniform_filter1d(q, max(5, len(q) // 6)); q = q - q.mean()
    if len(q) < 3 * lo or q.std() < 1e-6: return None, 0.0
    ac = np.correlate(q, q, "full")[len(q) - 1:]; ac /= ac[0] + 1e-9
    pk, _ = find_peaks(ac[:min(hi, len(ac))], height=0.1)
    pk = [k for k in pk if k >= lo]
    if not pk: return None, 0.0
    k = pk[0] if ac[pk[0]] > 0.6 * max(ac[j] for j in pk) else max(pk, key=lambda j: ac[j])   # primer pico fuerte (evita el doble)
    return int(k), float(ac[k])


def franja(g, ed, n=16):
    """Franja vertical (anchura W/8) con la periodicidad vertical de brillo más fuerte dentro del edificio."""
    H, W = g.shape; w = max(8, W // 8); mejor = None
    for a in range(0, W - w + 1, max(1, W // n)):
        sub = ed[:, a:a + w]; filas = np.where(sub.mean(1) > 0.6)[0]
        if len(filas) < H // 10: continue
        y0, y1 = filas.min(), filas.max()
        q = (g[y0:y1 + 1, a:a + w] * sub[y0:y1 + 1]).sum(1) / np.maximum(sub[y0:y1 + 1].sum(1), 1)
        P, f = _ac_pico(q, max(4, H // 100), max(8, (y1 - y0) // 3))
        if P and (mejor is None or f > mejor[0]): mejor = (f, a, w, P, y0, y1)
    return mejor


def cadena(q, P, tol=0.25):
    s = ndi.gaussian_filter1d(q, max(1.0, P / 4)); s = s - ndi.uniform_filter1d(s, max(3, int(2.5 * P)))   # σ=P/4: un pico por planta (forjado+antepecho se funden)
    pk, _ = find_peaks(s, distance=max(2, int(0.6 * P)), prominence=0.15 * (np.percentile(s, 95) - np.percentile(s, 5) + 1e-9))
    mejor = []
    for i in range(len(pk)):
        cad = [pk[i]]; d = P
        while True:
            c = [x for x in pk if x > cad[-1] and abs((x - cad[-1]) - d) <= tol * d]
            if not c: break
            x = min(c, key=lambda x: abs((x - cad[-1]) - d)); d = 0.5 * d + 0.5 * (x - cad[-1]); cad.append(x)
        if len(cad) > len(mejor): mejor = cad
    return mejor


def zona_periodica(g, ed):
    """v3: mapa de energía de bandas horizontales. Para cada longitud de onda λ, filtro paso-banda VERTICAL (diferencia de
    gaussianas en y) y energía local; se elige la λ con la zona de energía más concentrada; la zona = componente mayor."""
    H, W = g.shape; mejor = None
    for lam in np.geomspace(max(8, H / 60), H / 6, 10):
        r = ndi.gaussian_filter1d(g, lam / 6, axis=0) - ndi.gaussian_filter1d(g, lam / 2, axis=0)
        E = ndi.gaussian_filter(r * r, (lam, lam / 2)) * ed
        u = E > 0.4 * np.percentile(E, 99.5)
        lab, n = ndi.label(u)
        if n == 0: continue
        k = 1 + int(np.argmax(ndi.sum(np.ones_like(lab), lab, range(1, n + 1)))); comp = lab == k
        ys, xs = np.nonzero(comp); punt = float(E[comp].mean()) * np.sqrt(comp.sum()) / lam ** 0.5
        if mejor is None or punt > mejor[0]: mejor = (punt, lam, ys.min(), ys.max(), xs.min(), xs.max())
    return mejor


def cuenta(img, mask):
    g = ndi.gaussian_filter(np.asarray(img.convert("L"), np.float32), 1.0); ed = mask != 0
    z = zona_periodica(g, ed)
    if not z: return dict(bandas=0, plantas=0, ciclos=0, periodo_px=None, picos=[], franja=None)
    _, lam, y0, y1, x0, x1 = z; w = x1 - x0; a, b = int(x0 + 0.3 * w), int(x1 - 0.3 * w) + 1
    m = max(2, int(0.5 * lam)); y0, y1 = max(0, y0 - m), min(g.shape[0] - 1, y1 + m)
    q = g[y0:y1 + 1, a:b].mean(1)
    P, fu = _ac_pico(q, max(4, g.shape[0] // 100), max(8, len(q) // 3))       # periodo libre (no atado a λ)
    if not P: return dict(bandas=0, plantas=0, ciclos=0, periodo_px=None, picos=[], franja=[a, b], zona=[int(y0), int(y1)])
    c = [int(x + y0) for x in cadena(q, P)]
    paso = float(np.polyfit(range(len(c)), c, 1)[0]) if len(c) >= 3 else None
    # variante «demodulación»: amplitud local de la oscilación de periodo P (filtro de Gabor 1D); zona periódica = amplitud > 35 % del máximo
    t = np.arange(-2 * P, 2 * P + 1); gab = np.exp(-0.5 * (t / P) ** 2) * np.exp(2j * np.pi * t / P)
    qq = q - ndi.uniform_filter1d(q, max(3, int(2.5 * P))); amp = np.abs(np.convolve(qq, gab, "same"))
    zz = np.where(amp > 0.35 * amp.max())[0]; ciclos = (zz.max() - zz.min()) / P if len(zz) else 0
    return dict(bandas=len(c), plantas_cadena=max(len(c) - 1, 0), plantas=int(max(round(ciclos - 2), 0)), ciclos=round(float(ciclos), 2), periodo_px=P, lam=round(float(lam), 1), fuerza=round(fu, 2), paso_px=None if paso is None else round(paso, 2), picos=c, franja=[int(a), int(b)], zona=[int(y0), int(y1)])
