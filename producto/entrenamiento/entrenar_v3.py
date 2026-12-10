"""v3: ajuste fino de SegFormer en CMP (mismo reparto y protocolo que entrenar.py), con cada mejora como una variable aparte, para
medirlas de una en una contra la línea base. Todo por variables de entorno:
  BASE      pesos de partida en Hugging Face (nvidia/segformer-b0-finetuned-ade-512-512; b1, cityscapes…)
  EP        épocas (30)              BS   lote (8)           LR   lr del codificador (2e-4; el decodificador ×5)
  AUG       base | fuerte            (fuerte: escala 0,6–1,6, giro y perspectiva leves, color, desenfoque, ruido, recorte con relleno)
  PERDIDA   ce | pesos | ce_dice     (pesos: 1/√frecuencia; ce_dice: entropía + dice de las clases)
  EXTRA     carpetas con más fachadas, separadas por «:», en el formato unificado de entrenamiento/datos_fachadas.py (indice.json; etiqueta
            0..11, 100 = edificio sin distinguir, 101 = no ventana, 255 = ignorar). Se niega si alguna foto está en la lista del examen
            (EXAMEN_LISTA, por defecto evaluaciones/examen_algoritmo_lista.json)
  BF16      1 = cálculo en bfloat16 (CPU con AMX: unas tres veces más rápido)
  EXTRA_MEZCLA  x: en cada época, x × (fotos de CMP) fotos extra al azar (1 = mitad y mitad)
  EXTRA_SOLO_EDIFICIO 1: de las extra solo cuentan el edificio y sus partes (el fondo se ignora)
  MITAD     0 | 1: solo la mitad par o impar de las fotos de entrenamiento de CMP (el contador aprende con mapas de fotos no vistas)
  SALIDA    carpeta de los puntos de control (fuera del repositorio: aquí no puede quedar ningún peso)
Se guarda la época de mejor mIoU de validación (SALIDA/mejor) y la curva (SALIDA/curva.json). Reanuda desde SALIDA/last.pt.
Uso (desde entrenamiento/): SALIDA=/tmp/x BASE=... python entrenar_v3.py"""
import glob, json, math, os, random, time
import numpy as np, torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
from transformers import SegformerForSemanticSegmentation
from comun import *
from evaluar import evalua
import aumento as _A
lado_pre, n255 = _A.lado_pre, _A.n255

