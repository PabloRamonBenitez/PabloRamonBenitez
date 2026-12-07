"""EL EXAMEN DEL ALGORITMO (reconocedor de fachadas), honrado: con fotos reales que el entrenamiento no puede tocar.

Qué entra (la lista, con la huella de cada foto y de cada etiqueta, está en evaluaciones/examen_algoritmo_lista.json; las imágenes no
están en el repositorio):
  - CMP prueba: las 60 fotos de prueba del reparto fijo (entrenamiento/comun.py). Es el mismo protocolo de siempre (entrada 384 × 384).
  - ECP: 104 fotos reales enderezadas de fachadas de otra ciudad, con las ventanas marcadas (entrenamiento/datos_fachadas.py, «ecp_hf»).
  - TMBuD: 300 fotos reales de calle, sin enderezar, de otra ciudad, con edificio, ventana y puerta marcados («tmbud»).
  ECP y TMBuD son enteros del examen: no se entrena con ninguna de sus fotos (datos_fachadas.CONJUNTOS). huellas_del_examen() da las
  huellas prohibidas, para que el entrenamiento compruebe que no usa ninguna.

Qué mide:
  1. PÍXELES. Coincidencia (IoU) por clase y su media (mIoU):
     - CMP: las 12 clases; ventana, puerta y balcón aparte.
     - ECP: ventana / no ventana.
     - TMBuD: fondo / edificio (cualquier clase de fachada) / ventana / puerta. Su «edificio» incluye el tejado, que el modelo llama
       fondo, así que la mIoU de TMBuD está algo castigada; la ventana y la puerta no.
     Entrada: CMP a 384 × 384 (como se entrenó); las demás, la foto con su forma y el lado mayor a 512 px.
  2. CONTAR (fachadas enderezadas, ECP y CMP prueba), con proceso/algoritmo.py leer_fachada, que es lo que usa el método:
     - plantas: la verdad es el número de filas de ventanas de la etiqueta (ventanas que se solapan en alto, filas de 2 o más);
       exactas y ±1;
     - ventanas: la verdad son las manchas de ventana de la etiqueta; el modelo, sus huecos de clase ventana; exactas, ±1 y error medio.
     La escala que se le da (m_por_px) sale de la verdad: 3 m entre filas (en el método la da Google o un plano). No es una pista del
     número de plantas: la misma escala sirve para cualquier número de filas.
  3. DECIR QUE NO. Tiene que decir «no aplica» en trozos de foto sin ninguna ventana ni puerta en la etiqueta (el cuadrado más grande
     así de cada foto de ECP, CMP prueba y TMBuD) y en fotos con menos de dos filas de ventanas; y tiene que aplicar en las fachadas
     enderezadas con dos filas o más.

Uso (desde producto/):
  python evaluaciones/examen_algoritmo.py lista            rehace la lista desde las etiquetas (solo si cambian los conjuntos)
  python evaluaciones/examen_algoritmo.py examen [--modelo CARPETA] [--guardar] [--detalle RUTA.json]
     --modelo: una carpeta de SegFormer (config.json + model.safetensors) para examinar un candidato sin registrarlo; sin ella, el
     modelo registrado (modelos/registro.json). --guardar escribe el resultado en evaluaciones/algoritmo.json (clave «examen»), sin
     borrar lo demás; solo se guarda el del modelo registrado.
  Carpetas: --fachadas (FACHADAS_DIR) y --cmp (CMP_DIR)."""
