"""El esquema de los archivos de un edificio, con versión (specs/E6): qué tiene que decir cada uno para que el método lo lea sin
adivinar nada de un texto libre.

tres_vistas.json, formato 2 (lo que añade al formato de proceso/tres_vistas.py):
  "formato": 2
  cada pieza dice de qué parte del edificio es con "parte" (las piezas del bucle antiguo pueden seguir diciendo además "tablero");
  cada vista que no está en metros dice de dónde sale su escala, como dato: "escala": {"de": PROCEDENCIA, "puntos": [[x, y], [x, y]],
    "metros", "mecanismo"?, "nota"?}; si su cero (lo que vale su ancla) sale de otra fuente, "cero": {"de": PROCEDENCIA, "nota"?};
    y una vista con cámara dice con qué se situó: "camara": {…, "situada_con": [PROCEDENCIA…]};
  PROCEDENCIA es «google:<id>» (una medida de google_earth.json, por su "id"), «plano:<id>» (un plano de planos.json),
    «vista:<nombre>» (otra vista del mismo documento) o «satelite:<id>» (la escala propia de una imagen de satélite: la de su
    proyección, de la imagen que la vista dice en "archivo");
  los supuestos se declaran: "supuestos": {nombre: {"valor", "rango": [mín, máx], "por_que"}}, y donde se usan va
    {"supuesto": nombre} en vez del número ({"supuesto": nombre, "por": k, "mas": c} vale valor × k + c; "mas" puede ser otro uso).
    Ninguna otra clave puede llevar «supuest» en el nombre;
  los detalles (huecos leídos de una fachada) van en su propio archivo, detalles.json, no aquí.

google_earth.json, formato 2: {"formato": 2, "quien", "medidas": [{"id", "valor" o "metros", "margen"?, "pieza"?, "como"?…}]}.
fuentes.json, formato 2 (specs/A2): {"formato": 2, "imagenes": [{id, archivo, sha256, url, fuente, es_el_edificio (si / no / entorno /
  dudoso), prueba, tipo, vista, rumbo (grados o null), sirve_para, clasificada_por}]}.

validar(doc, carpeta) y validar_archivo(nombre, datos, carpeta) devuelven una lista de errores en español (vacía si está bien);
cada error nombra lo que falta o lo que no cuadra. Nada de aquí depende del edificio."""
import json, os, re

FORMATO = 2
CLASES = ("google", "plano", "vista", "satelite")
TIPOS_VISTA = ("planta", "frontal", "lateral", "foto")
MODOS = ("interseccion", "barrido", "extrusion", "hueco", "cono")


def _lee(carpeta, nombre):
    r = os.path.join(carpeta or "", nombre)
    if not carpeta or not os.path.exists(r): return None
    try: return json.load(open(r, encoding="utf-8"))
    except (OSError, ValueError): return None


def _numero(x): return isinstance(x, (int, float)) and not isinstance(x, bool)


# ---------- procedencias ----------
def partir(procedencia):
    """«google:visera» → ("google", "visera"); lo que no tiene esa forma → (None, None)."""
    m = re.fullmatch(r"([a-z_]+):(.+)", str(procedencia)) if isinstance(procedencia, str) else None
    return (m.group(1), m.group(2)) if m else (None, None)


def procedencia_de_escala(e):
    """De dónde sale una escala: su «de» si es una procedencia (formato 2); en el formato 1, «viene_de» si tiene esa forma."""
    e = e or {}
    if isinstance(e.get("de"), str): return e["de"]
    clase, _ = partir(e.get("viene_de"))
    return e["viene_de"] if clase in CLASES else None


def puntos_de_escala(e):
    """Los dos puntos de la imagen entre los que se midió la escala: «puntos» (formato 2) o «de»/«a» (formato 1)."""
    if e.get("puntos"): return e["puntos"][0], e["puntos"][1]
    return e["de"], e["a"]


def procedencias_de_vista(v):
    """Todo aquello de lo que depende una vista, como procedencias: su escala, su cero y con qué se situó su cámara."""
    out = []
    p = procedencia_de_escala(v.get("escala"))
    if p: out.append(("escala", p))
    if (v.get("escala") or {}).get("desde_vista"): out.append(("escala", "vista:" + str(v["escala"]["desde_vista"])))
    if isinstance(v.get("cero"), dict) and v["cero"].get("de"): out.append(("cero", v["cero"]["de"]))
    cam = v.get("camara") or {}
    for x in cam.get("situada_con") or []: out.append(("camara", x))
    clase, _ = partir(cam.get("escala_de"))
    if clase in CLASES: out.append(("camara", cam["escala_de"]))
    return out


