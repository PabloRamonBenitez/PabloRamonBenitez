"""CONTAR DESDE LA IMAGEN (D33): una cabeza entrenada sobre el codificador del B1 que da el número de plantas (filas de ventanas) y de
ventanas de la foto entera de una fachada enderezada, sin pasar por las manchas.

Datos (nunca nada del examen de D22 ni de la validación de ADE20K, que es la confirmación):
  - ADE20K ENTRENAMIENTO: cada edificio recortado por su polígono y enderezado, como en evaluaciones/confirmar_fachadas.py;
  - CMP entrenamiento (506) y LabelMeFacade (845 «test»), la foto entera.
La verdad sale de las ventanas de la etiqueta con la misma definición que el examen (proceso/contador.py). Validación: CMP validación,
LabelMeFacade «train» y las fachadas de una parte de ADE20K entrenamiento que no se usa para entrenar.
Pasos:
  rasgos  python entrenamiento/contar_imagen.py rasgos CONJUNTO SALIDA.npz [--aumentos N]   el codificador congelado, perfiles a lo alto
  entrenar python entrenamiento/contar_imagen.py entrenar --train A.npz,B.npz --val C.npz,D.npz --salida CARPETA
Los rasgos: la foto aplastada a 384 × 384; de las etapas 3 y 4 del codificador, la media y el máximo de cada fila (perfil a lo alto,
llevado a 24 puntos). Aumentos: espejo y recortes en alto y ancho (la verdad se vuelve a contar en el recorte)."""
import argparse, glob, io, json, os, random, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..")); sys.path.insert(0, AQUI)
S = 384
TODAS_LAS_ESCENAS = os.environ.get("TODAS_LAS_ESCENAS") == "1"   # ADE20K: cualquier escena con un edificio, no solo las urbanas


