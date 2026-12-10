"""El aumento y la pérdida de entrenar_v3.py, en un módulo que se puede importar sin entrenar (lo usan entrenar_v3.py y
afinar_multitarea.py)."""
import math, random
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
from comun import NC, S, MEAN, STD, CLASES

IGN, R = 255, 416
EDIFICIO, NO_VENTANA = 100, 101
EDIF_CLASES = [CLASES.index(c) for c in ("fachada", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local")]


def lado_pre(im, lb, lado):
    return (np.asarray(im.resize((lado, lado), Image.BILINEAR)),
            np.asarray(Image.fromarray(lb.astype(np.uint8)).resize((lado, lado), Image.NEAREST)).astype(np.int64))


def n255(a): return ((a / 255 - MEAN) / STD).transpose(2, 0, 1)


def muestra_base(im, lb):
    c = int(R * random.uniform(0.8, 1.0)); y0, x0 = random.randint(0, R - c), random.randint(0, R - c)
    im2 = np.asarray(Image.fromarray(im[y0:y0 + c, x0:x0 + c]).resize((S, S), Image.BILINEAR))
    lb2 = np.asarray(Image.fromarray(lb[y0:y0 + c, x0:x0 + c].astype(np.uint8)).resize((S, S), Image.NEAREST)).astype(np.int64)
    if random.random() < 0.5: im2, lb2 = im2[:, ::-1], lb2[:, ::-1]
    im2 = np.clip(im2.astype(np.float32) * random.uniform(0.8, 1.2) + random.uniform(-20, 20), 0, 255)
    return im2, lb2


def muestra_fuerte(im, lb):
    """Escala 0,6–1,6 sobre la imagen de 384 (las ventanas llegan de 6 a 40 px), giro ±4°, perspectiva leve, recorte de 384 con relleno
    sin etiqueta, espejo, color (brillo, contraste, saturación, tono), desenfoque o ruido."""
    import cv2
    s = random.uniform(0.6, 1.6) * S / R; asp = math.exp(random.uniform(-0.15, 0.15))
    sx, sy = s * asp, s / asp; H0, W0 = lb.shape
    src = np.float32([[0, 0], [W0, 0], [W0, H0], [0, H0]])
    j = 0.04 * min(W0, H0); dst = (src + np.random.uniform(-j, j, src.shape).astype(np.float32)) * np.float32([sx, sy])
    T = cv2.getPerspectiveTransform(src, dst)
    a = math.radians(random.uniform(-4, 4)); cx, cy = dst[:, 0].mean(), dst[:, 1].mean()
    Rm = np.array([[math.cos(a), -math.sin(a), cx - cx * math.cos(a) + cy * math.sin(a)], [math.sin(a), math.cos(a), cy - cx * math.sin(a) - cy * math.cos(a)], [0, 0, 1]])
    T = Rm @ T; w, h = int(math.ceil(dst[:, 0].max())) + 2, int(math.ceil(dst[:, 1].max())) + 2
    im2 = cv2.warpPerspective(im, T, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(124, 116, 104))
    lb2 = cv2.warpPerspective(lb.astype(np.uint8), T, (w, h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=IGN)
    ph, pw = max(0, S - h), max(0, S - w)
    if ph or pw:
        im2 = np.pad(im2, ((0, ph), (0, pw), (0, 0)), constant_values=120); lb2 = np.pad(lb2, ((0, ph), (0, pw)), constant_values=IGN)
    y0, x0 = random.randint(0, im2.shape[0] - S), random.randint(0, im2.shape[1] - S)
    im2 = im2[y0:y0 + S, x0:x0 + S]; lb2 = lb2[y0:y0 + S, x0:x0 + S].astype(np.int64)
    if random.random() < 0.5: im2, lb2 = im2[:, ::-1], lb2[:, ::-1]
    x = im2.astype(np.float32)
    g = x.mean(2, keepdims=True); x = g + (x - g) * random.uniform(0.6, 1.4)                         # saturación
    x = (x - x.mean()) * random.uniform(0.7, 1.3) + x.mean() * random.uniform(0.75, 1.25)           # contraste y brillo
    x = x * np.random.uniform(0.9, 1.1, 3).astype(np.float32)                                        # tono (balance de blancos)
    if random.random() < 0.2: x = g.repeat(3, 2) * random.uniform(0.8, 1.2)                           # foto en blanco y negro
    x = np.clip(x, 0, 255)
    r = random.random()
    if r < 0.25: x = np.asarray(Image.fromarray(x.astype(np.uint8)).filter(ImageFilter.GaussianBlur(random.uniform(0.5, 1.5))), np.float32)
    elif r < 0.45: x = np.clip(x + np.random.normal(0, random.uniform(3, 10), x.shape), 0, 255)
    return x, lb2


def parcial(lg, y):
    """Etiquetas parciales de otros conjuntos: EDIFICIO = alguna clase de fachada (−log de la suma de sus probabilidades);
    NO_VENTANA = cualquier clase menos ventana (−log(1 − p_ventana)). Suma de los píxeles (se divide fuera)."""
    lp = lg.log_softmax(1); tot = lg.new_zeros(())
    e = y == EDIFICIO
    if e.any(): tot = tot - torch.logsumexp(lp[:, EDIF_CLASES], 1)[e].sum()
    n = y == NO_VENTANA
    if n.any(): tot = tot - torch.log1p(-lp[:, 2].exp().clamp(max=1 - 1e-6))[n].sum()
    return tot, int(e.sum() + n.sum())


def perdida(lg, y, PERDIDA="ce_dice", W=None):
    ys = torch.where(y < NC, y, IGN); nn_ = int((ys != IGN).sum()); par, npar = parcial(lg, y)
    if PERDIDA == "pesos": return F.cross_entropy(lg, ys, weight=W, ignore_index=IGN) + par / max(nn_ + npar, 1)
    l = (F.cross_entropy(lg, ys, ignore_index=IGN, reduction="sum") + par) / max(nn_ + npar, 1)
    y = ys
    if PERDIDA == "ce_dice":
        v = (y != IGN); p = lg.float().softmax(1) * v[:, None]; oh = F.one_hot(torch.where(v, y, 0), NC).permute(0, 3, 1, 2).float() * v[:, None]
        inter = (p * oh).sum((0, 2, 3)); den = p.sum((0, 2, 3)) + oh.sum((0, 2, 3)); presente = oh.sum((0, 2, 3)) > 0
        l = l + (1 - (2 * inter + 1) / (den + 1))[presente].mean()
    return l
