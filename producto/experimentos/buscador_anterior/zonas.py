"""Cobertura por ZONAS DE CÁMARA (dónde estaba el fotógrafo), con fuentes sin clave.
Uso: python zonas.py config.json SALIDA   (SALIDA = la misma carpeta del agente, FUERA del repositorio; necesita catalogo.json y min/)

1. Busca fotos geolocalizadas desde el centro y desde 8 puntos en anillo (Commons geosearch, PastVu), no solo desde el centro
   (antes: una sola consulta de 400 m cortada en 200 resultados).
2. Pertinencia: parecido CLIP con las anclas seguras del agente (categoría de Commons + PastVu con el nombre en el título).
3. Zona de cada foto pertinente = rumbo edificio→cámara en 8 sectores (N, NE…) y distancia (cerca < 80 m, media < 250 m, lejos).
   Si la coordenada cae a < 15 m del centro es la posición del OBJETO, no de la cámara: queda «sin zona».
4. Dibuja la cobertura sobre ortofoto (Esri World Imagery, teselas públicas; atribución en la imagen) → cobertura.jpg
   y escribe zonas.json con la tabla y los huecos.
Limitación: Flickr (sin clave), la web y casi toda la categoría de Commons no traen posición: no entran en el mapa."""
import sys, os, json, math, time, io, collections
import numpy as np, torch
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(AQUI, "..", "triaje")); sys.path.insert(0, os.path.join(AQUI, "..", "..", "curador"))
import fuentes as F, triaje as T

SECT = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]


def desplaza(lat, lon, rumbo, m):
    return lat + m * math.cos(math.radians(rumbo)) / 111320, lon + m * math.sin(math.radians(rumbo)) / (111320 * math.cos(math.radians(lat)))


def rumbo_dist(lat0, lon0, lat, lon):
    dx = (lon - lon0) * 111320 * math.cos(math.radians(lat0)); dy = (lat - lat0) * 111320
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360, math.hypot(dx, dy)


def emb(im):
    M = T._modelo()
    with torch.no_grad():
        f = T._vec(M["m"].get_image_features(**M["p"](images=im.convert("RGB"), return_tensors="pt")))
    return (f / f.norm(dim=-1, keepdim=True))[0].numpy()


def recoge(lat, lon, nota):
    pts = [(lat, lon, 400)] + [desplaza(lat, lon, a, 250) + (250,) for a in range(0, 360, 45)]
    out = []
    for la, lo, r in pts:
        for nombre, fn in (("commons", lambda: F._commons_info([x["title"] for x in F._api_c(action="query", format="json", list="geosearch",
                                                         gscoord=f"{la}|{lo}", gsradius=r, gsnamespace=6, gslimit=500)["query"]["geosearch"]], "zonas")),
                           ("pastvu", lambda: F.pastvu(la, lo, 100))):
            try: lst = fn()
            except Exception as e: nota(f"  ! {nombre} ({la:.5f},{lo:.5f}): {type(e).__name__} {str(e)[:80]}"); lst = []
            out += lst; time.sleep(2)
        nota(f"  punto ({la:.5f},{lo:.5f}) r={r} m → acumuladas {len(out)}")
    return out


