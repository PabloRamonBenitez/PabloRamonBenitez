"""Fase 1: identificación del edificio, régimen, huella, altura, calles por sector y nombres (sección 4, fase 1)."""
import re, math
from . import http, geo
from .modelos import Edificio

WD = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"
IDIOMAS_PAIS = {"ua": ["uk", "ru", "en"], "ru": ["ru", "en"], "by": ["be", "ru", "en"], "es": ["es", "ca", "eu", "gl", "en"], "fr": ["fr", "en"],
                "de": ["de", "en"], "it": ["it", "en"], "pl": ["pl", "en"], "cz": ["cs", "en"], "br": ["pt", "en"], "pt": ["pt", "en"], "gb": ["en"], "us": ["en"]}
EXURSS = {"ua", "by", "kz", "ge", "am", "az", "lt", "lv", "ee", "md", "uz", "kg", "tj", "tm"}


def _wd(qid):
    d = http.get(WD.format(qid)); return d["entities"][qid] if d else {}


def _claims(e, p):
    return [c["mainsnak"].get("datavalue", {}).get("value") for c in e.get("claims", {}).get(p, [])]


def _year(v):
    return int(v["time"][1:5]) if isinstance(v, dict) and v.get("time") else None


def resolve(name, city, target_epoch=None):
    b = Edificio(name=name, city=city, target_epoch=target_epoch)
    cands = http.get("https://nominatim.openstreetmap.org/search", params=dict(q=f"{name}, {city}", format="jsonv2", limit=5, extratags=1,
                     namedetails=1, addressdetails=1, polygon_geojson=1)) or []
    if not cands:
        cands = http.get("https://nominatim.openstreetmap.org/search", params=dict(q=name, format="jsonv2", limit=5, extratags=1, namedetails=1,
                         addressdetails=1, polygon_geojson=1)) or []
    # desambiguación: ciudad en la dirección + etiquetas patrimoniales + importancia
    def score(c):
        ad = " ".join(str(v) for v in (c.get("address") or {}).values()).lower(); ex = c.get("extratags") or {}
        return (city.lower() in ad) * 1.0 + 0.3 * any(k in ex for k in ("heritage", "historic", "wikidata")) + float(c.get("importance") or 0)
    cands.sort(key=score, reverse=True)
    if len(cands) > 1 and score(cands[0]) - score(cands[1]) < 0.15:
        b.ambiguity_candidates = [dict(name=c.get("display_name"), osm=f"{c.get('osm_type')}/{c.get('osm_id')}", score=round(score(c), 2)) for c in cands[:4]]
        b.warnings.append("nombre ambiguo: se elige el candidato de mayor puntuación (ver ambiguity_candidates)")
    n = cands[0] if cands else {}
    ex = n.get("extratags") or {}; ad = n.get("address") or {}
    b.country = ad.get("country_code", ""); b.wikidata_id = ex.get("wikidata")
    if n:
        b.centroid_lat, b.centroid_lon = float(n["lat"]), float(n["lon"])
    g = n.get("geojson") or {}
    if g.get("type") in ("Polygon", "MultiPolygon"):
        ring = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len)
        (b.centroid_lat, b.centroid_lon), b.radius_m, area = geo.polygon_metrics(ring)
        b.footprint, b.footprint_source = ring, "OSM (Nominatim)"
        b.warnings.append(f"huella de OSM ({area:.0f} m²) sin validar contra ortofoto (sección 13)")
    if ex.get("height"):
        try: b.height_m = float(re.sub(r"[^\d.]", "", ex["height"]))
        except ValueError: pass
    if ex.get("building:levels"):
        try: b.levels = int(float(ex["building:levels"])); b.height_m = b.height_m or 3.0 * b.levels
        except ValueError: pass
    if not b.wikidata_id:   # OSM no lo etiqueta: buscar por nombre y quedarse con el más cercano (< 2 km), como en el buscador
        from . import fuentes as F
        try: b.wikidata_id = F.wikidata_buscar(name, b.centroid_lat, b.centroid_lon)
        except Exception: b.wikidata_id = None
        if b.wikidata_id: b.warnings.append("Wikidata encontrado por nombre y coordenadas (OSM no lo tenía)")
    if b.wikidata_id:
        e = _wd(b.wikidata_id)
        b.names = {}
        for k, v in e.get("labels", {}).items(): b.names.setdefault(k, []).append(v["value"])
        for k, vs in e.get("aliases", {}).items(): b.names.setdefault(k, []).extend(a["value"] for a in vs)
        dem = [_year(v) for v in _claims(e, "P576")]
        if any(dem):
            b.building_status, b.demolition_year, b.regime = "demolished", min(y for y in dem if y), "C_archival_demolished"
        b.inception_year = next((y for y in map(_year, _claims(e, "P571")) if y), None)
        b.commons_category = next(iter(_claims(e, "P373")), None)
        b.p18 = [v for v in _claims(e, "P18") if isinstance(v, str)]
        b.architect_qids = [v["id"] for v in _claims(e, "P84") if isinstance(v, dict)]
        b.archive_qids = [v["id"] for v in _claims(e, "P485") if isinstance(v, dict)]
        for q in b.architect_qids[:4]:
            ea = _wd(q); b.architects.append({k: v["value"] for k, v in ea.get("labels", {}).items() if k in ("uk", "ru", "en", "es", "fr", "de")})
            b.archive_qids += [v["id"] for v in _claims(ea, "P485") if isinstance(v, dict)]
        coord = next(iter(_claims(e, "P625")), None)
        if coord and not b.footprint: b.centroid_lat, b.centroid_lon = coord["latitude"], coord["longitude"]
    for k, v in (n.get("namedetails") or {}).items():
        if k.startswith("name:"): b.names.setdefault(k[5:], []).append(v)
    langs = list(IDIOMAS_PAIS.get(b.country, ["en"]))
    if b.country in EXURSS and (b.inception_year or 2000) < 1992 and "ru" not in langs: langs.insert(1, "ru")
    b.languages = langs
    b.names = {k: list(dict.fromkeys(v)) for k, v in b.names.items()}
    b.streets_by_sector = streets(b)
    return b


