"""El cerebro del buscaminas: para cada dato que falta, la siguiente jugada. Un solo sitio; de aquí salen la pasada (proceso/proyecto.py,
`--que-toca`), las peticiones al buscador (proceso/jugadas.py, `jugadas.json`) y los encargos al agente (`encargos.json`).

El ciclo entero, sin vídeo (docs/historico/ESTADO_Y_ROADMAP.md, sección 2c):
  fuentes → lectores (lo que se lee o se señala en ellas) → TABLERO (cruza rangos, propaga por reglas, marca contradicciones, dice qué
  falta: `Tablero.jugadas`) → AQUÍ: la siguiente jugada de cada hueco → encargo al agente o petición al buscador → respuesta en el archivo
  del proyecto que la lee → otra vuelta del comando del proyecto → diario de lo que cambió.

Para cada hueco (una pieza, un eje y su estado: no se sabe, solo supuesto, solo de otra época, o una sola fuente):
  1. Si espera a su marco (de lo grande a lo pequeño), todavía no toca.
  2. Las fuentes que enseñan esa pieza y ese eje, de la más fina a la más gruesa (proceso/seleccion.py), sin las que ya dieron justo eso.
  3. Con la mejor fuente que tenga herramienta:
       dibujo acotado o a escala → leer el plano · vista desde arriba → medir con su escala ·
       foto → abatir una cara conocida en cuyo plano está la pieza · medir la pieza en esquina (si se sabe una de sus medidas) ·
              medir por su contorno, si es redonda, tomando otra redonda de radio conocido · situarla respecto a una caja conocida ·
              y, como último recurso, abatir una cara en cuyo plano NO se sabe si está (lo medido saldrá como supuesto).
  4. Si hay fuentes pero ninguna herramienta sirve, se para y dice por qué. Si no hay ninguna fuente, se pide buscarla.
Y tres reglas para no pedir lo que no hace falta:
  · una pieza que está en una cara de otra (una puerta en una fachada) no pide su posición en el eje que atraviesa esa cara: es la de
    la cara; lo que entra o sale de ella es un detalle de más adelante;
  · lo que sale de otra variable de la misma pieza (el ancho de una pieza redonda sale de su radio) no se pide por separado;
  · la segunda fuente que cierra un dato tiene que ser independiente: no vale volver a leer una fuente que ya lo da, ni una de otra
    época si ya se sabe que entre las dos épocas ese dato cambió;
  · de una pieza girada respecto a los ejes del tablero (que no gira piezas) no se pide su ancho ni su fondo en esos ejes, que no son
    los suyos: se sitúa por su centro y se mide por sus medidas propias (largo, mitad del ancho)."""
from .tablero import NOMBRE, DEFINE

VISTAS = {"X": dict(vistas=["cenital", "aerea_oblicua", "suelo", "maqueta", "dibujo"], lado="de frente", bandas=["top_down", "elevated_oblique", "street"]),
          "Y": dict(vistas=["cenital", "aerea_oblicua", "suelo", "maqueta", "dibujo"], lado="de costado", bandas=["top_down", "elevated_oblique", "street"]),
          "XY": dict(vistas=["cenital", "aerea_oblicua", "maqueta"], lado="desde arriba", bandas=["top_down", "elevated_oblique"]),
          "Z": dict(vistas=["suelo", "aerea_oblicua", "maqueta", "dibujo"], lado="de frente o de costado", bandas=["street", "elevated_oblique"])}
CARA_DICHA = {"frente": "la fachada de frente", "lado": "el costado", "cubierta": "la cubierta"}
PALABRAS = {"top_down": {"es": ["vista aérea", "satélite", "cubierta"], "en": ["aerial view", "satellite", "rooftop"], "uk": ["аерофото", "з висоти", "дах"], "ru": ["аэрофото", "с высоты", "крыша"]},
            "elevated_oblique": {"es": ["dron", "vista aérea"], "en": ["drone", "aerial"], "uk": ["з дрона", "з висоти"], "ru": ["с дрона", "с высоты"]},
            "street": {"es": ["fachada", "lateral", "trasera"], "en": ["facade", "side view", "rear view"], "uk": ["фасад", "вид збоку", "вид ззаду"], "ru": ["фасад", "вид сбоку", "вид сзади"]}}
