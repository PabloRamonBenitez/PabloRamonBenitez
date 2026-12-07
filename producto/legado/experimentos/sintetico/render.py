"""Render sintético con etiquetas perfectas del modelo verificado del Hotel Salut (lanzado de rayos con Embree, solo CPU).
Cada píxel se etiqueta por el punto 3D que golpea el rayo (huecos del catálogo ventanas.py + zonas por cotas), con las 12 clases de CMP.
Los criterios de etiquetado son SUPUESTOS marcados abajo (p. ej. aletas → pilar, canto de forjado → balcón)."""
import json, os, math, numpy as np, trimesh
AQUI = os.path.dirname(os.path.abspath(__file__))
VOL = os.path.join(AQUI, "..", "..", "volumen"); D = np.load(f"{VOL}/modelo_salut.npz"); J = json.load(open(f"{VOL}/modelo_salut_cotas.json")); P = J["params"]; CAT = J["catalogo"]
MESH = trimesh.Trimesh(D["v"], D["f"], process=False)
from trimesh.ray.ray_pyembree import RayMeshIntersector
RAY = RayMeshIntersector(MESH, scale_to_box=False)
FN = MESH.face_normals
T = np.array(P["T"])
FONDO, FACH, VENT, PUERTA, COMISA, ANTEP, BALC, PERS, DECO, MOLD, PILAR, LOCAL = range(12)


def etiqueta(p, n):
    """p (N,3) puntos golpeados, n (N,3) normales → clase CMP (supuestos: aleta=pilar, canto de forjado=balcón, poyete=antepecho)."""
    N = len(p); lab = np.full(N, FACH, np.int8); x, y, z = p.T
    r = np.hypot(x - T[0], y - T[1]); zs = P["suelos"]
    # --- barril: aletas, cantos de forjado, poyetes
    barril = (r > P["RF"] - 0.3) & (r < P["R_AL"] + 0.2) & (z > P["Z_BI"] - 0.1) & (z < P["Z_B1"] + P["FOR_C"] + 0.05)
    aleta = barril & (r > P["R_B"] + 0.02) & (z > zs[0] - 1.0)
    lab[aleta] = PILAR
    for z0 in zs[:-1] + [zs[-1]]:                                       # canto = z0-FOR_C..z0 (balcón); poyete = z0+FOR_R..z0+FOR_R+FOR_P (antepecho)
        lab[barril & ~aleta & (z > z0 - P["FOR_C"] - 0.02) & (z <= z0 + 0.02) & (r > P["RF"] + 0.1)] = BALC
        lab[barril & ~aleta & (z >= z0 + P["FOR_R"] - 0.02) & (z <= z0 + P["FOR_R"] + P["FOR_P"] + 0.02) & (r > P["R_B"] - 0.35)] = ANTEP
    # --- tambor / banda / visera / remate
    lab[(r < P["R_T"] + 0.3) & (z > P["Z_B1"] + P["FOR_C"] + 0.05) & (z <= P["Z_T1"]) & (r > P["R_T"] - 1.0)] = FACH
    lab[(r < P["R_G"] + 0.4) & (z > P["Z_T1"]) & (z <= P["Z_G1"]) & (r > P["R_G"] - 1.2)] = VENT                       # banda acristalada
    lab[(z > P["Z_G1"]) & (z <= P["Z_V1"] + 0.05) & (r > P["R_R"] + 0.3) & (z > P["Z_G1"] + 0.05)] = COMISA              # visera
    # --- columna y pie
    lab[(r < P["R_COL"] + 0.6) & (z < P["Z_CU0"] + 0.1)] = PILAR
    # --- ala larga: peto/coronación
    ala = (x > -0.5) & (x < P["W_P"] + 1) & (y > 4) & (y < P["L_L"] + 2)
    lab[ala & (z > P["Z_P1"] + P["H_PET"] - 0.5) & (z < P["Z_P1"] + P["H_PET"] + 0.8) & (n[:, 2] > 0.5)] = COMISA
    # --- huecos del catálogo (prevalecen)
    for h in CAT:
        p0 = np.array(h["p"]); t = np.array(h["t"]); nn = np.array(h["n"]); w = h["w"]; z0, z1 = h["z0"], h["z1"]
        d = (x - p0[0]) * t[0] + (y - p0[1]) * t[1]; dep = (x - p0[0]) * nn[0] + (y - p0[1]) * nn[1]
        cerca = (np.abs(d) < w / 2 + 0.05) & (np.abs(dep) < 1.2) & (z > z0 - 0.05) & (z < z1 + 0.05)
        if h["tipo"] == "ojo":
            zc = (z0 + z1) / 2; cerca &= ((d / (w / 2)) ** 2 + ((z - zc) / ((z1 - z0) / 2)) ** 2) <= 1.05
            cerca &= dep > -0.6
        else:
            cerca &= (dep > -1.0) & (dep < 0.25)
        if not cerca.any(): continue
        tipo = h["tipo"]; lab[cerca] = {"ventana": VENT, "ojo": VENT, "puerta": PUERTA, "garaje": LOCAL}.get(tipo, VENT)
    lab[(z > 0.05) & False] = FACH
    return lab


