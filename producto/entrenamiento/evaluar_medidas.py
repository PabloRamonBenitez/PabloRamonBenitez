"""Mide con el postproceso (a) la máscara de verdad y (b) la máscara predicha, en el conjunto de prueba, y compara.
Uso: python evaluar_medidas.py [ruta_modelo] → medidas_prueba.json / .md"""
import sys, json, numpy as np, torch
sys.path.insert(0, "..")
from medir_fachada import medir, segmenta
from comun import *
modelo = sys.argv[1] if len(sys.argv) > 1 else None
filas = []
for f in split()["test"]:
    im = Image.open(f).convert("RGB"); lb = np.array(Image.open(f[:-3] + "png")).astype(np.int64) - 1
    g = medir(lb.astype(np.uint8))
    if modelo:
        p = medir(segmenta(im, modelo))
        filas.append(dict(f=os.path.basename(f), gt=g, pr=p) if False else dict(f=f.split("/")[-1], gt=g, pr=p))
    else: filas.append(dict(f=f.split("/")[-1], gt=g))
json.dump(filas, open("medidas_prueba.json", "w"), ensure_ascii=False)
v = [x for x in filas if x["gt"].get("paso_forjado_px")]
print("test con ≥2 huecos en la verdad:", len(v), "/", len(filas))
if modelo:
    v = [x for x in v if x["pr"].get("paso_forjado_px")]
    ep = np.array([abs(x["pr"]["plantas"] - x["gt"]["plantas"]) for x in v]); ex = (ep == 0).mean(); u1 = (ep <= 1).mean()
    err = np.array([abs(x["pr"]["paso_forjado_px"] / x["gt"]["paso_forjado_px"] - 1) for x in v])
    nv = np.array([abs(x["pr"]["n_huecos"] - x["gt"]["n_huecos"]) / max(x["gt"]["n_huecos"], 1) for x in v])
    r = dict(n=len(v), plantas_exactas=float(ex), plantas_pm1=float(u1), paso_err_mediano=float(np.median(err)), paso_dentro_3pct=float((err <= .03).mean()),
             paso_dentro_10pct=float((err <= .10).mean()), huecos_err_rel_mediano=float(np.median(nv)))
    print(json.dumps(r, indent=1)); json.dump(r, open("medidas_prueba_resumen.json", "w"), indent=1)
else:
    print("plantas (verdad) ejemplo:", [(x["f"], x["gt"]["plantas"], x["gt"].get("paso_forjado_px")) for x in filas[:8]])
