"""Línea base SIN entrenar en CMP: (a) SegFormer-B0 ADE20K con tabla ADE→CMP; (b) mit-b0 con cabeza aleatoria."""
import json, glob, torch, numpy as np
from transformers import SegformerForSemanticSegmentation
from evaluar import *
H = "/root/.cache/huggingface/hub/"
ade = glob.glob(H + "models--nvidia--segformer-b0-finetuned-ade-512-512/snapshots/*")[0]
m = SegformerForSemanticSegmentation.from_pretrained(ade).eval()
id2 = {int(k): v for k, v in m.config.id2label.items()}
tabla = np.zeros(150, np.int64)
for i, n in id2.items():
    n = n.lower()
    if n in ("building", "edifice", "house", "skyscraper", "wall", "tower"): tabla[i] = 1
    elif n.startswith("windowpane"): tabla[i] = 2
    elif n in ("door", "double door"): tabla[i] = 3
    elif n == "column": tabla[i] = 10
    elif n == "awning": tabla[i] = 4
res = {}
t = split()
for parte in ("val", "test"):
    (mi, iou, acc), _ = evalua(m, t[parte], tabla)
    res["ADE20K→CMP por tabla, " + parte] = dict(miou=mi, acc=acc, iou={c: float(v) for c, v in zip(CLASES, iou)})
mb = SegformerForSemanticSegmentation.from_pretrained(glob.glob(H + "models--nvidia--mit-b0/snapshots/*")[0], num_labels=NC)
mb.eval(); torch.manual_seed(0)
(mi, iou, acc), _ = evalua(mb, t["test"])
res["mit-b0 + cabeza aleatoria, test"] = dict(miou=mi, acc=acc, iou={c: float(v) for c, v in zip(CLASES, iou)})
json.dump(res, open("linea_base.json", "w"), ensure_ascii=False, indent=1)
for k, v in res.items(): print(k, "mIoU %.3f acc %.3f" % (v["miou"], v["acc"]))