def depende_de(vistas, b):
    """Las vistas de las que depende la vista b, siguiendo la cadena de procedencias: {vista: cómo (escala, cero o cámara)}."""
    out, pila = {}, [(b, None)]
    while pila:
        n, como0 = pila.pop()
        for como, p in procedencias_de_vista(vistas.get(n) or {}):
            clase, cual = partir(p)
            if clase == "vista" and cual in vistas and cual != b and cual not in out:
                out[cual] = como0 or como; pila.append((cual, como0 or como))
    return out


def _ids_google(carpeta):
    G = _lee(carpeta, "google_earth.json") or {}
    return {str(m.get("id")) for m in G.get("medidas", []) if m.get("id") is not None}


def _ids_planos(carpeta):
    P = _lee(carpeta, "planos.json") or {}
    return {str(p.get("id")) for p in P.get("planos", []) if p.get("id") is not None}


def comprobar_procedencia(p, donde, doc, carpeta, _cache=None):
    """Errores de una procedencia: que tenga la forma «clase:id» y que lo que cita exista."""
    clase, cual = partir(p)
    if clase is None: return [f"{donde}: «{p}» no es una procedencia: tiene que ser «google:<id>», «plano:<id>», «vista:<nombre>» o «satelite:<id>»"]
    if clase not in CLASES: return [f"{donde}: «{clase}» no es una clase de procedencia (google, plano, vista o satelite)"]
    c = _cache if _cache is not None else {}
    if clase == "google":
        ids = c.setdefault("google", _ids_google(carpeta))
        if cual not in ids: return [f"{donde}: la medida de Google «{cual}» no existe en google_earth.json" + (f" (hay: {', '.join(sorted(ids))})" if ids else " (no hay google_earth.json o no tiene medidas con «id»)")]
    elif clase == "plano":
        ids = c.setdefault("plano", _ids_planos(carpeta))
        if cual not in ids: return [f"{donde}: el plano «{cual}» no existe en planos.json"]
    elif clase == "vista":
        if cual not in (doc.get("vistas") or {}): return [f"{donde}: la vista «{cual}» no existe en el documento"]
    elif clase == "satelite":
        ims = {os.path.splitext(os.path.basename(str(v.get("archivo", ""))))[0] for v in (doc.get("vistas") or {}).values()}
        if cual not in ims: return [f"{donde}: la imagen de satélite «{cual}» no es el archivo de ninguna vista"]
    return []


# ---------- supuestos ----------
def usos_de_supuestos(x, donde="", out=None):
    """Dónde se usa cada supuesto ({"supuesto": nombre}) y las claves con «supuest» que no son un uso: ([(nombre, sitio)], [(clave, sitio)])."""
    usos, sueltas = out if out is not None else ([], [])
    if isinstance(x, dict):
        if isinstance(x.get("supuesto"), str) and set(x) <= {"supuesto", "por", "mas"}:          # un uso: valor × por + mas
            usos.append((x["supuesto"], donde)); usos_de_supuestos(x.get("mas"), donde, (usos, sueltas)); return usos, sueltas
        for k, v in x.items():
            if "supuest" in str(k).lower(): sueltas.append((k, donde))
            usos_de_supuestos(v, f"{donde}.{k}" if donde else str(k), (usos, sueltas))
    elif isinstance(x, list):
        for i, v in enumerate(x): usos_de_supuestos(v, f"{donde}[{i}]", (usos, sueltas))
    return usos, sueltas


def sin_declarar(doc):
    """Los supuestos sin declarar: claves con «supuest» en el nombre y usos de un supuesto que no está en "supuestos". [(qué, dónde)]."""
    decl = doc.get("supuestos") or {}; out = []
    for parte in ("piezas", "trazos", "vistas"):
        usos, sueltas = usos_de_supuestos(doc.get(parte), parte)
        out += [(f"la clave «{k}»", d) for k, d in sueltas]
        out += [(f"«{n}», que no está en «supuestos»", d) for n, d in usos if n not in decl]
    return out


