"""Evalúa un modelo en val/test de CMP (entrada 384x384, métrica a la resolución original reducida a 384)."""
import sys, json, torch, numpy as np
from transformers import SegformerForSemanticSegmentation
from comun import *
torch.set_num_threads(4)


def predice(model, im, ade_map=None):
    x = torch.from_numpy(norm(im.resize((S, S), Image.BILINEAR)))[None]
    with torch.no_grad(): lg = model(pixel_values=x).logits
    lg = torch.nn.functional.interpolate(lg, size=(S, S), mode="bilinear", align_corners=False)
    if ade_map is not None:  # ADE (150) -> 12 clases por tabla
        p = lg.argmax(1)[0].numpy(); return ade_map[p]
    return lg.argmax(1)[0].numpy()


def evalua(model, archivos, ade_map=None):
    cm = np.zeros((NC, NC), np.int64)
    for f in archivos:
        im, lb = carga(f, S); cm += confusion(predice(model, im, ade_map), lb)
    return miou(cm), cm


if __name__ == "__main__":
    ck, parte = sys.argv[1], sys.argv[2]
    m = SegformerForSemanticSegmentation.from_pretrained(ck).eval()
    (mi, iou, acc), cm = evalua(m, split()[parte])
    out = dict(parte=parte, miou=mi, acc=acc, iou={c: float(v) for c, v in zip(CLASES, iou)})
    print(json.dumps(out, ensure_ascii=False, indent=1))
