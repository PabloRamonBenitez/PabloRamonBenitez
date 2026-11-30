"""v2: igual que entrenar.py (mismo reparto, 30 épocas, ADE20K, lr) salvo:
 1) escala real: 70 % recortes de 512 px de la imagen NATIVA → 384 (escala ×0,6–1,2), coherente con el mosaico de medir_fachada;
    30 % imagen entera aplastada a 384 (lo que ve la pasada global que mide las plantas);
 2) pérdida ponderada por clase ∝ 1/√frecuencia (normalizada a media 1).
Reanuda desde ckpt_v2/last.pt. Uso: python entrenar_v2.py [épocas]"""
import sys, os, glob, json, time, random, torch, numpy as np
import torch.nn.functional as F
from transformers import SegformerForSemanticSegmentation
from comun import *
from evaluar import evalua
torch.set_num_threads(4); torch.manual_seed(0); random.seed(0); np.random.seed(0)
EP = int(sys.argv[1]) if len(sys.argv) > 1 else 30
BS, P_ENTERA = 8, 0.3
H = "/root/.cache/huggingface/hub/"
ade = glob.glob(H + "models--nvidia--segformer-b0-finetuned-ade-512-512/snapshots/*")[0]
os.makedirs("ckpt_v2", exist_ok=True)
sp = split()
datos = [carga(f) for f in sp["train"]]; datos = [(np.asarray(i), l) for i, l in datos]          # resolución nativa
freq = np.bincount(np.concatenate([l.ravel() for _, l in datos]), minlength=NC).astype(float); freq /= freq.sum()
W = 1 / np.sqrt(np.maximum(freq, 1e-4)); W = W / W.mean(); PESOS = torch.tensor(W, dtype=torch.float32)
print("frecuencias", np.round(freq, 3).tolist(), "\npesos", np.round(W, 2).tolist(), flush=True)
m = SegformerForSemanticSegmentation.from_pretrained(ade, num_labels=NC, ignore_mismatched_sizes=True,
    id2label={i: c for i, c in enumerate(CLASES)}, label2id={c: i for i, c in enumerate(CLASES)})
enc = [p for n, p in m.named_parameters() if n.startswith("segformer")]; dec = [p for n, p in m.named_parameters() if not n.startswith("segformer")]
opt = torch.optim.AdamW([dict(params=enc, lr=2e-4), dict(params=dec, lr=1e-3)], weight_decay=0.01)
nb = len(datos) // BS
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[2e-4, 1e-3], total_steps=EP * nb, pct_start=0.1)
ep0, log = 0, []
if os.path.exists("ckpt_v2/last.pt"):
    c = torch.load("ckpt_v2/last.pt", weights_only=False); m.load_state_dict(c["m"]); opt.load_state_dict(c["o"]); sched.load_state_dict(c["s"]); ep0 = c["ep"]; log = c["log"]; print("reanudo", ep0, flush=True)


def n255(a): return ((a / 255 - MEAN) / STD).transpose(2, 0, 1)


def muestra(im, lb):
    h, w = lb.shape
    if random.random() < P_ENTERA:
        im2 = np.asarray(Image.fromarray(im).resize((S, S), Image.BILINEAR)); lb2 = np.asarray(Image.fromarray(lb.astype(np.uint8)).resize((S, S), Image.NEAREST)).astype(np.int64)
    else:
        c = int(512 / random.uniform(0.6, 1.2) * 0.75 / 0.75)              # ventana nativa ~427–853 px → 384
        c = min(c, h, w); y0, x0 = random.randint(0, h - c), random.randint(0, w - c)
        im2 = np.asarray(Image.fromarray(im[y0:y0 + c, x0:x0 + c]).resize((S, S), Image.BILINEAR)); lb2 = np.asarray(Image.fromarray(lb[y0:y0 + c, x0:x0 + c].astype(np.uint8)).resize((S, S), Image.NEAREST)).astype(np.int64)
    if random.random() < 0.5: im2, lb2 = im2[:, ::-1], lb2[:, ::-1]
    im2 = np.clip(im2.astype(np.float32) * random.uniform(0.8, 1.2) + random.uniform(-20, 20), 0, 255)
    return n255(im2), lb2.copy()


for ep in range(ep0, EP):
    m.train(); t0 = time.time(); perm = np.random.permutation(len(datos)); ls = []
    for b in range(nb):
        X, Y = zip(*[muestra(*datos[i]) for i in perm[b * BS:(b + 1) * BS]])
        x, y = torch.from_numpy(np.stack(X)), torch.from_numpy(np.stack(Y))
        lg = F.interpolate(m(pixel_values=x).logits, size=(S, S), mode="bilinear", align_corners=False)
        loss = F.cross_entropy(lg, y, weight=PESOS); opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append(loss.item())
    m.eval(); (mi, iou, acc), _ = evalua(m, sp["val"])
    log.append(dict(ep=ep + 1, loss=float(np.mean(ls)), val_miou=mi, val_acc=acc, val_ventana=float(iou[2]), seg=time.time() - t0)); print(json.dumps(log[-1]), flush=True)
    torch.save(dict(m=m.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log), "ckpt_v2/last.pt.tmp"); os.replace("ckpt_v2/last.pt.tmp", "ckpt_v2/last.pt")
    if mi >= max([l["val_miou"] for l in log[:-1]] + [0]): m.save_pretrained("ckpt_v2/mejor"); json.dump(log[-1], open("ckpt_v2/mejor/epoca.json", "w"))
json.dump(log, open("curva_v2.json", "w"))