ENCUADRE = {1: "con el edificio entero, de lejos o desde arriba", 2: "con el edificio entero, de lejos o desde arriba", 3: "con la fachada entera", 4: "de la fachada, de cerca", 5: "de detalle, muy de cerca"}
PALABRAS_NIVEL = {4: {"es": ["ventanas"], "en": ["windows"]}, 5: {"es": ["detalle carpintería"], "en": ["window detail"]}}
FOTOS = ("suelo", "aerea_oblicua", "maqueta", "obra")
LADO_PARA = {"frente": (None, "frente", "esquina"), "lado": (None, "costado", "esquina"), "cubierta": (None, "frente", "esquina", "costado", "detras")}
EJE_DE = {"x": "X", "W": "X", "xc": "X", "y": "Y", "D": "Y", "yc": "Y", "z": "Z", "H": "Z", "zt": "Z"}
REDONDAS = ("cilindro", "revolucion")
CARAS_VARS = {"frente": ("x", "W", "z", "zt"), "lado": ("y", "D", "z", "zt"), "cubierta": ("x", "W", "y", "D")}      # las esquinas de cada cara
TAMANOS = ("H", "W", "D", "largo", "semiancho", "radio")                # lo que se puede medir con un objeto de tamaño conocido al lado (no posiciones)
DICHO_OBJETO = {"persona_adulta": "una persona", "turismo_largo": "un coche", "turismo_alto": "un coche", "turismo_rueda": "un coche", "furgoneta_alto": "una furgoneta",
                "furgoneta_techo_alto": "una furgoneta de techo alto", "autobus_largo": "un autobús", "microbus_largo": "un microbús", "puerta_paso": "una puerta",
                "escalon_contrahuella": "un escalón", "escalon_huella": "un escalón", "bordillo": "un bordillo", "barandilla": "una barandilla"}
def objetos_dichos(objetos): return " y ".join(dict.fromkeys(DICHO_OBJETO.get(o, o.replace("_", " ")) for o in objetos))
CAJAS = (None, "prisma", "caja")
ATRAVIESA = {"frente": "Y", "lado": "X"}                              # el eje que atraviesa cada cara (la cubierta, el Z, sí se pide: lo que hay encima tiene alto)
NO_SE_PIDE = ("espera", "en_su_cara", "sale_de", "girada")          # decisiones que no son una petición


class Contexto:
    """Lo que hace falta saber del proyecto para decidir, calculado una vez."""
    def __init__(self, tablero, estado, fuentes, nombres=(), idiomas=("es", "en")):
        from .jugadas import caras_listas
        self.T, self.E, self.F = tablero, estado, fuentes or {}; self.nombres, self.idiomas = list(nombres), idiomas
        self.V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}
        self.piezas = {p["id"]: p for p in tablero["piezas"] if not p.get("solo")}; self.nombre = {p["id"]: p.get("nombre", p["id"]) for p in tablero["piezas"]}
        self.girada = {p["id"]: p["girada"] for p in tablero["piezas"] if p.get("girada")}
        self.formas = {p["id"]: p.get("forma") for p in tablero["piezas"]}; self.en_cara = {p["id"]: (p.get("dentro_de"), p.get("cara")) for p in tablero["piezas"] if p.get("dentro_de")}
        self.caras = caras_listas(estado, tablero["piezas"]); self.epoca = estado.get("epoca_del_proyecto")
        self.genera = {}                                                # pieza → {variable que genera: variables que salen de ella}
        for p in tablero["piezas"]:
            vs = p.get("variables") or {}
            for g, spec in vs.items():
                hijas = set((spec.get("define") or DEFINE.get(g, {})).keys())
                if hijas: self.genera.setdefault(p["id"], {})[g] = hijas
        self.alias = {}                                                 # la misma imagen con dos nombres (misma_que): para todo esto, una sola fuente
        for im in self.F.get("imagenes", []):
            if im.get("misma_que"): self.alias.setdefault(im["id"], set()).add(im["misma_que"]); self.alias.setdefault(im["misma_que"], set()).add(im["id"])
        self.leido = set()
        for m in tablero.get("medidas", []):                            # leer el radio en una fuente es leer también su ancho y su fondo, y al revés
            for f in {m.get("fuente")} | self.alias.get(m.get("fuente"), set()):
                i, k = m["pieza"], m["variable"]; self.leido.add((f, i, k))
                for g, hijas in self.genera.get(i, {}).items():
                    if k == g: self.leido |= {(f, i, h) for h in hijas}
                    elif k in hijas: self.leido.add((f, i, g))
        self.cambio = {(x["pieza"], x["variable"]) for x in estado.get("cambios_entre_epocas", [])}
        for (q, k) in list(self.cambio):                                # en una pieza redonda, ancho, fondo y radio son la misma medida: si cambió una, cambiaron todas
            if self.formas.get(q) in REDONDAS and k in ("W", "D", "radio"): self.cambio |= {(q, "W"), (q, "D"), (q, "radio")}
        self.rechazo = {(f, q, r.get("herramienta")): r.get("motivo") for r in tablero.get("rechazadas", []) for q in r.get("piezas", [])
                        for f in {r.get("fuente")} | self.alias.get(r.get("fuente"), set())}      # respuestas que el algoritmo rechazó (también con el otro nombre de la imagen)
        self.no_sirve = {(a, n.get("pieza")) for im in self.F.get("imagenes", []) for n in im.get("no_sirve", []) if not n.get("herramienta") for a in {im["id"]} | self.alias.get(im["id"], set())}
        for im in self.F.get("imagenes", []):                           # «no se puede» con una herramienta concreta: esa no, otra quizá sí
            for n in im.get("no_sirve", []):
                if n.get("herramienta"): self.rechazo.update({(a, n.get("pieza"), n["herramienta"]): "según quien la miró, " + str(n.get("motivo")) for a in {im["id"]} | self.alias.get(im["id"], set())})
        self.huecos = {(j["pieza"], k) for j in estado.get("jugadas", []) if j.get("pieza") and j.get("variables") for k in j["variables"]}
        self.refs = [i for i, p in self.piezas.items() if p.get("forma") in ("prisma", "caja") and all(self.ok(i, k) for k in ("x", "W", "y", "z", "zt"))]
        self.hay_video = any(im.get("vista") == "recorrido" and im.get("es_el_edificio") == "si" for im in self.F.get("imagenes", []))
        # piezas que ya tienen medidas de Google Earth dadas por quien usa el sistema: a esas no se le pide otra medida de Google (C03), y
        # habiendo medidas de Google la escala no se saca de personas ni de coches (C12)
        self.con_google = {m["pieza"] for m in tablero.get("medidas", []) if m.get("fuente") == "google_earth" or m.get("mecanismo") == "google_earth"}
        self.hay_google = bool(self.con_google)

    def ok(self, p, k): return self.V.get((p, k), {}).get("estado") in ("acotada", "cerrada")
    def ya_lo_dan(self, p, ks):
        """Las fuentes que ya sostienen esas variables de la pieza (o la variable de la que salen): volver a leerlas no es independiente."""
        gs = {g for g, hijas in self.genera.get(p, {}).items() if set(ks) & hijas}
        dan = {f for k in set(ks) | gs for f in (self.V.get((p, k)) or {}).get("fuentes", []) if f}
        return dan | {a for f in dan for a in self.alias.get(f, set())}
    def de_otra_epoca(self, im): return bool(self.epoca) and im.get("epoca") not in (None, "") and str(im.get("epoca")) != str(self.epoca)
    @staticmethod
    def ve(im, pieza): return any(pieza in parte.split("|") for parte in im.get("partes", []))
    def propia(self, im): return bool(self.epoca) and str(im.get("epoca")) == str(self.epoca)


