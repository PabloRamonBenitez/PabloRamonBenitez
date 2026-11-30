"""Ajuste fino de SegFormer-B0 (partiendo de ADE20K) en CMP Facade, CPU. Reanuda desde ckpt/last.pt.
Uso: python entrenar.py [épocas]"""
import sys, os, glob, json, time, random, torch, numpy as np
import torch.nn.functional as F
from transformers import SegformerForSemanticSegmentation
from comun import *
from evaluar import evalua
torch.set_num_threads(4); torch.manual_seed(0); random.seed(0); np.random.seed(0)
EP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
BS, R = 8, 416           # lote y lado de precarga (recorte aleatorio a S=384)
H = "/root/.cache/huggingface/hub/"
BASE = os.environ.get("BASE", "segformer-b0-finetuned-ade-512-512")        # B1: BASE=segformer-b1-finetuned-ade-512-512
CK = os.environ.get("CKPT", "ckpt")
ade = glob.glob(H + f"models--nvidia--{BASE}/snapshots/*")[0]
os.makedirs(CK, exist_ok=True)
sp = split()
print("train/val/test", len(sp["train"]), len(sp["val"]), len(sp["test"]), flush=True)
datos = [carga(f, R) for f in sp["train"]]
datos = [(np.asarray(i), l) for i, l in datos]
m = SegformerForSemanticSegmentation.from_pretrained(ade, num_labels=NC, ignore_mismatched_sizes=True,
    id2label={i: c for i, c in enumerate(CLASES)}, label2id={c: i for i, c in enumerate(CLASES)})
enc = [p for n, p in m.named_parameters() if n.startswith("segformer")]
dec = [p for n, p in m.named_parameters() if not n.startswith("segformer")]
opt = torch.optim.AdamW([dict(params=enc, lr=2e-4), dict(params=dec, lr=1e-3)], weight_decay=0.01)
nb = len(datos) // BS; total = EP * nb
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[2e-4, 1e-3], total_steps=total, pct_start=0.1)
ep0, log = 0, []
if os.path.exists(f"{CK}/last.pt"):
    c = torch.load(f"{CK}/last.pt", weights_only=False); m.load_state_dict(c["m"]); opt.load_state_dict(c["o"]); sched.load_state_dict(c["s"]); ep0 = c["ep"]; log = c["log"]
    print("reanudo en época", ep0, flush=True)


def norm255(im):
    return ((im / 255 - MEAN) / STD).transpose(2, 0, 1)


def lote(idx):
    X, Y = [], []
    for i in idx:
        im, lb = datos[i]
        c = int(R * random.uniform(0.8, 1.0))
        y0, x0 = random.randint(0, R - c), random.randint(0, R - c)
        im = im[y0:y0 + c, x0:x0 + c]; lb = lb[y0:y0 + c, x0:x0 + c]
        im = np.asarray(Image.fromarray(im).resize((S, S), Image.BILINEAR)); lb = np.asarray(Image.fromarray(lb.astype(np.uint8)).resize((S, S), Image.NEAREST)).astype(np.int64)
        if random.random() < 0.5: im, lb = im[:, ::-1], lb[:, ::-1]      # espejo horizontal (no afecta a medidas verticales)
        im = im.astype(np.float32) * random.uniform(0.8, 1.2) + random.uniform(-20, 20)
        X.append(norm255(np.clip(im, 0, 255))); Y.append(lb.copy())
    return torch.from_numpy(np.stack(X)), torch.from_numpy(np.stack(Y))


for ep in range(ep0, EP):
    m.train(); t0 = time.time(); perm = np.random.permutation(len(datos)); ls = []
    for b in range(nb):
        x, y = lote(perm[b * BS:(b + 1) * BS])
        lg = F.interpolate(m(pixel_values=x).logits, size=(S, S), mode="bilinear", align_corners=False)
        loss = F.cross_entropy(lg, y); opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append(loss.item())
    m.eval(); (mi, iou, acc), _ = evalua(m, sp["val"])
    log.append(dict(ep=ep + 1, loss=float(np.mean(ls)), val_miou=mi, val_acc=acc, seg=time.time() - t0))
    print(json.dumps(log[-1]), flush=True)
    torch.save(dict(m=m.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log), f"{CK}/last.pt.tmp"); os.replace(f"{CK}/last.pt.tmp", f"{CK}/last.pt")
    if mi >= max([l["val_miou"] for l in log[:-1]] + [0]): m.save_pretrained(f"{CK}/mejor"); json.dump(log[-1], open(f"{CK}/mejor/epoca.json", "w"))
json.dump(log, open(f"curva_{CK}.json" if CK != "ckpt" else "curva.json", "w"))
