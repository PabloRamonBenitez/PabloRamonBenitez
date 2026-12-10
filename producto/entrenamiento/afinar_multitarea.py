"""Afinar el codificador del B1 junto con la cabeza de plantas (D34, intento 2): multitarea, para que el codificador aprenda a contar sin
perder la segmentación.
  - Se congelan las etapas 1 y 2 del codificador; aprenden las etapas 3 y 4, el decodificador de segmentación y la cabeza de plantas.
  - Cada paso: un lote de CMP entrenamiento para la segmentación (entropía + dice, aumento fuerte de entrenar_v3) y un lote de fotos de
    fachada (entrenamiento/contar_imagen.py imagenes) para las plantas (una clase por número de plantas) y las ventanas.
  - La cabeza empieza en la del intento 1 (CABEZA, con su media y desviación); el segmentador, en BASE.
  - Cada época: mIoU de CMP validación y plantas exactas de los juegos de elegir (VAL_IMG, carpetas de imagenes; las que empiezan por
    «neg» cuentan cuántos ve sin fachada). Se guarda la mejor por plantas (media) + 0,5 × «dice que no», siempre que la mIoU de CMP
    validación no baje más de MIOU_TOL de la de partida. Reanuda desde SALIDA/last.pt.
Variables: BASE, CABEZA, IMG (carpetas de entrenamiento, «:»), VAL_IMG, SALIDA, EP, PASOS (por época), LR_ENC, LR_CAB, MIOU_TOL."""
import json, os, random, sys, time
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(AQUI, ".."))
os.environ.setdefault("SALIDA", "/dev/null"); os.environ.setdefault("AUG", "fuerte")
from comun import split, carga, NC, S, MEAN, STD, CLASES
from evaluar import evalua
from proceso.contador import red_cabeza, L_PERFIL, PLANTAS_MAX
from transformers import SegformerForSemanticSegmentation

torch.set_num_threads(int(os.environ.get("HILOS", "4"))); random.seed(0); np.random.seed(0); torch.manual_seed(0)
SAL = os.environ["SALIDA"]; os.makedirs(SAL, exist_ok=True)
EP = int(os.environ.get("EP", "8")); PASOS = int(os.environ.get("PASOS", "200")); MIOU_TOL = float(os.environ.get("MIOU_TOL", "0.01"))


def perfil(hs):
    out = []
    for h in hs[2:4]:
        a = torch.cat([h.mean(3), h.amax(3)], 1)
        out.append(F.interpolate(a, size=L_PERFIL, mode="linear", align_corners=False))
    return torch.cat(out, 1)


def lee_img(carpeta):
    L = json.load(open(os.path.join(carpeta, "indice.json"))); return [(os.path.join(carpeta, x["foto"]), x["plantas"], x["ventanas"]) for x in L]


def tensor(rutas, voltear=False):
    X = []
    for r in rutas:
        a = np.asarray(Image.open(r).convert("RGB"), np.float32) / 255
        if voltear and random.random() < 0.5: a = a[:, ::-1]
        X.append(((a - MEAN) / STD).transpose(2, 0, 1))
    return torch.from_numpy(np.ascontiguousarray(np.stack(X)))


m = SegformerForSemanticSegmentation.from_pretrained(os.environ["BASE"]).float()
c = torch.load(os.environ["CABEZA"], weights_only=False); mu, sd = c["mu"].float(), c["sd"].float()
cab = red_cabeza(mu.shape[1]); cab.load_state_dict(c["red"])
for n_, p in m.segformer.named_parameters():
    p.requires_grad = not any(n_.startswith(f"encoder.{k}.0") or n_.startswith(f"encoder.{k}.1") for k in ("patch_embeddings", "block", "layer_norm"))
params = [dict(params=[p for p in m.segformer.parameters() if p.requires_grad], lr=float(os.environ.get("LR_ENC", "3e-5"))),
          dict(params=list(m.decode_head.parameters()), lr=float(os.environ.get("LR_ENC", "3e-5")) * 3),
          dict(params=list(cab.parameters()), lr=float(os.environ.get("LR_CAB", "3e-4")))]
