"""El 3D del tablero pieza a pieza, para el visor de la pantalla: cada pieza con su malla, su estado y sus medidas explicadas en palabras.

Reglas (las mismas que proceso/planos_tablero.py, para que planos y 3D no se contradigan):
  - Los números son el centro del rango de cada variable.
  - Una pieza solo se dibuja si se conocen las variables que la sitúan y la miden. Si falta alguna, no se inventa: va a «fuera» con lo
    que le falta, en palabras.
  - El estado de una pieza es el peor de las variables con las que se dibuja (cerrada < acotada < supuesta). Lo que es solo el origen
    de las medidas (convenio) no cuenta: es una definición, no un dato.

Formas: caja (prisma), cilindro, revolución (lente de eje vertical) y tronco con arcos (una concha maciza entre el arco de su frente y
un arco trasero más bajo, girada hacia donde mira). Una forma que no está aquí se dibuja como su caja y se dice.
Una pieza que va en una cara de otra (una entrada, una banda en la fachada) se dibuja en el plano de esa cara: su fondo lo da la cara,
no se mide (proceso/buscaminas.py, «en su cara»).
Uso (desde producto/): python -m legado.proceso_antiguo.modelo3d casos/<edificio> [SALIDA.stl]"""
import json, math, os, re, sys
import numpy as np

from .tablero import NOMBRE

PEOR = {"cerrada": 0, "acotada": 1, "supuesta": 2, "niebla": 3}
ESTADO = {0: "cerrada", 1: "acotada", 2: "supuesta", 3: "niebla"}
GRUESO_CARA = 0.3              # lo que sobresale, en el dibujo, una pieza que va en una cara (no es una medida: solo para verla)
# Tres preguntas por pieza, cada una con su estado: dónde está en planta, cuánto mide y a qué altura empieza. Así se ve que una pieza
# bien medida puede estar a una altura supuesta (por ejemplo, porque no se sabe lo que mide de alto lo que tiene debajo).
CRUZA = {"frente": ("y", "yc", "D"), "lado": ("x", "xc", "W")}      # lo que da la cara a una pieza que va en ella
ASPECTOS = {"posicion": ("x", "y", "xc", "yc"), "tamano": ("W", "D", "H", "radio", "semiancho", "largo", "razon_trasera"), "altura": ("z",)}
NOMBRE_EXTRA = {"razon_trasera": "cuánto baja hacia atrás (el arco trasero respecto al del frente)"}


def _valores(estado):
    V = {}
    for x in estado["variables"]: V.setdefault(x["pieza"], {})[x["variable"]] = x
    return V


def _centro(x):
    return None if x is None or x.get("min") is None or x.get("max") is None else (x["min"] + x["max"]) / 2


# ---------- formas: valores → (malla trimesh, variables de las que depende) o (None, lo que falta) ----------
def _caja(v, p, padre):
    import trimesh
    v = dict(v); simpl = None
    cara = p.get("cara")
    if cara in ("frente", "lado") and padre is not None:          # en el plano de la cara de su pieza madre: el fondo lo da la cara
        a, t = ("y", "D") if cara == "frente" else ("x", "W")
        if a not in v or t not in v:
            if padre.get(a) is None: return None, [a], None
            v[a] = padre[a] - GRUESO_CARA / 2; v[t] = GRUESO_CARA
            simpl = "va en la fachada de su pieza madre: se dibuja en ese plano, sin fondo propio (no hace falta medirlo)"
    falta = [k for k in ("x", "W", "y", "D", "z", "zt") if v.get(k) is None]
    if falta: return None, falta, None
    if v["W"] <= 0 or v["D"] <= 0 or v["zt"] <= v["z"]: return None, [k for k in ("W", "D", "zt") if v[k] <= (v["z"] if k == "zt" else 0)], None
    m = trimesh.creation.box(extents=[v["W"], v["D"], v["zt"] - v["z"]]); m.apply_translation([v["x"] + v["W"] / 2, v["y"] + v["D"] / 2, (v["z"] + v["zt"]) / 2])
    deps = ["x", "W", "y", "D", "z", "zt"]
    if simpl: deps = [k for k in deps if k not in (("y", "D") if cara == "frente" else ("x", "W"))]
    return m, deps, simpl


