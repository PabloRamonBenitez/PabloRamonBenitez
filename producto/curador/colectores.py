"""Fase 2: recolección multi-fuente (secciones 2.6–2.8 y fase 2). Cada colector devuelve Candidatas.
Sin clave: Commons, PastVu, Flickr público, artículos enlazados desde Wikipedia, OpenAerialMap, manual_inbox.
Con SERPAPI_KEY o BRAVE_API_KEY: búsqueda de imágenes dirigida, búsqueda inversa (Google Lens / Yandex) y descubrimiento en redes.
Con EUROPEANA_KEY: Europeana. Mapillary y la API de Flickr con clave quedan fuera (no se pueden conseguir gratis)."""
import os, re, sys, json, hashlib, glob, time
from . import http, geo
from .modelos import Candidata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "buscador"))
API_C = "https://commons.wikimedia.org/w/api.php"
KEYS = dict(serpapi=os.environ.get("SERPAPI_KEY"), brave=os.environ.get("BRAVE_API_KEY"), europeana=os.environ.get("EUROPEANA_KEY"))
# Presupuesto de búsquedas de pago por edificio (plan gratuito de SerpAPI: 250/mes). La caché HTTP hace que repetir no gaste.
PRESUPUESTO = dict(max=int(os.environ.get("CURADOR_BUSQUEDAS", "25")), usadas=0, omitidas=0)


