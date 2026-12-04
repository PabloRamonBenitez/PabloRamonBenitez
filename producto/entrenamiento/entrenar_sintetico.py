"""Ajuste fino mixto: parte de modelos/segformer_b0_cmp (CMP) y añade el sintético del Salut (producto/experimentos/sintetico/generar.py).
Cada época: todo CMP-train + SYN_POR_EPOCA vistas sintéticas aleatorias (con aumentos para acortar el salto sintético→real).
Selección por validación (CMP-val + sintético-val); las fotos reales del Salut NO se usan para entrenar ni para elegir.
Uso: python entrenar_sintetico.py DIR_SINTETICO [épocas]. Reanuda desde ckpt_syn/last.pt."""
import sys, os, json, time, random, numpy as np, torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
from transformers import SegformerForSemanticSegmentation
from comun import *
from evaluar import evalua
torch.set_num_threads(4); torch.manual_seed(1); random.seed(1); np.random.seed(1)
SYN = sys.argv[1]; EP = int(sys.argv[2]) if len(sys.argv) > 2 else 8
BS, R, SYN_POR_EPOCA = 8, 416, 400
AQUI = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(AQUI, "..", "modelos", "segformer_b0_cmp")
os.makedirs("ckpt_syn", exist_ok=True)
sp = split()
cmp_tr = [(np.asarray(i), l) for i, l in (carga(f, R) for f in sp["train"])]
syn_idx = lambda a, b: list(range(a, b))
SYN_TR, SYN_VA, SYN_TE = syn_idx(0, 800), syn_idx(800, 900), syn_idx(900, 1000)


def carga_syn(i, lado):
    im = Image.open(f"{SYN}/img/{i:04d}.png").convert("RGB"); lb = Image.open(f"{SYN}/lab/{i:04d}.png")
    return im.resize((lado, lado), Image.BILINEAR), np.array(lb.resize((lado, lado), Image.NEAREST)).astype(np.int64)


def aumenta_syn(im):
    """El render es gris y limpio; se le añade lo que tienen las fotos: color, desenfoque, ruido, baja resolución, contraste."""
    im = im.copy()
    if random.random() < 0.5: im = im.convert("L").convert("RGB")
    if random.random() < 0.5:
        k = random.uniform(0.4, 0.8); w = im.width; im = im.resize((int(w * k), int(w * k)), Image.BILINEAR).resize((w, w), Image.BILINEAR)
    if random.random() < 0.5: im = im.filter(ImageFilter.GaussianBlur(random.uniform(0.3, 1.5)))
    a = np.asarray(im, np.float32); a = (a - 128) * random.uniform(0.7, 1.4) + 128 + random.uniform(-25, 25)
    a = a * np.random.uniform(0.9, 1.1, 3)[None, None] + np.random.normal(0, random.uniform(0, 8), a.shape)
    return np.clip(a, 0, 255).astype(np.uint8)


def n255(a): return ((a / 255 - MEAN) / STD).transpose(2, 0, 1)


def muestra(im, lb, aug_syn):
    if aug_syn: im = aumenta_syn(Image.fromarray(im) if isinstance(im, np.ndarray) else im)
    im = np.asarray(im)
    c = int(R * random.uniform(0.8, 1.0)); y0, x0 = random.randint(0, R - c), random.randint(0, R - c)
    im = np.asarray(Image.fromarray(im[y0:y0 + c, x0:x0 + c]).resize((S, S), Image.BILINEAR)); lb = np.asarray(Image.fromarray(lb[y0:y0 + c, x0:x0 + c].astype(np.uint8)).resize((S, S), Image.NEAREST)).astype(np.int64)
    if random.random() < 0.5: im, lb = im[:, ::-1], lb[:, ::-1]
    return n255(np.clip(im.astype(np.float32) * (1 if aug_syn else random.uniform(0.8, 1.2)) + (0 if aug_syn else random.uniform(-20, 20)), 0, 255)), lb.copy()


m = SegformerForSemanticSegmentation.from_pretrained(BASE)
enc = [p for n, p in m.named_parameters() if n.startswith("segformer")]; dec = [p for n, p in m.named_parameters() if not n.startswith("segformer")]
opt = torch.optim.AdamW([dict(params=enc, lr=1e-4), dict(params=dec, lr=5e-4)], weight_decay=0.01)
nb = (len(cmp_tr) + SYN_POR_EPOCA) // BS
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[1e-4, 5e-4], total_steps=EP * nb, pct_start=0.15)
ep0, log = 0, []
if os.path.exists("ckpt_syn/last.pt"):
    c = torch.load("ckpt_syn/last.pt", weights_only=False); m.load_state_dict(c["m"]); opt.load_state_dict(c["o"]); sched.load_state_dict(c["s"]); ep0 = c["ep"]; log = c["log"]; print("reanudo", ep0, flush=True)


def eval_syn(idx):
    cm = np.zeros((NC, NC), np.int64); m.eval()
    for i in idx:
        im, lb = carga_syn(i, S)
        x = torch.from_numpy(norm(im))[None]
        with torch.no_grad(): p = m(pixel_values=x).logits.argmax(1)[0].numpy()
        p = np.asarray(Image.fromarray(p.astype(np.uint8)).resize((S, S), Image.NEAREST)); cm += confusion(p.astype(np.int64), lb)
    return miou(cm)[0]


for ep in range(ep0, EP):
    m.train(); t0 = time.time(); fuentes = [("c", i) for i in range(len(cmp_tr))] + [("s", i) for i in random.sample(SYN_TR, SYN_POR_EPOCA)]; random.shuffle(fuentes); ls = []
    for b in range(nb):
        X, Y = [], []
        for t, i in fuentes[b * BS:(b + 1) * BS]:
            if t == "c": x, y = muestra(*cmp_tr[i], False)
            else:
                im, lb = carga_syn(i, R); x, y = muestra(im, lb, True)
            X.append(x); Y.append(y)
        x, y = torch.from_numpy(np.stack(X)), torch.from_numpy(np.stack(Y))
        lg = F.interpolate(m(pixel_values=x).logits, size=(S, S), mode="bilinear", align_corners=False)
        loss = F.cross_entropy(lg, y); opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append(loss.item())
    m.eval(); mc = evalua(m, sp["val"])[0][0]; ms = eval_syn(SYN_VA)
    log.append(dict(ep=ep + 1, loss=float(np.mean(ls)), cmp_val_miou=mc, syn_val_miou=ms, seg=time.time() - t0)); print(json.dumps(log[-1]), flush=True)
    torch.save(dict(m=m.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log), "ckpt_syn/last.pt.tmp"); os.replace("ckpt_syn/last.pt.tmp", "ckpt_syn/last.pt")
    if (mc + ms) >= max([l["cmp_val_miou"] + l["syn_val_miou"] for l in log[:-1]] + [0]): m.save_pretrained("ckpt_syn/mejor"); json.dump(log[-1], open("ckpt_syn/mejor/epoca.json", "w"))
json.dump(log, open("curva_syn.json", "w"))