def _radio(v):
    return (v["radio"], "radio") if v.get("radio") is not None else (v["W"] / 2, "W") if v.get("W") is not None else (None, "radio")


def _cilindro(v, p, padre):
    import trimesh
    r, de = _radio(v); falta = [k for k in ("xc", "yc", "z", "zt") if v.get(k) is None] + ([de] if r is None else [])
    if falta: return None, falta, None
    if r <= 0 or v["zt"] <= v["z"]: return None, ([de] if r <= 0 else ["zt"]), None
    m = trimesh.creation.cylinder(radius=r, height=v["zt"] - v["z"], sections=72); m.apply_translation([v["xc"], v["yc"], (v["z"] + v["zt"]) / 2])
    return m, ["xc", "yc", de, "z", "zt"], None


def _revolucion(v, p, padre):
    import trimesh
    r, de = _radio(v); falta = [k for k in ("xc", "yc", "z", "zt") if v.get(k) is None] + ([de] if r is None else [])
    if falta: return None, falta, None
    if r <= 0 or v["zt"] <= v["z"]: return None, ([de] if r <= 0 else ["zt"]), None
    m = trimesh.creation.icosphere(subdivisions=3, radius=1.0); m.apply_scale([r, r, (v["zt"] - v["z"]) / 2])
    m.apply_translation([v["xc"], v["yc"], (v["z"] + v["zt"]) / 2])
    return m, ["xc", "yc", de, "z", "zt"], None


def _tronco_arcos(v, p, padre):
    """Concha maciza entre dos arcos de elipse paralelos: el del frente (mitad del ancho × alto) y el de atrás, a «razón trasera» del
    primero, a «largo» de distancia. «girada» es hacia dónde mira el frente, en grados desde el eje Y hacia el X (como un rumbo)."""
    import trimesh
    from representador.formas import arco
    alto = v.get("H") if v.get("H") is not None else (v["zt"] - v["z"] if v.get("zt") is not None and v.get("z") is not None else None)
    dep_alto = "H" if v.get("H") is not None else "zt"
    falta = [k for k in ("xc", "yc", "z", "semiancho", "largo") if v.get(k) is None] + (["H"] if alto is None else [])
    if falta: return None, falta, None
    k = v.get("razon_trasera"); simpl = None
    if k is None: k = 1.0; simpl = "sin saber cuánto baja hacia atrás: se dibuja con el arco trasero igual que el del frente"
    a, L = v["semiancho"], v["largo"]
    if a <= 0 or L <= 0 or alto <= 0: return None, [n for n, x in (("semiancho", a), ("largo", L), (dep_alto, alto)) if x <= 0], None
    az = math.radians(p.get("girada") or 0.0)
    f = np.array([math.sin(az), math.cos(az), 0.0]); u = np.array([math.cos(az), -math.sin(az), 0.0])
    c = np.array([v["xc"], v["yc"], v["z"]]); frente = c + f * L / 2; atras = c - f * L / 2
    P = np.vstack([arco(frente, u, [0, 0, 1], a, alto), arco(atras, u, [0, 0, 1], a * k, alto * k)])
    m = trimesh.convex.convex_hull(P)
    deps = ["xc", "yc", "z", "semiancho", "largo", dep_alto] + (["razon_trasera"] if v.get("razon_trasera") is not None else [])
    return m, deps, simpl


FORMAS = {"prisma": _caja, "caja": _caja, None: _caja, "cilindro": _cilindro, "revolucion": _revolucion, "tronco_arcos": _tronco_arcos}


# ---------- de dónde sale cada medida, en palabras ----------
VISTA = {"suelo": "la foto desde el suelo", "aerea_oblicua": "la foto aérea", "cenital": "la vista desde arriba", "mapa": "la vista desde arriba",
         "obra": "la foto de la obra", "maqueta": "la foto de la maqueta", "interior": "la foto del interior", "plano": "el plano", "dibujo": "el plano",
         "texto": "el texto", "documento": "el texto"}


