"""Vistas desde arriba de cualquier edificio: mosaico de satélite con su escala y huella en el mapa abierto. Lector del ciclo para el
papel «posición y escala en planta» (docs/DOCUMENTACION_PRODUCTO.md). No depende del edificio: solo de su latitud y longitud.

  - mosaico(lat, lon): teselas de satélite de un proveedor, pegadas, con los metros por píxel y el píxel del punto pedido.
    Los metros por píxel salen de la proyección del mapa, no de una medida: 156543,034 × cos(latitud) / 2^zoom.
  - huellas_osm(lat, lon): contornos de edificios de OpenStreetMap cerca del punto, en metros respecto a él (x al este, y al norte).
    Es otra fuente: la dibujó una persona sobre otra imagen. Puede estar simplificada o desfasada.
  - ejes_del_edificio(contorno): dirección dominante de sus lados, para girar las medidas a los ejes del edificio (ancho y fondo).

Las imágenes de satélite son de sus proveedores: se usan para medir y no se guardan en el repositorio.
Uso (desde producto/): python -m proceso.vista_arriba <lat> <lon> <carpeta de salida fuera del repositorio> [zoom] [lado]"""
import json, math, os, sys
import numpy as np

PROVEEDORES = {"esri": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
               "bing": "https://ecn.t{s}.tiles.virtualearth.net/tiles/a{q}.jpeg?g=1"}
R_TIERRA = 6378137.0


def m_por_px(lat, zoom): return 2 * math.pi * R_TIERRA * math.cos(math.radians(lat)) / (256 * 2 ** zoom)


def _tesela(lat, lon, z):
    n = 2 ** z; x = (lon + 180) / 360 * n; y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; return x, y


def _clave_bing(x, y, z):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def mosaico(lat, lon, zoom=19, lado=5, proveedor="esri", sesion=None):
    """Devuelve (imagen BGR, metros por píxel, [px_x, px_y] del punto pedido)."""
    import cv2, requests
    s = sesion or requests.Session(); fx, fy = _tesela(lat, lon, zoom); x0, y0 = int(fx) - lado // 2, int(fy) - lado // 2
    M = np.zeros((256 * lado, 256 * lado, 3), np.uint8)
    for j in range(lado):
        for i in range(lado):
            x, y = x0 + i, y0 + j
            url = PROVEEDORES[proveedor].format(z=zoom, x=x, y=y, s=(x + y) % 4, q=_clave_bing(x, y, zoom))
            r = s.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"}); r.raise_for_status()
            t = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
            if t is None: raise RuntimeError(f"tesela sin imagen ({proveedor}, zoom {zoom}): puede que ese zoom no exista ahí")
            M[256 * j:256 * (j + 1), 256 * i:256 * (i + 1)] = cv2.resize(t, (256, 256))
    return M, m_por_px(lat, zoom), [round((fx - x0) * 256, 1), round((fy - y0) * 256, 1)]


def a_metros(lat, lon, lat0, lon0):
    """Posición en metros (este, norte) de un punto respecto a otro cercano."""
    return (math.radians(lon - lon0) * R_TIERRA * math.cos(math.radians(lat0)), math.radians(lat - lat0) * R_TIERRA)


def huellas_osm(lat, lon, radio_m=120, sesion=None):
    """Edificios de OpenStreetMap alrededor del punto: [{id, etiquetas, contorno_m}], contorno en metros (este, norte) respecto al punto."""
    import requests
    q = f"[out:json][timeout:25];way(around:{radio_m},{lat},{lon})[building];out tags geom;"
    r = (sesion or requests.Session()).post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=60, headers={"User-Agent": "building-research-tool"}); r.raise_for_status()
    return [dict(id=w["id"], etiquetas=w.get("tags", {}), contorno_m=[list(map(lambda v: round(v, 2), a_metros(g["lat"], g["lon"], lat, lon))) for g in w["geometry"]])
            for w in r.json().get("elements", []) if w.get("geometry")]


