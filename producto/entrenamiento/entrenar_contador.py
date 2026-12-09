"""Entrena el CONTADOR (proceso/contador.py) con los mapas de entrenamiento/mapas_contador.py.

Aumento que imita fotos reales: estirar el ancho (0,6–1,5, como una foto aplastada a un cuadrado) y el alto (0,8–1,25), recortes que
dejan fachadas parciales (la verdad se vuelve a contar en el recorte) y espejo. Se elige la época con menos error en los conjuntos de
elegir (VAL), nunca con el examen.
Variables: TRAIN y VAL (carpetas de mapas separadas por «:»), EP (épocas), LR, CANALES, SALIDA (fuera del repositorio), SEMILLA.
Uso (desde producto/): TRAIN=... VAL=... SALIDA=... python entrenamiento/entrenar_contador.py"""
import glob, json, math, os, random, sys, time
import numpy as np, torch
import torch.nn.functional as F

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, ".."))
from proceso.contador import red, ventanas_verdad, filas_verdad, picos

torch.set_num_threads(int(os.environ.get("HILOS", "4"))); SEM = int(os.environ.get("SEMILLA", "0"))
random.seed(SEM); np.random.seed(SEM); torch.manual_seed(SEM)
EP = int(os.environ.get("EP", "30")); LR = float(os.environ.get("LR", "1e-3")); C = int(os.environ.get("CANALES", "32"))
SAL = os.environ["SALIDA"]; os.makedirs(SAL, exist_ok=True); SIG = 2.0


def carga(carpetas):
    out = []
    for c in carpetas.split(":"):
        for f in sorted(glob.glob(os.path.join(c, "*.npz"))):
            d = np.load(f); out.append((os.path.basename(f), d["P"].astype(np.float32), d["V"].astype(np.uint8)))
    return out


def verdad(V):
    cajas = ventanas_verdad(V, 1); filas = filas_verdad(cajas)
    return [((x0 + x1) / 2, (y0 + y1) / 2) for x0, y0, x1, y1 in cajas], [y for y, _ in filas]


def objetivos(V):
    h, w = V.shape; cen, fil = verdad(V)
    yy, xx = np.mgrid[0:h, 0:w]; T = np.zeros((h, w), np.float32); t = np.zeros(h, np.float32); ys = np.arange(h)
    for x, y in cen:
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * SIG ** 2)); T += g / g.sum()
    for y in fil:
        g = np.exp(-(ys - y) ** 2 / (2 * SIG ** 2)); t += g / g.sum()
    return T, t, len(cen), len(fil)


def aumenta(P, V):
    h, w = V.shape; sx, sy = random.uniform(0.6, 1.5), random.uniform(0.8, 1.25)
    H, W = max(24, int(h * sy)), max(24, int(w * sx))
    Pt = F.interpolate(torch.from_numpy(P)[None], size=(H, W), mode="bilinear", align_corners=False)[0].numpy()
    Vt = F.interpolate(torch.from_numpy(V.astype(np.float32))[None, None], size=(H, W), mode="nearest")[0, 0].numpy().astype(np.uint8)
    if random.random() < float(os.environ.get("RECORTE", "0.6")):
        ch, cw = int(H * random.uniform(0.45, 1.0)), int(W * random.uniform(0.45, 1.0)); ch, cw = max(24, ch), max(24, cw)
        y0, x0 = random.randint(0, H - ch), random.randint(0, W - cw); Pt, Vt = Pt[:, y0:y0 + ch, x0:x0 + cw], Vt[y0:y0 + ch, x0:x0 + cw]
    if random.random() < 0.5: Pt, Vt = Pt[:, :, ::-1], Vt[:, ::-1]
    return np.ascontiguousarray(Pt), np.ascontiguousarray(Vt)


def mide(m, datos):
    m.eval(); fil = []
    with torch.no_grad():
        for nombre, P, V in datos:
            cen, fl = verdad(V); d, r = m(torch.from_numpy(P)[None]); d, r = d[0].numpy(), r[0].numpy()
            fil.append(dict(foto=nombre, v=len(cen), p=len(fl), v_red=float(d.sum()), p_red=float(r.sum()), p_picos=len(picos(r))))
    n = len(fil); m.train()
    return dict(n=n, plantas_exactas=round(sum(round(f["p_red"]) == f["p"] for f in fil) / n, 3),
                plantas_picos=round(sum(f["p_picos"] == f["p"] for f in fil) / n, 3),
                plantas_1=round(sum(abs(round(f["p_red"]) - f["p"]) <= 1 for f in fil) / n, 3),
                ventanas_exactas=round(sum(round(f["v_red"]) == f["v"] for f in fil) / n, 3),
                ventanas_1=round(sum(abs(round(f["v_red"]) - f["v"]) <= 1 for f in fil) / n, 3),
                ventanas_error=round(float(np.mean([abs(f["v_red"] / max(f["v"], 1) - 1) for f in fil])), 3)), fil


if __name__ == "__main__":
    tr = carga(os.environ["TRAIN"]); va = {c: carga(c) for c in os.environ["VAL"].split(":")}
    print("entrenar", len(tr), {os.path.basename(c): len(v) for c, v in va.items()}, flush=True)
    m = red(C); opt = torch.optim.AdamW(m.parameters(), LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=EP * len(tr), pct_start=0.1)
    log, mejor, ep0 = [], None, 0
    if os.path.exists(os.path.join(SAL, "last.pt")):                                  # reanuda tras un reinicio
        c = torch.load(os.path.join(SAL, "last.pt"), weights_only=False); m.load_state_dict(c["m"]); opt.load_state_dict(c["o"]); sched.load_state_dict(c["s"])
        log, mejor, ep0 = c["log"], c["mejor"], c["ep"]; print("reanudo en época", ep0, flush=True)
    for ep in range(ep0, EP):
        t0 = time.time(); ls = []
        for i in np.random.permutation(len(tr)):
            _, P, V = tr[i]; P, V = aumenta(P, V); T, t, nv, nf = objetivos(V)
            d, r = m(torch.from_numpy(P)[None]); d, r = d[0], r[0]
            loss = 100 * ((d - torch.from_numpy(T)) ** 2).sum() + 100 * ((r - torch.from_numpy(t)) ** 2).sum() \
                + 0.05 * (d.sum() - nv).abs() + 0.5 * (r.sum() - nf).abs()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append(loss.item())
        res = {os.path.basename(c): mide(m, v)[0] for c, v in va.items()}
        nota = float(np.mean([x["plantas_exactas"] + x["ventanas_1"] - x["ventanas_error"] for x in res.values()]))
        log.append(dict(ep=ep + 1, loss=float(np.mean(ls)), nota=nota, val=res, seg=round(time.time() - t0))); print(json.dumps(log[-1]), flush=True)
        if mejor is None or nota >= mejor:
            mejor = nota; torch.save({k: v.half() for k, v in m.state_dict().items()}, os.path.join(SAL, "contador.pt")); json.dump(log[-1], open(os.path.join(SAL, "mejor.json"), "w"))
        json.dump(dict(EP=EP, LR=LR, C=C, TRAIN=os.environ["TRAIN"], log=log), open(os.path.join(SAL, "curva.json"), "w"), indent=1)
        torch.save(dict(m=m.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log, mejor=mejor), os.path.join(SAL, "last.pt.tmp"))
        os.replace(os.path.join(SAL, "last.pt.tmp"), os.path.join(SAL, "last.pt"))