def _quien(a):
    """El autor de una fuente dicho corto: «F09» para las que solo tienen nombre de archivo, «de Kiyanka» para las de Wikimedia."""
    a = str(a or "").strip()
    m = re.match(r"sin autor \((.+)\)$", a)
    if m: return f"«{m.group(1)}»"
    m = re.search(r"\(([^,()]+),[^()]*\)\s*$", a)                  # «https://…jpg (Autor, licencia, año)»
    if m: return "de " + m.group(1).strip()
    if not a or a == "None" or a.startswith("http"): return ""
    if a.lower().startswith(("aportad", "de ", "del ")): return a
    if "(" not in a and len(a.split()) <= 3 and a[0].isupper(): return "de " + a
    return f"«{a}»"


def nombre_fuente(fid, imagenes):
    """«la ortofoto de Esri», «la foto aérea de Kiyanka (2013)», «la foto desde el suelo «F09»»: una frase corta para una fuente."""
    if fid == "google_earth": return "Google Earth"
    i = imagenes.get(fid)
    if i is None: return f"la fuente «{fid.replace('_', ' ')}»"
    if i.get("es_plano"): return f"el plano «{i['nombre']}»"
    base = "la ortofoto" if fid.startswith("ortofoto") else VISTA.get(i.get("vista"), "la fuente")
    q = _quien(i.get("autor")); año = i.get("año") or (re.search(r"(1[89]\d\d|20\d\d)\)?\s*$", str(i.get("autor") or "")) or [None, None])[1]
    return " ".join(x for x in (base, q, f"({año})" if año and str(año) not in q else "") if x)


QUE = {"evidencia": "lectura en", "huella": "contorno en", "objeto": "personas o coches de tamaño conocido en", "caja": "caja señalada en",
       "anillos": "anillos en", "abatimiento": "medida sobre una cara en", "situar": "situada en", "alturas": "alturas leídas en", "forma": "forma sacada de"}


def de_donde(mecanismo, imagenes):
    """Un mecanismo del tablero dicho en palabras, sin códigos."""
    if mecanismo == "google_earth": return "medida a mano en Google Earth"
    if mecanismo == "convenio": return "origen de las medidas (un convenio, no un dato)"
    tipo, _, resto = mecanismo.partition("@"); fid = resto.split(":")[0]
    if tipo == "satelite": return f"satélite de {fid.capitalize()}" if fid else "satélite"
    if tipo.startswith("proyecto"): return "plano del proyecto" + (f" ({fid.replace('_', ' ')})" if fid else "")
    if tipo in QUE: return f"{QUE[tipo]} {nombre_fuente(fid, imagenes)}"
    return mecanismo.replace("_", " ").replace("@", " en ")


def _medida(x, imagenes, convenio=False):
    mn, mx = x.get("min"), x.get("max")
    return dict(variable=x["variable"], nombre=NOMBRE_EXTRA.get(x["variable"]) or NOMBRE.get(x["variable"], x["variable"]),
                valor=None if mn is None or mx is None else round((mn + mx) / 2, 3), min=mn, max=mx,
                margen=None if mn is None or mx is None else round((mx - mn) / 2, 3), estado=x["estado"], convenio=convenio,
                otra_epoca=bool(x.get("de_otra_epoca")), fuentes=sorted({de_donde(m, imagenes) for m in x.get("mecanismos") or []}),
                sale_de=list(x.get("deducida_de") or []))


def _imagenes(carpeta):
    """Las fuentes con nombre: las imágenes de fuentes.json y los planos de planos.json (para decirlas en palabras, nunca por su código)."""
    out = {}
    f = os.path.join(carpeta, "fuentes.json") if carpeta else None
    if f and os.path.exists(f): out = {i["id"]: i for i in (json.load(open(f, encoding="utf-8")).get("imagenes") or []) if i.get("id")}
    g = os.path.join(carpeta, "planos.json") if carpeta else None
    if g and os.path.exists(g):
        for p in json.load(open(g, encoding="utf-8")).get("planos", []):
            if p.get("id") and p["id"] not in out: out[p["id"]] = dict(id=p["id"], es_plano=True, nombre=p.get("nombre") or p["id"].replace("_", " "))
    return out


