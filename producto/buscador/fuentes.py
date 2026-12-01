"""Fuentes del buscador. Cada función devuelve candidatos con el mismo formato:
dict(fuente, url_imagen, url_miniatura, pagina, titulo, autor, licencia, ancho, alto, anio, lat, lon, direccion, consulta, idioma)
Solo APIs abiertas (sin clave): Wikidata, Wikimedia Commons, Openverse, PastVu, Nominatim; y, opcional, búsqueda web de imágenes (ddgs).
Instagram, Google Imágenes y vídeos NO se recorren (sus normas lo prohíben): se dejan como enlaces para revisión manual."""
import json, re, time, urllib.parse, requests
UA = {"User-Agent": "producto-fachadas/0.2 (investigacion; buscador de fotos de edificios)"}
S = requests.Session(); S.headers.update(UA)


FALLOS = []      # (url, motivo) de cada petición que agotó los reintentos: se informa en el resumen
BLOQUEADOS = {}  # host → motivo: el servidor pide esperar > 60 s (cuota agotada); se deja de llamar en esta ejecución


def _get(url, intentos=5, **kw):
    err = None; host = url.split("/")[2]
    if host in BLOQUEADOS: raise requests.HTTPError(f"{host} desactivado: {BLOQUEADOS[host]}")
    for i in range(intentos):
        try:
            r = S.get(url, timeout=40, **kw)
            if r.status_code in (429, 503):
                ra = r.headers.get("retry-after"); err = requests.HTTPError(f"{r.status_code} en {url}")
                if ra and ra.isdigit() and float(ra) > 60:
                    BLOQUEADOS[host] = f"{r.status_code}, retry-after {ra} s ({r.text[:100]})"; FALLOS.append((host, BLOQUEADOS[host])); raise err
                time.sleep(min(60, float(ra)) if ra and ra.isdigit() else 5 * (i + 1)); continue
            r.raise_for_status(); return r
        except requests.RequestException as e:
            err = e; time.sleep(2 * (i + 1))
    FALLOS.append((host, str(err)[:160])); raise err


def cand(**k):
    base = dict(fuente=None, url_imagen=None, url_miniatura=None, pagina=None, titulo="", autor="", licencia="", ancho=None, alto=None,
                anio=None, lat=None, lon=None, direccion=None, consulta="", idioma="")
    base.update(k); return base


# ------------------------------------------------------------------ Nominatim y Wikidata: identidad del edificio
def nominatim(nombre):
    r = _get("https://nominatim.openstreetmap.org/search", params=dict(q=nombre, format="jsonv2", limit=1, extratags=1, namedetails=1, addressdetails=1, polygon_geojson=1)).json()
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


def _api_c(**params):
    """Commons responde a veces HTTP 200 con {"error": {"code": "cirrussearch-too-busy-error" | "ratelimited" | "maxlag"}}:
    antes se tomaba como «0 resultados». Ahora se reintenta y, si persiste, se anota en FALLOS y se lanza."""
    for i in range(6):
        r = _get(API_C, params=params).json()
        if "error" not in r: return r
        cod = r["error"].get("code") if isinstance(r["error"], dict) else str(r["error"])[:60]
        time.sleep(3 * (i + 1))
    FALLOS.append(("commons.wikimedia.org", f"error API persistente: {cod}")); raise requests.HTTPError(f"Commons: {cod}")


def _commons_info(titulos, consulta="", idioma=""):
    out = []
    for i in range(0, len(titulos), 40):
        r = _api_c(**dict(action="query", format="json", titles="|".join(titulos[i:i + 40]), prop="imageinfo",
                                    iiprop="url|size|extmetadata|mime", iiurlwidth=800))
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
            r = _api_c(**p)
            for m in r["query"]["categorymembers"]:
                if m["ns"] == 6: archivos.append(m["title"])
                elif m["ns"] == 14 and d < profundidad: cola.append((m["title"].split(":", 1)[1], d + 1))
            cont = r.get("continue", {}).get("cmcontinue")
            if not cont: break
    return _commons_info(sorted(set(archivos)), consulta=f"categoría {cat}")


