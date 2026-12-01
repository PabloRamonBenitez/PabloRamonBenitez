"""Fase 3: descarga de trabajo, pre-filtro técnico (3.1), clasificación semántica (3.2) y deduplicación por punto de vista (3.3).
3.2 se hace con CLIP sin entrenar (no hay VLM local en CPU); 3.3 con DINOv2 (VPR), que la especificación prefiere a CLIP."""
import os, io, glob, time, numpy as np
from PIL import Image
from . import http, geo

_M = {}


def descargar(cands, carpeta, max_lado=1024):
    os.makedirs(carpeta, exist_ok=True)
    for c in cands:
        if c.local_path and os.path.exists(c.local_path): continue
        url = c.thumb_url or c.image_url
        ruta = os.path.join(carpeta, c.id + ".jpg")
        if os.path.exists(ruta): c.local_path = ruta; continue
        if url and "wikimedia.org" in url: time.sleep(0.7)          # Wikimedia corta con 429 si se descarga deprisa
        raw = http.get(url, json_out=False, timeout=60, intentos=3) if url and url.startswith("http") else None
        if not raw: c.rejected = "descarga"; continue
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB"); im.thumbnail((max_lado, max_lado)); im.save(ruta, quality=90); c.local_path = ruta
        except Exception: c.rejected = "imagen ilegible"


def prefiltro(cands, lado_min=640):
    import imagehash
    vistos = {}
    for c in cands:
        if c.rejected or not c.local_path: continue
        im = Image.open(c.local_path)
        w, h = (c.width or im.width), (c.height or im.height)
        if max(w, h) < lado_min: c.rejected = f"resolución {max(w, h)} px < {lado_min}"; continue
        g = np.asarray(im.convert("L"), np.float32)
        lap = g[1:-1, 1:-1] * -4 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
        c.sharpness = float(lap.var())
        if c.sharpness < 15: c.rejected = "desenfocada"; continue
        c.phash = str(imagehash.phash(im))
        dup = next((k for k in vistos if imagehash.hex_to_hash(k) - imagehash.hex_to_hash(c.phash) <= 6), None)
        if dup:
            o = vistos[dup]
            if (c.width or 0) * (c.height or 0) > (o.width or 0) * (o.height or 0): o.rejected = f"duplicado pHash de {c.id}"; vistos[dup] = c
            else: c.rejected = f"duplicado pHash de {o.id}"
        else: vistos[c.phash] = c
        luz = float(g.mean()); c.quality_score = round(min(1, c.sharpness / 400) * 0.5 + min(1, max(w, h) / 2000) * 0.3 + (0.2 if 50 < luz < 210 else 0.0), 3)


# ------------------------------------------------------------------ 3.2 clasificación (CLIP)
P = {
    "exterior": (["a photo of the outside of a building", "an exterior view of a building"], ["a photo of the interior of a room", "an indoor photo of a hall or museum"]),
    "media_type": {
        "modern_photo": ["a modern color photograph of a building"], "archival_photo": ["an old black and white archival photograph of a building", "a vintage sepia photo"],
        "drawing_or_engraving": ["an architectural drawing or sketch or engraving"], "blueprint_or_plan": ["an architectural floor plan or section blueprint with lines"],
        "physical_scale_model": ["a photo of a physical architectural scale model"], "render_3d": ["a grey 3D computer rendering of a building"]},
    "elevation_band": {"street": ["a photo of a building taken from street level looking up", "a street-level photo of a building facade"],
                       "elevated_oblique": ["an elevated oblique view of a building from a high viewpoint or drone"],
                       "top_down": ["a top-down aerial or satellite view of a roof"]},
    "shot_scale": {"full_building": ["a photo showing the whole building"], "partial_facade": ["a photo of part of a building facade"],
                   "architectural_detail": ["a close-up of an architectural detail"]},
}


def _clip():
    if "clip" not in _M:
        import torch, glob as g
        from transformers import CLIPModel, CLIPProcessor
        torch.set_num_threads(4)
        r = g.glob("/root/.cache/huggingface/hub/models--openai--clip-vit-base-patch32/snapshots/*")[0]
        _M["clip"] = (CLIPModel.from_pretrained(r).eval(), CLIPProcessor.from_pretrained(r))
    return _M["clip"]


def _vec(o):
    import torch
    return o if torch.is_tensor(o) else o.pooler_output


def _emb_img(paths):
    import torch
    m, p = _clip(); out = []
    for i in range(0, len(paths), 16):
        ims = [Image.open(x).convert("RGB") for x in paths[i:i + 16]]
        with torch.no_grad(): f = _vec(m.get_image_features(**p(images=ims, return_tensors="pt")))
        out.append((f / f.norm(dim=-1, keepdim=True)).numpy())
    return np.concatenate(out) if out else np.zeros((0, 512))


def _emb_txt(txts):
    import torch
    m, p = _clip()
    with torch.no_grad(): f = _vec(m.get_text_features(**p(text=txts, return_tensors="pt", padding=True)))
    return (f / f.norm(dim=-1, keepdim=True)).numpy()


def _elige(E, opciones):
    nombres = list(opciones); txt = [t for n in nombres for t in opciones[n]]; T = _emb_txt(txt); S = 100 * E @ T.T
    idx = np.cumsum([0] + [len(opciones[n]) for n in nombres]); sc = np.stack([S[:, idx[i]:idx[i + 1]].max(1) for i in range(len(nombres))], 1)
    pr = np.exp(sc - sc.max(1, keepdims=True)); pr /= pr.sum(1, keepdims=True)
    return [nombres[k] for k in pr.argmax(1)], pr.max(1)


