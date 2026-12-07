"""El CAMINO: del nombre de un edificio a su archivo 3D comprobado, en ocho etapas (specs/A1_un_solo_camino.md).

Cada etapa dice qué archivos lee («entra») y cuáles escribe («sale»). Ningún archivo lo escriben dos etapas. Las personas solo ponen
tres cosas (ENTRADAS_DE_PERSONAS): el encargo (Pablo), las medidas de Google (Pablo) y las marcas (el lector).

Las rutas son relativas a la carpeta del edificio (casos/<edificio>/). Una ruta que acaba en «/» es una carpeta entera."""

ETAPAS = [
    dict(nombre="buscar", que="El agente busca el edificio: fotos, planos y textos",
         entra=["encargo.json"], sale=["busqueda.json", "imagenes/"]),
    dict(nombre="clasificar", que="De cada imagen: si es el edificio, qué tipo es, desde qué lado y qué piezas se ven",
         entra=["busqueda.json"], sale=["fuentes.json"]),
    dict(nombre="leer", que="El lector marca las fotos (el algoritmo entrenado puede proponerle forjados y filas: proceso/algoritmo.py)",
         entra=["fuentes.json", "marcas.json"], sale=["lectura.json"]),
    dict(nombre="medir", que="Escalas de Google, cámaras y medidas con su margen",
         entra=["lectura.json", "google_earth.json"], sale=["tres_vistas.json"]),
    dict(nombre="construir", que="El volumen, pieza a pieza",
         entra=["tres_vistas.json"], sale=["volumen/"]),
    dict(nombre="comprobar", que="Las comprobaciones del volumen y la puerta",
         entra=["tres_vistas.json", "volumen/"], sale=["comprobaciones.json", "puerta.json"]),
    dict(nombre="examinar", que="Solo si hay respuesta conocida: el volumen contra ella",
         entra=["volumen/"], sale=["examen_resultado.json"]),
    dict(nombre="entregar", que="Archivo 3D, lámina y visor, solo con la puerta en verde para esa misma huella",
         entra=["puerta.json", "volumen/", "tres_vistas.json"], sale=["entrega/"]),
]

ENTRADAS_DE_PERSONAS = {"encargo.json", "google_earth.json", "marcas.json"}


def mapa():
    """Las etapas en una línea de texto, tal como las declara este módulo: es lo que docs/ARQUITECTURA.md copia (specs/A5)."""
    return "**Las etapas, tal como las declara `proceso/camino.py`** (qué escribe cada una): " + " → ".join(
        f"{e['nombre']} ({', '.join('`' + f + '`' for f in e['sale'])})" for e in ETAPAS) + "."


# ---------------------------------------------------------------------------------------------------------------------------------
# Hacer el camino: cada etapa, en orden, con la huella de lo que lee y de lo que escribe (camino.json)
# ---------------------------------------------------------------------------------------------------------------------------------
import hashlib, json, os, shutil, sys

ORDEN = [e["nombre"] for e in ETAPAS]
POR_NOMBRE = {e["nombre"]: e for e in ETAPAS}


def _huella(carpeta, rel):
    """La huella de un archivo o de una carpeta entera (sus archivos, en orden), o None si no está."""
    r = os.path.join(carpeta, rel.rstrip("/"))
    if os.path.isfile(r): return hashlib.sha1(open(r, "rb").read()).hexdigest()[:12]
    if os.path.isdir(r):
        h = hashlib.sha1(); n = 0
        for raiz, dirs, fs in os.walk(r):
            dirs.sort()
            for f in sorted(fs):
                p = os.path.join(raiz, f); h.update(os.path.relpath(p, r).encode()); h.update(open(p, "rb").read()); n += 1
        return h.hexdigest()[:12] if n else None
    return None


def _registro(carpeta):
    r = os.path.join(carpeta, "camino.json"); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else {}


def _quien_escribe(nombre_archivo):
    return next((e["nombre"] for e in ETAPAS if nombre_archivo in e["sale"]), None)


def _imagenes_de_las_fuentes(carpeta):
    r = os.path.join(carpeta, "fuentes.json")
    if not os.path.exists(r): return []
    return [os.path.splitext(os.path.basename(str(im.get("archivo") or im["id"])))[0] for im in json.load(open(r, encoding="utf-8")).get("imagenes", [])
            if im.get("es_el_edificio") == "si" and im.get("tipo", "foto") in ("foto", "satelite", "plano", "alzado", "dibujo")]      # no los textos ni los vídeos


