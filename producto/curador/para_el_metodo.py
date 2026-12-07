"""El agente como etapas «buscar» y «clasificar» del camino (specs/A2, specs/A1).

buscar(carpeta, busqueda_guardada=None) → busqueda.json: las consultas (por idioma y tipo, y una por cada petición del método en
    peticiones.json), las búsquedas de pago usadas (0: no se hacen salvo que se pida expresamente) y los resultados tal cual.
    Sin red, repite una búsqueda guardada; la búsqueda con red es la del agente entero (python -m curador), que deja su resultado en
    una búsqueda guardada.
clasificar(carpeta) → fuentes.json (formato 2, en español): de cada imagen, si es el edificio (si / no / entorno / dudoso) con su
    prueba, tipo, vista, el rumbo de la cámara si trae su posición (nunca adivinado), para qué vista sirve y quién la clasificó.
Las mismas entradas dan siempre lo mismo."""
import hashlib, json, math, os

VERSION = "para_el_metodo 1"
CERCA_M, LEJOS_M = 300.0, 1000.0        # a menos de 300 m, es el edificio (si el título lo nombra); a más de 1 km, es otro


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


def clasificar(carpeta):
    E = _lee(carpeta, "encargo.json"); B = _lee(carpeta, "busqueda.json")
    if not B: raise ValueError("falta busqueda.json: la etapa «buscar» va antes")
    aqui = (float(E["lat"]), float(E["lon"])); nombre = E["nombre"].lower(); imagenes = []
    for r in B["resultados"]:
        texto = f"{r.get('titulo', '')} {r.get('texto', '')}".lower()
        if r.get("lat") is not None and r.get("lon") is not None:
            d = _distancia_m(aqui, (float(r["lat"]), float(r["lon"])))
            if d > LEJOS_M: es, prueba = "no", f"está a {d / 1000:.0f} km del edificio" if d >= 10000 else f"está a {d:.0f} m del edificio"
            elif d <= CERCA_M and nombre in texto: es, prueba = "si", f"está a {d:.0f} m del edificio y el título lo nombra"
            elif d <= CERCA_M: es, prueba = "entorno", f"está a {d:.0f} m del edificio, pero el título no lo nombra"
            else: es, prueba = "dudoso", f"está a {d:.0f} m del edificio"
        else: es, prueba = ("dudoso", "no dice dónde está; el título lo nombra") if nombre in texto else ("dudoso", "no dice dónde está")
        satelite = r.get("tipo") == "satelite" or "satélite" in texto or "satelite" in texto
        tipo = "satelite" if satelite else (r.get("tipo") if r.get("tipo") in ("plano", "alzado", "dibujo") else "foto")
        vista = "cenital" if satelite else "aerea" if ("aérea" in texto or "aerea" in texto or "dron" in texto) else "calle"
        rumbo = _rumbo(aqui, (float(r["cam_lat"]), float(r["cam_lon"]))) if r.get("cam_lat") is not None and r.get("cam_lon") is not None else None
        sirve = ["planta"] if vista == "cenital" else (["planta", "frontal", "lateral"] if vista == "aerea" else ["frontal", "lateral"])
        archivo = r.get("archivo")
        imagenes.append(dict(id=r["id"], archivo=archivo, sha256=_huella(os.path.join(carpeta, archivo)) if archivo else None, url=r.get("url"),
                             fuente=B.get("de", "búsqueda"), titulo=r.get("titulo"), es_el_edificio=es, prueba=prueba, tipo=tipo, vista=vista, rumbo=rumbo,
                             sirve_para=sirve, clasificada_por=VERSION))
    F = dict(formato=2, edificio=E["nombre"], lugar=dict(lat=aqui[0], lon=aqui[1]), imagenes=imagenes)
    json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return F