def _abatir(c, i, eje, im):
    """Las caras conocidas de otras piezas sobre las que se puede abatir, en esta foto, para medir el eje `eje` de la pieza i.
    Devuelve (las que valen: [(firme, cara, en el plano)], las descartadas porque i NO está en su plano)."""
    from proceso.abatir import mismo_plano, CARAS
    valen, fuera = [], []
    for k in c.caras:
        eh, ev, _ = CARAS[k["cara"]]
        if k["pieza"] == i or eje not in (eh, ev) + (("XY",) if k["cara"] == "cubierta" else ()): continue
        r, _ = mismo_plano(c.E["variables"], k["pieza"], k["cara"], i, c.formas, c.en_cara)
        if r == "no": fuera.append(k); continue
        vista_ok = im.get("vista") == "aerea_oblicua" if k["cara"] == "cubierta" else im.get("vista") in ("suelo", "aerea_oblicua")
        if vista_ok and c.ve(im, k["pieza"]) and im.get("lado") in LADO_PARA[k["cara"]]: valen.append((r == "si", k, r))
    valen.sort(key=lambda x: (not x[0], not x[1]["firme"])); return valen, fuera


def _herramienta(c, hueco, im, firme_solo):
    """La herramienta que sirve para este hueco con esta fuente, o None. firme_solo: si no se acepta abatir sin saber si la pieza está
    en el plano (eso va en una segunda pasada, como último recurso). Si el hueco ya tiene una fuente y lo que falta es la segunda, una
    herramienta que se apoya en otra pieza (abatir sobre su cara, situar respecto a ella, medir tomándola de referencia) solo vale si
    lo que se sabe de esa pieza no sale de la misma fuente: si no, lo medido no sería independiente."""
    for h in _herramientas(c, hueco, im, firme_solo):
        if not _independiente(c, hueco, h) or (im["id"], hueco["pieza"], h["herramienta"]) in c.rechazo: continue
        return h
    return None


def _independiente(c, hueco, h):
    """¿Lo que mediría la herramienta h sería independiente de lo que ya se sabe de ese hueco? Solo importa cuando ya hay una fuente."""
    if hueco["estado"] not in ("acotada", "otra_epoca"): return True
    if h["herramienta"] == "leer_alzado":                               # el lector toma la escala solo de las fuentes que no dan ya el dato (proceso/alzado.py)
        return bool(c.ya_lo_dan(hueco["pieza"], [h.get("escala_de")]) - c.ya_lo_dan(hueco["pieza"], hueco["falta"]))
    if h["herramienta"] == "leer_cajas": de, usa = hueco["pieza"], (h.get("escala_de"),)               # toma la escala de una medida de la propia pieza
    else: de, usa = h.get("referencia"), {"abatir": CARAS_VARS.get(h.get("cara"), ()), "situar": ("x", "W", "y", "D", "z", "zt"), "medir_anillos": ("radio", "z", "zt")}.get(h["herramienta"], ())
    return not (de and usa and c.ya_lo_dan(de, [k for k in usa if k]) & c.ya_lo_dan(hueco["pieza"], hueco["falta"]))


