"""Un proyecto de fotos: del sitio y el nombre de un edificio a una carpeta con sus mejores fotos (lo que pidió Pablo el 07/12).

  1. El usuario escribe el sitio y el nombre.
  2. El agente busca en internet (fuentes gratuitas; búsquedas de pago solo con clave y si se piden), descarta lo que no es el edificio
     y propone las mejores, repartidas por lados (curador.pipeline.curar).
  3. El usuario sube a mano sus fotos.
  4. De cada foto se ve lo que propone el agente y por qué; el usuario acepta o quita.
  5. Se hace la carpeta: las fotos aceptadas y fuentes.json (formato 2: de dónde sale cada una, quién la propuso y quién la aceptó),
     que es lo que lee la etapa siguiente del camino.

Las fotos son de terceros: el proyecto vive en una carpeta FUERA del repositorio (por defecto ~/edificios/<nombre>). Nada aquí depende
de un edificio concreto. Estado del proyecto: <carpeta>/proyecto.json."""
import datetime, hashlib, json, os, re, shutil, threading, unicodedata

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")


def _slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:60] or "proyecto"


def _ahora(): return datetime.datetime.now().isoformat(timespec="seconds")


def carpeta_por_defecto(nombre):
    return os.path.join(os.path.expanduser("~"), "edificios", _slug(nombre))


def _fuera_del_repositorio(carpeta):
    c = os.path.realpath(carpeta)
    if c == REPO or c.startswith(REPO + os.sep): raise ValueError("el proyecto lleva fotos de terceros: tiene que estar fuera del repositorio, que es público")
    return c


def _ruta(carpeta): return os.path.join(carpeta, "proyecto.json")


def leer(carpeta):
    return json.load(open(_ruta(carpeta), encoding="utf-8"))


def _guardar(carpeta, P):
    tmp = _ruta(carpeta) + ".tmp"; json.dump(P, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, _ruta(carpeta))


def crear(nombre, sitio, carpeta=None):
    """Crea (o abre) el proyecto de un edificio. Devuelve su carpeta."""
    if not nombre.strip() or not sitio.strip(): raise ValueError("hace falta el nombre del edificio y el sitio (ciudad o dirección)")
    carpeta = _fuera_del_repositorio(carpeta or carpeta_por_defecto(nombre)); os.makedirs(os.path.join(carpeta, "mias"), exist_ok=True)
    if not os.path.exists(_ruta(carpeta)):
        _guardar(carpeta, dict(formato=1, nombre=nombre.strip(), sitio=sitio.strip(), creado=_ahora(), busqueda=dict(estado="sin_empezar", registro=[]), fotos=[]))
    return carpeta


# ---------- 2. lo que trae y propone el agente ----------
def _de_candidata(c):
    """Una candidata del agente → una foto del proyecto, con lo que propone y por qué."""
    d = c if isinstance(c, dict) else c.as_dict()
    if d.get("rejected"): propone, por = "quitar", d["rejected"]
    elif d.get("selected"): propone, por = "aceptar", "es el edificio y cubre un lado que hace falta" + (f" (desde {round(d['azimuth_deg'])}°)" if d.get("azimuth_deg") is not None else "")
    elif d.get("auxiliary"): propone, por = "quitar", "sirve de referencia (plano, dibujo), no como foto"
    else: propone, por = "quitar", "es del edificio, pero otras cubren mejor ese lado"
    return dict(id=d["id"], origen="agente", fuente=d.get("source"), url=d.get("source_url") or d.get("image_url"), archivo=d.get("local_path"),
                titulo=d.get("title"), autor=d.get("author"), licencia=d.get("license"), ano=d.get("year"),
                rumbo=d.get("azimuth_deg"), vista={"street": "calle", "elevated_oblique": "aerea", "top_down": "cenital"}.get(d.get("elevation_band")),
                propone=propone, por_que=por, decision=None)