def commons_busca(q, idioma, n=50):
    r = _api_c(action="query", format="json", list="search", srsearch=q, srnamespace=6, srlimit=n)
    return _commons_info([x["title"] for x in r.get("query", {}).get("search", [])], q, idioma)


def commons_cerca(lat, lon, radio=400, n=200):
    r = _api_c(action="query", format="json", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=radio, gsnamespace=6, gslimit=n)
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
GENERICAS = {"hotel", "готель", "гостиница", "київ", "киев", "kyiv", "kiev", "фото", "photo", "architecture", "архітектура", "архитектура",
             "історія", "brutalism", "soviet", "modernism", "park", "парк", "wall", "стена", "стіна", "1980-е"}
WEB_STATS = {"brutos": 0, "relevantes": 0}


def _int(v):
    try: return int(v)
    except (TypeError, ValueError): return None


def web_imagenes(q, idioma, n=40):
    """ddgs (DuckDuckGo/Bing). Se descartan los resultados sin ningún término propio de la consulta en título/URL:
    desde este entorno el motor devolvía resultados ajenos a la consulta (peinados, rifles…)."""
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    reg = {"uk": "ua-uk", "ru": "ru-ru", "en": "wt-wt"}.get(idioma, "wt-wt")
    try: res = DDGS().images(q, region=reg, max_results=n)
    except Exception as e:
        FALLOS.append(("ddgs", f"{type(e).__name__}: {str(e)[:100]}")); return []
    claves = [t for t in re.findall(r"\w+", q.lower()) if len(t) >= 4 and t not in GENERICAS]
    ok = [x for x in res if any(k in (x.get("title", "") + " " + urllib.parse.unquote(x.get("url", "") + " " + x.get("image", ""))).lower() for k in claves)]
    WEB_STATS["brutos"] += len(res); WEB_STATS["relevantes"] += len(ok)
    return [cand(fuente="web", url_imagen=x.get("image"), url_miniatura=x.get("thumbnail"), pagina=x.get("url"), titulo=x.get("title", ""),
                 ancho=_int(x.get("width")), alto=_int(x.get("height")), licencia="desconocida (web)", consulta=q, idioma=idioma) for x in ok]


# ------------------------------------------------------------------ Flickr: canal público por etiquetas (API documentada, sin clave)
def flickr_etiquetas(tags, idioma=""):
    """tags: lista de etiquetas que deben aparecer todas (tagmode=all). El canal devuelve como mucho 20 fotos por consulta."""
    try:
        r = _get("https://www.flickr.com/services/feeds/photos_public.gne",
                 params=dict(tags=",".join(tags), tagmode="all", format="json", nojsoncallback=1)).json()
    except Exception:
        return []
    out = []
    for x in r.get("items", []):
        m = (x.get("media") or {}).get("m", "")
        if not m: continue
        fecha = x.get("date_taken") or ""; a = re.match(r"(18|19|20)\d\d", fecha)
        out.append(cand(fuente="flickr", url_imagen=m.replace("_m.", "_b."), url_miniatura=m.replace("_m.", "_z."), pagina=x.get("link"),
                        titulo=(x.get("title") or "") + " | tags: " + (x.get("tags") or "")[:200], autor=x.get("author", "")[:120],
                        licencia="Flickr (ver página)", anio=int(a.group(0)) if a else None, consulta="flickr:" + ",".join(tags), idioma=idioma))
    return out


# ------------------------------------------------------------------ Artículos: imágenes de páginas que HABLAN del edificio (sin buscador)
# Motivo (30/11/2026): las fotos que aportan información distinta (maquetas del proyecto, perspectivas, aéreas del remate, traseras)
# no están en Flickr ni en Commons sino en artículos de historia de la arquitectura. Ningún buscador web responde sin clave desde
# un servidor, pero las Wikipedias del edificio enlazan esas fuentes. Se sigue un salto más a enlaces que nombran el edificio.
NO_PAGINA = ("geohack", "maps.google", "openstreetmap.org", "yandex.ru/maps", "booking.com", "web.archive.org", "facebook.com", "instagram.com",
             "twitter.com", "x.com/", "youtube.com", "google.com/search", "wikipedia.org", "wikimedia.org", "wikidata.org")
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"}