def piezas(tablero, estado, carpeta=None):
    """Lista de piezas para el visor y las que no se pueden dibujar. Cada pieza: id, nombre, forma, estado, malla (v, f planos, en metros),
    simplificada (o None), medidas (en palabras) y otra_epoca."""
    V = _valores(estado); imagenes = _imagenes(carpeta); out, fuera = [], []
    vals = {pid: {k: _centro(x) for k, x in vs.items() if _centro(x) is not None} for pid, vs in V.items()}
    for p in tablero["piezas"]:
        if p.get("solo"): continue
        vs = V.get(p["id"], {}); v = vals.get(p["id"], {})
        f = FORMAS.get(p.get("forma")); aviso = None
        if f is None: f = _caja; aviso = "su forma no está entre las que el programa sabe dibujar: se dibuja como la caja que la envuelve"
        padre = vals.get(p.get("dentro_de")) if p.get("dentro_de") else None
        m, deps, simpl = f(v, p, padre)
        conv = {k for k, x in vs.items() if (x.get("mecanismos") or []) == ["convenio"]}
        de_la_cara = set(CRUZA.get(p.get("cara"), ())) if simpl and p.get("cara") else set()      # en su cara: ese eje lo da la cara
        no_suyas = de_la_cara | ({"x", "y", "W", "D"} if p.get("girada") else set())             # en una pieza girada, x, y, ancho y fondo del tablero no son suyos
        medidas = [_medida(x, imagenes, k in conv) for k, x in sorted(vs.items(), key=lambda kv: list(NOMBRE).index(kv[0]) if kv[0] in NOMBRE else 99)
                   if k not in no_suyas]
        if m is None:
            fuera.append(dict(id=p["id"], nombre=p.get("nombre", p["id"]), falta=[NOMBRE.get(k, k) for k in deps], medidas=medidas)); continue
        usadas = [k for k in deps if k in vs and k not in conv]
        peor = max([PEOR.get(vs[k]["estado"], 2) for k in usadas] or [0])
        estados = {}
        for aspecto, ks in ASPECTOS.items():
            ks = [k for k in ks if k in vs and k not in conv and k not in no_suyas]
            if aspecto == "tamano" and "H" not in vs and "zt" in usadas: ks.append("zt")
            estados[aspecto] = ESTADO[max(PEOR.get(vs[k]["estado"], 2) for k in ks)] if ks else None
        V3 = np.round(np.asarray(m.vertices, float), 3)
        out.append(dict(id=p["id"], nombre=p.get("nombre", p["id"]), forma=p.get("forma") or "prisma", estado=ESTADO[peor], estados=estados,
                        depende_de=[NOMBRE.get(k, k) for k in usadas], otra_epoca=any(vs[k].get("de_otra_epoca") for k in usadas),
                        simplificada="; ".join(s for s in (aviso, simpl) if s) or None, girada=p.get("girada"),
                        medidas=medidas, malla=dict(v=V3.ravel().tolist(), f=np.asarray(m.faces, int).ravel().tolist())))
    return dict(formato=1, piezas=out, fuera=fuera)


def malla_total(modelo):
    """Todas las piezas en una sola malla (para el STL)."""
    import trimesh
    ms = [trimesh.Trimesh(np.reshape(p["malla"]["v"], (-1, 3)), np.reshape(p["malla"]["f"], (-1, 3)), process=False) for p in modelo["piezas"]]
    return trimesh.util.concatenate(ms) if ms else None


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    from legado.proceso_antiguo.tablero import resolver
    carpeta = sys.argv[1]; T = json.load(open(os.path.join(carpeta, "tablero.json"), encoding="utf-8")); E = resolver(T).informe()
    M = piezas(T, E, carpeta)
    for p in M["piezas"]: print(f"{p['nombre']}: {p['estado']}, {len(p['malla']['f']) // 3} triángulos" + (f" ({p['simplificada']})" if p["simplificada"] else ""))
    for p in M["fuera"]: print(f"{p['nombre']}: no se puede dibujar, falta {', '.join(p['falta'])}")
    if len(sys.argv) > 2 and M["piezas"]: malla_total(M).export(sys.argv[2])
