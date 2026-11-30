"""Genera el conjunto sintético: python generar.py SALIDA N [semilla]  → SALIDA/{img,lab}/NNNN.png + indice.json (grupo y cámara de cada vista).
Grupos: A barril desde la plaza (tipo F09/F14/F02), B ala larga oblicua (tipo F73), C aéreas (tipo F01/F23). Semilla fija ⇒ reproducible."""
import sys, os, json, math, numpy as np
from multiprocessing import Pool
from PIL import Image
import render as R
T = R.T


def vista(rng):
    g = rng.choice(["A", "B", "C"], p=[0.4, 0.35, 0.25])
    if g == "A":      # barril desde la plaza (-y, azimut ±100°), a pie de calle
        az = math.radians(-90 + rng.uniform(-100, 100)); dist = rng.uniform(32, 85); h = rng.uniform(1.4, 4.0)
        pos = (T[0] + dist * math.cos(az), T[1] + dist * math.sin(az), h); tgt = (T[0] + rng.normal(0, 2), T[1] + rng.normal(0, 2), rng.uniform(18, 30)); fov = rng.uniform(26, 44)
    elif g == "B":    # ala larga por su cara exterior (x>W_P), cerca del testero u oblicua desde el lado
        if rng.random() < 0.6: pos = (rng.uniform(18, 48), rng.uniform(104, 145), rng.uniform(1.5, 3.5)); tgt = (rng.uniform(4, 12), rng.uniform(40, 85), rng.uniform(5, 9))
        else: pos = (rng.uniform(25, 60), rng.uniform(20, 95), rng.uniform(1.5, 4)); tgt = (rng.uniform(5, 12), rng.uniform(35, 85), rng.uniform(5, 9))
        fov = rng.uniform(28, 45)
    else:             # aéreas
        az = math.radians(-90 + rng.uniform(-130, 130)); dist = rng.uniform(55, 120); h = rng.uniform(25, 70)
        pos = (T[0] + dist * math.cos(az), T[1] + dist * math.sin(az), h); tgt = (T[0] + rng.normal(0, 8), T[1] + rng.normal(0, 12), rng.uniform(8, 25)); fov = rng.uniform(24, 42)
    f = np.array(tgt[:2]) - np.array(pos[:2]); f /= np.linalg.norm(f)
    a = math.radians(rng.uniform(-70, 70)); c, s = math.cos(a), math.sin(a); Lh = np.array([f[0] * c - f[1] * s, f[0] * s + f[1] * c])   # el sol viene por detrás de la cámara ±70°
    el = math.radians(rng.uniform(20, 70)); sol = (Lh[0] * math.cos(el), Lh[1] * math.cos(el), -math.sin(el))
    return g, pos, tgt, fov, sol


def uno(args):
    i, semilla, out = args
    rng = np.random.default_rng([semilla, i]); g, pos, tgt, fov, sol = vista(rng)
    im, lb = R.render(pos, tgt, fov, 512, 384, sol, rng)
    Image.fromarray(im).save(f"{out}/img/{i:04d}.png"); Image.fromarray(lb.astype(np.uint8)).save(f"{out}/lab/{i:04d}.png")
    return dict(i=i, grupo=str(g), pos=[float(x) for x in pos], tgt=[float(x) for x in tgt], fov=float(fov), clases=np.bincount(lb.ravel(), minlength=12).tolist())


if __name__ == "__main__":
    out, n = sys.argv[1], int(sys.argv[2]); semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    os.makedirs(f"{out}/img", exist_ok=True); os.makedirs(f"{out}/lab", exist_ok=True)
    with Pool(3) as p: idx = p.map(uno, [(i, semilla, out) for i in range(n)], chunksize=8)
    json.dump(idx, open(f"{out}/indice.json", "w")); print("generadas", len(idx))