def _herramientas(c, hueco, im, firme_solo):
    """Las herramientas que podrían servir con esta fuente, en orden de preferencia."""
    i, eje, vs = hueco["pieza"], hueco["eje"], hueco["falta"]; p = c.piezas.get(i, {}); nom = c.nombre[i]
    if im.get("acotado"): yield dict(herramienta="leer_plano", como="leyendo sus cotas y midiendo a escala sobre el dibujo", frase="Es un dibujo acotado: se lee directamente, con sus cotas y su escala.")
    elif im.get("ejes"): yield dict(herramienta="leer_plano", como="midiendo a escala sobre el dibujo", frase="Es un dibujo a escala: se mide sobre él.")
    if im.get("vista") == "cenital": yield dict(herramienta="vista_arriba", como="midiendo sobre ella con su escala", frase="Se puede medir sobre ella con su escala.")
    if im.get("vista") not in FOTOS: return
    valen, _ = _abatir(c, i, eje, im)
    for _, k, r in [v for v in valen if v[0]]:
        como = f"abatiendo {CARA_DICHA[k['cara']]} de {c.nombre[k['pieza']]}, que ya se conoce, y señalando en la foto los bordes de {nom}"
        yield dict(herramienta="abatir", referencia=k["pieza"], cara=k["cara"], en_el_plano=r, como=como, frase="Se puede sacar " + como + ".")
    en_una_cara = (c.en_cara.get(i) or (None, None))[1] in ("frente", "lado")                       # lo que está en una fachada no tiene esquina
    if p.get("forma") in ("prisma", "caja") and not en_una_cara and eje in ("Y", "Z") and im.get("vista") in ("suelo", "aerea_oblicua") and c.ok(i, "W") and set(vs) & {"D", "H"}:
        como = "señalando en la foto sus dos caras en esquina (ya se sabe su ancho, que da la escala)"            # de una caja en esquina salen su fondo y su alto, con la escala de su ancho
        yield dict(herramienta="leer_cajas", escala_de="W", como=como, frase="Se puede sacar " + como + ".")
    if im.get("vista") in ("suelo", "aerea_oblicua", "obra") and im.get("lado") in ("frente", "detras", "costado") and not en_una_cara:
        mide = {"H", "razon_trasera"} | ({"zt"} if c.ok(i, "z") else set())        # lo que da un alzado: alturas desde el pie (y con un lateral, cuánto baja hacia atrás)
        girada = i in c.girada; vars_ = (p.get("variables") or {})
        orden = ("largo", "D", "radio") if im.get("lado") == "costado" else ("semiancho", "W", "radio")
        escala = next((k for k in orden if c.ok(i, k) and not (girada and k in ("W", "D")) and (k in ("W", "D") or k in vars_)), None)
        if set(vs) & mide and escala:
            dicho = "su diámetro" if escala == "radio" or (escala == "W" and p.get("forma") in REDONDAS) else {"semiancho": "su ancho de lado a lado"}.get(escala, NOMBRE.get(escala, escala))
            como = f"leyendo la foto como un alzado: señalar sus dos pies ({dicho}, que la planta ya da, hace de escala) y lo más alto"
            yield dict(herramienta="leer_alzado", escala_de=escala, vista_de=im.get("lado"), como=como, frase="Se puede sacar " + como + ".")
    if p.get("forma") in REDONDAS and set(vs) & {"radio", "W", "D", "z", "zt", "H"}:
        for ref in [q for q, pq in c.piezas.items() if q != i and pq.get("forma") in REDONDAS and "radio" in (pq.get("variables") or {}) and c.ok(q, "radio") and c.ve(im, q)]:
            como = f"por su contorno, tomando {c.nombre[ref]} como referencia (hay que señalar el contorno de las dos)"
            yield dict(herramienta="medir_anillos", referencia=ref, como=como, frase="Se puede sacar " + como + ".")
    if set(vs) & {"x", "y"} and im.get("vista") in ("suelo", "aerea_oblicua") and p.get("forma") in CAJAS:         # se sitúa por el pie de una esquina: una pieza redonda no la tiene
        marco = c.piezas.get(i, {}).get("dentro_de")
        for ref in sorted([a for a in c.refs if a != i and c.ve(im, a)], key=lambda a: a != marco):
            como = f"situándola respecto a {c.nombre[ref]}: señalar las dos caras de {c.nombre[ref]} y el pie de una esquina de {nom}"
            yield dict(herramienta="situar", referencia=ref, como=como, frase="Se puede sacar " + como + ".")
    redonda = p.get("forma") in REDONDAS                                # con un objeto al lado solo se mide lo que queda de frente a la cámara: el alto siempre;
    de_frente = {"H"} | ({"W", "D", "radio"} if redonda else set()) | ({"W", "semiancho"} if im.get("lado") in ("frente", "detras") else set()) | ({"D", "largo"} if im.get("lado") == "costado" else set())
    if im.get("objetos") and im.get("vista") in ("suelo", "aerea_oblicua", "obra") and set(vs) & de_frente:      # una persona o un coche al lado: dan la escala
        como = f"con {objetos_dichos(im['objetos'])} que sale{'n' if len(im['objetos']) > 1 else ''} a su lado en la foto (hay que señalar sus extremos y los de {nom})"
        yield dict(herramienta="objeto_de_escala", objetos=im["objetos"], como=como, frase="Se puede sacar " + como + ".")
    for _, k, r in (valen if not firme_solo else []):
        como = f"abatiendo {CARA_DICHA[k['cara']]} de {c.nombre[k['pieza']]}, si {nom} está en su mismo plano (no se sabe)"
        yield dict(herramienta="abatir", referencia=k["pieza"], cara=k["cara"], en_el_plano=r, como=como, frase=f"Se podría sacar {como}; mientras no se compruebe, lo medido será un supuesto.")