def tesela(z, x, y):
    r = F._get(f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", intentos=3)
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def ortofoto(lat, lon, z=18, n=5):
    N = 2 ** z; fx = (lon + 180) / 360 * N; fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * N
    x0, y0 = int(fx) - n // 2, int(fy) - n // 2; L = Image.new("RGB", (256 * n, 256 * n))
    for i in range(n):
        for j in range(n):
            try: L.paste(tesela(z, x0 + i, y0 + j), (256 * i, 256 * j))
            except Exception: pass
            time.sleep(0.2)
    def px(la, lo):
        X = (lo + 180) / 360 * N; Y = (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * N
        return (X - x0) * 256, (Y - y0) * 256
    return L, px


def main(cfg, out):
    log = []
    def nota(*a): s = " ".join(map(str, a)); print(s, flush=True); log.append(s)
    n = F.nominatim(cfg["nombre"]); lat, lon = float(cfg.get("lat") or n["lat"]), float(cfg.get("lon") or n["lon"])
    cat = json.load(open(f"{out}/catalogo.json")); por_url = {c["url_imagen"]: c for c in cat}
    import agente as AG
    ag = AG.Agente(cfg, out); ag.identidad(); claves = set(ag.claves())   # antes había palabras del Salut y del crematorio escritas a mano
    anc = [c for c in cat if c.get("min") and (c.get("consulta", "").startswith("categoría") or (c["fuente"] == "pastvu" and any(k in (c.get("titulo") or "").lower() for k in claves)))]
    A = np.stack([emb(Image.open(f"{out}/{c['min']}")) for c in anc]); nota(f"[zonas] {len(anc)} anclas")
    nuevos = [c for c in recoge(lat, lon, nota) if c.get("url_imagen") and c["url_imagen"] not in por_url]
    uniq = {c["url_imagen"]: c for c in nuevos}; nota(f"[zonas] {len(uniq)} candidatas geolocalizadas nuevas")
    os.makedirs(f"{out}/min_zonas", exist_ok=True); filas = []
    todas = [c for c in cat if c.get("lat") and c.get("min")] + list(uniq.values())
    for k, c in enumerate(todas):
        if not c.get("lat") or not c.get("lon"): continue
        try:
            if c.get("min"): im = Image.open(f"{out}/{c['min']}")
            else:
                p = f"{out}/min_zonas/{k}.jpg"
                if not os.path.exists(p):
                    im = Image.open(io.BytesIO(F._get(c.get("url_miniatura") or c["url_imagen"], intentos=3).content)).convert("RGB"); im.thumbnail((640, 640)); im.save(p)
                im = Image.open(p); c["min"] = os.path.relpath(p, out)
        except Exception: continue
        e = emb(im); sim = float((A @ e).max()); ancla = c in anc
        rb, d = rumbo_dist(lat, lon, c["lat"], c["lon"])
        filas.append(dict(min=c["min"], fuente=c["fuente"], titulo=(c.get("titulo") or "")[:90], pagina=c.get("pagina"), anio=c.get("anio"), lat=c["lat"], lon=c["lon"],
                          sim=round(sim, 3), pertinente=bool(ancla or sim > 0.80), dudosa=bool(not ancla and 0.72 < sim <= 0.80),
                          rumbo=round(rb), dist_m=round(d), sector=None if d < 15 else SECT[int(((rb + 22.5) % 360) // 45)],
                          banda=None if d < 15 else ("cerca" if d < 80 else "media" if d < 250 else "lejos")))
    per = [f for f in filas if f["pertinente"]]
    tabla = {s: collections.Counter(f["banda"] for f in per if f["sector"] == s) for s in SECT}
    huecos = [s for s in SECT if sum(tabla[s].values()) == 0]
    res = dict(edificio=cfg["nombre"], centro=[lat, lon], geolocalizadas=len(filas), pertinentes=len(per), dudosas=sum(f["dudosa"] for f in filas),
               sin_zona=sum(1 for f in per if f["sector"] is None), cobertura={s: dict(tabla[s]) for s in SECT}, huecos=huecos, fotos=filas, registro=log)
    json.dump(res, open(f"{out}/zonas.json", "w"), ensure_ascii=False, indent=1)
    # mapa
    L, px = ortofoto(lat, lon); d = ImageDraw.Draw(L); cx, cy = px(lat, lon)
    geo = (n or {}).get("geojson", {})
    if geo.get("type") == "Polygon": d.line([px(b, a) for a, b in geo["coordinates"][0]], fill=(255, 255, 0), width=3)
    for s, a in zip(SECT, range(0, 360, 45)):
        x2, y2 = px(*desplaza(lat, lon, a + 22.5, 400)); d.line([(cx, cy), (x2, y2)], fill=(255, 255, 255), width=1)
        tx, ty = px(*desplaza(lat, lon, a, 230)); k = sum(tabla[s].values())
        d.rectangle([tx - 26, ty - 12, tx + 26, ty + 12], fill=(200, 30, 30) if k == 0 else (20, 20, 20)); d.text((tx - 22, ty - 6), f"{s} {k}", fill=(255, 255, 255))
    for f in filas:
        x, y = px(f["lat"], f["lon"]); col = (0, 230, 120) if f["pertinente"] else ((255, 170, 0) if f["dudosa"] else (160, 160, 160))
        r = 6 if f["pertinente"] else 3; d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(0, 0, 0))
    d.text((8, L.height - 18), "Ortofoto: Esri World Imagery (Esri, Maxar, Earthstar Geographics). Verde = foto del edificio; naranja = dudosa; gris = otra", fill=(255, 255, 255))
    L.save(f"{out}/cobertura.jpg", quality=88)
    nota(f"[zonas] pertinentes {len(per)} (sin zona {res['sin_zona']}); cobertura {res['cobertura']}; HUECOS: {huecos}")
    return res


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
    assert not os.path.abspath(out).startswith(os.path.abspath(os.path.join(AQUI, "..", "..", ".."))), "SALIDA fuera del repositorio"
    main(cfg, out)
