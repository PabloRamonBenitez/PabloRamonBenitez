"""Asistente de dos clics (algoritmo de referencia; la página web hace lo mismo en JavaScript).
Entrada: foto y dos clics (primer y último forjado del cuerpo a medir). Salida: nº de plantas entre ellos, paso en px,
posiciones de cada forjado y, con la altura de planta conocida, la escala m/px.
Pasos: franja vertical centrada en los clics → perfil de brillo → periodo por autocorrelación en el rango que permite
la distancia entre clics (2–14 plantas) → n = round(d / P) → paso = d / n (los extremos los fija la persona)."""
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import find_peaks


def mide(gray, p1, p2, planta_m=None, n_forzado=None):
    (x1, y1), (x2, y2) = sorted([p1, p2], key=lambda p: p[1]); d = float(np.hypot(x2 - x1, y2 - y1))
    if d < 10: raise ValueError("clics demasiado juntos")
    H, W = gray.shape; xc = (x1 + x2) / 2; w = max(4, int(0.12 * d))
    a, b = max(0, int(xc - w)), min(W, int(xc + w) + 1); ya, yb = max(0, int(y1 - 0.15 * d)), min(H, int(y2 + 0.15 * d) + 1)
    g = ndi.gaussian_filter(gray.astype(np.float32), 1.0)
    q = g[ya:yb, a:b].mean(1); q = q - ndi.uniform_filter1d(q, max(5, int(d / 3))); q -= q.mean()
    ac = np.correlate(q, q, "full")[len(q) - 1:]; ac /= ac[0] + 1e-9
    lo, hi = max(3, int(d / 14 * 0.8)), int(d / 2 * 1.2)
    pk, _ = find_peaks(ac[:hi + 1], height=0.05); pk = [k for k in pk if k >= lo]
    if n_forzado: n = n_forzado; P = None; conf = None
    elif pk:
        top = max(ac[k] for k in pk); k = next(k for k in pk if ac[k] >= 0.6 * top)   # primer pico fuerte: evita el doble del periodo
        P = int(k); conf = float(ac[k]); n = max(1, int(round(d / P)))
    else: P = None; conf = 0.0; n = None
    if not n: return dict(plantas=None, aviso="no se ve un patrón repetido entre los clics")
    paso = d / n
    forjados = [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n + 1)]
    r = dict(plantas=n, paso_px=round(paso, 2), periodo_autocorr_px=P, confianza=None if conf is None else round(conf, 2), forjados=[[round(x, 1), round(y, 1)] for x, y in forjados])
    if planta_m: r["m_por_px"] = round(planta_m / paso, 5)
    return r