def incorporar_busqueda(carpeta, candidatas):
    """Mete en el proyecto lo que encontró el agente (sin tocar las decisiones ya tomadas ni las fotos subidas)."""
    P = leer(carpeta); antes = {f["id"]: f for f in P["fotos"]}
    nuevas = [_de_candidata(c) for c in candidatas]
    nuevas = [f for f in nuevas if f["archivo"] and os.path.exists(f["archivo"])]          # solo lo que se puede ver
    for f in nuevas:
        if f["id"] in antes: f["decision"] = antes[f["id"]].get("decision")
    P["fotos"] = [f for f in P["fotos"] if f["origen"] == "usuario"] + nuevas; _guardar(carpeta, P); return P


def buscar(carpeta, objetivo=(30, 50), max_iter=2, curar=None):
    """El agente busca, filtra, verifica y propone (puede tardar minutos). `curar` se puede cambiar en las pruebas."""
    P = leer(carpeta); P["busqueda"] = dict(estado="buscando", empezada=_ahora(), registro=[]); _guardar(carpeta, P)
    try:
        if curar is None:
            from .pipeline import curar
        b, cands, elegidos, cob = curar(P["nombre"], P["sitio"], os.path.join(carpeta, "agente"), max_iter=max_iter, objetivo=objetivo)
        incorporar_busqueda(carpeta, cands); P = leer(carpeta)
        P["busqueda"].update(estado="hecha", acabada=_ahora(), encontradas=len(cands), propuestas=sum(f["propone"] == "aceptar" for f in P["fotos"] if f["origen"] == "agente"),
                             pago=dict((cob or {}).get("busquedas_de_pago") or {}).get("usadas", 0))
    except Exception as e:
        import traceback
        P = leer(carpeta); P["busqueda"].update(estado="error", acabada=_ahora(), error=f"{type(e).__name__}: {e}".strip(), traza=traceback.format_exc()[-2000:])
        _guardar(carpeta, P)
        rescatadas = lo_que_se_bajo(carpeta)                                         # que un fallo del agente no tire lo que ya bajó
        if rescatadas:
            incorporar_busqueda(carpeta, rescatadas); P = leer(carpeta)
            P["busqueda"]["rescatadas"] = sum(f["origen"] == "agente" for f in P["fotos"])
    _guardar(carpeta, P); return P


def lo_que_se_bajo(carpeta):
    """Si el agente se corta, las candidatas que ya bajó (su estado guardado y sus imágenes), marcadas como sin verificar."""
    r = os.path.join(carpeta, "agente", "estado.json"); t = os.path.join(carpeta, "agente", "_trabajo")
    if not os.path.exists(r): return []
    out = []
    for c in json.load(open(r, encoding="utf-8")).get("candidates", []):
        lp = c.get("local_path") or os.path.join(t, c["id"] + ".jpg")
        if os.path.exists(lp):
            out.append(dict(c, local_path=lp, selected=False, rejected=c.get("rejected") or "sin verificar: la búsqueda del agente se cortó antes de comprobarla"))
    return out


def buscar_en_segundo_plano(carpeta, **k):
    h = threading.Thread(target=buscar, args=(carpeta,), kwargs=k, daemon=True); h.start(); return h


def registro_de_la_busqueda(carpeta, ultimas=12):
    r = os.path.join(carpeta, "agente", "registro.txt")
    return open(r, encoding="utf-8", errors="replace").read().splitlines()[-ultimas:] if os.path.exists(r) else []


# ---------- 3. las fotos del usuario ----------
def subir(carpeta, nombre_archivo, datos):
    """Guarda una foto subida por el usuario. Las suyas entran propuestas para aceptar: las ha elegido él."""
    base = os.path.basename(nombre_archivo or "foto.jpg"); ext = os.path.splitext(base)[1].lower()
    if ext not in EXT: raise ValueError(f"«{base}» no es una imagen ({', '.join(EXT)})")
    h = hashlib.sha256(datos).hexdigest(); ruta = os.path.join(carpeta, "mias", h[:12] + ext)
    open(ruta, "wb").write(datos)
    P = leer(carpeta)
    if not any(f["id"] == "mia_" + h[:12] for f in P["fotos"]):
        P["fotos"].insert(0, dict(id="mia_" + h[:12], origen="usuario", fuente="subida por el usuario", url=None, archivo=ruta, titulo=base, autor=None,
                                  licencia=None, ano=None, rumbo=None, vista=None, propone="aceptar", por_que="la has subido tú", decision=None))
    _guardar(carpeta, P); return P