def _sin_herramienta(c, hueco, im):
    """Por qué ninguna herramienta sirve con la mejor fuente, en palabras."""
    i, eje, vs = hueco["pieza"], hueco["eje"], hueco["falta"]; p = c.piezas.get(i, {}); nom = c.nombre[i]; _, fuera = _abatir(c, i, eje, im)
    rechazadas = [h for h in _herramientas(c, hueco, im, False) if (im["id"], i, h["herramienta"]) in c.rechazo]
    if rechazadas:
        motivo = c.rechazo[(im["id"], i, rechazadas[0]["herramienta"])]; agente = str(motivo).startswith("según quien la miró")
        return ("ya se intentó", f"Ya se intentó en esta foto: {motivo}." if agente else f"Ya se intentó en esta foto y el algoritmo rechazó la respuesta: {motivo}.",
                f"ya se intentó en esa foto: no se puede {motivo}" if agente else f"ya se intentó en esa foto y el algoritmo rechazó la respuesta ({motivo})")
    dependen = [h for h in _herramientas(c, hueco, im, False) if not _independiente(c, hueco, h)]
    if dependen:
        de = ", ".join(f"«{x}»" for x in sorted(c.ya_lo_dan(hueco["pieza"], hueco["falta"])))        # entre «»: así lo de enseñar lo cambia por su nombre (C14)
        return ("no sería independiente", f"Lo que lo mediría en esta foto se apoya en lo mismo que ya lo da ({de}): no sería una segunda fuente independiente.",
                f"lo que lo mediría en esa foto se apoya en lo mismo que ya lo da ({de}), así que no sería una segunda fuente independiente")
    if set(vs) & {"x", "y"} and p.get("forma") not in CAJAS and im.get("vista") in FOTOS:
        mide = bool(set(vs) & {"W", "D", "H", "z", "zt", "radio"})          # además de situarla, hay que medirla
        return ("solo proporciones", "Es redonda: situarla en una foto pide señalar el pie de una esquina, y no tiene" + (", y para medirla haría falta otra pieza redonda de radio conocido en la misma foto" if mide else "") + ". Se puede situar en una vista desde arriba o en Google Earth.",
                "es redonda: situarla en una foto se hace por el pie de una esquina, que no tiene" + (", y medirla en una foto solo está hecho para cajas o tomando como referencia otra pieza redonda de radio conocido" if mide else ""))
    if fuera and im.get("vista") in FOTOS:
        return ("ninguna cara conocida está en su plano", f"No se puede abatir sobre {c.nombre[fuera[0]['pieza']]}: {nom} no está en el plano de ninguna de sus caras conocidas. Por ahora solo daría proporciones.",
                "ninguna cara conocida está en su plano, y medir en una foto solo está hecho para cajas" if p.get("forma") not in ("prisma", "caja") else "no está en el plano de ninguna cara conocida y no se sabe ninguna medida suya de la que partir (ni ancho ni alto)")
    if set(vs) & {"x", "y"} and not [a for a in c.refs if a != i]:
        return ("solo proporciones", "Todavía no hay ninguna pieza en forma de caja, de posición y medidas conocidas, que sirva de referencia para situarla: por ahora solo daría proporciones.",
                "para situarla en una foto hace falta antes una pieza en forma de caja con posición y medidas conocidas, y no hay ninguna todavía")
    if p.get("forma") in REDONDAS and c.ok(i, "radio") and set(vs) & {"z", "zt", "H"}:
        return ("solo proporciones", "Su radio ya se sabe, pero en esta foto no se pueden medir sus alturas: hace falta una foto de frente o de lado para leerla como alzado (con su ancho de escala), o una caja o una cara ya conocidas.",
                "en esa foto no se pueden medir sus alturas: hace falta una de frente o de lado para leerla como alzado, o una caja o una cara ya conocidas")
    if p.get("forma") not in ("prisma", "caja"):
        return ("solo proporciones", "Todavía no hay ninguna cara conocida con la que abatirla: por ahora solo daría proporciones.",
                "es una pieza redonda o de otra forma: medirla en una foto pide leerla como alzado (una foto de frente o de lado y una medida suya en planta) o una caja")
    return ("solo proporciones", "Todavía no hay ninguna cara conocida con la que abatirla: por ahora solo daría proporciones.", "no se sabe ninguna medida suya de la que partir (ni ancho ni alto)")