def ade_fachadas(parquet):
    """(foto RGB, máscara de ventanas) de cada edificio de ADE20K con 6 ventanas o más y 15 % de la foto, recortado y enderezado."""
    import cv2, pyarrow.parquet as pq
    from PIL import Image, ImageDraw
    from proceso.enderezar import enderezar
    sys.path.insert(0, os.path.join(AQUI, "..", "evaluaciones")); import confirmar_fachadas as CF
    from confirmar_fachadas_r2 import apartada
    f = pq.ParquetFile(parquet)
    for g in range(f.num_row_groups):
        for r in f.read_row_group(g, columns=["image", "filename", "scene", "objects"]).to_pylist():
            if apartada(r["filename"]): continue                      # la confirmación de la ronda 2 (D34): nunca se entrena con ella
            sc = list(r["scene"])
            if not TODAS_LAS_ESCENAS and (len(sc) < 2 or sc[:2] != ["outdoor", "urban"]): continue
            if TODAS_LAS_ESCENAS and not any(o["name"].startswith("building") for o in r["objects"]): continue
            img = np.asarray(Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")); H, W = img.shape[:2]
            for e in r["objects"]:
                if not e["name"].startswith("building") or e["parts"]["part_level"] != 0 or len(e["polygon"]["x"]) < 3: continue
                vent = [o for o in r["objects"] if o["name"] == "window" and o["parts"]["is_part_of"] == e["id"] and len(o["polygon"]["x"]) >= 3]
                if len(vent) < CF.MIN_VENTANAS: continue
                pe = Image.new("L", (W, H), 0); ImageDraw.Draw(pe).polygon(list(zip(e["polygon"]["x"], e["polygon"]["y"])), fill=1); pe = np.asarray(pe).astype(bool)
                if pe.mean() < CF.AREA_MIN: continue
                ys, xs = np.nonzero(pe); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                rec = img[y0:y1, x0:x1].copy(); rec[~pe[y0:y1, x0:x1]] = CF.GRIS
                lv = Image.new("L", (x1 - x0, y1 - y0), 0); d = ImageDraw.Draw(lv)
                for o in vent: d.polygon([(x - x0, y - y0) for x, y in zip(o["polygon"]["x"], o["polygon"]["y"])], fill=1)
                lv = np.asarray(lv); end, Hm, info = enderezar(rec)
                if info["enderezada"]: lv = cv2.warpPerspective(lv, Hm, (end.shape[1], end.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
                yield np.ascontiguousarray(end), lv


def muestras(conjunto):
    """(foto, máscara de ventanas 0/1) de un conjunto: ade:RUTA.parquet, cmp_train, cmp_val, lmf, lmf_dev."""
    from PIL import Image
    if conjunto.startswith("ade:"):
        yield from ade_fachadas(conjunto[4:]); return
    if conjunto.startswith("cmp"):
        import comun
        for f in comun.split()["train" if conjunto == "cmp_train" else "val"]:
            lb = np.clip(np.array(Image.open(f[:-3] + "png")).astype(np.int64) - 1, 0, 11)
            yield np.asarray(Image.open(f).convert("RGB")), (lb == 2).astype(np.uint8)
        return
    import datos_fachadas as D
    rep = "train" if conjunto == "lmf_dev" else "test"
    for x in D.indice("labelmefacade"):
        if x["reparto"] != rep: continue
        yield np.asarray(Image.open(x["foto"]).convert("RGB")), (np.asarray(Image.open(x["etiqueta"])) == 2).astype(np.uint8)


def verdad(m):
    from proceso.contador import ventanas_verdad, filas_verdad
    V = ventanas_verdad(m, 1); return len(filas_verdad(V)), len(V)


def recorte(img, m, rng):
    h, w = m.shape; ch, cw = int(h * rng.uniform(0.55, 1)), int(w * rng.uniform(0.55, 1)); y0, x0 = rng.integers(0, h - ch + 1), rng.integers(0, w - cw + 1)
    return img[y0:y0 + ch, x0:x0 + cw], m[y0:y0 + ch, x0:x0 + cw]


def rasgos(conjunto, salida, aumentos=0):
    import torch, cv2
    from proceso.algoritmo import modelo, MEAN, STD
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    m, _ = modelo(); enc = m.segformer; rng = np.random.default_rng(0); X, Y = [], []
    for img, mask in muestras(conjunto):
        versiones = [(img, mask)] + [(lambda a, b: (a[:, ::-1], b[:, ::-1]) if k % 2 else recorte(a, b, rng))(img, mask) for k in range(aumentos)]
        for im, mk in versiones:
            p, v = verdad(mk)
            if p < 1: continue
            perf = [perfil_imagen(enc, im, MEAN, STD)]
            X.append(perf[0].astype(np.float16)); Y.append((p, v))
    np.savez_compressed(salida, X=np.stack(X), Y=np.array(Y)); print(conjunto, len(X), "muestras en", salida)


def negativos(conjunto, salida):
    """Rasgos de trozos SIN ventanas (el cuadrado más grande sin ventana de cada foto, como en el examen): la cabeza aprende a dar 0
    plantas donde no hay fachada que contar, para que leer_fachada pueda seguir diciendo «no aplica»."""
    import torch
    from proceso.algoritmo import modelo, MEAN, STD
    sys.path.insert(0, os.path.join(AQUI, "..", "evaluaciones")); from examen_algoritmo import cuadrado_sin_huecos
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    m, _ = modelo(); enc = m.segformer; X, Y = [], []
    for img, mask in muestras(conjunto):
        c = cuadrado_sin_huecos(mask.astype(np.int64) * 2)
        if not c: continue
        x0, y0, l = c; X.append(perfil_imagen(enc, img[y0:y0 + l, x0:x0 + l], MEAN, STD).astype(np.float16)); Y.append((0, 0))
    np.savez_compressed(salida, X=np.stack(X), Y=np.array(Y)); print(conjunto, len(X), "negativos en", salida)


def imagenes(conjunto, carpeta, aumentos=0, negativos_tambien=True):
    """Las mismas muestras que rasgos(), pero como fotos de 384 × 384 en una carpeta (JPG) con su verdad en indice.json, para afinar
    el codificador junto con la cabeza (afinar_multitarea.py). Con negativos_tambien, añade el trozo sin ventanas de cada foto (0, 0)."""
    import cv2
    from PIL import Image
    sys.path.insert(0, os.path.join(AQUI, "..", "evaluaciones")); from examen_algoritmo import cuadrado_sin_huecos
    os.makedirs(carpeta, exist_ok=True); rng = np.random.default_rng(0); ind = []; k = 0
    def guarda(im, p, v):
        nonlocal k
        x = cv2.resize(np.ascontiguousarray(im), (S, S), interpolation=cv2.INTER_AREA); nombre = f"{k:06d}.jpg"; k += 1
        Image.fromarray(x).save(os.path.join(carpeta, nombre), quality=92); ind.append(dict(foto=nombre, plantas=int(p), ventanas=int(v)))
    for img, mask in muestras(conjunto):
        versiones = [(img, mask)] + [(lambda a, b: (a[:, ::-1], b[:, ::-1]) if j % 2 else recorte(a, b, rng))(img, mask) for j in range(aumentos)]
        for im, mk in versiones:
            p, v = verdad(mk)
            if p >= 1: guarda(im, p, v)
        if negativos_tambien:
            c = cuadrado_sin_huecos(mask.astype(np.int64) * 2)
            if c: x0, y0, l = c; guarda(img[y0:y0 + l, x0:x0 + l], 0, 0)
    json.dump(ind, open(os.path.join(carpeta, "indice.json"), "w")); print(conjunto, len(ind), "fotos en", carpeta)


from proceso.contador import red_cabeza as red, perfil_imagen, PLANTAS_MAX, L_PERFIL  # noqa: E402  (la misma red y los mismos rasgos que usa el producto)


def entrenar(train, val, salida, ep=60, lr=1e-3, semilla=0):
    import torch, torch.nn.functional as F
    torch.manual_seed(semilla); os.makedirs(salida, exist_ok=True)
    def carga(L):
        X = np.concatenate([np.load(f)["X"] for f in L]).astype(np.float32); Y = np.concatenate([np.load(f)["Y"] for f in L]); return torch.from_numpy(X), torch.from_numpy(Y)
    Xt, Yt = carga(train); mu, sd = Xt.mean((0, 2), keepdim=True), Xt.std((0, 2), keepdim=True) + 1e-4; Xt = (Xt - mu) / sd
    V = {os.path.basename(f): carga([f]) for f in val}; V = {k: ((x - mu) / sd, y) for k, (x, y) in V.items()}
    m = red(Xt.shape[1]); opt = torch.optim.AdamW(m.parameters(), lr, weight_decay=1e-3); mejor, log = -1, []
    for e in range(ep):
        m.train(); perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 64):
            b = perm[i:i + 64]; o = m(Xt[b]); p = Yt[b, 0].clamp(max=PLANTAS_MAX)
            loss = F.cross_entropy(o[:, :PLANTAS_MAX + 1], p) + 0.3 * F.smooth_l1_loss(o[:, -1], torch.log1p(Yt[b, 1].float()))
            opt.zero_grad(); loss.backward(); opt.step()
        m.eval(); res = {}
        with torch.no_grad():
            for k, (x, y) in V.items():
                o = m(x); pp = o[:, :PLANTAS_MAX + 1].argmax(1); vv = torch.expm1(o[:, -1]).round()
                res[k] = dict(n=len(y), plantas_exactas=round(float((pp == y[:, 0]).float().mean()), 3), plantas_1=round(float(((pp - y[:, 0]).abs() <= 1).float().mean()), 3),
                              ventanas_1=round(float(((vv - y[:, 1]).abs() <= 1).float().mean()), 3), ventanas_error=round(float(((vv - y[:, 1]).abs() / y[:, 1].clamp(min=1)).mean()), 3))
        for k, (x, y) in V.items():                                              # juegos de negativos (neg_*): cuántos ve sin fachada (< 2 plantas)
            if k.startswith("neg_"):
                with torch.no_grad(): pp = m(x)[:, :PLANTAS_MAX + 1].argmax(1)
                res[k] = dict(n=len(y), dice_no=round(float((pp < 2).float().mean()), 3))
        pos = [r["plantas_exactas"] for k, r in res.items() if not k.startswith("neg_")]; neg = [r["dice_no"] for k, r in res.items() if k.startswith("neg_")]
        nota = float(np.mean(pos)) + (0.5 * float(np.mean(neg)) if neg else 0.0); log.append(dict(ep=e + 1, nota=nota, val=res)); print(json.dumps(log[-1]), flush=True)
        if nota > mejor: mejor = nota; torch.save(dict(red=m.state_dict(), mu=mu, sd=sd), os.path.join(salida, "cabeza.pt")); json.dump(log[-1], open(os.path.join(salida, "mejor.json"), "w"))
    json.dump(log, open(os.path.join(salida, "curva.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("orden"); ap.add_argument("conjunto", nargs="?"); ap.add_argument("salida_npz", nargs="?")
    ap.add_argument("--aumentos", type=int, default=0); ap.add_argument("--train"); ap.add_argument("--val"); ap.add_argument("--salida"); ap.add_argument("--ep", type=int, default=60)
    a = ap.parse_args()
    if a.orden == "rasgos": rasgos(a.conjunto, a.salida_npz, a.aumentos)
    elif a.orden == "negativos": negativos(a.conjunto, a.salida_npz)
    elif a.orden == "imagenes": imagenes(a.conjunto, a.salida_npz, a.aumentos)
    else: entrenar(a.train.split(","), a.val.split(","), a.salida, a.ep)