# ---------- 4. aceptar o quitar ----------
def decidir(carpeta, ident, decision):
    if decision not in ("aceptar", "quitar", None): raise ValueError("la decisión es «aceptar», «quitar» o ninguna")
    P = leer(carpeta)
    for f in P["fotos"]:
        if f["id"] == ident: f["decision"] = decision; _guardar(carpeta, P); return P
    raise KeyError(f"no hay ninguna foto «{ident}» en el proyecto")


def aceptar_lo_propuesto(carpeta):
    """Acepta lo que propone el agente en las fotos que el usuario aún no ha decidido."""
    P = leer(carpeta)
    for f in P["fotos"]:
        if f["decision"] is None: f["decision"] = f["propone"]
    _guardar(carpeta, P); return P


def queda(f): return (f["decision"] or f["propone"]) == "aceptar" if f["decision"] is None else f["decision"] == "aceptar"


# ---------- 5. la carpeta con las mejores ----------
def hacer_carpeta(carpeta):
    """Copia las fotos aceptadas a <carpeta>/mejores/ y escribe fuentes.json (formato 2). Solo cuentan las que el usuario ha decidido:
    lo que el agente propone y nadie ha mirado no entra. Devuelve fuentes.json."""
    P = leer(carpeta); dest = os.path.join(carpeta, "mejores")
    if os.path.isdir(dest): shutil.rmtree(dest)
    os.makedirs(dest); imagenes = []
    elegidas = [f for f in P["fotos"] if f["decision"] == "aceptar"]
    if not elegidas: raise ValueError("no hay ninguna foto aceptada: acepta las que quieras (o acepta lo que propone el agente) antes de hacer la carpeta")
    for i, f in enumerate(elegidas, 1):
        ext = os.path.splitext(f["archivo"])[1].lower() or ".jpg"; nombre = f"{i:03d}_{f['id']}{ext}"; shutil.copy(f["archivo"], os.path.join(dest, nombre))
        datos = open(os.path.join(dest, nombre), "rb").read()
        imagenes.append(dict(id=f["id"], archivo=nombre, sha256=hashlib.sha256(datos).hexdigest(), url=f.get("url"), fuente=f.get("fuente"), autor=f.get("autor"),
                             licencia=f.get("licencia"), ano=f.get("ano"), es_el_edificio="si", prueba=("subida por el usuario" if f["origen"] == "usuario" else f["por_que"]),
                             tipo="foto", vista=f.get("vista"), rumbo=f.get("rumbo"), sirve_para=(["planta"] if f.get("vista") == "cenital" else ["frontal", "lateral"]),
                             clasificada_por="usuario" if f["origen"] == "usuario" else "agente, aceptada por el usuario",
                             propuso=f["origen"] if f["origen"] == "usuario" else ("agente" if f["propone"] == "aceptar" else "nadie"), acepto="usuario"))
    F = dict(formato=2, edificio=P["nombre"], sitio=P["sitio"], hecha=_ahora(), imagenes=imagenes)
    json.dump(F, open(os.path.join(dest, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    P["carpeta_hecha"] = dict(cuando=_ahora(), fotos=len(imagenes)); _guardar(carpeta, P); return F


def resumen(P):
    ag = [f for f in P["fotos"] if f["origen"] == "agente"]; mias = [f for f in P["fotos"] if f["origen"] == "usuario"]
    return dict(encontradas=len(ag), propuestas=sum(f["propone"] == "aceptar" for f in ag), subidas=len(mias),
                aceptadas=sum(f["decision"] == "aceptar" for f in P["fotos"]), quitadas=sum(f["decision"] == "quitar" for f in P["fotos"]),
                sin_decidir=sum(f["decision"] is None for f in P["fotos"]))