torch.set_num_threads(int(os.environ.get("HILOS", "4"))); SEM = int(os.environ.get("SEMILLA", "0"))
torch.manual_seed(SEM); random.seed(SEM); np.random.seed(SEM)
BASE = os.environ.get("BASE", "nvidia/segformer-b0-finetuned-ade-512-512"); EP = int(os.environ.get("EP", "30"))
BS = int(os.environ.get("BS", "8")); LR = float(os.environ.get("LR", "2e-4")); AUG = os.environ.get("AUG", "base")
PERDIDA = os.environ.get("PERDIDA", "ce"); BF16 = os.environ.get("BF16", "1") == "1"; SAL = os.environ["SALIDA"]
EXTRA = [c for c in os.environ.get("EXTRA", "").split(":") if c]; IGN = 255; R = 416
EDIFICIO, NO_VENTANA = 100, 101
DEV_REPARTO = os.environ.get("DEV_REPARTO", "train")    # LabelMeFacade trae 100 «train» + 845 «test»: se entrena con las 845 y las 100 sirven para elegir
EDIF_CLASES = [CLASES.index(c) for c in ("fachada", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local")]
os.makedirs(SAL, exist_ok=True)


def huellas_prohibidas():
    """Las huellas de las fotos del examen de fotos reales (lista del examen), con las que no se puede entrenar."""
    import hashlib
    ruta = os.environ.get("EXAMEN_LISTA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evaluaciones", "examen_algoritmo_lista.json"))
    if not os.path.exists(ruta): return None
    return {i["sha256_foto"] for i in json.load(open(ruta, encoding="utf-8"))["imagenes"]}


sp = split()
MITAD = os.environ.get("MITAD")                         # «0» o «1»: entrenar con una mitad de CMP (para leer la otra sin haberla visto)
if MITAD: sp["train"] = sp["train"][int(MITAD)::2]
datos = [lado_pre(*carga(f), R) for f in sp["train"]]; N_CMP = len(datos)
EXTRA_MEZCLA = float(os.environ.get("EXTRA_MEZCLA", "0"))   # >0: en cada época, tantas fotos extra (al azar) como esto × las de CMP
EXTRA_SOLO_EDIFICIO = os.environ.get("EXTRA_SOLO_EDIFICIO") == "1"   # de las extra, solo edificio y sus partes: el resto (fondo) se ignora
PROHIBIDAS = huellas_prohibidas()
for c in EXTRA:                                   # formato unificado: indice.json + <id>.jpg + <id>.png (0..11, EDIFICIO, NO_VENTANA, 255)
    L = json.load(open(os.path.join(c, "indice.json")))
    if PROHIBIDAS is None: raise SystemExit("falta la lista del examen (EXAMEN_LISTA): sin ella no se puede comprobar que no se entrena con él")
    malas = [x["id"] for x in L if x["sha256_foto"] in PROHIBIDAS]
    if malas: raise SystemExit(f"{len(malas)} fotos de {c} son del examen (la primera: {malas[0]}): no se entrena con ellas")
    L = [x for x in L if x.get("reparto") != DEV_REPARTO]      # una parte queda para elegir entre candidatos (no es el examen)
    for x in L:
        im = Image.open(os.path.join(c, x["foto"])).convert("RGB"); lb = np.array(Image.open(os.path.join(c, x["etiqueta"]))).astype(np.int64)
        if EXTRA_SOLO_EDIFICIO: lb = np.where(lb == 0, IGN, lb)
        datos.append(lado_pre(im, lb, R))
    print("extra", c, len(L), flush=True)
print("entrenamiento", len(datos), "validación", len(sp["val"]), flush=True)

freq = np.bincount(np.concatenate([l[l < NC].ravel() for _, l in datos]), minlength=NC).astype(float); freq /= freq.sum()
W = 1 / np.sqrt(np.maximum(freq, 1e-4)); W = torch.tensor(W / W.mean(), dtype=torch.float32)

m = SegformerForSemanticSegmentation.from_pretrained(BASE, num_labels=NC, ignore_mismatched_sizes=True,
    id2label={i: c for i, c in enumerate(CLASES)}, label2id={c: i for i, c in enumerate(CLASES)})
enc = [p for n, p in m.named_parameters() if n.startswith("segformer")]; dec = [p for n, p in m.named_parameters() if not n.startswith("segformer")]
opt = torch.optim.AdamW([dict(params=enc, lr=LR), dict(params=dec, lr=5 * LR)], weight_decay=0.01)
def orden_epoca():
    """Las fotos de una época: todas las de CMP y, con EXTRA_MEZCLA, solo una muestra al azar de las extra."""
    if EXTRA_MEZCLA > 0 and len(datos) > N_CMP:
        k = min(len(datos) - N_CMP, int(EXTRA_MEZCLA * N_CMP))
        return np.random.permutation(np.r_[np.arange(N_CMP), N_CMP + np.random.choice(len(datos) - N_CMP, k, replace=False)])
    return np.random.permutation(len(datos))


nb = len(orden_epoca()) // BS
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[LR, 5 * LR], total_steps=EP * nb, pct_start=0.1)
ep0, log = 0, []
if os.path.exists(f"{SAL}/last.pt"):
    c = torch.load(f"{SAL}/last.pt", weights_only=False); m.load_state_dict(c["m"]); opt.load_state_dict(c["o"]); sched.load_state_dict(c["s"])
    ep0, log = c["ep"], c["log"]; print("reanudo en época", ep0, flush=True)


muestra = _A.muestra_fuerte if AUG == "fuerte" else _A.muestra_base


def perdida(lg, y): return _A.perdida(lg, y, PERDIDA, W)


for ep in range(ep0, EP):
    m.train(); t0 = time.time(); perm = orden_epoca(); ls = []
    for b in range(nb):
        X, Y = zip(*[muestra(*datos[i]) for i in perm[b * BS:(b + 1) * BS]])
        x = torch.from_numpy(np.stack([n255(a) for a in X]).astype(np.float32)); y = torch.from_numpy(np.stack([a.copy() for a in Y]))
        with torch.autocast("cpu", dtype=torch.bfloat16, enabled=BF16):
            lg = m(pixel_values=x).logits
        lg = F.interpolate(lg.float(), size=(S, S), mode="bilinear", align_corners=False)
        loss = perdida(lg, y); opt.zero_grad(); loss.backward(); opt.step(); sched.step(); ls.append(loss.item())
    m.eval(); (mi, iou, acc), _ = evalua(m, sp["val"])
    log.append(dict(ep=ep + 1, loss=float(np.mean(ls)), val_miou=mi, val_acc=acc, val_ventana=float(iou[2]), val_puerta=float(iou[3]), seg=time.time() - t0))
    print(json.dumps(log[-1]), flush=True)
    torch.save(dict(m=m.state_dict(), o=opt.state_dict(), s=sched.state_dict(), ep=ep + 1, log=log), f"{SAL}/last.pt.tmp"); os.replace(f"{SAL}/last.pt.tmp", f"{SAL}/last.pt")
    if mi >= max([l["val_miou"] for l in log[:-1]] + [0]): m.save_pretrained(f"{SAL}/mejor"); json.dump(log[-1], open(f"{SAL}/mejor/epoca.json", "w"))
    json.dump(dict(BASE=BASE, EP=EP, BS=BS, LR=LR, AUG=AUG, PERDIDA=PERDIDA, EXTRA=EXTRA, BF16=BF16, log=log), open(f"{SAL}/curva.json", "w"), indent=1)
