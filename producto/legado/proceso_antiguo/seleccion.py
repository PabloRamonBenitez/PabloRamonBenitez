"""Qué fuente da cada dato: se calcula, no se elige a ojo. Un solo sitio para todo el sistema (peticiones, encargos, buscador).

De cada fuente se sabe desde dónde mira, y de ahí sale QUÉ EJES enseña y con cuánta finura:
  - un alzado de frente proyecta a lo largo del fondo: da el ancho y el alto, y del fondo no dice nada;
  - una planta o una vista cenital da ancho y fondo, y nada del alto;
  - un alzado lateral o una sección da fondo y alto;
  - una foto en esquina o una aérea oblicua enseña los tres, cada uno peor que una vista que lo mire de frente.
Y de su clase sale la finura esperable: un dibujo acotado da centímetros; uno a escala o una vista de satélite, decímetros; una foto, del
orden del metro, peor cuanto más de canto vea ese eje.

Para un dato (pieza y eje) se queda con las fuentes que enseñan la pieza y ese eje, descarta las que ya dieron justo ese dato, y las
ordena por la finura esperable; a igualdad, la de la época del proyecto y la que enseña más piezas a la vez. De las descartadas dice
por qué, para que quien lo lea no tenga que adivinarlo."""

# cuánto enseña cada tipo de vista de cada eje (0 = nada, 1 = lo mira de frente). `lado` afina las fotos desde el suelo.
ENSENA = {"cenital": dict(X=1.0, Y=1.0, Z=0.0), "aerea_oblicua": dict(X=0.7, Y=0.7, Z=0.6), "maqueta": dict(X=0.6, Y=0.6, Z=0.6), "interior": dict(X=0.0, Y=0.0, Z=0.0),
          "suelo": dict(X=0.6, Y=0.35, Z=1.0), "suelo:frente": dict(X=1.0, Y=0.1, Z=1.0), "suelo:costado": dict(X=0.1, Y=1.0, Z=1.0), "suelo:esquina": dict(X=0.7, Y=0.7, Z=1.0),
          "obra": dict(X=0.4, Y=0.4, Z=0.6), "detalle": dict(X=0.2, Y=0.2, Z=0.2),
          "dibujo": dict(X=0.5, Y=0.5, Z=0.5)}                        # un dibujo que no dice qué ejes enseña (una perspectiva, un croquis): como una foto, no como un plano
FINURA = {"acotado": 0.05, "a_escala": 0.3, "foto": 1.0}            # metros, de orden de magnitud
EJE_DICHO = {"X": "a lo ancho", "Y": "en fondo", "Z": "en alto", "XY": "en planta"}
VISTA_DICHA = {"texto": "texto", "recorrido": "vídeo o serie de fotos alrededor del edificio", "cenital": "vista desde arriba", "aerea_oblicua": "vista aérea en escorzo", "suelo": "foto desde el suelo", "maqueta": "maqueta", "dibujo": "dibujo", "obra": "foto de obra", "detalle": "foto de detalle", "interior": "foto de interior"}


def ensena(im):
    """Cuánto enseña la fuente de cada eje. Un dibujo, los ejes que declara (un alzado: X y Z); una foto, según desde dónde está tomada."""
    if im.get("ejes"): return {e: (1.0 if e in im["ejes"] else 0.0) for e in "XYZ"}
    v = im.get("vista"); return ENSENA.get(f"{v}:{im.get('lado')}", ENSENA.get(v, dict(X=0.3, Y=0.3, Z=0.3)))


def finura(im, eje):
    """Margen esperable, en metros, de lo que esta fuente da en ese eje. None si no lo enseña."""
    s = ensena(im); k = min(s[e] for e in (("X", "Y") if eje == "XY" else (eje,)))
    if k <= 0.05: return None
    clase = "acotado" if im.get("acotado") else "a_escala" if im.get("vista") == "cenital" or im.get("ejes") else "foto"      # solo es «a escala» un dibujo que dice qué ejes enseña
    return FINURA[clase] / k


def nombre_de(im): return ("dibujo acotado" if im.get("acotado") else VISTA_DICHA.get(im.get("vista"), im.get("vista") or "fuente")) + f" «{im['id']}»"