def _faltan_entradas(carpeta, e):
    """Lo que falta para hacer una etapa, dicho como lo que tiene que hacer alguien (nunca «más fotos»)."""
    falta = []
    for f in e["entra"]:
        if _huella(carpeta, f) is not None: continue
        if f == "marcas.json":
            ids = _imagenes_de_las_fuentes(carpeta)
            lista = ", ".join(ids[:6]) + (f" y {len(ids) - 6} más" if len(ids) > 6 else "")
            falta.append(f"el lector tiene que marcar {len(ids)} imagen(es) del edificio ({lista})" if ids else "el lector tiene que marcar las imágenes del edificio")
            falta[-1] += " en marcas.json: de cada una, los píxeles de cada borde, de qué pieza es y qué borde es"
        elif f == "google_earth.json": falta.append("Pablo tiene que dar la medida de Google Earth (google_earth.json)")
        elif f == "encargo.json":
            if _huella(carpeta, "edificio.json") or _huella(carpeta, "fuentes.json"): continue      # el edificio ya está dicho (formato antiguo): no se le vuelve a pedir
            falta.append("Pablo tiene que decir el edificio (encargo.json: nombre y dónde está)")
        else: falta.append(f"falta «{f}», que escribe la etapa «{_quien_escribe(f)}»")
    return falta


EN_PALABRAS = dict(hecha="hecha", al_dia="al día", falta="falta", error="error", no_aplica="no hace falta", sin_empezar="sin hacer")