def streets(b, extra=120):
    """Calles y plazas alrededor, por sector de 22,5° (Overpass). Si Overpass no responde, se deja vacío y se avisa."""
    r = b.radius_m + extra
    q = f'[out:json][timeout:40];way(around:{r:.0f},{b.centroid_lat},{b.centroid_lon})["highway"]["name"];out tags center;'
    d = http.get("https://overpass-api.de/api/interpreter", params=dict(data=q), timeout=60, intentos=2)
    if not d:
        return streets_reverse(b)
    out = {}
    for w in d.get("elements", []):
        c = w.get("center"); nm = w.get("tags", {}).get("name")
        if not c or not nm: continue
        s = geo.sector(geo.bearing(b.centroid_lat, b.centroid_lon, c["lat"], c["lon"]))
        out.setdefault(s, [])
        if nm not in out[s]: out[s].append(nm)
    return out


def all_names(b, max_per_lang=4):
    out = []
    for l in b.languages + ["en"]:
        out += b.names.get(l, [])[:max_per_lang]
    return [x for x in dict.fromkeys(out) if x]


def streets_reverse(b, n=16):
    """Alternativa sin Overpass: Nominatim inverso en n puntos alrededor del edificio (radio + 40 m)."""
    import time
    out = {}; r = b.radius_m + 40
    for s in range(n):
        az = math.radians(s * 360 / n); dn, de = r * math.cos(az), r * math.sin(az)
        lat = b.centroid_lat + math.degrees(dn / geo.R); lon = b.centroid_lon + math.degrees(de / (geo.R * math.cos(math.radians(b.centroid_lat))))
        d = http.get("https://nominatim.openstreetmap.org/reverse", params=dict(lat=lat, lon=lon, format="jsonv2", zoom=17, addressdetails=1))
        time.sleep(1.05)
        if d and (d.get("address") or {}).get("road"): out.setdefault(s, []).append(d["address"]["road"])
    if not out: b.warnings.append("sin calles por sector (ni Overpass ni Nominatim inverso)")
    else: b.warnings.append("calles por sector con Nominatim inverso (Overpass no respondió)")
    return out
