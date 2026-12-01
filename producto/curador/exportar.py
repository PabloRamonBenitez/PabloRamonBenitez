"""Exportación (sección 6): images/ (fotos seleccionadas a la mejor resolución disponible), auxiliary_references/, manifest.json,
coverage_report.json, footprint.geojson, contact_sheet.jpg. Las fotos son de terceros: la salida va FUERA del repositorio."""
import os, json, shutil, io
from PIL import Image
from . import http


def exportar(b, cands, elegidos, cobertura, doc, leads, salida, max_lado=2500):
    os.makedirs(f"{salida}/images", exist_ok=True); os.makedirs(f"{salida}/auxiliary_references", exist_ok=True)
    for i, c in enumerate(elegidos, 1):
        az = f"az{int(c.azimuth_deg):03d}" if c.azimuth_deg is not None else "azNA"
        nombre = f"{i:03d}_{c.elevation_band or 'NA'}_{az}.jpg"; destino = f"{salida}/images/{nombre}"
        raw = http.get(c.image_url, json_out=False, timeout=90, intentos=2) if c.image_url.startswith("http") else open(c.local_path, "rb").read()
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB") if raw else Image.open(c.local_path).convert("RGB")
            im.thumbnail((max_lado, max_lado)); im.save(destino, quality=92); c.width, c.height = im.size
        except Exception: shutil.copy(c.local_path, destino)
        c.filename = nombre
    for c in cands:
        if c.auxiliary and not c.rejected and c.local_path: shutil.copy(c.local_path, f"{salida}/auxiliary_references/{c.media_type}_{c.id}.jpg")
    man = dict(building={k: v for k, v in b.__dict__.items() if k != "footprint"}, coverage_summary=cobertura,
               images=[dict(c.as_dict(), filename=getattr(c, "filename", None)) for c in elegidos],
               auxiliary_references=[c.as_dict() for c in cands if c.auxiliary and not c.rejected],
               rejected_summary={}, documentation=doc, outreach_leads=leads, http_failures=http.FALLOS)
    for c in cands:
        if c.rejected: k = c.rejected.split(" (")[0].split(" de ")[0][:40]; man["rejected_summary"][k] = man["rejected_summary"].get(k, 0) + 1
    json.dump(man, open(f"{salida}/manifest.json", "w"), ensure_ascii=False, indent=1, default=str)
    json.dump(cobertura, open(f"{salida}/coverage_report.json", "w"), ensure_ascii=False, indent=1, default=str)
    json.dump(leads, open(f"{salida}/outreach_leads.json", "w"), ensure_ascii=False, indent=1)
    if b.footprint:
        json.dump(dict(type="Feature", properties=dict(source=b.footprint_source, height_m=b.height_m, levels=b.levels),
                       geometry=dict(type="Polygon", coordinates=[b.footprint])), open(f"{salida}/footprint.geojson", "w"))
    ims = [Image.open(f"{salida}/images/{c.filename}") for c in elegidos if getattr(c, "filename", None)]
    if ims:
        t, W = 220, 8; L = Image.new("RGB", (W * t, ((len(ims) - 1) // W + 1) * t), "white")
        for i, im in enumerate(ims):
            im = im.copy(); im.thumbnail((t - 6, t - 6)); L.paste(im, ((i % W) * t + 3, (i // W) * t + 3))
        L.save(f"{salida}/contact_sheet.jpg", quality=85)
