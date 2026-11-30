"""Fuentes del buscador. Cada función devuelve candidatos con el mismo formato:
dict(fuente, url_imagen, url_miniatura, pagina, titulo, autor, licencia, ancho, alto, anio, lat, lon, direccion, consulta, idioma)
Solo APIs abiertas (sin clave): Wikidata, Wikimedia Commons, Openverse, PastVu, Nominatim; y, opcional, búsqueda web de imágenes (ddgs).
Instagram, Google Imágenes y vídeos NO se recorren (sus normas lo prohíben): se dejan como enlaces para revisión manual."""
import json, re, time, urllib.parse, requests
UA = {"User-Agent": "producto-fachadas/0.2 (investigacion; buscador de fotos de edificios)"}
S = requests.Session(); S.headers.update(UA)


def _get(url, **kw):
    for i in range(3):
        try:
            r = S.get(url, timeout=40, **kw)
            if r.status_code == 429: time.sleep(5 * (i + 1)); continue
            r.raise_for_status(); return r
        except requests.RequestException as e:
            err = e; time.sleep(2 * (i + 1))
    raise err


def cand(**k):
    base = dict(fuente=None, url_imagen=None, url_miniatura=None, pagina=None, titulo="", autor="", licencia="", ancho=None, alto=None,
                anio=None, lat=None, lon=None, direccion=None, consulta="", idioma="")
    base.update(k); return base


# ------------------------------------------------------------------ Nominatim y Wikidata: identidad del edificio
def nominatim(nombre):
    r = _get("https://nominatim.openstreetmap.org/search", params=dict(q=nombre, format="jsonv2", limit=1, extratags=1, namedetails=1, polygon_geojson=1)).json()
    time.sleep(1.1); return r[0] if r else None