def camara(pos, tgt, fov, w, h):
    pos = np.asarray(pos, float); f = np.asarray(tgt, float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    ys, xs = np.mgrid[0:h, 0:w]; s = math.tan(math.radians(fov) / 2)
    px = (2 * (xs + 0.5) / w - 1) * s * (w / h); py = (1 - 2 * (ys + 0.5) / h) * s
    d = f[None, None] + px[..., None] * r + py[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return pos, d.reshape(-1, 3)


def render(pos, tgt, fov=40, w=512, h=384, sol=(0.35, 0.75, -0.65), rng=None):
    rng = rng or np.random.default_rng(0)
    o, d = camara(pos, tgt, fov, w, h); O = np.tile(o, (len(d), 1))
    loc, ir, it = RAY.intersects_location(O, d, multiple_hits=False)
    t_hit = np.full(len(d), np.inf); P_ = np.zeros((len(d), 3)); Nn = np.zeros((len(d), 3)); hit = np.zeros(len(d), bool)
    t_hit[ir] = np.linalg.norm(loc - o, axis=1); P_[ir] = loc; Nn[ir] = FN[it]; hit[ir] = True
    # suelo z=0
    tg = np.where(d[:, 2] < -1e-6, -o[2] / np.minimum(d[:, 2], -1e-6), np.inf); suelo = (tg < t_hit)
    P_[suelo] = o + d[suelo] * tg[suelo, None]; Nn[suelo] = [0, 0, 1]; hit |= suelo
    lab = np.full(len(d), FONDO, np.int8); m = hit & ~suelo
    lab[m] = etiqueta(P_[m], Nn[m])
    # sombreado (Lambert + ambiente) con signo de la normal hacia la cámara
    nv = Nn * np.where(((Nn * d).sum(1) > 0)[:, None], -1, 1); L = np.asarray(sol, float); L /= np.linalg.norm(L)
    lam = np.clip((nv * -L).sum(1) * -1, 0, 1) if False else np.clip((nv * L[None]).sum(1) * -1 * -1, 0, 1)
    lam = np.clip((nv @ (-L)), 0, 1)
    gris = 0.38 + 0.52 * lam
    # sombra proyectada sobre el edificio y el suelo (un rayo al sol por píxel; coste ≈ el de la imagen)
    idx = np.where(hit)[0]
    if len(idx):
        org = P_[idx] + nv[idx] * 0.02; dirs = np.tile(-L, (len(idx), 1))
        en_sombra = RAY.intersects_any(org, dirs); gris[idx[en_sombra]] *= 0.55
    img = np.zeros((len(d), 3), float)
    img[hit] = gris[hit, None] * np.array([0.78, 0.76, 0.72])[None] * (1 + 0.15 * rng.standard_normal((hit.sum(), 1)) * 0.2)
    # cielo en degradado
    cielo = (~hit); gz = np.clip(d[cielo, 2], 0, 1)
    img[cielo] = (np.array([0.85, 0.90, 0.97]) * (1 - gz[:, None]) + np.array([0.55, 0.72, 0.93]) * gz[:, None])
    img[suelo] = gris[suelo, None] * np.array([0.52, 0.52, 0.5])[None] + 0.1
    return (np.clip(img, 0, 1).reshape(h, w, 3) * 255).astype(np.uint8), lab.reshape(h, w)


PAL = np.array([[0, 0, 0], [200, 200, 200], [0, 90, 255], [255, 0, 0], [255, 200, 0], [150, 0, 150], [0, 200, 0], [0, 200, 200], [255, 120, 0], [120, 80, 0], [255, 0, 255], [90, 90, 0]], np.uint8)
if __name__ == "__main__":
    import sys, time
    from PIL import Image
    t = time.time()
    vistas = {"plaza_barril": ((8, -45, 2), (T[0], T[1], 24), 38), "f73_like": ((34, 118, 2.5), (10, 40, 8), 34), "chaflan": ((40, -35, 2), (T[0], T[1], 22), 38)}
    for k, (pos, tgt, fov) in vistas.items():
        im, lb = render(pos, tgt, fov); Image.fromarray(im).save(f"/tmp/syn_{k}.png")
        ov = (0.5 * im + 0.5 * PAL[lb]).astype(np.uint8); Image.fromarray(np.hstack([im, ov])).save(f"/tmp/syn_{k}_lab.png"); print(k, round(time.time() - t, 1), np.bincount(lb.ravel(), minlength=12))
