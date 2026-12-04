"""Verificación GEOMÉTRICA de identidad (especificación, fase 3.4 «componente conexa principal»), sin GPU:
una foto pertenece al edificio solo si comparte puntos SIFT que encajan por RANSAC (matriz fundamental) con una foto ya
verificada. Raíz = imagen oficial de Wikidata (P18) + fotos confirmadas por la persona (manual_inbox). El parecido
(CLIP/DINOv2) solo ordena a quién comparar primero; NUNCA decide por sí solo que una foto es del edificio.
Lo que no conecta va a «dudosas» y no entra en el conjunto."""
import numpy as np, cv2
from PIL import Image

MIN_INLIERS = 30          # puntos que encajan en una misma geometría
MIN_RATIO = 0.25          # fracción de inliers sobre las correspondencias candidatas


def _feat(path, lado=1024):
    im = Image.open(path).convert("L"); im.thumbnail((lado, lado)); g = np.asarray(im)
    g = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g)      # fotos de archivo con poco contraste
    kp, des = cv2.SIFT_create(nfeatures=4000).detectAndCompute(g, None)
    return (np.float32([k.pt for k in kp]) if kp else np.zeros((0, 2), np.float32)), des


def encaje(fa, fb):
    (pa, da), (pb, db) = fa, fb
    if da is None or db is None or len(da) < 20 or len(db) < 20: return 0, 0.0
    m = cv2.FlannBasedMatcher(dict(algorithm=1, trees=5), dict(checks=64)).knnMatch(da, db, k=2)
    buenos = [x[0] for x in m if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    if len(buenos) < 12: return 0, 0.0
    A = pa[[g.queryIdx for g in buenos]]; B = pb[[g.trainIdx for g in buenos]]
    F, mask = cv2.findFundamentalMat(A, B, cv2.USAC_MAGSAC, 2.0, 0.999, 10000)
    if F is None or mask is None: return 0, 0.0
    n = int(mask.sum()); return n, n / len(buenos)


def verificar(cands, raices, emb=None, vecinos=12):
    """cands: Candidatas con local_path. raices: ids verificados de partida. emb: dict id → vector (DINOv2) para elegir con quién comparar.
    Devuelve dict id → (verificado: bool, evidencia)."""
    F = {}
    def f(c):
        if c.id not in F: F[c.id] = _feat(c.local_path)
        return F[c.id]
    por_id = {c.id: c for c in cands if c.local_path}
    ver = {r: ("raíz", None) for r in raices if r in por_id}
    pendientes = [c for c in por_id.values() if c.id not in ver]
    cambio = True
    while cambio and pendientes:
        cambio = False
        for c in list(pendientes):
            refs = list(ver)
            if emb is not None and c.id in emb:
                refs.sort(key=lambda r: -float(emb[r] @ emb[c.id]) if r in emb else 0)
            for r in refs[:vecinos]:
                n, q = encaje(f(c), f(por_id[r]))
                if n >= MIN_INLIERS and q >= MIN_RATIO:
                    ver[c.id] = (f"encaja con {r}", n); pendientes.remove(c); cambio = True; break
    return {i: (i in ver, ver.get(i)) for i in por_id}
