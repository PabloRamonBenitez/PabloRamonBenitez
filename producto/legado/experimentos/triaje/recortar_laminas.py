"""Recorta cada miniatura de las láminas de maqueta_salut (celdas de 300×300, rótulo arriba) por su caja no blanca."""
import os, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(AQUI, "..", "..", "..", "maqueta_salut")
def miniaturas():
    out = {}
    for lam, n0 in (("fotos_F01-F24.png", 1), ("fotos_F25-F46.png", 25)):
        im = Image.open(os.path.join(L, lam)).convert("RGB"); a = np.asarray(im)
        for k in range(24):
            c, r = k % 6, k // 6; x0, y0 = c * 300, r * 300 + 20
            cel = a[y0:y0 + 280, x0:x0 + 298]; m = (cel < 245).any(2)
            if m.sum() < 500: continue
            ys, xs = np.nonzero(m); out[f"F{n0 + k:02d}"] = im.crop((x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1))
    return out