def _serp(params):
    """Llamada a SerpAPI respetando el presupuesto; las respuestas en caché no cuentan."""
    import hashlib as _h, json as _j
    key = _h.sha256(_j.dumps(["GET", "https://serpapi.com/search.json", params, None], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    en_cache = os.path.exists(os.path.join(http.CACHE, key[:2], key))
    if not en_cache and PRESUPUESTO["usadas"] >= PRESUPUESTO["max"]:
        PRESUPUESTO["omitidas"] += 1; return None
    if not en_cache: PRESUPUESTO["usadas"] += 1
    return http.get("https://serpapi.com/search.json", params=params)


def _id(url): return hashlib.sha1(url.encode()).hexdigest()[:14]


def _txt(md, k): return re.sub("<[^>]+>", "", (md.get(k) or {}).get("value", "")).strip()


# ------------------------------------------------------------------ Wikimedia Commons (con posición de cámara)
def _commons_info(titles, query):
    out = []
    for i in range(0, len(titles), 40):
        d = http.get(API_C, params=dict(action="query", format="json", titles="|".join(titles[i:i + 40]), prop="imageinfo|coordinates",
                                        iiprop="url|size|extmetadata|mime", iiurlwidth=1024, coprimary="all", coprop="type|dim"))
        for p in ((d or {}).get("query") or {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [None])[0]
            if not ii or not ii.get("mime", "").startswith("image/"): continue
            md = ii.get("extmetadata", {}); fecha = _txt(md, "DateTimeOriginal") or _txt(md, "DateTime"); y = re.search(r"(18|19|20)\d\d", fecha)
            cam = next((c for c in p.get("coordinates", []) if c.get("primary") is not None or c.get("type") == "camera"), None)
            out.append(Candidata(id=_id(ii["url"]), source="wikimedia_commons", source_url=ii.get("descriptionurl"), image_url=ii["url"], thumb_url=ii.get("thumburl"),
                                 license=_txt(md, "LicenseShortName"), author=_txt(md, "Artist")[:120], data_provider=_txt(md, "Credit")[:160] or None,
                                 title=p["title"], year=int(y.group(0)) if y else None, width=ii.get("width"), height=ii.get("height"),
                                 cam_lat=cam["lat"] if cam else None, cam_lon=cam["lon"] if cam else None, query=query))
    return out


KW_SUB = re.compile(r"exterior|facade|fa[cç]ade|aerial|view|north|south|east|west|roof|histor|construct|model|plan|drawing|фасад|вид|аеро|аэро|будів|строит|истор|історі|макет|план", re.I)


def commons_category(cat, depth=2, max_files=600):
    seen, queue, files = set(), [(cat, 0)], []
    while queue and len(files) < max_files:
        c, dd = queue.pop(0)
        if c in seen: continue
        seen.add(c); cont = None
        while True:
            pr = dict(action="query", format="json", list="categorymembers", cmtitle="Category:" + c, cmlimit=500, cmtype="file|subcat")
            if cont: pr["cmcontinue"] = cont
            d = http.get(API_C, params=pr)
            if not d: break
            for m in d.get("query", {}).get("categorymembers", []):
                if m["ns"] == 6: files.append(m["title"])
                elif m["ns"] == 14 and dd < depth and (dd == 0 or KW_SUB.search(m["title"])): queue.append((m["title"].split(":", 1)[1], dd + 1))
            cont = (d.get("continue") or {}).get("cmcontinue")
            if not cont: break
    return _commons_info(sorted(set(files))[:max_files], f"category:{cat}")


def commons_geosearch(lat, lon, radius=250, n=300):
    d = http.get(API_C, params=dict(action="query", format="json", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=radius, gsnamespace=6, gslimit=min(n, 500)))
    return _commons_info([x["title"] for x in ((d or {}).get("query") or {}).get("geosearch", [])], f"geosearch {radius} m")


# ------------------------------------------------------------------ PastVu, Flickr público, artículos (reutiliza producto/buscador/fuentes.py)
def pastvu(lat, lon, n=100):
    import fuentes as F
    out = []
    for c in F.pastvu(lat, lon, n):
        out.append(Candidata(id=_id(c["url_imagen"]), source="pastvu", source_url=c["pagina"], image_url=c["url_imagen"], thumb_url=c["url_miniatura"],
                             license=c["licencia"], title=c["titulo"], year=c["anio"], cam_lat=c["lat"], cam_lon=c["lon"],
                             heading_deg=c["direccion"], query="pastvu cerca"))
    return out


def flickr_public(names, city):
    import fuentes as F
    out, tags = [], set()
    for nm in names:
        w = [t.lower() for t in re.findall(r"\w{4,}", nm) if t.lower() not in F.GENERICAS][:2]
        if w: tags.add(tuple(w + [city.lower()]))
    for t in list(tags)[:10]:
        for c in F.flickr_etiquetas(list(t)):
            out.append(Candidata(id=_id(c["url_imagen"]), source="flickr_public", source_url=c["pagina"], image_url=c["url_imagen"], thumb_url=c["url_miniatura"],
                                 license=c["licencia"], author=c["autor"], title=c["titulo"], year=c["anio"], query=c["consulta"]))
        time.sleep(0.5)
    return out


def articles(qid, names):
    import fuentes as F
    try: seeds = F.enlaces_wikipedia(qid)
    except Exception: return []
    claves = [F.normaliza(n).strip() for n in names if len(n) >= 5]
    try: cs = F.articulos(seeds, claves, saltos=1, max_paginas=40)
    except Exception as e:
        http.FALLOS.append(("articulos", str(e)[:120])); return []
    return [Candidata(id=_id(c["url_imagen"]), source="article", source_url=c.get("pagina"), image_url=c["url_imagen"], thumb_url=c.get("url_miniatura"),
                      license="ver página (copyright del medio)", title=c.get("titulo", ""), width=c.get("ancho"), height=c.get("alto"), query="artículos enlazados")
            for c in cs]


# ------------------------------------------------------------------ OpenAerialMap (cubierta, banda top_down)
def openaerialmap(lat, lon, r_m=150):
    d = r_m / 111000; bbox = f"{lon - d},{lat - d},{lon + d},{lat + d}"
    j = http.get("https://api.openaerialmap.org/meta", params=dict(bbox=bbox, limit=20))
    out = []
    for x in (j or {}).get("results", []):
        url = (x.get("properties") or {}).get("thumbnail") or x.get("uuid")
        if not url: continue
        out.append(Candidata(id=_id(url), source="openaerialmap", source_url=x.get("uuid", ""), image_url=url, thumb_url=url, license="CC-BY 4.0 (OpenAerialMap)",
                             author=x.get("provider", ""), title=x.get("title", ""), media_type="modern_photo", elevation_band="top_down", query="OAM bbox"))
    return out


# ------------------------------------------------------------------ SerpAPI / Brave (búsqueda, inversa, redes)
def web_images(q, lang="en", n=40):
    out = []
    if KEYS["serpapi"]:
        j = _serp(dict(engine="google_images", q=q, hl=lang, api_key=KEYS["serpapi"]))
        for x in (j or {}).get("images_results", [])[:n]:
            out.append(Candidata(id=_id(x.get("original", x.get("thumbnail", ""))), source="web:serpapi", source_url=x.get("link", ""), image_url=x.get("original") or x.get("thumbnail"),
                                 thumb_url=x.get("thumbnail"), license="desconocida (web)", title=x.get("title", ""), width=x.get("original_width"), height=x.get("original_height"), query=q))
    elif KEYS["brave"]:
        j = http.get("https://api.search.brave.com/res/v1/images/search", params=dict(q=q, count=min(n, 100)), headers={"X-Subscription-Token": KEYS["brave"]})
        for x in (j or {}).get("results", [])[:n]:
            p = x.get("properties", {})
            out.append(Candidata(id=_id(p.get("url", x.get("url", ""))), source="web:brave", source_url=x.get("url", ""), image_url=p.get("url"),
                                 thumb_url=(x.get("thumbnail") or {}).get("src"), license="desconocida (web)", title=x.get("title", ""), query=q))
    return [c for c in out if c.image_url]


def reverse_search(image_url, engines=("google_lens", "yandex_images")):
    """Bola de nieve (sección 2.7): copias de mayor resolución, origen y fotos parecidas. Solo con SERPAPI_KEY."""
    if not KEYS["serpapi"]: return []
    out = []
    for eng in engines:
        pr = dict(engine=eng, api_key=KEYS["serpapi"], url=image_url)
        j = _serp(pr) or {}
        for x in (j.get("visual_matches") or j.get("image_results") or j.get("similar_images") or [])[:30]:
            img = x.get("image") or x.get("original") or x.get("thumbnail")
            w = h = None
            if isinstance(img, dict): w, h, img = img.get("width"), img.get("height"), img.get("link")     # Google Lens: {"link", "width", "height"}
            th = x.get("thumbnail"); th = th.get("link") if isinstance(th, dict) else th
            if isinstance(img, str) and img.startswith("http"):
                out.append(Candidata(id=_id(img), source=f"reverse:{eng}", source_url=x.get("link", ""), image_url=img, thumb_url=th, width=w, height=h,
                                     license="desconocida (web)", title=x.get("title", ""), data_provider=x.get("source"), query=f"inversa {eng}"))
    return out


def web_links(q, n=20):
    """Enlaces (no imágenes) para descubrimiento en redes sociales y archivos (sección 2.6). Solo con clave."""
    if KEYS["serpapi"]:
        j = _serp(dict(engine="google", q=q, num=n, api_key=KEYS["serpapi"])) or {}
        return [dict(title=x.get("title"), url=x.get("link"), snippet=x.get("snippet")) for x in j.get("organic_results", [])]
    if KEYS["brave"]:
        j = http.get("https://api.search.brave.com/res/v1/web/search", params=dict(q=q, count=n), headers={"X-Subscription-Token": KEYS["brave"]}) or {}
        return [dict(title=x.get("title"), url=x.get("url"), snippet=x.get("description")) for x in (j.get("web") or {}).get("results", [])]
    return []


def europeana(name, city, n=50):
    if not KEYS["europeana"]: return []
    j = http.get("https://api.europeana.eu/record/v2/search.json", params=dict(wskey=KEYS["europeana"], query=f'"{name}" "{city}"', qf="TYPE:IMAGE", rows=n, thumbnail="true")) or {}
    return [Candidata(id=_id(x["edmIsShownBy"][0]), source="europeana", source_url=(x.get("guid") or ""), image_url=x["edmIsShownBy"][0], thumb_url=(x.get("edmPreview") or [None])[0],
                      license=(x.get("rights") or [""])[0], data_provider=(x.get("dataProvider") or [None])[0], title=(x.get("title") or [""])[0], query="europeana")
            for x in j.get("items", []) if x.get("edmIsShownBy")]


# ------------------------------------------------------------------ Bandeja manual (redes sociales conseguidas a mano, archivos privados)
def manual_inbox(folder):
    """Fotos que una persona deja en manual_inbox/ (Instagram, Facebook, VK, archivos). Opcional: un .json al lado con source/autor/permiso."""
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "*"))):
        if not re.search(r"\.(jpe?g|png|webp|tiff?)$", f, re.I): continue
        meta = {}
        side = os.path.splitext(f)[0] + ".json"
        if os.path.exists(side):
            try: meta = json.load(open(side))
            except Exception: pass
        out.append(Candidata(id=_id(os.path.abspath(f)), source="manual_inbox:" + meta.get("source", "desconocida"), source_url=meta.get("url", "file://" + os.path.abspath(f)),
                             image_url="file://" + os.path.abspath(f), license=meta.get("permiso", "permiso pendiente de anotar"), author=meta.get("autor", ""),
                             year=meta.get("anio"), local_path=os.path.abspath(f), query="manual_inbox"))
    return out