def _errores_supuestos(doc):
    E = []; S = doc.get("supuestos")
    if S is None: S = {}
    if not isinstance(S, dict): return ["«supuestos» tiene que ser {nombre: {valor, rango, por_que}}"]
    for n, s in S.items():
        if not isinstance(s, dict): E.append(f"el supuesto «{n}» tiene que decir valor, rango y por_que"); continue
        if not _numero(s.get("valor")): E.append(f"el supuesto «{n}» no dice su «valor» (un número)")
        r = s.get("rango")
        if not (isinstance(r, list) and len(r) == 2 and all(_numero(x) for x in r) and r[0] <= r[1]): E.append(f"el supuesto «{n}» no dice su «rango» ([mín, máx])")
        elif _numero(s.get("valor")) and not r[0] <= s["valor"] <= r[1]: E.append(f"el supuesto «{n}»: su valor {s['valor']} no está dentro de su rango {r}")
        if not str(s.get("por_que") or "").strip(): E.append(f"el supuesto «{n}» no dice «por_que»")
    E += [f"supuesto sin declarar: {que} en {donde}" for que, donde in sin_declarar(doc)]
    return E


# ---------- tres_vistas.json ----------
def validar(doc, carpeta):
    """Los errores de un documento de tres vistas frente al formato 2. Lista vacía: está bien."""
    if not isinstance(doc, dict): return ["el documento no es un objeto JSON"]
    E = []; cache = {}
    if doc.get("formato") != FORMATO: E.append(f"falta «formato»: {FORMATO}" if "formato" not in doc else f"«formato» es {doc['formato']!r} y tiene que ser {FORMATO}")
    V = doc.get("vistas"); T = doc.get("trazos"); P = doc.get("piezas")
    if not isinstance(V, dict) or not V: E.append("faltan las «vistas»"); V = {}
    if not isinstance(T, dict): E.append("faltan los «trazos»"); T = {}
    if not isinstance(P, list) or not P: E.append("faltan las «piezas»"); P = []
    for n, v in V.items():
        donde = f"la vista «{n}»"
        if v.get("tipo", n) not in TIPOS_VISTA: E.append(f"{donde}: «tipo» es {v.get('tipo')!r} (planta, frontal, lateral o foto)")
        if v.get("detalle_de"): E.append(f"{donde} es de detalles: los detalles van en detalles.json, no en tres_vistas.json")
        con_camara = v.get("tipo") == "foto" and v.get("camara")
        if not (v.get("en_metros") or v.get("plano") or v.get("suelo") or v.get("escala") or con_camara):
            E.append(f"{donde} no tiene escala: ni «escala», ni «en_metros», ni plano abatido, ni suelo, ni cámara")
        if v.get("escala") is not None:
            e = v["escala"]
            if not isinstance(e, dict): E.append(f"{donde}: «escala» tiene que ser un objeto"); continue
            if not isinstance(e.get("de"), str): E.append(f"{donde}: la escala no dice de dónde sale («escala»: {{\"de\": \"google:<id>\" | \"plano:<id>\" | \"vista:<nombre>\"}})")
            else:
                E += comprobar_procedencia(e["de"], f"{donde}, escala", doc, carpeta, cache)
                if e["de"] == f"vista:{n}": E.append(f"{donde}: la escala no puede salir de la propia vista")
            if not (_numero(e.get("metros")) and e["metros"] > 0): E.append(f"{donde}: la escala no dice cuántos «metros» mide")
        if v.get("cero") is not None:
            c = v["cero"]
            if not (isinstance(c, dict) and isinstance(c.get("de"), str)): E.append(f"{donde}: «cero» tiene que ser {{\"de\": procedencia}}")
            else: E += comprobar_procedencia(c["de"], f"{donde}, cero", doc, carpeta, cache)
        if v.get("camara") is not None and isinstance(v["camara"], dict):
            s = v["camara"].get("situada_con")
            if not isinstance(s, list) or not s: E.append(f"{donde}: la cámara no dice con qué se situó («situada_con»: [procedencia…])")
            else:
                for x in s: E += comprobar_procedencia(x, f"{donde}, cámara", doc, carpeta, cache)
        if isinstance(v.get("fuente"), str) and partir(v["fuente"])[0] in CLASES: E += comprobar_procedencia(v["fuente"], f"{donde}, fuente", doc, carpeta, cache)
    for n, t in T.items():
        if not isinstance(t, dict): E.append(f"el trazo «{n}» no es un objeto"); continue
        if t.get("vista") not in V: E.append(f"el trazo «{n}»: su vista «{t.get('vista')}» no existe")
        if not isinstance(t.get("puntos"), list) or not t["puntos"]: E.append(f"el trazo «{n}» no tiene «puntos»")
        if str(n).startswith("det_"): E.append(f"el trazo «{n}» es un detalle: los detalles van en detalles.json")
    ids = set()
    for i, p in enumerate(P):
        if not isinstance(p, dict): E.append(f"la pieza {i + 1} no es un objeto"); continue
        pid = p.get("id"); donde = f"la pieza «{pid}»" if pid else f"la pieza {i + 1}"
        if not pid: E.append(f"{donde} no tiene «id»")
        elif pid in ids: E.append(f"{donde} está repetida")
        ids.add(pid)
        if not (isinstance(p.get("parte"), str) and p["parte"].strip()): E.append(f"{donde} no dice de qué parte del edificio es («parte»)")
        if p.get("copia_de"):
            if p["copia_de"] not in ids: E.append(f"{donde} es copia de «{p['copia_de']}», que no está antes en la lista")
            continue
        if p.get("modo", "interseccion") not in MODOS: E.append(f"{donde}: «modo» es {p.get('modo')!r} ({', '.join(MODOS)})")
        s = p.get("seccion")
        refs = list(p.get("recortes", [])) + list(p.get("guias", [])) + list(p.get("contornos", [])) + [p.get("trazo")] + ([s] if isinstance(s, str) else [x.get("trazo") for x in s or [] if isinstance(x, dict)])
        for r in refs:
            if r and r not in T: E.append(f"{donde}: el trazo «{r}» no existe")
    for n in doc.get("lineas", []) or []:
        if n not in T: E.append(f"la línea «{n}» no es ningún trazo")
    if "detalles" in doc: E.append("«detalles» va en su propio archivo, detalles.json, no en tres_vistas.json")
    E += _errores_supuestos(doc)
    return E