import argparse, datetime, hashlib, json, math, os, sys, time
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); PRODUCTO = os.path.join(AQUI, "..")
sys.path.insert(0, PRODUCTO); sys.path.insert(0, os.path.join(PRODUCTO, "entrenamiento"))
LISTA = os.path.join(AQUI, "examen_algoritmo_lista.json"); SALIDA = os.path.join(AQUI, "algoritmo.json")
CMP_DIR = os.environ.get("CMP_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "entrenamiento", "datos_cmp"))   # fuera de git; o donde diga CMP_DIR
PASO_M = 3.0             # metros entre filas de ventanas, para dar la escala
LADO = 512               # lado mayor de la entrada para ECP y TMBuD
M_TMBUD = 0.03           # m/px que se da en los trozos de TMBuD (sin filas no hay paso del que sacarla)
HUECO_ECP = [2, 6, 7]   # ventana, balcón, persiana: lo que en ECP es «ventana»
LADO_NEG_MIN = 0.4       # el trozo sin huecos tiene que medir al menos esto del lado menor de la foto, y 160 px


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------------------------------------------
# La verdad que se saca de la etiqueta
# ---------------------------------------------------------------------------------------------------------------------------------
def ventanas_verdad(lb, V=2):
    """Las ventanas de la etiqueta: cajas [x0, y0, x1, y1] de cada mancha (8 vecinos), sin las motas (menos del 10 % del área mediana)."""
    from scipy import ndimage as ndi
    L, n = ndi.label(lb == V, structure=np.ones((3, 3)))
    if not n: return []
    areas = ndi.sum(np.ones_like(L), L, index=np.arange(1, n + 1)); minimo = max(12.0, 0.1 * float(np.median(areas)))
    return [[s[1].start, s[0].start, s[1].stop, s[0].stop] for s, a in zip(ndi.find_objects(L), areas) if a >= minimo]


def filas_verdad(cajas):
    """Filas de ventanas: una ventana entra en una fila si se solapa en alto con ella al menos la mitad de la menor de las dos alturas.
    Cuentan las filas de dos ventanas o más. Devuelve [(y_centro, n_ventanas)] de arriba abajo."""
    filas = []
    for x0, y0, x1, y1 in sorted(cajas, key=lambda c: (c[1] + c[3]) / 2):
        for f in filas:
            a, b = float(np.median(f["y0"])), float(np.median(f["y1"]))
            if min(y1, b) - max(y0, a) >= 0.5 * min(y1 - y0, b - a): f["y0"].append(y0); f["y1"].append(y1); break
        else: filas.append(dict(y0=[y0], y1=[y1]))
    out = [((float(np.median(f["y0"])) + float(np.median(f["y1"]))) / 2, len(f["y0"])) for f in filas if len(f["y0"]) >= 2]
    return sorted(out)


def cuadrado_sin_huecos(lb, prohibidas=(2, 3), lado_min=160):
    """El cuadrado más grande sin ningún píxel de ventana ni puerta (ni sin etiqueta) en la etiqueta: [x0, y0, lado] o None."""
    from scipy import ndimage as ndi
    malo = np.isin(lb, list(prohibidas) + [255]); H, W = malo.shape; k = max(1, min(H, W) // 128)
    m = malo[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k).any((1, 3))     # rejilla gruesa (conservadora)
    S = np.zeros((m.shape[0] + 1, m.shape[1] + 1), np.int32)                          # mayor cuadrado libre (programación dinámica)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            if not m[i, j]: S[i + 1, j + 1] = 1 + min(S[i, j], S[i + 1, j], S[i, j + 1])
    i, j = np.unravel_index(int(S.argmax()), S.shape); lado = int(S[i, j]) * k
    if lado < max(lado_min, LADO_NEG_MIN * min(H, W)): return None
    return [int((j - S[i, j]) * k), int((i - S[i, j]) * k), lado]


# ---------------------------------------------------------------------------------------------------------------------------------
# La lista (se hace una vez; el examen comprueba las huellas)
# ---------------------------------------------------------------------------------------------------------------------------------
def hacer_lista(fachadas, cmp_dir):
    import datos_fachadas as D
    from PIL import Image
    os.environ["CMP_DIR"] = cmp_dir; import comun; comun.CMP = cmp_dir
    items = []
    for f in comun.split()["test"]:
        lb = D.etiqueta_cmp(f[:-3] + "png"); items.append(dict(conjunto="cmp_prueba", id=os.path.basename(f)[:-4],
                                                               ruta="cmp:" + os.path.relpath(f, cmp_dir), sha256_foto=sha256(f),
                                                               sha256_etiqueta=sha256(f[:-3] + "png"), _lb=lb))
    for n in ("ecp_hf", "tmbud"):
        for m in D.indice(n, fachadas):
            items.append(dict(conjunto=n, id=m["id"], ruta=f"fachadas:{n}/unificado/{os.path.basename(m['foto'])}", sha256_foto=m["sha256_foto"],
                              sha256_etiqueta=sha256(m["etiqueta"]), _lb=np.asarray(Image.open(m["etiqueta"]))))
    for it in items:
        lb = it.pop("_lb"); it["alto"], it["ancho"] = int(lb.shape[0]), int(lb.shape[1]); papeles = ["pixeles"]
        if it["conjunto"] in ("cmp_prueba", "ecp_hf"):
            V = ventanas_verdad(lb); F = filas_verdad(V)
            it["verdad"] = dict(ventanas=len(V), plantas=len(F))
            if len(F) >= 2:
                paso = float(np.median(np.diff([y for y, _ in F]))); it["verdad"]["m_por_px"] = round(PASO_M / paso, 5); papeles.append("contar")
            else: papeles.append("debe_decir_no")
        else:
            V = ventanas_verdad(lb); it["verdad"] = dict(ventanas=len(V))
        c = cuadrado_sin_huecos(lb)
        if c: it["trozo_sin_huecos"] = c; papeles.append("trozo_debe_decir_no")
        it["papeles"] = papeles
    L = dict(que="El examen del algoritmo: fotos, huellas y verdad sacada de las etiquetas (evaluaciones/examen_algoritmo.py)",
             hecho=datetime.date.today().isoformat(), carpetas={"cmp": "CMP_DIR (base/ y extended/)", "fachadas": "FACHADAS_DIR (entrenamiento/datos_fachadas.py preparar)"},
             protocolo=dict(paso_m=PASO_M, lado=LADO, m_tmbud=M_TMBUD, lado_neg_min=LADO_NEG_MIN), n=len(items),
             cuentas={k: sum(1 for i in items if k in i["papeles"]) for k in ("pixeles", "contar", "debe_decir_no", "trozo_debe_decir_no")},
             por_conjunto={c: sum(1 for i in items if i["conjunto"] == c) for c in ("cmp_prueba", "ecp_hf", "tmbud")}, imagenes=items)
    json.dump(L, open(LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return L


def huellas_del_examen():
    """Las huellas (sha256) de todas las fotos del examen: el entrenamiento no puede usar ninguna."""
    return {i["sha256_foto"] for i in json.load(open(LISTA, encoding="utf-8"))["imagenes"]}


def _ruta(it, fachadas, cmp_dir):
    base, rel = it["ruta"].split(":", 1)
    return os.path.join(cmp_dir if base == "cmp" else fachadas, rel)


def _etiqueta(it, foto):
    import datos_fachadas as D
    from PIL import Image
    if it["conjunto"] == "cmp_prueba": return D.etiqueta_cmp(foto[:-3] + "png"), foto[:-3] + "png"
    e = foto[:-3] + "png"; return np.asarray(Image.open(e)), e


# ---------------------------------------------------------------------------------------------------------------------------------
# El examen
# ---------------------------------------------------------------------------------------------------------------------------------
def cargar_modelo(carpeta=None):
    """(modelo, sha256 del model.safetensors). Sin carpeta, el registrado. Con carpeta, además lo pone en proceso.algoritmo para que
    leer_fachada lo use."""
    import torch
    from proceso import algoritmo as A
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    if not carpeta: return A.modelo()
    from transformers import SegformerForSemanticSegmentation
    m = SegformerForSemanticSegmentation.from_pretrained(carpeta).eval(); sha = sha256(os.path.join(carpeta, "model.safetensors"))
    A._CACHE["modelo"] = (m, sha); return m, sha


def segmentar(m, img, lado=None, cuadrado=None):
    """Clase de cada píxel (alto, ancho) para una RGB uint8. cuadrado: entrada cuadrada de ese lado (protocolo CMP); lado: lado mayor."""
    import torch, cv2
    H, W = img.shape[:2]
    if cuadrado: w = h = cuadrado
    else: s = lado / max(H, W); w, h = max(32, int(round(W * s))), max(32, int(round(H * s)))
    x = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if w < W else cv2.INTER_LINEAR)
    from comun import norm
    with torch.no_grad(): lg = m(pixel_values=torch.from_numpy(norm(x))[None]).logits
    return torch.nn.functional.interpolate(lg, size=(H, W), mode="bilinear", align_corners=False).argmax(1)[0].numpy()


def _iou(cm):
    inter = np.diag(cm).astype(float); union = cm.sum(0) + cm.sum(1) - np.diag(cm); pres = cm.sum(1) > 0
    iou = np.where(union > 0, inter / np.maximum(union, 1), np.nan)
    return iou, float(np.nanmean(np.where(pres, iou, np.nan)))


def examen(fachadas, cmp_dir, carpeta_modelo=None, detalle=None, solo=None):
    import datos_fachadas as D
    from PIL import Image
    from proceso.algoritmo import leer_fachada
    os.environ["CMP_DIR"] = cmp_dir; import comun; comun.CMP = cmp_dir
    L = json.load(open(LISTA, encoding="utf-8")); m, sha = cargar_modelo(carpeta_modelo); t0 = time.time()
    NC = len(comun.CLASES); EDIF = np.zeros(256, np.int64); EDIF[D.EDIFICIO_CLASES] = 1
    cm = dict(cmp_prueba=np.zeros((NC, NC), np.int64), ecp_hf=np.zeros((2, 2), np.int64), ecp_hueco=np.zeros((2, 2), np.int64), tmbud=np.zeros((4, 4), np.int64))
    contar, negativos, positivos_aplica, malas = [], [], [], []
    for k, it in enumerate(L["imagenes"]):
        if solo and it["conjunto"] not in solo: continue
        foto = _ruta(it, fachadas, cmp_dir)
        if not os.path.exists(foto): malas.append(f"falta {it['ruta']}"); continue
        lb, ruta_lb = _etiqueta(it, foto)
        if sha256(foto) != it["sha256_foto"] or sha256(ruta_lb) != it["sha256_etiqueta"]: malas.append(f"huella distinta: {it['ruta']}"); continue
        img = np.asarray(Image.open(foto).convert("RGB"))
        # 1. píxeles
        if it["conjunto"] == "cmp_prueba":
            im, lbr = comun.carga(foto, comun.S); p = segmentar(m, np.asarray(im), cuadrado=comun.S); cm["cmp_prueba"] += comun.confusion(p, lbr)
        else:
            p = segmentar(m, img, lado=LADO)
            if it["conjunto"] == "ecp_hf":
                g = (lb == 2).astype(np.int64); q = (p == 2).astype(np.int64); cm["ecp_hf"] += np.bincount(g.ravel() * 2 + q.ravel(), minlength=4).reshape(2, 2)
                q2 = np.isin(p, HUECO_ECP).astype(np.int64); cm["ecp_hueco"] += np.bincount(g.ravel() * 2 + q2.ravel(), minlength=4).reshape(2, 2)
            else:
                gm = np.full(lb.shape, -1, np.int64); gm[lb == 0] = 0; gm[lb == D.EDIFICIO] = 1; gm[lb == 2] = 2; gm[lb == 3] = 3
                pm = np.where(p == 2, 2, np.where(p == 3, 3, np.where(EDIF[p] == 1, 1, 0))); ok = gm >= 0
                cm["tmbud"] += np.bincount(gm[ok] * 4 + pm[ok], minlength=16).reshape(4, 4)
        # 2. contar y 3. decir que no
        v = it.get("verdad", {})
        if "contar" in it["papeles"] or "debe_decir_no" in it["papeles"]:
            mpp = v.get("m_por_px") or 0.03
            R = leer_fachada(img, mpp); nv = sum(1 for h in R["huecos"] if h["clase"] == "ventana")
            fila = dict(id=it["id"], conjunto=it["conjunto"], aplica=R["aplica"], por_que_no=R["por_que_no"],
                        plantas=R["plantas"]["n"] if R["aplica"] else None, plantas_verdad=v.get("plantas"), ventanas=nv, ventanas_verdad=v["ventanas"])
            if "contar" in it["papeles"]: contar.append(fila); positivos_aplica.append(R["aplica"])
            else: negativos.append(dict(fila, tipo="menos de dos filas"))
        if "trozo_debe_decir_no" in it["papeles"]:
            x0, y0, s = it["trozo_sin_huecos"]; t = np.ascontiguousarray(img[y0:y0 + s, x0:x0 + s])
            mpp = v.get("m_por_px") or (M_TMBUD if it["conjunto"] == "tmbud" else 0.03)
            R = leer_fachada(t, mpp)
            negativos.append(dict(id=it["id"], conjunto=it["conjunto"], tipo="trozo sin huecos", aplica=R["aplica"], por_que_no=R["por_que_no"],
                                  plantas=R["plantas"]["n"] if R["aplica"] else None))
        if k % 50 == 0: print(f"  {k}/{len(L['imagenes'])} ({time.time() - t0:.0f} s)", file=sys.stderr, flush=True)
    if malas: raise RuntimeError(f"{len(malas)} fotos del examen faltan o no tienen su huella; la primera: {malas[0]}")
    E = dict(modelo_sha256=sha, modelo=carpeta_modelo or "registrado", fecha=datetime.date.today().isoformat(), segundos=round(time.time() - t0))
    if cm["cmp_prueba"].sum():
        iou, mi = _iou(cm["cmp_prueba"]); n = lambda c: round(float(iou[comun.CLASES.index(c)]), 4)
        E["cmp_prueba"] = dict(fotos=L["por_conjunto"]["cmp_prueba"], miou=round(mi, 4), ventana=n("ventana"), puerta=n("puerta"), balcon=n("balcón"),
                               por_clase={c: round(float(x), 4) for c, x in zip(comun.CLASES, iou)})
    if cm["ecp_hf"].sum():
        iou, mi = _iou(cm["ecp_hf"]); E["ecp_fotos_reales"] = dict(fotos=L["por_conjunto"]["ecp_hf"], miou=round(mi, 4), ventana=round(float(iou[1]), 4), clases="no ventana / ventana",
                                     ventana_o_lo_que_la_tapa=round(float(_iou(cm["ecp_hueco"])[0][1]), 4),
                                     nota="ECP marca entero el hueco aunque lo tape una barandilla, una persiana o sea un escaparate; CMP lo llama balcón, "
                                          "persiana o local. «ventana_o_lo_que_la_tapa» cuenta como acierto ventana, persiana o balcón (secundaria)")
    if cm["tmbud"].sum():
        iou, mi = _iou(cm["tmbud"])
        E["tmbud_fotos_reales"] = dict(fotos=L["por_conjunto"]["tmbud"], miou=round(mi, 4), ventana=round(float(iou[2]), 4), puerta=round(float(iou[3]), 4),
                                       edificio=round(float(iou[1]), 4), fondo=round(float(iou[0]), 4), clases="fondo / edificio / ventana / puerta",
                                       nota="el edificio de TMBuD incluye el tejado, que el modelo llama fondo")
    if contar:
        def resumen(F):
            if not F: return None
            a = [f for f in F if f["aplica"]]; dp = [abs(f["plantas"] - f["plantas_verdad"]) for f in a]
            dv = [abs(f["ventanas"] - f["ventanas_verdad"]) for f in F]; rv = [abs(f["ventanas"] / max(f["ventanas_verdad"], 1) - 1) for f in F]
            return dict(fachadas=len(F), aplica=len(a),
                        plantas_exactas=round(sum(d == 0 for d in dp) / len(F), 3), plantas_mas_menos_1=round(sum(d <= 1 for d in dp) / len(F), 3),
                        plantas_exactas_de_las_que_lee=round(sum(d == 0 for d in dp) / len(a), 3) if a else None,
                        ventanas_exactas=round(sum(d == 0 for d in dv) / len(F), 3), ventanas_mas_menos_1=round(sum(d <= 1 for d in dv) / len(F), 3),
                        ventanas_error_medio=round(float(np.mean(rv)), 3))
        E["contar"] = dict(nota="plantas y ventanas: sobre todas las fachadas (no leer cuenta como fallo); escala: 3 m entre filas de la verdad",
                           ecp=resumen([f for f in contar if f["conjunto"] == "ecp_hf"]), cmp_prueba=resumen([f for f in contar if f["conjunto"] == "cmp_prueba"]),
                           todas=resumen(contar))
    if negativos or positivos_aplica:
        E["decir_que_no"] = dict(debe_decir_no=len(negativos), dice_no=sum(1 for f in negativos if not f["aplica"]),
                                 acierto_no=round(sum(1 for f in negativos if not f["aplica"]) / len(negativos), 3) if negativos else None,
                                 por_conjunto={c: dict(n=sum(1 for f in negativos if f["conjunto"] == c), dice_no=sum(1 for f in negativos if f["conjunto"] == c and not f["aplica"]))
                                               for c in sorted({f["conjunto"] for f in negativos})},
                                 por_tipo={t: dict(n=sum(1 for f in negativos if f["tipo"] == t), dice_no=sum(1 for f in negativos if f["tipo"] == t and not f["aplica"]))
                                           for t in sorted({f["tipo"] for f in negativos})},
                                 debe_aplicar=len(positivos_aplica), aplica=int(sum(positivos_aplica)),
                                 acierto_si=round(sum(positivos_aplica) / len(positivos_aplica), 3) if positivos_aplica else None)
    if detalle: json.dump(dict(E, contar_detalle=contar, negativos_detalle=negativos), open(detalle, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return E


def linea(E):
    c, e, t, n, q = E.get("cmp_prueba", {}), E.get("ecp_fotos_reales", {}), E.get("tmbud_fotos_reales", {}), E.get("contar", {}).get("todas") or {}, E.get("decir_que_no", {})
    return (f"CMP mIoU {c.get('miou')} (ventana {c.get('ventana')}, puerta {c.get('puerta')}, balcón {c.get('balcon')}) | ECP ventana {e.get('ventana')} | "
            f"TMBuD mIoU {t.get('miou')} (ventana {t.get('ventana')}, puerta {t.get('puerta')}) | plantas exactas {n.get('plantas_exactas')} (±1 {n.get('plantas_mas_menos_1')}), "
            f"ventanas exactas {n.get('ventanas_exactas')} (±1 {n.get('ventanas_mas_menos_1')}, error {n.get('ventanas_error_medio')}) | "
            f"dice no {q.get('dice_no')}/{q.get('debe_decir_no')}, aplica {q.get('aplica')}/{q.get('debe_aplicar')}")


if __name__ == "__main__":
    import datos_fachadas as D
    ap = argparse.ArgumentParser(); ap.add_argument("orden", choices=["lista", "examen"]); ap.add_argument("--fachadas", default=D.FACHADAS)
    ap.add_argument("--cmp", default=CMP_DIR); ap.add_argument("--modelo"); ap.add_argument("--guardar", action="store_true"); ap.add_argument("--detalle")
    ap.add_argument("--solo", nargs="*", help="solo estos conjuntos (cmp_prueba, ecp_hf, tmbud): para probar; no se guarda")
    a = ap.parse_args()
    if a.orden == "lista":
        L = hacer_lista(a.fachadas, a.cmp); print(L["n"], "imágenes", L["por_conjunto"], L["cuentas"])
    else:
        E = examen(a.fachadas, a.cmp, a.modelo, a.detalle, a.solo); print(linea(E))
        if a.guardar and not a.modelo and not a.solo:
            S = json.load(open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
            S["examen"] = dict(E, programa="evaluaciones/examen_algoritmo.py", lista="evaluaciones/examen_algoritmo_lista.json")
            json.dump(S, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("guardado en", SALIDA)