def enlaces_wikipedia(qid):
    e = _get(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json").json()["entities"][qid].get("sitelinks", {})
    urls = set()
    for k, v in e.items():
        if not k.endswith("wiki") or k == "commonswiki": continue
        api = f"https://{k[:-4].replace('_', '-')}.wikipedia.org/w/api.php"
        try: r = _get(api, params=dict(action="query", format="json", titles=v["title"], prop="extlinks", ellimit=500)).json()
        except Exception: continue
        for p in r.get("query", {}).get("pages", {}).values():
            urls |= {l["*"] for l in p.get("extlinks", [])}
    return sorted(u for u in urls if u.startswith("http") and not any(b in u for b in NO_PAGINA))


def _imagenes_html(url, html):
    urls = set(re.findall(r'(?:src|data-src|data-lazy-src|data-original|content|href)=["\']([^"\']+\.(?:jpe?g|png|webp)(?:\?[^"\']*)?)["\']', html, re.I))
    for s in re.findall(r'srcset=["\']([^"\']+)["\']', html): urls |= {x.strip().split(" ")[0] for x in s.split(",") if x.strip()}
    return {urllib.parse.urljoin(url, u.replace("&amp;", "&")) for u in urls if not re.search(r"logo|icon|avatar|sprite|favicon|banner", u, re.I)}


def articulos(semillas, claves, saltos=1, max_paginas=40):
    """Devuelve candidatos (fuente=articulo) con la imagen YA descargada en `_bytes` (las webs no siempre dejan volver a pedirla)."""
    vistas, cola, out = set(), [(u, 0) for u in semillas], []
    while cola and len(vistas) < max_paginas:
        url, d = cola.pop(0)
        if url in vistas: continue
        vistas.add(url)
        try: r = S.get(url, timeout=40, headers=NAVEGADOR); r.raise_for_status()
        except Exception as e: FALLOS.append((url.split("/")[2], f"articulo: {str(e)[:80]}")); continue
        ct = r.headers.get("content-type", "")
        if "pdf" in ct or url.lower().endswith(".pdf"):
            try:
                import fitz
                doc = fitz.open(stream=r.content, filetype="pdf")
                for pg in doc:
                    for im in pg.get_images(full=True):
                        x = doc.extract_image(im[0]); out.append(cand(fuente="articulo", url_imagen=f"{url}#p{pg.number + 1}-{im[0]}", pagina=url,
                                                                       titulo=f"PDF p. {pg.number + 1}", licencia="ver página", consulta="articulo", _bytes=x["image"]))
            except Exception as e: FALLOS.append((url.split("/")[2], f"pdf: {str(e)[:80]}"))
            continue
        html = r.text; titulo = (re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S) or [None, ""])[1].strip()[:120]
        nombra = any(k in html.lower() for k in claves)
        if not nombra: continue
        for u in _imagenes_html(url, html):
            try: b = S.get(u, timeout=30, headers=NAVEGADOR).content
            except Exception: continue
            out.append(cand(fuente="articulo", url_imagen=u, pagina=url, titulo=titulo, licencia="ver página", consulta="articulo", _bytes=b)); time.sleep(0.15)
        if d < saltos:   # un salto: enlaces cuyo texto o URL nombra el edificio
            for href, txt in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.I | re.S):
                h = urllib.parse.urljoin(url, href)
                if h.startswith("http") and not any(b in h for b in NO_PAGINA) and any(k in (urllib.parse.unquote(h) + " " + txt).lower() for k in claves):
                    cola.append((h.split("#")[0], d + 1))
    return out