# ---------- otros archivos ----------
def _validar_google(G, carpeta):
    E = []
    if not isinstance(G, dict): return ["google_earth.json no es un objeto JSON"]
    if G.get("formato") not in (None, FORMATO): E.append(f"google_earth.json: «formato» es {G.get('formato')!r} y tiene que ser {FORMATO}")
    M = G.get("medidas")
    if not isinstance(M, list): return E + ["google_earth.json: faltan las «medidas»"]
    vistos = set()
    for i, m in enumerate(M):
        donde = f"google_earth.json, medida {i + 1}" + (f" «{m.get('id')}»" if isinstance(m, dict) and m.get("id") else "")
        if not isinstance(m, dict): E.append(f"{donde}: no es un objeto"); continue
        if not m.get("id"): E.append(f"{donde}: no tiene «id» (con él se cita: «google:<id>»)")
        elif m["id"] in vistos: E.append(f"{donde}: el «id» está repetido")
        vistos.add(m.get("id"))
        if "valor" not in m and "metros" not in m: E.append(f"{donde}: no dice cuánto mide («valor» o «metros»)")
        x = m.get("valor", m.get("metros"))
        if x is not None and not _numero(x): E.append(f"{donde}: lo que mide no es un número")
    return E


CAMPOS_FUENTE = ("id", "archivo", "sha256", "url", "fuente", "es_el_edificio", "prueba", "tipo", "vista", "rumbo", "sirve_para", "clasificada_por")
ES_EL_EDIFICIO = ("si", "no", "entorno", "dudoso")
TIPOS_IMAGEN = ("foto", "satelite", "satélite", "plano", "alzado", "dibujo")
SIRVE_PARA = ("planta", "frontal", "lateral")