def decidir(c, j):
    """La siguiente jugada para un hueco del tablero (una entrada de `Tablero.jugadas`). Devuelve un dict con el formato de las
    peticiones (tipo leer | buscar | resolver, pieza, eje, estado, falta, fuente, como, texto...) más `herramienta`, `referencia`,
    `cara` y, si no hay herramienta, `causa` (por qué)."""
    from .seleccion import elegir
    if j["tipo"] == "mina": return dict(tipo="resolver", texto=j["texto"], accion="decidir cuál de las fuentes vale, o conseguir una tercera que desempate")
    if j["tipo"] == "relacion": return dict(tipo="resolver", texto=j["texto"], accion="comprobar las medidas de las dos piezas o la lectura de las fotos: una de las dos cosas no es cierta")
    eje, pieza = j["eje"], j["pieza"]; V = VISTAS[eje]; niv = j.get("nivel", 1); nom = c.nombre[pieza]
    base = dict(pieza=pieza, eje=eje, estado=j["tipo"], falta=j["variables"], lado=V["lado"], nivel=niv)
    if j.get("espera_a"): return dict(base, tipo="espera", espera_a=j["espera_a"], texto=f"{nom}: todavía no toca; antes hay que atar {c.nombre.get(j['espera_a'], j['espera_a'])}.")
    marco, cara = c.en_cara.get(pieza, (None, None))
    if ATRAVIESA.get(cara) == eje:
        return dict(base, tipo="en_su_cara", texto=f"{nom}: está en {CARA_DICHA[cara]} de {c.nombre.get(marco, marco)}, así que su posición {'en fondo' if eje == 'Y' else 'a lo ancho'} es la de esa cara; lo que entra o sale de ella es un detalle para más adelante.")
    if pieza in c.girada and set(j["variables"]) <= {"x", "W", "y", "D"}:
        return dict(base, tipo="girada", texto=f"{nom}: está girada respecto a los ejes del tablero ({c.girada[pieza]:g}°), así que su ancho y su fondo en esos ejes no son los suyos: se sitúa por su centro y se mide por sus propias medidas.")
    madre = next((g for g, hijas in c.genera.get(pieza, {}).items() if g not in j["variables"] and set(j["variables"]) <= hijas and (pieza, g) in c.huecos), None)
    if madre: return dict(base, tipo="sale_de", de=madre, texto=f"{nom}: {' y '.join(NOMBRE.get(k, k) for k in j['variables'])} sale de su {NOMBRE.get(madre, madre)}; se sabrá al saber eso.")
    mira = "X" if eje == "XY" and "radio" in j["variables"] else eje                # el radio de una pieza redonda se ve igual desde cualquier lado: como un ancho
    elegidas, descartadas = elegir(c.F, pieza, mira, j["variables"], c.leido, c.epoca); ya = [x for x in elegidas if x["im"].get("vista") in VISTAS[mira]["vistas"]]
    ya = [x for x in ya if (x["im"]["id"], pieza) not in c.no_sirve]                 # «no sirve», también si se dijo de la misma imagen con otro nombre
    if j["tipo"] in ("acotada", "otra_epoca"):                          # la segunda fuente tiene que ser independiente de la que ya lo da
        dan = c.ya_lo_dan(pieza, j["variables"]); ya = [x for x in ya if x["im"]["id"] not in dan]
        if any((pieza, k) in c.cambio for k in j["variables"]): ya = [x for x in ya if not c.de_otra_epoca(x["im"])]      # ya se sabe que cambió entre épocas
    if j["tipo"] == "otra_epoca": ya = [x for x in ya if c.propia(x["im"])]
    que = " y ".join(NOMBRE.get(k, k) for k in j["variables"])
    if j["tipo"] == "otra_epoca" and not ya:
        return dict(base, tipo="buscar", texto=j["texto"], para_el_buscador=dict(epoca=c.epoca, debe_verse=nom, lado=V["lado"], consultas=[f'"{n}" {c.epoca or ""}'.strip() for n in c.nombres[:2]]))
    if not ya:
        banda = V["bandas"][0] if niv <= 2 else "street"; pal = [w for i in c.idiomas for w in (PALABRAS_NIVEL.get(niv, {}).get(i) or PALABRAS[banda].get(i, [])[:2])]
        return dict(base, tipo="buscar", para_el_buscador=dict(altura_de_camara=banda, lado=V["lado"], debe_verse=nom, encuadre=ENCUADRE.get(niv, ENCUADRE[1]), consultas=[f'"{n}" {w}' for n in c.nombres[:2] for w in pal] or pal),
                    texto=f"{nom} ({que}): " + ("no hay ninguna imagen sin leer que lo enseñe" if c.F.get("imagenes") else "el proyecto no tiene lista de imágenes")
                          + ". Hay que buscar una vista " + ("desde arriba" if banda == "top_down" else V["lado"]) + f", {ENCUADRE.get(niv, ENCUADRE[1])}, donde se vea {nom}.")
    elegida, herr = None, None
    for firme_solo in (True, False):                                    # primero una herramienta que dé medidas firmes; abatir a ciegas, al final
        for x in ya:
            herr = _herramienta(c, base, x["im"], firme_solo)
            if herr: elegida = x; break
        if herr: break
    x = elegida or ya[0]; im = x["im"]
    d = dict(base, tipo="leer", fuente=im["id"], vista="dibujo acotado" if im.get("acotado") else im.get("vista"), otras=[y["im"]["id"] for y in ya if y is not x][:3], porque=x["porque"],
             no_sirven=[dd for dd in descartadas if "no enseña nada" in dd["motivo"]][:3])
    if herr:
        d.update({k: v for k, v in herr.items() if k != "frase"})
        d["texto"] = f"{nom} ({que}): ya hay una imagen sin leer que lo enseña ({str(im.get('vista')).replace('_', ' ')}). {herr['frase']}"
    else:
        como, frase, causa = _sin_herramienta(c, base, im)
        d.update(herramienta=None, como=como, causa=causa, texto=f"{nom} ({que}): ya hay una imagen sin leer que lo enseña ({str(im.get('vista')).replace('_', ' ')}). {frase}")
    return d