def _hacer_una(carpeta, nombre, busqueda):
    """Hace una etapa. Devuelve (estado, motivo)."""
    if nombre == "buscar":
        from curador import para_el_metodo as A
        A.buscar(carpeta, busqueda); return "hecha", ""
    if nombre == "clasificar":
        from curador import para_el_metodo as A
        A.clasificar(carpeta); return "hecha", ""
    if nombre == "leer":
        M = json.load(open(os.path.join(carpeta, "marcas.json"), encoding="utf-8")); F = json.load(open(os.path.join(carpeta, "fuentes.json"), encoding="utf-8"))
        del_edificio = {im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si"}
        M = dict(M, imagenes=[im for im in M.get("imagenes", []) if im["id"] in del_edificio])     # solo lo que es el edificio
        json.dump(M, open(os.path.join(carpeta, "lectura.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return "hecha", ""
    if nombre == "medir":
        from . import medir
        L = json.load(open(os.path.join(carpeta, "lectura.json"), encoding="utf-8")); G = json.load(open(os.path.join(carpeta, "google_earth.json"), encoding="utf-8"))
        L["google"] = G.get("medidas", []) or L.get("google", [])
        json.dump(medir.de_marcas(L), open(os.path.join(carpeta, "tres_vistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return "hecha", ""
    if nombre == "construir":
        from . import tres_vistas as tv
        d = os.path.join(carpeta, "volumen"); shutil.rmtree(d, ignore_errors=True); tv.hacer(os.path.join(carpeta, "tres_vistas.json"), d); return "hecha", ""
    if nombre == "comprobar":
        from . import puerta
        P = puerta.pasar(carpeta, examen=False)
        return "hecha", ("" if P["se_puede_ensenar"] else "la puerta está en rojo: " + "; ".join(P["por_que"][:3]))
    if nombre == "examinar":
        from . import examen
        if not examen.hay_respuesta(carpeta): return "no_aplica", "no hay respuesta conocida para este edificio"
        examen.pasar(carpeta); return "hecha", ""
    if nombre == "entregar":
        from .puerta import en_verde
        from . import examen
        ok, por_que = en_verde(carpeta)
        if not ok: return "falta", por_que
        if examen.hay_respuesta(carpeta):                                             # con respuesta conocida, también el examen aprobado
            r = os.path.join(examen.donde(carpeta), "examen_resultado.json")
            if not os.path.exists(r) or not json.load(open(r, encoding="utf-8")).get("aprobado"): return "falta", "el examen no aprueba: no se entrega"
        d = os.path.join(carpeta, "entrega"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for f in ("total.stl", "lamina.png"): shutil.copy(os.path.join(carpeta, "volumen", f), os.path.join(d, f))
        return "hecha", ""
    raise ValueError(nombre)


def hacer(carpeta, busqueda=None, desde=None, hasta=None):
    """Hace el camino de un edificio, de `desde` a `hasta` (por defecto, entero). Cada etapa se hace si cambió lo que lee o falta lo que
    escribe; si no, queda «al_dia». Un archivo que escribió una etapa y alguien ha cambiado después («tocado a mano») para el camino.
    Si falta algo de una persona, para y dice exactamente qué. Devuelve {"etapas": [{nombre, estado, motivo, falta}], "entregado"}."""
    carpeta = str(carpeta); C = _registro(carpeta); salidas_de = {}
    for n, x in C.items():
        for f, h in (x.get("salidas") or {}).items(): salidas_de[f] = (n, h)
    i0 = ORDEN.index(desde) if desde else 0; i1 = ORDEN.index(hasta) if hasta else len(ORDEN) - 1
    etapas, parado, rehecha = [], False, False
    for i, n in enumerate(ORDEN):
        e = POR_NOMBRE[n]; R = dict(nombre=n, estado="sin_empezar", motivo="", falta=[])
        if i < i0 or i > i1 or parado:
            if parado and i0 <= i <= i1: R["motivo"] = "el camino se ha parado antes"
            etapas.append(R); continue
        tocados = [f for f in set(e["entra"]) | set(e["sale"]) if f in salidas_de and _huella(carpeta, f) not in (None, salidas_de[f][1])]
        if tocados:
            R.update(estado="error", motivo=f"«{tocados[0]}» se ha tocado a mano: su huella no es la que dejó la etapa «{salidas_de[tocados[0]][0]}»"); etapas.append(R); parado = True; continue
        falta = _faltan_entradas(carpeta, e) if not (n == "buscar" and busqueda) else []
        if n == "buscar" and not busqueda and _huella(carpeta, "busqueda.json"): falta = []
        if falta:
            R.update(estado="falta", falta=falta, motivo="; ".join(falta)); etapas.append(R); parado = True; continue
        entradas = {f: _huella(carpeta, f) for f in e["entra"] if _huella(carpeta, f)}
        if n == "buscar" and busqueda and os.path.exists(busqueda): entradas[os.path.basename(busqueda)] = hashlib.sha1(open(busqueda, "rb").read()).hexdigest()[:12]
        if n == "buscar" and os.path.exists(os.path.join(carpeta, "peticiones.json")): entradas["peticiones.json"] = _huella(carpeta, "peticiones.json")
        previo = C.get(n) or {}
        if not rehecha and previo.get("entradas") == entradas and all(_huella(carpeta, f) == h for f, h in (previo.get("salidas") or {}).items()) and previo.get("estado") in ("hecha", "no_aplica"):
            R["estado"] = "al_dia" if previo.get("estado") == "hecha" else "no_aplica"; etapas.append(R); continue
        if n == "buscar" and not busqueda: R["estado"] = "al_dia"; etapas.append(R); continue     # sin búsqueda nueva, vale la que hay
        try: estado, motivo = _hacer_una(carpeta, n, busqueda)
        except Exception as ex: estado, motivo = "error", f"{type(ex).__name__}: {ex}"
        R.update(estado=estado, motivo=motivo); rehecha = rehecha or estado == "hecha"
        if estado in ("hecha", "no_aplica"):
            C[n] = dict(estado=estado, entradas=entradas, salidas={f: _huella(carpeta, f) for f in e["sale"] if _huella(carpeta, f)})
            for f, h in C[n]["salidas"].items(): salidas_de[f] = (n, h)
        else: parado = True
        etapas.append(R)
    json.dump(C, open(os.path.join(carpeta, "camino.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    E = {x["nombre"]: x for x in etapas}
    return dict(etapas=etapas, entregado=E["entregar"]["estado"] in ("hecha", "al_dia") and i1 == len(ORDEN) - 1)


def estado(carpeta):
    """¿Dónde estamos? De cada etapa: hecha y al día, si falta algo (y qué), si hay un error (un archivo tocado a mano) o sin empezar.
    No cambia nada."""
    carpeta = str(carpeta); C = _registro(carpeta); out = []
    for e in ETAPAS:
        n = e["nombre"]; x = C.get(n) or {}
        tocado = [f for f, h in (x.get("salidas") or {}).items() if _huella(carpeta, f) != h]
        falta = _faltan_entradas(carpeta, e) if n != "buscar" or not _huella(carpeta, "busqueda.json") else []
        if tocado: out.append(dict(nombre=n, estado="error", motivo=f"«{tocado[0]}» ha cambiado después de que lo escribiera esta etapa"))
        elif x.get("estado") == "no_aplica": out.append(dict(nombre=n, estado="no_aplica", motivo="no hay respuesta conocida"))
        elif x and all(_huella(carpeta, f) == h for f, h in (x.get("entradas") or {}).items()): out.append(dict(nombre=n, estado="al_dia"))
        elif falta: out.append(dict(nombre=n, estado="falta", falta=falta))
        elif x: out.append(dict(nombre=n, estado="sin_empezar", motivo="ha cambiado lo que lee: hay que volver a hacerla"))
        else: out.append(dict(nombre=n, estado="sin_empezar", motivo="no la ha hecho el camino" + (" (sus archivos los escribió otro programa)" if all(_huella(carpeta, f) for f in e["sale"]) else "")))
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args: sys.exit("uso: python -m proceso.camino [--estado] casos/<edificio> [--busqueda RUTA] [--desde ETAPA] [--hasta ETAPA]")
    opc = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    if "--estado" in sys.argv:
        for x in estado(args[0]): print(f"{x['nombre']:<11} {EN_PALABRAS[x['estado']]:<14} {'; '.join(x.get('falta') or []) or x.get('motivo', '')}")
    else:
        R = hacer(args[0], busqueda=opc("--busqueda"), desde=opc("--desde"), hasta=opc("--hasta"))
        for x in R["etapas"]: print(f"{x['nombre']:<11} {EN_PALABRAS[x['estado']]:<14} {x.get('motivo', '')}")
        print("ENTREGADO" if R["entregado"] else "SIN ENTREGAR"); sys.exit(0 if R["entregado"] else 1)