def _validar_fuentes(F, carpeta):
    E = []
    if not isinstance(F, dict): return ["fuentes.json no es un objeto JSON"]
    if F.get("formato") != FORMATO: E.append(f"fuentes.json: falta «formato»: {FORMATO}" if "formato" not in F else f"fuentes.json: «formato» es {F['formato']!r} y tiene que ser {FORMATO}")
    I = F.get("imagenes")
    if not isinstance(I, list): return E + ["fuentes.json: faltan las «imagenes»"]
    vistos = set()
    for i, im in enumerate(I):
        donde = f"fuentes.json, imagen {i + 1}" + (f" «{im.get('id')}»" if isinstance(im, dict) and im.get("id") else "")
        if not isinstance(im, dict): E.append(f"{donde}: no es un objeto"); continue
        faltan = [c for c in CAMPOS_FUENTE if c not in im]
        if faltan: E.append(f"{donde}: le faltan {', '.join(faltan)}")
        if im.get("id") in vistos: E.append(f"{donde}: el «id» está repetido")
        vistos.add(im.get("id"))
        if "es_el_edificio" in im and im["es_el_edificio"] not in ES_EL_EDIFICIO: E.append(f"{donde}: «es_el_edificio» es {im['es_el_edificio']!r} (si, no, entorno o dudoso)")
        if im.get("es_el_edificio") in ("no", "entorno", "dudoso") and not im.get("prueba"): E.append(f"{donde}: dice «{im['es_el_edificio']}» sin «prueba»")
        if im.get("sha256") is not None and not re.fullmatch(r"[0-9a-f]{64}", str(im["sha256"])): E.append(f"{donde}: «sha256» no es una huella sha256")
        if im.get("tipo") is not None and im["tipo"] not in TIPOS_IMAGEN: E.append(f"{donde}: «tipo» es {im['tipo']!r} ({', '.join(TIPOS_IMAGEN[:1] + TIPOS_IMAGEN[2:])} o satelite)")
        r = im.get("rumbo")
        if r is not None and not (_numero(r) and 0 <= r < 360): E.append(f"{donde}: «rumbo» tiene que ser grados (0 a 360) o null si no se sabe")
        s = im.get("sirve_para")
        if s is not None and not (isinstance(s, list) and all(x in SIRVE_PARA for x in s)): E.append(f"{donde}: «sirve_para» es una lista de planta, frontal o lateral")
        if "clasificada_por" in im and not im["clasificada_por"]: E.append(f"{donde}: «clasificada_por» está vacío")
    return E


def _validar_detalles(D, carpeta):
    if not isinstance(D, dict): return ["detalles.json no es un objeto JSON"]
    E = []
    for k in ("vistas", "trazos"):
        if not isinstance(D.get(k, {}), dict): E.append(f"detalles.json: «{k}» tiene que ser un objeto")
    for n, t in (D.get("trazos") or {}).items():
        if t.get("vista") not in (D.get("vistas") or {}): E.append(f"detalles.json: el trazo «{n}»: su vista «{t.get('vista')}» no está en detalles.json")
    return E


ESQUEMAS = {"tres_vistas.json": validar, "google_earth.json": _validar_google, "fuentes.json": _validar_fuentes, "detalles.json": _validar_detalles}


def validar_archivo(nombre, datos, carpeta):
    """Los errores de un archivo de un edificio frente a su esquema (por su nombre: tres_vistas.json, google_earth.json, fuentes.json,
    detalles.json). Un archivo sin esquema da un error que lo dice."""
    f = ESQUEMAS.get(os.path.basename(str(nombre)))
    if f is None: return [f"no hay esquema para «{nombre}» (los hay para {', '.join(sorted(ESQUEMAS))})"]
    return f(datos, carpeta)


def validar_caso(carpeta):
    """Los errores de todos los archivos con esquema de una carpeta de edificio: {archivo: [errores]} (solo los que tienen alguno)."""
    out = {}
    for nombre in ESQUEMAS:
        d = _lee(carpeta, nombre)
        if d is None: continue
        if nombre == "fuentes.json" and d.get("formato") != FORMATO: continue      # las fuentes en formato 1 las pasará al 2 el agente (specs/A2)
        e = validar_archivo(nombre, d, carpeta)
        if e: out[nombre] = e
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpetas = sys.argv[1:] or sorted(os.path.join("casos", c) for c in os.listdir("casos") if os.path.exists(os.path.join("casos", c, "tres_vistas.json")))
    malos = 0
    for c in carpetas:
        R = validar_caso(c); malos += sum(len(x) for x in R.values())
        print(f"{c}: " + ("cumple el esquema" if not R else "; ".join(f"{k}: {len(v)} errores, por ejemplo {v[0]}" for k, v in R.items())))
    sys.exit(1 if malos else 0)