def huella_por_punto(lat, lon, sesion=None):
    """El edificio de OpenStreetMap que contiene el punto, pedido al geocodificador (vale cuando el servidor de huellas no responde).
    Devuelve {id, etiquetas, contorno_m} o None si en ese punto no hay un edificio dibujado."""
    import requests
    r = (sesion or requests.Session()).get("https://nominatim.openstreetmap.org/reverse", params=dict(lat=lat, lon=lon, format="json", zoom=18, polygon_geojson=1, extratags=1),
                                           timeout=40, headers={"User-Agent": "building-research-tool"}); r.raise_for_status(); d = r.json(); g = d.get("geojson") or {}
    if d.get("class") != "building" or g.get("type") != "Polygon": return None
    return dict(id=d.get("osm_id"), etiquetas=dict(d.get("extratags") or {}, tipo=d.get("type")), contorno_m=[[round(v, 2) for v in a_metros(la, lo, lat, lon)] for lo, la in g["coordinates"][0][:-1]])


def ejes_del_edificio(contorno_m):
    """Rumbo del lado largo (grados desde el este, antihorario, en [0, 180)) ponderando cada lado por su longitud, módulo 90°."""
    P = np.asarray(contorno_m, float); d = np.diff(np.vstack([P, P[:1]]), axis=0); L = np.hypot(d[:, 0], d[:, 1]); a = np.arctan2(d[:, 1], d[:, 0])
    c = (L * np.exp(4j * a)).sum(); base = (np.angle(c) / 4) % (math.pi / 2)                    # dirección de la retícula, módulo 90°
    R = lambda t: np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); Q = P @ R(base).T
    if np.ptp(Q[:, 0]) < np.ptp(Q[:, 1]): base += math.pi / 2
    return math.degrees(base) % 180


def caja_en_sus_ejes(contorno_m, rumbo_grados=None):
    """La caja que envuelve un contorno medida en los ejes del edificio: (ancho a lo largo del rumbo, fondo perpendicular, rumbo)."""
    g = ejes_del_edificio(contorno_m) if rumbo_grados is None else rumbo_grados; t = math.radians(g)
    Q = np.asarray(contorno_m, float) @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]).T
    return float(np.ptp(Q[:, 0])), float(np.ptp(Q[:, 1])), g


def circulo_en_vista(img, m_px, punto_px, centro_m, radio_m, holgura=0.2, desplazamiento_max_m=14.0):
    """Busca en una vista desde arriba una circunferencia de la que ya hay una pista (centro y radio aproximados, de otra fuente).
    Para cada posible centro alrededor de la pista y cada ángulo, toma el borde más fuerte entre (1 ± holgura) × radio; se queda con el
    centro en el que más ángulos coinciden en un mismo radio, y ajusta la circunferencia a esos puntos. Admite que el centro aparezca
    desplazado (una cubierta alta se ve corrida en una vista inclinada). Devuelve radio, centro, cuánto contorno se ve y el ajuste."""
    import cv2
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); H, W = g.shape
    ang = np.radians(np.arange(0, 360, 2.0)); ca, sa = np.cos(ang), np.sin(ang); rs = np.arange(radio_m * (1 - holgura), radio_m * (1 + holgura), m_px) / m_px
    c0 = np.array([punto_px[0] + centro_m[0] / m_px, punto_px[1] - centro_m[1] / m_px]); paso = max(1.0, 1.0 / m_px); n = int(desplazamiento_max_m / m_px / paso); mejor = None
    umbral = float(np.percentile(np.hypot(gx, gy), 80))
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            c = c0 + [dx * paso, dy * paso]
            X = np.clip((c[0] + np.outer(rs, ca)).round().astype(int), 0, W - 1); Y = np.clip((c[1] + np.outer(rs, sa)).round().astype(int), 0, H - 1)
            G = np.abs(gx[Y, X] * ca + gy[Y, X] * sa); k = G.argmax(0); fuerte = G.max(0) >= umbral        # gradiente a lo largo del radio
            if fuerte.sum() < 20: continue
            r = rs[k][fuerte]; med = np.median(r); cerca = np.abs(r - med) <= 1.0 / m_px; punt = cerca.sum()
            if mejor is None or punt > mejor[0]: mejor = (punt, c, k, fuerte, med)
    if mejor is None: return None
    _, c, k, fuerte, med = mejor; idx = np.where(fuerte)[0]; r = rs[k][idx]; ok = np.abs(r - med) <= 1.0 / m_px; idx, r = idx[ok], r[ok]
    P = np.c_[c[0] + r * ca[idx], c[1] + r * sa[idx]]; A = np.c_[2 * P, np.ones(len(P))]; s, *_ = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)
    cc = s[:2]; rr = math.sqrt(max(s[2] + cc @ cc, 0)); res = np.abs(np.hypot(*(P - cc).T) - rr) * m_px
    return dict(radio_m=round(rr * m_px, 2), centro_m=[round((cc[0] - punto_px[0]) * m_px, 2), round(-(cc[1] - punto_px[1]) * m_px, 2)], contorno_visto=round(len(idx) / len(ang), 2),
                ajuste_m=round(float(np.sqrt((res ** 2).mean())), 2), desplazado_m=round(float(np.hypot(*(cc - c0)) * m_px), 1),
                fiable=bool(len(idx) / len(ang) >= 0.7 and np.sqrt((res ** 2).mean()) <= 0.4))        # se ve casi todo el contorno y encaja bien


