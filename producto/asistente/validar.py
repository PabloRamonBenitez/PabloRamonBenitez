"""Validación con las lecturas manuales de revision_20 (F09, F01): clics en el primer y último forjado; y robustez
desplazando los clics ±4 y ±8 px en vertical y ±20 px en horizontal."""
import json, sys, os, itertools, numpy as np
from PIL import Image
from dos_clics import mide
D = sys.argv[1]; L = json.load(open(os.path.join(os.path.dirname(__file__), "..", "fotos_salut", "lecturas_manuales.json")))["lecturas_manuales"]
res = {}
for k in ("F09", "F01"):
    f = L[k]["forjados"]; xc = sum(L[k]["barril"]) / 2; man = (f[-1] - f[0]) / (len(f) - 1)
    g = np.asarray(Image.open(f"{D}/{k}.webp").convert("L"))
    base = mide(g, (xc, f[0]), (xc, f[-1]), 3.10)
    ok = tot = 0; pasos = []
    for dy1, dy2, dx in itertools.product((-8, -4, 0, 4, 8), (-8, -4, 0, 4, 8), (-20, 0, 20)):
        r = mide(g, (xc + dx, f[0] + dy1), (xc + dx, f[-1] + dy2)); tot += 1; ok += r["plantas"] == len(f) - 1; pasos.append(r["paso_px"])
    res[k] = dict(intervalos_verdad=len(f) - 1, plantas=base["plantas"], paso_auto=base["paso_px"], paso_manual=round(man, 2), confianza=base["confianza"],
                  robustez=f"{ok}/{tot} desplazamientos dan {len(f) - 1}", paso_rango=[min(pasos), max(pasos)])
    print(k, res[k])
json.dump(res, open(os.path.join(os.path.dirname(__file__), "validacion.json"), "w"), indent=1)