import re
AUX = ("drawing_or_engraving", "blueprint_or_plan", "physical_scale_model", "render_3d")
AUX_TITULO = re.compile(r"макет|maquet|model|modell|модел|render|візуал|визуал|проєкт|проект|project|plan|план|схем|draw|dessin|креслен|чертеж|section|розріз|разрез|elevation|alzado|sketch|ескіз|эскиз", re.I)


def _gris(path):
    a = np.asarray(Image.open(path).convert("RGB"), np.float32); return float(np.abs(a - a.mean(2, keepdims=True)).mean()) < 6


def clasificar(cands, b):
    vivos = [c for c in cands if not c.rejected and c.local_path]
    if not vivos: return
    E = _emb_img([c.local_path for c in vivos])
    pos, neg = P["exterior"]; T = _emb_txt(pos + neg); S = E @ T.T
    ext = S[:, :len(pos)].max(1) > S[:, len(pos):].max(1)
    mt, mtp = _elige(E, P["media_type"]); eb, _ = _elige(E, P["elevation_band"]); ss, _ = _elige(E, P["shot_scale"])
    # ¿es el edificio? anclas = categoría de Commons del edificio y PastVu con el nombre; coherencia: el ancla debe parecerse a otra ancla
    nombres = [n.lower() for v in b.names.values() for n in v]
    anc = [i for i, c in enumerate(vivos) if c.query.startswith("category:") or (c.source == "pastvu" and any(n[:12] in (c.title or "").lower() for n in nombres))
           or c.source.startswith("manual_inbox")]
    if len(anc) >= 2:
        A = E[anc]; SA = A @ A.T; np.fill_diagonal(SA, 0); anc = [a for a, s in zip(anc, SA.max(1)) if s >= 0.78] or anc
    for i, c in enumerate(vivos):
        c.is_exterior = bool(ext[i]); c.elevation_band = c.elevation_band or eb[i]; c.shot_scale = ss[i]
        tipo = mt[i]
        # CLIP confunde el hormigón blanco con maquetas: material auxiliar SOLO si CLIP está muy seguro Y el título lo apoya
        if tipo in AUX and not (mtp[i] > 0.6 and AUX_TITULO.search(f"{c.title} {c.source_url} {c.query}")):
            tipo = "archival_photo" if _gris(c.local_path) else "modern_photo"
        c.media_type = c.media_type or tipo
        c.is_target = 1.0 if i in anc else (float(max(0.0, (E[anc] @ E[i]).max())) if anc else 0.5)
        if c.media_type in ("drawing_or_engraving", "blueprint_or_plan", "physical_scale_model", "render_3d"): c.auxiliary = True
        if c.is_target < 0.72 and not c.auxiliary: c.rejected = c.rejected or f"no parece el edificio (sim. {c.is_target:.2f})"
        elif not c.is_exterior and not c.auxiliary: c.rejected = c.rejected or "interior"
        elif c.shot_scale == "architectural_detail" and not c.auxiliary: c.rejected = c.rejected or "detalle aislado"
        if b.building_status == "extant" and c.media_type == "archival_photo" and b.target_epoch is None: c.quality_score *= 0.9
    _epoca(vivos, b)


def _epoca(vivos, b):
    """Sección 12: estado objetivo. Penaliza fotos fuera del intervalo; en demolidos, rechaza las posteriores a la demolición."""
    for c in vivos:
        if not c.year: continue
        if b.building_status == "demolished" and b.demolition_year and c.year > b.demolition_year:
            c.rejected = c.rejected or f"posterior a la demolición ({c.year} > {b.demolition_year})"
        elif b.target_epoch:
            a0, a1 = b.target_epoch
            if not (a0 <= c.year <= a1): c.quality_score *= max(0.4, 1 - min(abs(c.year - a0), abs(c.year - a1)) / 40)


# ------------------------------------------------------------------ 3.3 VPR con DINOv2
def _dino():
    if "dino" not in _M:
        import torch, glob as g
        from transformers import AutoModel, AutoImageProcessor
        r = g.glob("/root/.cache/huggingface/hub/models--facebook--dinov2-small/snapshots/*")[0]
        _M["dino"] = (AutoModel.from_pretrained(r).eval(), AutoImageProcessor.from_pretrained(r))
    return _M["dino"]


def vpr_dedup(cands, umbral=0.88, top=2):
    import torch
    vivos = [c for c in cands if not c.rejected and not c.auxiliary and c.local_path]
    if len(vivos) < 2: return
    m, p = _dino(); E = []
    for i in range(0, len(vivos), 8):
        ims = [Image.open(c.local_path).convert("RGB") for c in vivos[i:i + 8]]
        with torch.no_grad(): o = m(**p(images=ims, return_tensors="pt"))
        f = torch.cat([o.last_hidden_state[:, 0], o.last_hidden_state[:, 1:].mean(1)], 1)    # CLS + media de parches
        E.append(torch.nn.functional.normalize(f, dim=-1).numpy())
    E = np.concatenate(E); S = E @ E.T
    orden = sorted(range(len(vivos)), key=lambda i: -(vivos[i].quality_score - 0.5 * vivos[i].occlusion_score))
    grupo = [-1] * len(vivos); g = 0
    for i in orden:
        if grupo[i] >= 0: continue
        miembros = [j for j in orden if grupo[j] < 0 and S[i, j] > umbral]
        for k, j in enumerate(miembros):
            grupo[j] = g; vivos[j].vpr_group = g
            if k >= top: vivos[j].rejected = f"mismo punto de vista que el grupo VPR {g} (DINOv2 > {umbral})"
        g += 1
    return E