def jugadas(tablero, estado, fuentes=None, nombres=(), idiomas=("es", "en")):
    """La siguiente jugada de cada hueco del tablero, de más a menos urgente (el orden de `Tablero.jugadas`: lo que se contradice, y
    después de lo grande a lo pequeño). Incluye las que esperan a su marco, marcadas como tipo «espera»."""
    c = Contexto(tablero, estado, fuentes, nombres, idiomas); return [decidir(c, j) for j in estado["jugadas"]], c


def por_pieza(decisiones, contexto):
    """La pasada: de cada pieza, la jugada que toca ya (la más urgente que tenga herramienta) o, si ninguna la tiene, dónde se para y
    por qué; y si todo lo suyo espera a su marco, que todavía no toca. Ordenadas de lo grande a lo pequeño."""
    c = contexto; por = {}
    for d in decisiones:
        if d.get("pieza"): por.setdefault(d["pieza"], []).append(d)
    orden = {"niebla": 0, "supuesta": 1, "otra_epoca": 2, "acotada": 3}; pasos = []
    for i, ds in por.items():
        nom = c.nombre[i]; ds = sorted([d for d in ds if d["tipo"] not in ("en_su_cara", "sale_de", "girada")], key=lambda d: orden.get(d.get("estado"), 9))
        if not ds: continue
        falta_t = [k for d in ds for k in d["falta"] if k in ("W", "D", "H")]; falta_p = [k for d in ds for k in d["falta"] if k in ("x", "y", "z")]
        info = dict(pieza=i, nivel=ds[0].get("nivel", 1), urgencia=orden.get(ds[0].get("estado"), 9), falta_tamano=sorted(set(falta_t)), falta_posicion=sorted(set(falta_p)), datos=len(ds))
        if all(d["tipo"] == "espera" for d in ds): pasos.append(dict(info, espera_a=ds[0]["espera_a"], texto=ds[0]["texto"])); continue
        vivas = [d for d in ds if d["tipo"] != "espera"]; toca = next((d for d in vivas if d.get("herramienta")), None)
        por_que = {"acotada": " Es la segunda fuente, independiente, que hace falta para cerrarlo.",
                   "otra_epoca": " Lo que se sabe de eso es de otra época: hace falta verlo en la del proyecto" + (f" ({c.epoca})." if c.epoca else ".")}
        if toca:
            que = " y ".join(NOMBRE.get(k, k) for k in toca["falta"]); f = toca["fuente"]; h = toca["herramienta"]; ref = c.nombre.get(toca.get("referencia"), toca.get("referencia"))
            if h == "abatir":
                from proceso.abatir import CARAS
                mide = [k for k in ("x", "W", "y", "D", "z", "zt", "H") if EJE_DE.get(k) in CARAS[toca["cara"]][:2] and not c.ok(i, k)] or toca["falta"]
                texto = (f"{nom}: medir {' y '.join(NOMBRE.get(k, k) for k in mide)} abatiendo {CARA_DICHA[toca['cara']]} de {ref}, que el tablero ya conoce, en la foto «{f}» (hay que señalar sus cuatro esquinas y los bordes de {nom})"
                         + (". Vale si está en el mismo plano que esa cara: no se sabe, así que lo medido saldrá como supuesto." if toca.get("en_el_plano") != "si" else ".")) + por_que.get(toca["estado"], "")
                pasos.append(dict(info, herramienta=h, fuente=f, referencia=toca["referencia"], cara=toca["cara"], mide=mide, en_el_plano=toca.get("en_el_plano"), estado=toca["estado"], variables=toca["falta"], texto=texto)); continue
            texto = {"leer_plano": f"{nom}: leer {que} en el dibujo «{f}».", "vista_arriba": f"{nom}: medir {que} en la vista desde arriba «{f}».",
                     "leer_cajas": f"{nom}: medir {que} en la foto «{f}», señalando sus dos caras.",
                     "leer_alzado": f"{nom}: medir {' y '.join(NOMBRE.get(k, k) for k in toca['falta'] if k in ('H', 'razon_trasera', 'zt')) or que} leyendo la foto «{f}» como un alzado (sus dos pies, que la planta ya mide, dan la escala; hay que señalarlos y lo más alto).",
                     "medir_anillos": f"{nom}: medir su radio y sus cotas por su contorno en «{f}», tomando {ref} como referencia (hay que señalar el contorno de las dos).",
                     "situar": f"{nom}: situarla respecto a {ref} en la foto «{f}».",
                     "objeto_de_escala": f"{nom}: medir {que} en la foto «{f}» con {objetos_dichos(toca.get('objetos', []))} que sale{'n' if len(toca.get('objetos', [])) > 1 else ''} a su lado (hay que señalar sus extremos y los de {nom})."}[h]
            texto += por_que.get(toca["estado"], "")
            pasos.append(dict(info, herramienta=h, fuente=f, referencia=toca.get("referencia"), estado=toca["estado"], variables=toca["falta"], objetos=toca.get("objetos"),
                              escala_de=toca.get("escala_de"), vista_de=toca.get("vista_de"), texto=texto)); continue
        d = vivas[0]; que = " y ".join(NOMBRE.get(k, k) for k in d["falta"])
        if d["tipo"] == "buscar":
            ya_google = i in c.con_google
            pasos.append(dict(info, falta="una fuente que enseñe esa pieza", estado=d["estado"], variables=d["falta"], google_earth=not ya_google,
                              texto=f"{nom}: falta saber {que} y ninguna fuente lo enseña: hay que buscarla (va en las peticiones al buscador)" + (", o leerlo de las medidas de Google Earth que ya se dieron." if ya_google else ", o medirlo en Google Earth."))); continue
        causa = d.get("causa") or "no hay herramienta para medirla ahí"; independiente = "no sería una segunda fuente independiente" in causa
        falta = "una fuente independiente" if independiente else "otra respuesta u otra fuente" if causa.startswith("ya se intentó") else "una pieza de referencia" if "pieza en forma de caja" in causa else "una herramienta"
        de_fachada = (c.en_cara.get(i) or (None, None))[1] in ("frente", "lado")          # un elemento de fachada no se mide desde arriba
        ya_google = i in c.con_google                                                     # ya hay medidas de Google suyas de esta pieza: se leen, no se piden
        if c.hay_google:                                                                  # con medidas de Google, nada de personas ni coches
            otra = ("Hay que leerlo de las medidas de Google Earth que ya se dieron de esta pieza, o pasar a otra foto." if ya_google
                    else "Se puede pasar a otra foto o medirlo en Google Earth." if not de_fachada else "Se puede pasar a otra foto.")
        else:
            otra = ("Haría falta una fuente que no dependa de esa: una foto con una persona o un coche a su lado, o medirlo en Google Earth." if independiente
                    else "Se puede pasar a otra foto (con una persona o un coche a su lado) o medirlo en Google Earth." if causa.startswith("ya se intentó")
                    else "Se puede medir con una persona o un coche que salga a su lado en alguna foto, o en Google Earth.")
            if de_fachada: otra = otra.replace(", o medirlo en Google Earth.", ".").replace(" o medirlo en Google Earth.", ".").replace(", o en Google Earth.", ".")
        texto = f"{nom}: falta {que}. La mejor fuente es «{d['fuente']}», pero no hay herramienta para medirlo ahí: {causa}. " + otra
        paso = dict(info, falta=falta, fuente=d["fuente"], estado=d["estado"], variables=d["falta"], google_earth=not de_fachada and not ya_google, texto=texto)
        pasos.append(paso)
    return sorted(pasos, key=lambda p: (p["nivel"], bool(p.get("espera_a")), p["urgencia"]))
