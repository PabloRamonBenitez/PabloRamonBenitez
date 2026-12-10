"""El agente como etapas «buscar» y «clasificar» del camino (specs/A2, specs/A1).

buscar(carpeta, busqueda_guardada=None) → busqueda.json: las consultas (por idioma y tipo, y una por cada petición del método en
    peticiones.json), las búsquedas de pago usadas (0: no se hacen salvo que se pida expresamente) y los resultados tal cual.
    Sin red, repite una búsqueda guardada; la búsqueda con red es la del agente entero (python -m curador), que deja su resultado en
    una búsqueda guardada.
clasificar(carpeta) → fuentes.json (formato 2, en español): de cada imagen, si es el edificio (si / no / entorno / dudoso) con su
    prueba, tipo, vista, el rumbo de la cámara si trae su posición (nunca adivinado), para qué vista sirve y quién la clasificó.

Cómo decide si es el edificio:
  1. Dónde está: si la foto (o su cámara) está a más de 1 km, es otro («no»).
  2. Si el título lo nombra: todas las palabras de uno de sus nombres (encargo.json: «nombre» y «nombres», en cualquier idioma),
     comparadas por su raíz (las cinco primeras letras, para que valgan las declinaciones); no cuenta si el nombre va detrás de
     «en el recinto de», «junto a», «near»… (la foto es de otra cosa que está allí).
  3. Si hay bastantes fotos que lo nombran (al menos 6) y se pueden mirar (CLIP, en local, sin red), manda la imagen: las fotos que
     lo nombran son el núcleo, y una foto es el edificio si se parece a las del núcleo que más se le parecen (media de sus 5 más
     parecidas ≥ 0,80). Así salen fuera los otros edificios del recinto y las fotos de cosas que están allí, aunque el título lo
     nombre, y entran las del edificio que no lo nombran.
  Sin imágenes o con pocas, decide lo de antes: cerca y nombrado, «si»; cerca sin nombrar, «entorno»; sin saber dónde, «dudoso».
La vista: un satélite es «cenital»; si no, la imagen (CLIP) dice si es de calle, aérea o de dentro (interior); sin imagen, el texto.
Las mismas entradas dan siempre lo mismo."""
import hashlib, json, math, os, re

VERSION = "para_el_metodo 2"
CERCA_M, LEJOS_M = 300.0, 1000.0        # a menos de 300 m, es el edificio (si el título lo nombra); a más de 1 km, es otro
MIN_NUCLEO, VECINOS, PARECIDO = 6, 5, 0.80
RAIZ = 5                                # letras con las que se comparan las palabras (київський ~ київського, crematorium ~ crematoria)
LOCATIVOS = ("на території", "на территории", "біля", "поруч з", "поблизу", "около", "возле", "рядом с", "near", "next to", "beside",
             "in the grounds of", "cerca de", "junto a", "en el recinto de", "près de", "à côté de", "neben", "bei")
VISTAS_CLIP = {
    "calle": ["a photo taken outdoors from the ground", "a photo of the outside of a building seen from the ground"],
    "aerea": ["an aerial photograph taken from a drone high above the ground", "a bird's eye view of a building and its surroundings from above"],
    "interior": ["a photo taken inside a building, with a ceiling and electric lights", "an indoor photo of a room"],
    "cenital": ["a satellite image seen from directly above"],
}
SIRVE = {"cenital": ["planta"], "aerea": ["planta", "frontal", "lateral"], "calle": ["frontal", "lateral"], "interior": []}


def _distancia_m(a, b):
    """Metros entre dos puntos (lat, lon), por la fórmula del semiverseno."""
    R = 6371000.0; p1, p2 = math.radians(a[0]), math.radians(b[0]); dp = p2 - p1; dl = math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * R * math.asin(math.sqrt(h))


def _rumbo(edificio, camara):
    """Desde el edificio hacia la cámara, en grados desde el este hacia el norte (270: la cámara está al sur)."""
    dx = math.radians(camara[1] - edificio[1]) * math.cos(math.radians(edificio[0])); dy = math.radians(camara[0] - edificio[0])
    return round(math.degrees(math.atan2(dy, dx)) % 360.0, 1)


def _lee(carpeta, nombre, defecto=None):
    r = os.path.join(carpeta, nombre); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else defecto