def elegir(fuentes, pieza, eje, variables=(), leido=(), epoca=None):
    """Devuelve (candidatas ordenadas, descartadas con su motivo). Cada candidata: dict(fuente, finura_m, porque)."""
    ve = lambda im: any(pieza in parte.split("|") for parte in im.get("partes", [])); cand, fuera = [], []
    for im in (fuentes or {}).get("imagenes", []):
        if im.get("es_el_edificio") != "si": continue
        if im.get("vista") == "recorrido": fuera.append(dict(fuente=im["id"], motivo="es un vídeo o una serie de fotos seguidas: con él se levanta la forma (proceso/levantar_forma.py), no se mide como una foto")); continue
        if im.get("vista") == "texto": fuera.append(dict(fuente=im["id"], motivo="es un texto: da datos escritos (plantas, fechas), que entran por textos.json; no se mide como una imagen")); continue
        f = finura(im, eje)
        if not ve(im): fuera.append(dict(fuente=im["id"], motivo="no enseña esa pieza")); continue
        if f is None: fuera.append(dict(fuente=im["id"], motivo=f"{nombre_de(im)} no enseña nada {EJE_DICHO[eje]}: mira justo en esa dirección")); continue
        if variables and all((im["id"], pieza, k) in leido for k in variables): fuera.append(dict(fuente=im["id"], motivo="ya ha dado justo ese dato")); continue
        ns = [n for n in im.get("no_sirve", []) if n.get("pieza") == pieza and not n.get("herramienta") and (not n.get("variables") or not variables or set(n["variables"]) & set(variables))]
        if ns: fuera.append(dict(fuente=im["id"], motivo=f"quien la miró dice que no sirve para eso: {ns[0].get('motivo') or 'sin motivo'}")); continue
        propia = bool(epoca) and str(im.get("epoca")) == str(epoca)
        cand.append(dict(fuente=im["id"], im=im, finura_m=round(f, 2), de_la_epoca=propia,
                         porque=f"{nombre_de(im)}: enseña esa pieza {EJE_DICHO[eje]}, con un margen esperable de {'centímetros' if f < 0.15 else 'decímetros' if f < 0.8 else 'un metro o más'}"
                                + (", y es de la época del proyecto" if propia else "")))
    cand.sort(key=lambda c: (c["finura_m"], not c["de_la_epoca"], -len(c["im"].get("partes", []))))
    return cand, fuera


def ya_lo_da(estado, pieza):
    """Qué se sabe ya de dónde está una pieza y gracias a qué fuente, en palabras: «a lo ancho y en alto: alzado principal»."""
    por = {}
    for v in estado["variables"]:
        if v["pieza"] == pieza and v["variable"] in ("x", "y", "z") and v["estado"] in ("acotada", "cerrada"):
            fu = ", ".join(sorted(f for f in v.get("fuentes", []) if f)) or "convenio"; por.setdefault(fu, []).append(EJE_DICHO[v["eje"]])
    return [f"{' y '.join(ejes)}: {fu.replace('_', ' ')}" for fu, ejes in por.items()]


# ---------- clasificar fuentes: encargo para quien mira la imagen, y recogida de la respuesta ----------
VISTAS = ("cenital", "aerea_oblicua", "suelo", "interior", "maqueta", "dibujo", "obra", "detalle", "recorrido", "texto"); LADOS = ("frente", "esquina", "costado", "detras")


def _objetos():
    from expediente.escala import OBJETOS
    return list(OBJETOS)


def pendiente(im):
    """¿Falta clasificar esta fuente? Si lo que se sabe de ella es una deducción sin revisar, o si es una imagen del edificio que no dice
    qué piezas enseña. Un texto o un vídeo no se miden como una imagen: no tienen que decir qué piezas enseñan."""
    if str(im.get("clasificada", "")).startswith("historia"): return False      # un registro de un trabajo anterior ya hecho: no se vuelve a revisar
    return "sin revisar" in str(im.get("clasificada", "")) or (im.get("es_el_edificio") == "si" and not im.get("partes") and im.get("vista") not in ("texto", "recorrido"))


