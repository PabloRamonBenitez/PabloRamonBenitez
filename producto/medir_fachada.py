#!/usr/bin/env python3
"""foto → máscaras (SegFormer-B0 ajustado en CMP) → medidas de proporción en JSON.

Uso:  python medir_fachada.py foto.jpg [--planta-m 3.10] [--modelo DIR] [--mascara salida.png] [--recorte x0,y0,x1,y1]
Salida (stdout y, con --json, fichero): plantas, paso entre forjados (px y m), huecos por fila, ancho y ritmo, hueco/macizo.
Con la regla de las dos referencias (M9): el paso en px ÷ la planta conocida da m/px; sin referencia solo salen proporciones.
La función `medir(mask)` también se puede llamar con una máscara ya hecha (p. ej. la de verdad de CMP).
Para contar plantas, paso y huecos en una cara enderezada, la entrada del camino es proceso/algoritmo.py (leer_fachada): dice «no
aplica» cuando no puede y cuenta por rejilla; el contador de aquí (_paso_perfil) fallaba en 3 de 7 rejillas dibujadas (specs/A3)."""
import argparse, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
CLASES = ["fondo", "fachada", "ventana", "puerta", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local"]
VENT, BALC, PUERTA, FACH, LOCAL = 2, 6, 3, 1, 11
MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)


_MODELOS = {}


def _modelo(ruta):
    import torch
    from transformers import SegformerForSemanticSegmentation
    torch.set_num_threads(4)
    if not ruta:                                                   # el modelo vigente, el del registro, con su huella comprobada
        sys.path.insert(0, AQUI)
        from proceso.algoritmo import modelo
        return modelo()[0]
    if ruta not in _MODELOS: _MODELOS[ruta] = SegformerForSemanticSegmentation.from_pretrained(ruta).eval()
    return _MODELOS[ruta]


