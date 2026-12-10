"""Prueba de CMP a resolución NATIVA: foto entera aplastada a 384 (como antes) frente a mosaico de teselas de 512 (medir_fachada.segmenta)."""
import sys, json, numpy as np
sys.path.insert(0, "..")
from PIL import Image
from comun import *
import medir_fachada as MF
cm = {"global": np.zeros((NC, NC), np.int64), "mosaico": np.zeros((NC, NC), np.int64)}
for f in split()["test"]:
    im = Image.open(f).convert("RGB"); lb = np.clip(np.array(Image.open(f[:-3] + "png")).astype(np.int64) - 1, 0, NC - 1)
    cm["global"] += confusion(MF.segmenta(im, mosaico=False).astype(np.int64), lb)
    cm["mosaico"] += confusion(MF.segmenta(im, mosaico=True, tesela=512).astype(np.int64), lb)
out = {}
for k, c in cm.items():
    mi, iou, acc = miou(c); out[k] = dict(miou=mi, acc=acc, iou={n: float(v) for n, v in zip(CLASES, iou)}); print(k, "mIoU %.3f acc %.3f ventana %.3f" % (mi, acc, iou[2]))
json.dump(out, open("resultados_mosaico_cmp.json", "w"), ensure_ascii=False, indent=1)