def encargo_de_clasificar(tablero, estado, fuentes):
    """Lo que hay que preguntar de cada fuente sin clasificar, igual para cualquier edificio: si es el edificio, qué tipo de vista es, desde
    qué lado, y cuáles de las piezas se ven. Las piezas van descritas por su nombre y por dónde están (de abajo arriba), que es lo único
    que quien mira necesita saber. Devuelve dict(piezas, preguntas, fuentes pendientes)."""
    V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}; alto = lambda p: (V.get((p, "z"), {}).get("min") if V.get((p, "z"), {}).get("min") is not None else 1e9)
    piezas = sorted([p for p in tablero["piezas"] if not p.get("solo")], key=lambda p: alto(p["id"]))
    desc = [dict(id=p["id"], nombre=p.get("nombre", p["id"]), forma=p.get("forma"), desde_m=V.get((p["id"], "z"), {}).get("min"), hasta_m=V.get((p["id"], "zt"), {}).get("max")) for p in piezas]
    pend = [im["id"] for im in (fuentes or {}).get("imagenes", []) if pendiente(im)]
    return dict(piezas=desc, pendientes=pend, preguntas=dict(es_el_edificio=["si", "no", "entorno", "dudoso"], vista=list(VISTAS), lado=list(LADOS) + [None], partes="lista de ids de las piezas que se ven, aunque sea en parte",
                                                          misma_que="si es la misma imagen que otra fuente de la lista (con otro nombre), el id de esa otra; si no, nada",
                                                          objetos="objetos de tamaño conocido que se ven junto al edificio (personas, coches, furgonetas, puertas…): " + ", ".join(_objetos())))


def aplicar_clasificacion(fuentes, respuestas, quien):
    """Mete en la lista de fuentes lo que ha contestado quien miró las imágenes. Solo acepta valores del vocabulario y piezas que existen;
    lo demás lo rechaza y lo dice. Si la fuente ya decía qué piezas enseña (porque se midieron en ella) y la respuesta no las incluye,
    se anota como discrepancia y se conservan las dos. Devuelve (aceptadas, rechazadas con motivo, discrepancias)."""
    por = {im["id"]: im for im in fuentes["imagenes"]}; piezas = set(fuentes.get("partes", [])); ok, mal, dis = 0, [], []
    for r in respuestas:
        im = por.get(r.get("id")) or next((x for k, x in por.items() if k.lower() == str(r.get("id")).lower()), None)       # el nombre del archivo puede venir en otras mayúsculas
        if not im: mal.append(dict(id=r.get("id"), motivo="no es una fuente del proyecto")); continue
        if r.get("vista") not in VISTAS or r.get("es_el_edificio") not in ("si", "no", "entorno", "dudoso") or r.get("lado") not in LADOS + (None,): mal.append(dict(id=r["id"], motivo="respuesta fuera del vocabulario")); continue
        existe = lambda p: all(a in piezas for a in str(p).split("|"))     # «a|b»: una de las dos, sin saber cuál
        nuevas = [p for p in r.get("partes", []) if existe(p)]; raras = [p for p in r.get("partes", []) if not existe(p)]
        if raras: mal.append(dict(id=r["id"], motivo="nombra piezas que no existen: " + ", ".join(raras))); continue
        vistas = {a for n in nuevas for a in str(n).split("|")}; cubre = lambda p: any(a in vistas for a in str(p).split("|"))
        faltan = [p for p in im.get("partes", []) if not cubre(p)]
        if faltan: dis.append(dict(id=r["id"], texto=f"en ella se midieron {', '.join(faltan)} y quien la ha mirado no las ve"))
        if r.get("misma_que") and (r["misma_que"] not in por or r["misma_que"] == im["id"]): mal.append(dict(id=r["id"], motivo=f"dice que es la misma que «{r['misma_que']}», que no es otra fuente del proyecto")); continue
        im.update(es_el_edificio=r["es_el_edificio"], vista=r["vista"], partes=sorted(set(nuevas) | {p for p in im.get("partes", []) if not cubre(p) or p in nuevas}), clasificada=f"por {quien}"); ok += 1
        if r.get("lado"): im["lado"] = r["lado"]
        if r.get("misma_que"): im["misma_que"] = r["misma_que"]          # la misma imagen con dos nombres: para el buscaminas, una sola fuente
        if r.get("objetos"): im["objetos"] = sorted({o for o in r["objetos"] if o in _objetos()})      # personas, coches…: dan escala
    return ok, mal, dis
