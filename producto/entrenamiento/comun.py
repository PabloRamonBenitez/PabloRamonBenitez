"""Datos y métricas comunes: CMP Facade (base+extended = 606 imágenes), 12 clases + fondo."""
import glob, os, random
import numpy as np
from PIL import Image
CMP = os.environ.get("CMP_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_cmp"))   # CMP Facade (base/ y extended/), fuera de git
CLASES = ["fondo", "fachada", "ventana", "puerta", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local"]
NC = len(CLASES)
MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)
S = 384


def lista():
    f = sorted(glob.glob(f"{CMP}/base/*.jpg")) + sorted(glob.glob(f"{CMP}/extended/*.jpg"))
    return f


def split(seed=0):
    """Reparto fijo y reproducible: 60 prueba, 40 validación, resto entrenamiento (todo mezclado base+extended)."""
    f = lista(); r = random.Random(seed); r.shuffle(f)
    return dict(test=sorted(f[:60]), val=sorted(f[60:100]), train=sorted(f[100:]))


def carga(jpg, lado=None):
    im = Image.open(jpg).convert("RGB"); lb = Image.open(jpg[:-3] + "png")
    lb = np.array(lb).astype(np.int64) - 1          # 1..12 → 0..11
    lb = np.clip(lb, 0, NC - 1)
    if lado: 
        im = im.resize((lado, lado), Image.BILINEAR); lb = np.array(Image.fromarray(lb.astype(np.uint8)).resize((lado, lado), Image.NEAREST)).astype(np.int64)
    return im, lb


def norm(im):
    return ((np.asarray(im, np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)


def confusion(pred, gt, n=NC):
    return np.bincount(gt.ravel() * n + pred.ravel(), minlength=n * n).reshape(n, n)


def miou(cm):
    iou = np.diag(cm) / np.maximum(cm.sum(0) + cm.sum(1) - np.diag(cm), 1)
    presente = cm.sum(1) > 0
    return float(iou[presente].mean()), iou, float(np.diag(cm).sum() / cm.sum())