def wikidata(qid):
    e = _get(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json").json()["entities"][qid]
    val = lambda p: [c["mainsnak"].get("datavalue", {}).get("value") for c in e.get("claims", {}).get(p, [])]
    labels = {k: v["value"] for k, v in e.get("labels", {}).items()}
    aliases = {k: [a["value"] for a in v] for k, v in e.get("aliases", {}).items()}
    arq = []
    for a in val("P84"):
        if isinstance(a, dict) and "id" in a:
            try:
                ea = _get(f"https://www.wikidata.org/wiki/Special:EntityData/{a['id']}.json").json()["entities"][a["id"]]
                arq.append({k: v["value"] for k, v in ea.get("labels", {}).items() if k in ("uk", "ru", "en")})
            except Exception: pass
    coord = (val("P625") or [None])[0]; inicio = (val("P571") or [None])[0]
    return dict(qid=qid, etiquetas=labels, alias=aliases, categoria_commons=(val("P373") or [None])[0], imagen=(val("P18") or [None])[0],
                lat=coord["latitude"] if coord else None, lon=coord["longitude"] if coord else None, arquitectos=arq,
                anio=int(inicio["time"][1:5]) if inicio and inicio.get("time") else None)


# ------------------------------------------------------------------ Wikimedia Commons
API_C = "https://commons.wikimedia.org/w/api.php"


def _commons_info(titulos, consulta="", idioma=""):
    out = []
    for i in range(0, len(titulos), 40):
        r = _get(API_C, params=dict(action="query", format="json", titles="|".join(titulos[i:i + 40]), prop="imageinfo",
                                    iiprop="url|size|extmetadata|mime", iiurlwidth=800)).json()
        for p in r.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or not ii.get("mime", "").startswith("image/"): continue
            md = ii.get("extmetadata", {}); g = lambda k: re.sub("<[^>]+>", "", md.get(k, {}).get("value", "")).strip()
            fecha = g("DateTimeOriginal") or g("DateTime"); m = re.search(r"(18|19|20)\d\d", fecha)
            lat = g("GPSLatitude"); lon = g("GPSLongitude")
            out.append(cand(fuente="commons", url_imagen=ii["url"], url_miniatura=ii.get("thumburl"), pagina=ii.get("descriptionurl"), titulo=p["title"],
                            autor=g("Artist")[:120], licencia=g("LicenseShortName"), ancho=ii.get("width"), alto=ii.get("height"),
                            anio=int(m.group(0)) if m else None, lat=float(lat) if lat else None, lon=float(lon) if lon else None, consulta=consulta, idioma=idioma))
    return out


def commons_categoria(cat, profundidad=2):
    vistos, cola, archivos = set(), [(cat, 0)], []
    while cola:
        c, d = cola.pop(0)
        if c in vistos: continue
        vistos.add(c); cont = None
        while True:
            p = dict(action="query", format="json", list="categorymembers", cmtitle="Category:" + c, cmlimit=500, cmtype="file|subcat")
            if cont: p["cmcontinue"] = cont
            r = _get(API_C, params=p).json()
            for m in r["query"]["categorymembers"]:
                if m["ns"] == 6: archivos.append(m["title"])
                elif m["ns"] == 14 and d < profundidad: cola.append((m["title"].split(":", 1)[1], d + 1))
            cont = r.get("continue", {}).get("cmcontinue")
            if not cont: break
    return _commons_info(sorted(set(archivos)), consulta=f"categoría {cat}")


def commons_busca(q, idioma, n=50):
    r = _get(API_C, params=dict(action="query", format="json", list="search", srsearch=q, srnamespace=6, srlimit=n)).json()
    return _commons_info([x["title"] for x in r.get("query", {}).get("search", [])], q, idioma)


def commons_cerca(lat, lon, radio=400, n=200):
    r = _get(API_C, params=dict(action="query", format="json", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=radio, gsnamespace=6, gslimit=n)).json()
    return _commons_info([x["title"] for x in r.get("query", {}).get("geosearch", [])], f"cerca {radio} m")


# ------------------------------------------------------------------ Openverse (agregador de imágenes con licencia libre)
def openverse(q, idioma, n=50):
    try: r = _get("https://api.openverse.org/v1/images/", params=dict(q=q, page_size=n)).json()
    except Exception: return []
    return [cand(fuente="openverse:" + str(x.get("source")), url_imagen=x.get("url"), url_miniatura=x.get("thumbnail"), pagina=x.get("foreign_landing_url"),
                 titulo=x.get("title") or "", autor=x.get("creator") or "", licencia=f"{x.get('license')} {x.get('license_version') or ''}".strip(),
                 ancho=x.get("width"), alto=x.get("height"), consulta=q, idioma=idioma) for x in r.get("results", [])]


# ------------------------------------------------------------------ PastVu (fotos antiguas fechadas y situadas, ex-URSS)
DIRS = dict(n=0, ne=45, e=90, se=135, s=180, sw=225, w=270, nw=315)


def pastvu(lat, lon, n=100):
    p = json.dumps(dict(geo=[lat, lon], limit=n))
    try: r = _get("https://pastvu.com/api2", params=dict(method="photo.giveNearestPhotos", params=p)).json()
    except Exception: return []
    out = []
    for x in (r.get("result") or {}).get("photos", []):
        g = x.get("geo") or [None, None]
        out.append(cand(fuente="pastvu", url_imagen=f"https://pastvu.com/_p/a/{x['file']}", url_miniatura=f"https://pastvu.com/_p/d/{x['file']}",
                        pagina=f"https://pastvu.com/p/{x['cid']}", titulo=x.get("title", ""), anio=x.get("year"), lat=g[0], lon=g[1],
                        direccion=DIRS.get(x.get("dir")), licencia="PastVu (ver página)", consulta="cerca (PastVu)"))
    return out


# ------------------------------------------------------------------ búsqueda web de imágenes (opcional; requiere red abierta)
def web_imagenes(q, idioma, n=40):
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    reg = {"uk": "ua-uk", "ru": "ru-ru", "en": "wt-wt"}.get(idioma, "wt-wt")
    try: res = DDGS().images(q, region=reg, max_results=n)
    except Exception: return []
    return [cand(fuente="web", url_imagen=x.get("image"), url_miniatura=x.get("thumbnail"), pagina=x.get("url"), titulo=x.get("title", ""),
                 ancho=x.get("width"), alto=x.get("height"), licencia="desconocida (web)", consulta=q, idioma=idioma) for x in res]