def leer_proyecto(carpeta, dir_imagenes):
    """Lee `<proyecto>/vistas_arriba.json` (qué círculos buscar y con qué pista) sobre las vistas guardadas en dir_imagenes (fuera del
    repositorio) y escribe `<proyecto>/vistas_arriba_lecturas.json`: solo números, sin imágenes."""
    import cv2
    V = json.load(open(os.path.join(carpeta, "vistas_arriba.json"), encoding="utf-8")); info = json.load(open(os.path.join(dir_imagenes, "vista_arriba.json"), encoding="utf-8")); L = []
    for prov, d in info["vistas"].items():
        if "error" in d: continue
        im = cv2.imread(os.path.join(dir_imagenes, d["archivo"]))
        for c in V.get("circulos", []):
            r = circulo_en_vista(im, d["m_px"], d["punto_px"], c["pista"]["centro_m"], c["pista"]["radio_m"])
            if r: L.append(dict(proveedor=prov, pieza=c["pieza"], variable=c["variable"], factor=c.get("factor", 1), m_px=d["m_px"], **{k: (float(v) if not isinstance(v, (list, bool)) else ([float(x) for x in v] if isinstance(v, list) else v)) for k, v in r.items()}))
    json.dump(dict(formato=1, epoca=V.get("epoca"), lecturas=L), open(os.path.join(carpeta, "vistas_arriba_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return L


if __name__ == "__main__":
    import cv2
    if sys.argv[1] == "--proyecto":
        for l in leer_proyecto(sys.argv[2], sys.argv[3]): print(l["proveedor"], l["pieza"], "radio", l["radio_m"], "m; se ve", l["contorno_visto"], "del contorno; ajuste", l["ajuste_m"], "m →", "fiable" if l["fiable"] else "NO fiable")
        raise SystemExit
    lat, lon, salida = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]; zoom = int(sys.argv[4]) if len(sys.argv) > 4 else 19; lado = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    os.makedirs(salida, exist_ok=True); info = dict(lat=lat, lon=lon, zoom=zoom, vistas={})
    for p in PROVEEDORES:
        try:
            im, mpx, c = mosaico(lat, lon, zoom, lado, p); cv2.imwrite(os.path.join(salida, f"satelite_{p}.png"), im); info["vistas"][p] = dict(m_px=round(mpx, 5), punto_px=c, archivo=f"satelite_{p}.png")
        except Exception as e: info["vistas"][p] = dict(error=str(e)[:160])
    try: info["huellas_osm"] = huellas_osm(lat, lon)
    except Exception as e:
        info["huellas_osm_error"] = str(e)[:160]
        try: h = huella_por_punto(lat, lon); info["huellas_osm"] = [h] if h else []
        except Exception as e2: info["huellas_osm_error"] += " | " + str(e2)[:120]
    json.dump(info, open(os.path.join(salida, "vista_arriba.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: (v if "error" in v else v["m_px"]) for k, v in info["vistas"].items()}, "| huellas:", len(info.get("huellas_osm", [])), info.get("huellas_osm_error", ""))