def _probs(m, img, lado, w, h):
    import torch
    x = ((np.asarray(img.resize((lado, lado), Image.BILINEAR), np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)
    with torch.no_grad():
        lg = m(pixel_values=torch.from_numpy(x)[None]).logits
        return torch.nn.functional.interpolate(lg, size=(h, w), mode="bilinear", align_corners=False).softmax(1)[0]


def segmenta(img, modelo=None, lado=384, mosaico=True, tesela=512, solape=0.25, peso_global=0.0):
    """Máscara de clases a la resolución de la foto.
    mosaico=True (por defecto desde el 30/11): además de la pasada global (foto entera a lado×lado, da el contexto),
    se recorre la foto en teselas de `tesela` px con `solape`, cada una a lado×lado, y se promedian las probabilidades.
    Sin mosaico, una foto de 1800 px deja las ventanas pequeñas en ~5 px y desaparecen (F73, ala larga).
    Historia: primero se fijó peso_global=0,5 a priori; en F73 la pasada global borraba las ventanas del ala, y se pasó a
    peso_global=0 (solo teselas) MIRANDO F73 (elección no ciega). Se comprobó después en la prueba de CMP a resolución nativa."""
    import torch
    m = _modelo(modelo); w, h = img.size
    P = _probs(m, img, lado, w, h)
    if mosaico and max(w, h) > tesela * 1.15:
        acc = torch.zeros_like(P); cnt = torch.zeros((1, h, w))
        paso = int(tesela * (1 - solape))
        ys = list(range(0, max(h - tesela, 0) + 1, paso)) or [0]; xs = list(range(0, max(w - tesela, 0) + 1, paso)) or [0]
        if ys[-1] + tesela < h: ys.append(max(h - tesela, 0))
        if xs[-1] + tesela < w: xs.append(max(w - tesela, 0))
        for y0 in ys:
            for x0 in xs:
                tw, th = min(tesela, w - x0), min(tesela, h - y0)
                acc[:, y0:y0 + th, x0:x0 + tw] += _probs(m, img.crop((x0, y0, x0 + tw, y0 + th)), lado, tw, th); cnt[:, y0:y0 + th, x0:x0 + tw] += 1
        P = peso_global * P + (1 - peso_global) * acc / cnt.clamp(min=1)
    return P.argmax(0).numpy().astype(np.uint8)


def _filas(cajas, h_med):
    """Agrupa huecos en filas por el centro vertical (hueco > 0,6·altura mediana ⇒ fila nueva)."""
    cajas = sorted(cajas, key=lambda c: c["cy"]); filas = []
    for c in cajas:
        if filas and c["cy"] - np.mean([k["cy"] for k in filas[-1]]) < 0.6 * h_med: filas[-1].append(c)
        else: filas.append([c])
    return filas


def _paso_perfil(vent):
    """Perfil vertical de píxeles de ventana → picos → cadena más larga de picos equiespaciados (±20 %).
    Robusto a bandas de ventanas continuas que los componentes conectados funden en una sola."""
    from scipy.signal import find_peaks
    H = vent.shape[0]
    p = ndi.gaussian_filter1d(vent.sum(1).astype(float), max(1.0, H / 150))
    if p.max() <= 0: return None, 0, []
    pk, _ = find_peaks(p, prominence=0.15 * p.max(), distance=max(3, H // 80))
    mejor = []
    for i in range(len(pk)):
        for j in range(i + 1, len(pk)):
            d = pk[j] - pk[i]; cad = [pk[i], pk[j]]; sig = pk[j]
            while True:
                c = [q for q in pk if q > sig and abs((q - sig) - d) <= 0.2 * d]
                if not c: break
                q = min(c, key=lambda q: abs((q - sig) - d)); cad.append(q); d = (q - cad[0]) / (len(cad) - 1); sig = q
            if len(cad) > len(mejor): mejor = cad
    # recorte de extremos: una fila cuyo espaciado con la vecina es >12 % MAYOR que la mediana del resto no es planta (p. ej. ojos de buey del tambor)
    # (regla añadida tras ver F09, donde la fila de ojos de buey daba 7 plantas; ajustada a posteriori)
    while len(mejor) > 4:
        d = np.diff(mejor); cambio = False
        for ext, resto in ((0, d[1:]), (-1, d[:-1])):
            if d[ext] / np.median(resto) - 1 > 0.12: mejor = mejor[1:] if ext == 0 else mejor[:-1]; cambio = True; break
        if not cambio: break
    if len(mejor) < 3: return None, len(mejor), list(mejor)
    paso = float(np.polyfit(np.arange(len(mejor)), mejor, 1)[0])      # pendiente: paso medio por mínimos cuadrados
    return paso, len(mejor), mejor


def contar_filas(mask, clase=None, area_min=60, max_ang=35.0, seed=0):
    """Cuenta huecos por FILAS INCLINADAS (perspectiva): componentes de la clase → centros → rectas por RANSAC.
    Cada recta: dos centros, inliers a < 0,5·altura mediana, inclinación < max_ang. Se quita la mejor y se repite.
    Fragmentos del mismo hueco (centros a < 0,5·ancho mediano a lo largo de la recta) se funden en uno.
    'posibles_ocultos': saltos > 1,6× el paso local entre huecos vecinos (estimación, NO cuenta como hueco visto)."""
    clase = VENT if clase is None else clase
    lab, n = ndi.label(ndi.binary_opening(mask == clase, iterations=1))
    obj = ndi.find_objects(lab); C = []
    for i, sl in enumerate(obj, 1):
        a = int((lab[sl] == i).sum())
        if a < area_min: continue
        ys, xs = np.nonzero(lab[sl] == i)
        C.append((xs.mean() + sl[1].start, ys.mean() + sl[0].start, sl[1].stop - sl[1].start, sl[0].stop - sl[0].start))
    if len(C) < 3: return dict(n_componentes=len(C), filas=[])
    C = np.array(C, float); hm = float(np.median(C[:, 3])); wm = float(np.median(C[:, 2]))
    libres = np.ones(len(C), bool); filas = []
    while libres.sum() >= 3:
        idx = np.where(libres)[0]; mejor = None
        for i in idx:
            for j in idx:
                if j <= i: continue
                d = C[j, :2] - C[i, :2]; L = np.hypot(*d)
                if L < 1e-6 or abs(np.degrees(np.arctan2(d[1], d[0]))) % 180 > max_ang and abs(np.degrees(np.arctan2(d[1], d[0]))) % 180 < 180 - max_ang: continue
                nrm = np.array([-d[1], d[0]]) / L
                dist = np.abs((C[idx, :2] - C[i, :2]) @ nrm); inl = idx[dist < 0.5 * hm]
                res = float(dist[dist < 0.5 * hm].mean())
                if mejor is None or len(inl) > len(mejor[0]) or (len(inl) == len(mejor[0]) and res < mejor[1]): mejor = (inl, res, d / L)
        if mejor is None or len(mejor[0]) < 3: break
        inl, _, u = mejor
        t = np.sort(C[inl, :2] @ u); grupos = [[t[0]]]
        for v in t[1:]:
            if v - grupos[-1][-1] < 0.5 * wm: grupos[-1].append(v)
            else: grupos.append([v])
        cen = np.array([np.mean(g) for g in grupos]); gap = np.diff(cen); ocult = 0
        for k in range(len(gap)):
            loc = np.median(np.r_[gap[max(0, k - 2):k], gap[k + 1:k + 3]]) if len(gap) > 1 else gap[k]
            if gap[k] > 1.6 * loc: ocult += int(round(gap[k] / loc)) - 1
        yc = float(C[inl, 1].mean()); ang = float(np.degrees(np.arctan2(u[1], u[0])))
        filas.append(dict(y_media_px=round(yc, 1), inclinacion_grados=round(ang, 1), huecos_vistos=len(grupos), posibles_ocultos=ocult,
                          x_px=[round(float(x), 1) for x in sorted(C[inl, 0])]))
        libres[inl] = False
    filas.sort(key=lambda f: f["y_media_px"])
    return dict(n_componentes=int(len(C)), filas=filas)


def medir(mask, planta_m=None, min_area_rel=4e-4):
    H, W = mask.shape
    vent = (mask == VENT) | (mask == BALC) * 0
    lab, n = ndi.label(ndi.binary_opening(vent, iterations=1))
    cajas = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        a = int((lab[sl] == i).sum())
        if a < min_area_rel * H * W: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        if (y1 - y0) < 1.1 * (x1 - x0) * 0.4 and (x1 - x0) > 4 * (y1 - y0): continue   # franjas muy planas ≠ hueco
        cajas.append(dict(x0=x0, x1=x1, y0=y0, y1=y1, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, w=x1 - x0, h=y1 - y0))
    out = dict(imagen_px=[W, H], n_huecos=len(cajas))
    fachada_px = int(((mask != 0)).sum())
    out["hueco_macizo"] = round(float((mask == VENT).sum() / max(((mask == FACH) | (mask == VENT)).sum(), 1)), 3)
    if len(cajas) < 2 and (mask == VENT).sum() < 20:
        out.update(plantas=len(cajas), paso_forjado_px=None, aviso="menos de 2 huecos: no hay ritmo medible"); return out
    h_med = float(np.median([c["h"] for c in cajas])); w_med = float(np.median([c["w"] for c in cajas]))
    filas = _filas(cajas, h_med)
    paso, plantas, picos = _paso_perfil(vent)
    out.update(plantas_con_huecos=len(filas), plantas=plantas, paso_forjado_px=None if paso is None else round(paso, 2), picos_y_px=[round(float(p), 1) for p in picos])
    if paso is None: out["aviso"] = "no se encontró una cadena de ≥3 filas de ventanas equiespaciadas"
    if paso and planta_m: out.update(m_por_px=round(planta_m / paso, 5), paso_forjado_m=planta_m)
    filas_out = []
    for f in sorted(filas, key=lambda f: np.mean([c["cy"] for c in f])):
        xs = sorted(c["cx"] for c in f)
        filas_out.append(dict(y_px=round(float(np.mean([c["cy"] for c in f])), 1), n=len(f), ancho_px=round(float(np.median([c["w"] for c in f])), 1),
                              ritmo_px=round(float(np.median(np.diff(xs))), 1) if len(xs) > 1 else None))
    out["filas"] = filas_out
    out["ancho_hueco_px"] = round(w_med, 1); out["alto_hueco_px"] = round(h_med, 1)
    rit = [f["ritmo_px"] for f in filas_out if f["ritmo_px"]]
    out["ritmo_horizontal_px"] = round(float(np.median(rit)), 1) if rit else None
    if "m_por_px" in out:
        k = out["m_por_px"]; out["ancho_hueco_m"] = round(w_med * k, 2); out["ritmo_horizontal_m"] = None if not rit else round(out["ritmo_horizontal_px"] * k, 2)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("foto"); ap.add_argument("--planta-m", type=float); ap.add_argument("--modelo")
    ap.add_argument("--mascara"); ap.add_argument("--json"); ap.add_argument("--recorte"); ap.add_argument("--sin-mosaico", action="store_true")
    a = ap.parse_args()
    im = Image.open(a.foto).convert("RGB")
    if a.recorte: im = im.crop(tuple(int(v) for v in a.recorte.split(",")))
    # plantas y paso: pasada GLOBAL (validada: F09 +0,5 %, F01 −0,6 %); conteo de huecos: MOSAICO (ventanas pequeñas).
    # Separación decidida el 30/11 tras ver que el mosaico movía el paso de F01 de −0,6 % a −2,8 % (no ciega).
    mk_g = segmenta(im, a.modelo, mosaico=False)
    mk = mk_g if a.sin_mosaico else segmenta(im, a.modelo, mosaico=True)
    if a.mascara:
        pal = np.array([[0, 0, 0], [200, 200, 200], [0, 90, 255], [255, 0, 0], [255, 200, 0], [150, 0, 150], [0, 200, 0], [0, 200, 200], [255, 120, 0], [120, 80, 0], [255, 0, 255], [90, 90, 0]], np.uint8)
        Image.fromarray(pal[mk]).save(a.mascara)
    r = medir(mk_g, a.planta_m); r["foto"] = os.path.basename(a.foto); r["filas_inclinadas"] = contar_filas(mk)
    s = json.dumps(r, ensure_ascii=False, indent=1); print(s)
    if a.json: open(a.json, "w").write(s)