def buscar(carpeta, busqueda_guardada=None):
    E = _lee(carpeta, "encargo.json")
    if not E: raise ValueError("falta el encargo (encargo.json): el nombre del edificio y dónde está")
    if not busqueda_guardada or not os.path.exists(busqueda_guardada):
        raise ValueError("no hay búsqueda guardada: la búsqueda con red la hace el agente entero (python -m curador «nombre» «ciudad» --salida CARPETA)")
    G = json.load(open(busqueda_guardada, encoding="utf-8")); nombre = E["nombre"]
    consultas = [dict(texto=nombre, idioma="es", tipo="fotos"), dict(texto=nombre, idioma="es", tipo="satelite"), dict(texto=nombre, idioma="es", tipo="planos")]
    for p in (_lee(carpeta, "peticiones.json", {}) or {}).get("peticiones", []):
        consultas.append(dict(texto=f"{nombre} {p.get('lado', '')} {p.get('pieza', '')}".strip(), idioma="es", tipo="fotos", peticion=p["id"], que=p.get("que")))
    B = dict(formato=2, consulta=nombre, consultas=consultas, pago=0, de=os.path.basename(busqueda_guardada), resultados=G.get("resultados", []))
    json.dump(B, open(os.path.join(carpeta, "busqueda.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return B


def _huella(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest() if os.path.exists(ruta) else None


# ---------------------------------------------------------------- el nombre en el título
def _nombres(E):
    """Los nombres del edificio: el del encargo y los demás que dé (lista, o {idioma: [nombres]})."""
    otros = E.get("nombres") or []
    if isinstance(otros, dict): otros = [n for v in otros.values() for n in (v if isinstance(v, list) else [v])]
    return [n for n in [E["nombre"], *otros] if n]


def _palabras(t): return [(m.group(0).lower(), m.start()) for m in re.finditer(r"\w+", t or "")]


def nombra(texto, nombres):
    """Si el texto nombra el edificio como lo que se ve (no como el sitio donde está otra cosa). Devuelve el nombre o None."""
    w = _palabras(texto); bajo = (texto or "").lower()
    for n in nombres:
        claves = [p for p, _ in _palabras(n) if len(p) >= 4]
        if not claves or not all(any(x[:RAIZ] == c[:RAIZ] for x, _ in w) for c in claves): continue
        inicio = min(pos for x, pos in w if any(x[:RAIZ] == c[:RAIZ] for c in claves))
        antes = re.sub(r"\s+", " ", bajo[:inicio]).rstrip(" «\"'(")
        if any(antes == l or antes.endswith(" " + l) for l in LOCATIVOS): continue
        return n
    return None


# ---------------------------------------------------------------- mirar las imágenes (CLIP local; sin él, no se mira)
def _mirar(rutas):
    """Los vectores CLIP de las imágenes (normalizados), o None si no se puede mirar (sin modelo en local o sin imágenes)."""
    if not rutas: return None
    try:
        from . import filtros
        return filtros._emb_img(rutas), filtros
    except Exception:
        return None


def _vista_clip(filtros, V):
    nombres, _ = filtros._elige(V, VISTAS_CLIP); return nombres


def _apoyo(S, i, nucleo):
    """Cuánto se parece la imagen i a las del núcleo que más se le parecen (media de las VECINOS más parecidas, sin ella misma)."""
    otros = sorted((S[i][j] for j in nucleo if j != i), reverse=True)[:VECINOS]
    return round(float(sum(otros) / len(otros)), 3) if otros else 0.0


def clasificar(carpeta):
    E = _lee(carpeta, "encargo.json"); B = _lee(carpeta, "busqueda.json")
    if not B: raise ValueError("falta busqueda.json: la etapa «buscar» va antes")
    aqui = (float(E["lat"]), float(E["lon"])); nombres = _nombres(E); R = B["resultados"]
    fila = []
    for r in R:
        texto = f"{r.get('titulo', '')} {r.get('texto', '')}"; bajo = texto.lower()
        satelite = r.get("tipo") == "satelite" or "satélite" in bajo or "satelite" in bajo
        tipo = "satelite" if satelite else (r.get("tipo") if r.get("tipo") in ("plano", "alzado", "dibujo") else "foto")
        donde = None
        if r.get("lat") is not None and r.get("lon") is not None: donde = ("la foto", _distancia_m(aqui, (float(r["lat"]), float(r["lon"]))))
        elif r.get("cam_lat") is not None and r.get("cam_lon") is not None: donde = ("la cámara", _distancia_m(aqui, (float(r["cam_lat"]), float(r["cam_lon"]))))
        archivo = r.get("archivo"); ruta = os.path.join(carpeta, archivo) if archivo else None
        fila.append(dict(r=r, bajo=bajo, tipo=tipo, donde=donde, nombra=nombra(texto, nombres), ruta=ruta if ruta and os.path.exists(ruta) else None))
    # las fotos que se pueden mirar
    fotos = [k for k, x in enumerate(fila) if x["tipo"] == "foto" and x["ruta"]]
    mirado = _mirar([fila[k]["ruta"] for k in fotos]) if fotos else None
    vec, vistas, apoyo = {}, {}, {}
    if mirado:
        V, filtros = mirado
        for k, v, vi in zip(fotos, V, _vista_clip(filtros, V)): vec[k] = v; vistas[k] = vi
        nucleo = [k for k in fotos if fila[k]["nombra"]]
        if len(nucleo) >= MIN_NUCLEO:
            S = {i: {j: float(vec[i] @ vec[j]) for j in nucleo} for i in fotos}
            apoyo = {k: _apoyo(S, k, nucleo) for k in fotos}
    imagenes = []
    for k, x in enumerate(fila):
        r, d, n = x["r"], x["donde"], x["nombra"]
        lejos = d is not None and d[1] > LEJOS_M
        if lejos:
            es, prueba = "no", (f"{d[0]} está a {d[1] / 1000:.0f} km del edificio" if d[1] >= 10000 else f"{d[0]} está a {d[1]:.0f} m del edificio")
        elif k in apoyo:
            a = apoyo[k]; sitio = f"; {d[0]} está a {d[1]:.0f} m" if d else ""
            if a >= PARECIDO: es, prueba = "si", f"se parece a las fotos que lo nombran (parecido {a:.2f} ≥ {PARECIDO}){sitio}"
            elif n: es, prueba = "dudoso", f"el título lo nombra, pero no se parece a las demás fotos que lo nombran (parecido {a:.2f}){sitio}"
            elif d and d[1] <= CERCA_M: es, prueba = "entorno", f"{d[0]} está a {d[1]:.0f} m, pero no se parece a las fotos que lo nombran (parecido {a:.2f})"
            else: es, prueba = "dudoso", f"no se parece a las fotos que lo nombran (parecido {a:.2f}){sitio}"
        elif d is not None:
            m = d[1]
            if m <= CERCA_M and n: es, prueba = "si", f"{d[0]} está a {m:.0f} m del edificio y el título lo nombra"
            elif m <= CERCA_M: es, prueba = "entorno", f"{d[0]} está a {m:.0f} m del edificio, pero el título no lo nombra"
            else: es, prueba = "dudoso", f"{d[0]} está a {m:.0f} m del edificio"
        else: es, prueba = ("dudoso", "no dice dónde está; el título lo nombra") if n else ("dudoso", "no dice dónde está")
        tipo, bajo = x["tipo"], x["bajo"]
        if tipo == "satelite": vista = "cenital"
        elif "aérea" in bajo or "aerea" in bajo or "dron" in bajo: vista = "aerea"
        elif k in vistas: vista = vistas[k]
        else: vista = "calle"
        rumbo = _rumbo(aqui, (float(r["cam_lat"]), float(r["cam_lon"]))) if r.get("cam_lat") is not None and r.get("cam_lon") is not None else None
        archivo = r.get("archivo")
        imagenes.append(dict(id=r["id"], archivo=archivo, sha256=_huella(os.path.join(carpeta, archivo)) if archivo else None, url=r.get("url"),
                             fuente=B.get("de", "búsqueda"), titulo=r.get("titulo"), es_el_edificio=es, prueba=prueba, tipo=tipo, vista=vista, rumbo=rumbo,
                             sirve_para=SIRVE[vista], clasificada_por=VERSION + (" + imagen (CLIP)" if k in vec else "")))
    F = dict(formato=2, edificio=E["nombre"], lugar=dict(lat=aqui[0], lon=aqui[1]), imagenes=imagenes)
    json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return F