opt = torch.optim.AdamW(params, weight_decay=0.01)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[g["lr"] for g in params], total_steps=EP * PASOS, pct_start=0.1)
sp = split(); R = 416
import aumento as AUG                                                                # el aumento fuerte y la pérdida de entrenar_v3
cmp = [AUG.lado_pre(*carga(f), R) for f in sp["train"]]
fach = [x for c_ in os.environ["IMG"].split(":") for x in lee_img(c_)]
vals = {os.path.basename(c_): lee_img(c_) for c_ in os.environ["VAL_IMG"].split(":")}
print("cmp", len(cmp), "fachadas", len(fach), {k: len(v) for k, v in vals.items()}, flush=True)
ep0, log, mejor = 0, [], None
if os.path.exists(f"{SAL}/last.pt"):
    k = torch.load(f"{SAL}/last.pt", weights_only=False); m.load_state_dict(k["m"]); cab.load_state_dict(k["c"]); opt.load_state_dict(k["o"]); sched.load_state_dict(k["s"])
    ep0, log, mejor = k["ep"], k["log"], k["mejor"]; print("reanudo", ep0, flush=True)


def evalua_contar():
    m.eval(); cab.eval(); res = {}
    with torch.no_grad():
        for k_, L in vals.items():
            pp, yy = [], []
            for i in range(0, len(L), 16):
                b = L[i:i + 16]; hs = m.segformer(pixel_values=tensor([r for r, _, _ in b]), output_hidden_states=True).hidden_states
                pp += cab((perfil(hs) - mu) / sd)[:, :PLANTAS_MAX + 1].argmax(1).tolist(); yy += [p for _, p, _ in b]
            pp, yy = np.array(pp), np.array(yy)
            res[k_] = dict(n=len(yy), dice_no=round(float((pp < 2).mean()), 3)) if k_.startswith("neg") else \
                dict(n=len(yy), plantas_exactas=round(float((pp == yy).mean()), 3), plantas_1=round(float((np.abs(pp - yy) <= 1).mean()), 3))
    return res


if ep0 == 0:
    (mi0, iou0, _), _ = evalua(m.eval(), sp["val"]); r0 = evalua_contar(); print(json.dumps(dict(ep=0, val_miou=mi0, contar=r0)), flush=True)
    log.append(dict(ep=0, val_miou=mi0, contar=r0))
mi0 = log[0]["val_miou"]
for ep in range(ep0, EP):
    m.train(); cab.train(); t0 = time.time(); ls = []
    for paso in range(PASOS):
        X, Y = zip(*[AUG.muestra_fuerte(*cmp[i]) for i in np.random.randint(0, len(cmp), 4)])
        x = torch.from_numpy(np.stack([AUG.n255(a) for a in X]).astype(np.float32)); y = torch.from_numpy(np.stack([a.copy() for a in Y]))
        lg = F.interpolate(m(pixel_values=x).logits, size=(S, S), mode="bilinear", align_corners=False); l_seg = AUG.perdida(lg, y)
        b = [fach[i] for i in np.random.randint(0, len(fach), 8)]
        hs = m.segformer(pixel_values=tensor([r for r, _, _ in b], voltear=True), output_hidden_states=True).hidden_states
        o = cab((perfil(hs) - mu) / sd); p_ = torch.tensor([min(p, PLANTAS_MAX) for _, p, _ in b]); v_ = torch.tensor([float(v) for _, _, v in b])
        l_con = F.cross_entropy(o[:, :PLANTAS_MAX + 1], p_) + 0.3 * F.smooth_l1_loss(o[:, -1], torch.log1p(v_))
        loss = l_seg + l_con; opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append((l_seg.item(), l_con.item()))
    (mi, iou, _), _ = evalua(m.eval(), sp["val"]); res = evalua_contar()
    pos = [r["plantas_exactas"] for k_, r in res.items() if not k_.startswith("neg")]; neg = [r["dice_no"] for k_, r in res.items() if k_.startswith("neg")]
    nota = float(np.mean(pos)) + 0.5 * (float(np.mean(neg)) if neg else 0)
    log.append(dict(ep=ep + 1, perdidas=np.mean(ls, 0).round(3).tolist(), val_miou=mi, val_ventana=float(iou[2]), nota=nota, contar=res, seg=round(time.time() - t0)))
    print(json.dumps(log[-1]), flush=True)
    if mi >= mi0 - MIOU_TOL and (mejor is None or nota > mejor):
        mejor = nota; m.save_pretrained(f"{SAL}/mejor"); torch.save(dict(red=cab.state_dict(), mu=mu, sd=sd), f"{SAL}/mejor/cabeza.pt"); json.dump(log[-1], open(f"{SAL}/mejor/epoca.json", "w"))
    torch.save(dict(m=m.state_dict(), c=cab.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log, mejor=mejor), f"{SAL}/last.pt.tmp"); os.replace(f"{SAL}/last.pt.tmp", f"{SAL}/last.pt")
json.dump(log, open(f"{SAL}/curva.json", "w"), indent=1)
