"""Un solo comando por proyecto: lleva las fuentes al tablero, lee lo que dependa de él (volúmenes en esquina, piezas situadas, la
forma levantada con un vídeo), vuelve a resolver hasta que nada cambie, y escribe planos, peticiones y encargos. Sustituye a ejecutar
los pasos a mano y en orden.
Uso (desde producto/): python -m proceso.proyecto casos/<proyecto> [carpeta de imágenes] [carpeta de salida para lámina y volumen]
                       [--forma <carpeta de trabajo del vídeo>] [--video <archivo> ...]   (levantar y medir la forma: proceso/levantar_forma.py)
                       [--que-toca] [--comprobar]"""
import json, os, sys


CON_LECTOR = {"tablero_base.json", "representacion.json", "cotas.json", "lecturas.json", "evidencias.json", "planos.json", "textos.json", "vistas_arriba.json", "vistas_arriba_lecturas.json",
              "abatimientos.json", "cajas.json", "cajas_lecturas.json", "situaciones.json", "situar_lecturas.json", "anillos.json", "anillos_lecturas.json", "fuentes.json", "seleccion.json", "edificio.json",
              "tablero.json", "tablero_estado.json", "planos_tablero.json", "jugadas.json", "encargos.json", "forma.json", "forma_lecturas.json", "diario.json"}
RESPONDE_EN = {"situar": "situaciones.json", "abatir": "abatimientos.json", "leer_cajas": "cajas.json", "medir_anillos": "anillos.json"}     # dónde deja el agente lo que señala, por herramienta
VISTA_DE_TIPO = {"satelite": "cenital", "ortofoto": "cenital", "plano": "dibujo", "dibujo": "dibujo", "maqueta": "maqueta", "foto": "suelo", "video": "recorrido"}


def _lee(carpeta, n):
    r = os.path.join(carpeta, n); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else None


def unificar_fuentes(carpeta):
    """Una sola lista de fuentes por proyecto. Lo que está en el expediente antiguo (`evidencias.json`) y no en `fuentes.json` se añade,
    con lo que se pueda deducir sin mirar la imagen: el tipo de vista, de su tipo; las piezas que enseña, de lo que se midió en ella.
    Queda marcado como deducido, para que quien clasifique lo revise. Devuelve cuántas ha añadido."""
    ev = _lee(carpeta, "evidencias.json"); F = _lee(carpeta, "fuentes.json") or dict(formato=1, partes=[], imagenes=[])
    if not ev: return 0
    lista = ev.get("evidencias", ev) if isinstance(ev, dict) else ev; lista = list(lista.values()) if isinstance(lista, dict) else lista
    T = _lee(carpeta, "tablero.json") or _lee(carpeta, "tablero_base.json") or {}; piezas = [p["id"] for p in T.get("piezas", []) if not p.get("solo")]
    ya = {im["id"] for im in F["imagenes"]}; n = 0
    for e in lista:
        if not isinstance(e, dict) or e.get("id") in ya: continue
        claves = " ".join((e.get("en_bruto") or {}).keys()); partes = [p for p in piezas if p in claves]
        F["imagenes"].append(dict(id=e["id"], autor=e.get("autor") or e.get("fuente") or f"sin autor ({e['id']})", fuente=e.get("fuente"), url=None, año=None, es_el_edificio="si",
                                  vista=VISTA_DE_TIPO.get(e.get("tipo"), "suelo"), partes=partes, hechos=[], nota="venía del expediente antiguo", clasificada="deducido de lo que se midió en ella; sin revisar")); n += 1
    if n:
        F["partes"] = sorted(set(F.get("partes", [])) | set(piezas)); json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n


def comprobar(carpeta):
    """Lo que no cuadra dentro de la carpeta de un proyecto, en palabras. No arregla nada: lo dice."""
    P = []; T = _lee(carpeta, "tablero.json"); F = _lee(carpeta, "fuentes.json")
    if not T: return ["no hay tablero: hay que ejecutar el proyecto"]
    piezas = {p["id"] for p in T["piezas"] if not p.get("solo")}
    if not F: P.append("no hay lista de fuentes: no se puede elegir ninguna")
    else:
        ids = {im["id"] for im in F["imagenes"]}; partes = set(F.get("partes", []))
        if partes - piezas: P.append("partes de la lista de fuentes que no son piezas del tablero: " + ", ".join(sorted(partes - piezas)))
        if piezas - partes: P.append("piezas del tablero que ninguna fuente puede enseñar porque no están entre las partes: " + ", ".join(sorted(piezas - partes)))
        citadas = {x for m in T["medidas"] if m.get("fuente") for x in str(m["fuente"]).split("+")}; sin = sorted(x for x in citadas if x not in ids and os.path.splitext(x)[0] not in ids)
        if sin: P.append(f"{len(sin)} fuentes que dan medidas y no están en la lista: " + ", ".join(sin[:8]) + ("…" if len(sin) > 8 else ""))
        sin_partes = [im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si" and not im.get("partes")]
        if sin_partes: P.append(f"{len(sin_partes)} fuentes del edificio sin decir qué piezas enseñan")
        sin_rev = sum(1 for im in F["imagenes"] if "sin revisar" in str(im.get("clasificada", "")))
        if sin_rev: P.append(f"{sin_rev} fuentes clasificadas por deducción, sin revisar")
        if T.get("epoca") and not any(im.get("epoca") for im in F["imagenes"]): P.append("el proyecto tiene época y ninguna fuente dice de cuándo es")
        rec = [im["id"] for im in F["imagenes"] if im.get("vista") == "recorrido"]; fj = _lee(carpeta, "forma.json")
        if rec and not fj: P.append(f"hay {'un vídeo' if len(rec) == 1 else 'vídeos'} ({', '.join(rec)}) y falta forma.json: cómo prepararlo para levantar la forma")
        if fj and fj.get("fuente") not in ids: P.append(f"forma.json dice levantar la forma con «{fj.get('fuente')}», que no está en la lista de fuentes")
    if not T.get("epoca"): P.append("el proyecto no dice de qué época es el edificio que se quiere dibujar")
    if not any(p.get("nivel") or p.get("dentro_de") for p in T["piezas"]): P.append("las piezas no tienen niveles: no se puede trabajar de lo grande a lo pequeño")
    for m in T["medidas"]:
        if (m["pieza"], m["variable"]) and m["pieza"] not in {p["id"] for p in T["piezas"]}: P.append(f"medida {m.get('id')} de una pieza que no existe")
    E = _lee(carpeta, "tablero_estado.json") or {}; neg = [f"{v['pieza']}.{v['variable']}" for v in E.get("variables", []) if v["variable"] in ("W", "D", "H") and v["min"] is not None and v["min"] < -1e-6]
    if neg: P.append("tamaños que pueden salir negativos con lo que se sabe: " + ", ".join(neg))
    huerfanos = sorted(f for f in os.listdir(carpeta) if f.endswith(".json") and f not in CON_LECTOR and not f.startswith("plano_"))
    if huerfanos: P.append(f"{len(huerfanos)} archivos que el sistema actual no lee: " + ", ".join(huerfanos))
    return P


def que_toca(carpeta):
    """La pasada, pieza a pieza y de lo grande a lo pequeño: qué es lo siguiente que hay que conseguir de cada pieza que aún no está atada,
    con qué fuente y con qué herramienta de las que hay; y, si ninguna sirve, qué falta exactamente. Es lo que encadena los encargos:
    clasificar → medir el volumen → situar → lo de dentro. Devuelve una lista de pasos en palabras, con `herramienta` o `falta`."""
    from proceso.seleccion import elegir
    T, E, F = _lee(carpeta, "tablero.json"), _lee(carpeta, "tablero_estado.json"), _lee(carpeta, "fuentes.json")
    V = {(v["pieza"], v["variable"]): v for v in E["variables"]}; ok = lambda p, k: V.get((p, k), {}).get("estado") in ("acotada", "cerrada")
    nivel = {p["id"]: n["nivel"] for n in E.get("niveles", []) for p in n["piezas"]}; espera = {p["id"]: p["espera_a"] for n in E.get("niveles", []) for p in n["piezas"]}
    piezas = sorted([p for p in T["piezas"] if not p.get("solo")], key=lambda p: nivel.get(p["id"], 1)); nombre = {p["id"]: p.get("nombre", p["id"]) for p in piezas}
    from proceso.tablero import NOMBRE as NOMBRE_VAR
    cajas = [p["id"] for p in piezas if p.get("forma") in ("prisma", "caja")]; ref_lista = [a for a in cajas if all(ok(a, k) for k in ("x", "W", "y", "D", "z", "zt"))]
    sin_clasificar = sum(1 for im in (F or {}).get("imagenes", []) if "sin revisar" in str(im.get("clasificada", "")) or (im.get("es_el_edificio") == "si" and not im.get("partes")))
    from proceso.jugadas import caras_listas, CARA_DICHA
    from proceso.abatir import mismo_plano, CARAS
    caras = caras_listas(E, T["piezas"]); formas = {p["id"]: p.get("forma") for p in T["piezas"]}; en_cara = {p["id"]: (p.get("dentro_de"), p.get("cara")) for p in T["piezas"] if p.get("dentro_de")}
    EJE_DE = {"x": "X", "W": "X", "y": "Y", "D": "Y", "z": "Z", "H": "Z"}; LADO_PARA = {"frente": (None, "frente", "esquina"), "lado": (None, "costado", "esquina"), "cubierta": (None, "frente", "esquina", "costado", "detras")}
    def para_abatir(i, faltan):
        """La cara de otra pieza, con sus cuatro esquinas en el tablero, sobre la que se puede abatir para medir lo que falta de i, y la
        foto (desde el suelo o aérea) que enseña las dos y ve esa cara. Antes las caras en cuyo plano se SABE que está i; antes las firmes."""
        ejes = {EJE_DE[k] for k in faltan if k in EJE_DE}; mejores = []
        for c in caras:
            eh, ev, _ = CARAS[c["cara"]]
            if c["pieza"] == i or not ejes & {eh, ev}: continue
            r, _ = mismo_plano(E["variables"], c["pieza"], c["cara"], i, formas, en_cara)
            if r == "no": continue
            ve = lambda im, q: any(q in parte.split("|") for parte in im.get("partes", []))
            vistas = ("aerea_oblicua",) if c["cara"] == "cubierta" else ("suelo", "aerea_oblicua")              # una cubierta solo se ve desde arriba
            fotos = [im for im in F["imagenes"] if im.get("es_el_edificio") == "si" and im.get("vista") in vistas and ve(im, i) and ve(im, c["pieza"]) and im.get("lado") in LADO_PARA[c["cara"]]]
            fotos.sort(key=lambda im: (not (E.get("epoca_del_proyecto") and str(im.get("epoca")) == str(E.get("epoca_del_proyecto"))), im.get("lado") is None))
            if fotos: mejores.append(((r != "si", not c["firme"]), c, fotos[0], r))
        return min(mejores, key=lambda x: x[0])[1:] if mejores else None
    def abatir_paso(i, faltan, paso):
        c, im, r = para_abatir(i, faltan)
        mide = [k for k in faltan if EJE_DE.get(k) in CARAS[c["cara"]][:2]]
        paso.update(herramienta="abatir", fuente=im["id"], referencia=c["pieza"], cara=c["cara"], mide=mide, en_el_plano=r,
                    texto=f"{nombre[i]}: medir {' y '.join(NOMBRE_VAR.get(k, k) for k in mide)} abatiendo {CARA_DICHA[c['cara']]} de {nombre.get(c['pieza'], c['pieza'])}, que el tablero ya conoce, en la foto «{im['id']}» (hay que señalar sus cuatro esquinas y los bordes de {nombre[i]})"
                          + (". Vale si está en el mismo plano que esa cara: no se sabe, así que lo medido saldrá como supuesto." if r != "si" else "."))
    def redondas_ref(i, im):                                        # otra pieza redonda, de radio y cotas conocidos, que salga en la misma fuente
        ve = lambda q: any(q in parte.split("|") for parte in im.get("partes", []))
        return next((q["id"] for q in piezas if q["id"] != i and "radio" in (q.get("variables") or {}) and ok(q["id"], "radio") and ve(q["id"])), None)          # basta su radio: la cota del suelo la puede declarar quien señala
    pasos = []
    if not F or not F.get("imagenes"): return [dict(pieza=None, falta="una lista de fuentes", texto="No hay lista de fuentes: lo primero es reunirlas.")]
    if sin_clasificar: pasos.append(dict(pieza=None, herramienta="clasificar", texto=f"Clasificar {sin_clasificar} fuentes (qué vista son y qué piezas enseñan): sin eso no se pueden elegir."))
    rec = [im for im in F["imagenes"] if im.get("vista") == "recorrido" and im.get("es_el_edificio") == "si"]; FJ = _lee(carpeta, "forma.json") or {}; FL = _lee(carpeta, "forma_lecturas.json") or {}
    for im in rec:                                                  # un vídeo alrededor del edificio: con él se levanta la forma (proceso/levantar_forma.py)
        if FJ.get("fuente") != im["id"]: pasos.append(dict(pieza=None, falta="cómo preparar el vídeo", fuente=im["id"], texto=f"Hay un vídeo «{im['id']}», pero forma.json no dice cómo prepararlo (qué parte del fotograma es imagen y qué rótulos tapar): sin eso no se puede levantar la forma."))
        elif FL.get("fuente") != im["id"] or "en_unidades" not in (FL.get("medido") or {}): pasos.append(dict(pieza=None, herramienta="levantar_forma", fuente=im["id"], texto=f"Levantar la forma con el vídeo «{im['id']}» y contrastarla con el tablero (python -m proceso.proyecto <proyecto> --forma <carpeta de trabajo> --video <archivos>)."))
        elif (FL.get("contraste") or {}).get("estado") == "no_cuadra": pasos.append(dict(pieza=None, falta="decidir", fuente=im["id"], texto="La forma levantada no cuadra con el tablero: " + " ".join(a["texto"] for a in FL.get("avisos", []) if a["tipo"] == "no_cuadra")))
        else: pasos.append(dict(pieza=None, fuente=im["id"], texto=f"Forma levantada con «{im['id']}»: {FL.get('resumen', '')}."))
    for p in piezas:
        i = p["id"]; tam = [k for k in ("W", "D", "H") if not ok(i, k)]; pos = [k for k in ("x", "y", "z") if not ok(i, k)]
        if not tam and not pos: continue
        if espera.get(i): pasos.append(dict(pieza=i, espera_a=espera[i], texto=f"{nombre[i]}: todavía no toca; antes hay que atar {nombre[espera[i]]}.")); continue
        def mejor(eje, variables):
            c, _ = elegir(F, i, eje, variables, {(m.get("fuente"), m["pieza"], m["variable"]) for m in T["medidas"]}, E.get("epoca_del_proyecto")); return c[0] if c else None
        paso = dict(pieza=i, falta_tamano=tam, falta_posicion=pos)
        if tam:                                                     # primero cuánto mide; después dónde está
            eje = "Z" if tam == ["H"] else "XY" if "H" not in tam else "X"; c = mejor("XY" if set(tam) & {"W", "D"} else "Z", tam); im = c["im"] if c else {}
            redonda = "radio" in (p.get("variables") or {}); sabe_radio = redonda and ok(i, "radio")
            if not c: paso.update(falta="una fuente que enseñe esa pieza", texto=f"{nombre[i]}: falta saber cuánto mide y ninguna fuente la enseña: hay que buscarla.")
            elif im.get("acotado") or im.get("ejes"): paso.update(herramienta="leer_plano", fuente=im["id"], texto=f"{nombre[i]}: leer sus medidas en el dibujo «{im['id']}».")
            elif im.get("vista") == "cenital": paso.update(herramienta="vista_arriba", fuente=im["id"], texto=f"{nombre[i]}: medir su huella en la vista desde arriba «{im['id']}».")
            elif para_abatir(i, tam) and para_abatir(i, tam)[2] == "si": abatir_paso(i, tam, paso)
            elif p.get("forma") in ("prisma", "caja") and (ok(i, "W") or ok(i, "H")): paso.update(herramienta="leer_cajas", fuente=im["id"], texto=f"{nombre[i]}: medir lo que falta en la foto «{im['id']}», señalando sus dos caras.")
            elif redonda and redondas_ref(i, im): paso.update(herramienta="medir_anillos", fuente=im["id"], referencia=redondas_ref(i, im), texto=f"{nombre[i]}: medir su radio y sus cotas por su contorno en «{im['id']}», tomando {nombre[redondas_ref(i, im)]} como referencia (hay que señalar el contorno de las dos).")
            elif redonda and sabe_radio and "H" in tam: paso.update(falta="una herramienta", fuente=im["id"], texto=f"{nombre[i]}: falta su alto. La mejor fuente es «{im['id']}», pero medir alturas en una foto solo está hecho para cajas o sobre una cara ya conocida.")
            elif redonda and sabe_radio: paso.update(herramienta=None, texto=f"{nombre[i]}: su radio ya se sabe; lo que falta sale de él.")
            elif para_abatir(i, tam): abatir_paso(i, tam, paso)
            else:
                causa = ("no se sabe ninguna medida suya de la que partir (ni ancho ni alto)" if p.get("forma") in ("prisma", "caja") else "es una pieza redonda o de otra forma, y medir en una foto solo está hecho para cajas")
                paso.update(falta="una herramienta", fuente=im["id"], texto=f"{nombre[i]}: la mejor fuente es «{im['id']}», pero no hay herramienta para medirla ahí: {causa}. Haría falta un dibujo, una vista desde arriba, o partir de otra pieza de medida conocida."
                            + ("" if rec else " Un vídeo o una serie de fotos seguidas alrededor del edificio permitiría levantar su forma real (hoy eso da la forma y las medidas del conjunto, no las de cada pieza por separado)."))
                if not rec: paso["pide"] = "un vídeo o una serie de fotos seguidas alrededor del edificio"
        elif pos:
            refs = [a for a in ref_lista if a != i]; c = mejor("XY" if set(pos) & {"x", "y"} else "Z", pos)
            if not c: paso.update(falta="una fuente que enseñe esa pieza", texto=f"{nombre[i]}: falta situarla y ninguna fuente la enseña.")
            elif c["im"].get("acotado") or c["im"].get("ejes") or c["im"].get("vista") == "cenital": paso.update(herramienta="vista_arriba" if c["im"].get("vista") == "cenital" else "leer_plano", fuente=c["fuente"], texto=f"{nombre[i]}: situarla leyendo «{c['fuente']}».")
            elif para_abatir(i, pos): abatir_paso(i, pos, paso)
            elif refs: paso.update(herramienta="situar", fuente=c["fuente"], referencia=refs[0], texto=f"{nombre[i]}: situarla respecto a {nombre[refs[0]]} en la foto «{c['fuente']}».")
            else: paso.update(falta="una pieza de referencia", texto=f"{nombre[i]}: falta situarla, y para hacerlo en una foto hace falta antes una pieza en forma de caja con posición y medidas conocidas. No hay ninguna todavía.")
        pasos.append(paso)
    return pasos


def encargos(carpeta, T, E, F):
    """Todo lo que el algoritmo le pide al agente, en una lista: situar una pieza (proceso/situar.py), y de la pasada, abatir una cara,
    medir un volumen en esquina o un cuerpo redondo por su contorno. Cada encargo dice en qué foto, qué señalar y en qué archivo del
    proyecto se deja la respuesta (`responde_en`), que es el que el comando del proyecto lee en la vuelta siguiente."""
    from proceso import situar
    out = [dict(e, herramienta="situar", responde_en=RESPONDE_EN["situar"]) for e in situar.encargos(T, E, F)]
    nombre = {p["id"]: p.get("nombre", p["id"]) for p in T["piezas"]}
    from proceso.jugadas import CARA_DICHA
    for q in que_toca(carpeta):
        h = q.get("herramienta")
        if h not in ("abatir", "leer_cajas", "medir_anillos"): continue
        e = dict(id=f"{h}:{q['pieza']}" + (f":{q['referencia']}" if q.get("referencia") else ""), herramienta=h, pieza=q["pieza"], foto=q.get("fuente"), referencia=q.get("referencia"), texto=q["texto"], responde_en=RESPONDE_EN[h])
        if h == "abatir":
            e.update(cara=q["cara"], mide=q["mide"], marcar=[f"las cuatro esquinas de {CARA_DICHA[q['cara']]} de {nombre.get(q['referencia'], q['referencia'])}, en este orden: abajo a la izquierda, abajo a la derecha, arriba a la derecha, arriba a la izquierda",
                                                        f"de {nombre[q['pieza']]}: sus bordes izquierdo y derecho y, si se ven, el de abajo y el de arriba (si no se ven los bordes, su centro)"],
                     respuesta=dict(foto=q.get("fuente"), pieza=q["referencia"], cara_del_tablero=q["cara"], referencia_px="[[x, y] × 4, en ese orden]", marcas=f"[{{pieza: {q['pieza']}, que: izquierda | derecha | abajo | arriba | centro, px: [x, y]}}]"))
        out.append(e)
    return out


def diario(carpeta, antes, E, T):
    """El diario del buscaminas: qué ha cambiado en esta pasada respecto a la anterior, en frases (qué dato pasa a saberse o a cerrarse,
    qué contradicción aparece o se resuelve, qué medidas nuevas han entrado y de qué lector). Se añade a `diario.json`; si no ha cambiado
    nada y la última vuelta tampoco cambió nada, solo se actualiza su fecha."""
    import datetime
    from proceso.tablero import NOMBRE as NV
    D = _lee(carpeta, "diario.json") or dict(formato=1, vueltas=[]); frases = []
    viejo = {(v["pieza"], v["variable"]): v for v in ((antes or {}).get("estado") or {}).get("variables", [])}; nombre = {p["id"]: p.get("nombre", p["id"]) for p in T["piezas"]}
    ancho = lambda v: (v["max"] - v["min"]) if v and v.get("min") is not None else None; por = {}
    for v in E["variables"]:
        if v["variable"] in ("xc", "yc") and v["pieza"] in nombre and v["estado"] == "niebla": continue
        k = (v["pieza"], v["variable"]); a = viejo.get(k); que = NV.get(v["variable"], v["variable"])
        if a is None and viejo: por.setdefault(v["pieza"], []).append(f"aparece {que} ({v['estado']})")
        elif a and a["estado"] != v["estado"]: por.setdefault(v["pieza"], []).append(f"{que}: de {a['estado']} a {v['estado']}" + (f" ({v['min']:.2f}–{v['max']:.2f} m)" if v.get("min") is not None else ""))
        elif a and ancho(a) and ancho(v) is not None and ancho(v) < 0.75 * ancho(a): por.setdefault(v["pieza"], []).append(f"{que} se estrecha de {ancho(a):.2f} a {ancho(v):.2f} m")
    for p, cs in por.items(): frases.append(f"{nombre.get(p, p)}: " + "; ".join(cs) + ".")
    clave = lambda m: (m.get("tipo"), m.get("pieza"), m.get("variable"), json.dumps(m.get("variables")), m.get("regla"))      # una contradicción es la misma aunque cambie cómo se cuenta
    mv = {clave(m): m["texto"] for m in ((antes or {}).get("estado") or {}).get("minas", [])}; mn = {clave(m): m["texto"] for m in E.get("minas", [])}
    frases += [f"Nueva contradicción: {mn[k]}" for k in sorted(set(mn) - set(mv), key=str)] + [f"Ya no se contradicen: {mv[k]}" for k in sorted(set(mv) - set(mn), key=str)]
    ids = {m.get("id") for m in ((antes or {}).get("tablero") or {}).get("medidas", [])}; nuevas = {}
    for m in T["medidas"]:
        if m.get("id") not in ids: nuevas[m.get("lector") or m.get("metodo") or "?"] = nuevas.get(m.get("lector") or m.get("metodo") or "?", 0) + 1
    if antes and antes.get("tablero") and nuevas: frases.append("Medidas nuevas: " + ", ".join(f"{n} de {l}" for l, n in sorted(nuevas.items())) + ".")
    fa, fn = ((antes or {}).get("forma") or {}).get("contraste", {}).get("estado"), (_lee(carpeta, "forma_lecturas.json") or {}).get("contraste", {}).get("estado")
    if fn and fa != fn: frases.append(f"La forma levantada con vídeo pasa a: {fn.replace('_', ' ')}.")
    resumen = f"{', '.join(f'{n} {k}' for k, n in sorted(E['resumen'].items()))}; {len(E.get('minas', []))} contradicciones"
    if not antes or not antes.get("estado"): frases = [f"Primera pasada: {resumen}."]
    elif not D.get("vueltas"): frases = [f"Empieza el diario: {resumen}."] + frases
    ahora = datetime.datetime.now().isoformat(timespec="seconds"); V = D.setdefault("vueltas", [])
    if not frases:
        if V and V[-1].get("frases") == ["Nada nuevo: el tablero sigue igual."]: V[-1]["fecha"] = ahora
        else: V.append(dict(fecha=ahora, disparador="proyecto", frases=["Nada nuevo: el tablero sigue igual."]))
    else: V.append(dict(fecha=ahora, disparador="proyecto", frases=frases))
    D["vueltas"] = V[-60:]; json.dump(D, open(os.path.join(carpeta, "diario.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return V[-1]


def ejecutar(carpeta, dir_imagenes=None, salida=None, vueltas=4, forma_trabajo=None, videos=()):
    """forma_trabajo: carpeta de trabajo de la forma (fuera del repositorio). Con vídeos, o con fotos ya preparadas y sin nube, se
    levanta la forma (lo caro); con la nube, se mide. Haya o no carpeta de trabajo, lo medido se contrasta en cada vuelta con el tablero."""
    unificar_fuentes(carpeta)
    antes_de_empezar = dict(estado=_lee(carpeta, "tablero_estado.json"), tablero=_lee(carpeta, "tablero.json"), forma=_lee(carpeta, "forma_lecturas.json"))
    from proceso import al_tablero, leer_cajas, situar, jugadas, planos_tablero, revolucion, levantar_forma
    from proceso.tablero import resolver
    if forma_trabajo:
        if videos or (os.path.isdir(os.path.join(forma_trabajo, "img")) and not os.path.exists(os.path.join(forma_trabajo, "forma_nube.npz"))): levantar_forma.levantar(carpeta, forma_trabajo, videos)
        levantar_forma.medir(carpeta, forma_trabajo)
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    escribe = lambda n, d: json.dump(d, open(os.path.join(carpeta, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    antes = None
    for vuelta in range(vueltas):                                   # lo leído en fotos depende del tablero, y el tablero de lo leído: se repite hasta que no cambie
        T = al_tablero.construir(carpeta); E = resolver(T).informe(); escribe("tablero.json", T); escribe("tablero_estado.json", E)
        huella = json.dumps([(v["pieza"], v["variable"], v["min"], v["max"], v["estado"]) for v in E["variables"]])
        if huella == antes: break
        antes = huella
        if dir_imagenes and lee("cajas.json"): leer_cajas.leer_proyecto(carpeta, dir_imagenes)
        situar.leer_proyecto(carpeta, dir_imagenes)
        revolucion.leer_proyecto(carpeta)
        levantar_forma.al_dia(carpeta)                              # lo medido en la forma, contrastado con el tablero de esta vuelta
    P = planos_tablero.dibujables(T, E); escribe("planos_tablero.json", P)
    escribe("encargos.json", dict(formato=1, encargos=encargos(carpeta, T, E, lee("fuentes.json"))))
    diario(carpeta, antes_de_empezar, E, T)
    ed = lee("edificio.json") or {}; FL = lee("forma_lecturas.json"); J = jugadas.peticiones(T, E, lee("fuentes.json"), nombres=[ed["nombre"]] if ed.get("nombre") else []) + jugadas.de_la_forma(FL)
    from proceso.entre_fotos import orden_de_puntos
    escribe("jugadas.json", dict(formato=1, resumen=jugadas.resumen(J), caras_para_abatir=jugadas.caras_listas(E, T["piezas"]), peticiones=J, en_espera=jugadas.en_espera(E), orden_de_puntos=orden_de_puntos(E),
                                 forma=dict(resumen=FL.get("resumen"), avisos=FL.get("avisos", [])) if FL else None))
    if salida:
        os.makedirs(salida, exist_ok=True); nombre = os.path.basename(os.path.normpath(carpeta)); planos_tablero.dibujar(P, os.path.join(salida, nombre + ".png"))
        m, _ = planos_tablero.volumen(T, E)
        if m is not None: m.export(os.path.join(salida, nombre + ".stl"))
    return dict(vueltas=vuelta + 1, resumen=E["resumen"], peticiones=jugadas.resumen(J), minas=len(E["minas"]), encargos=len((lee("encargos.json") or {}).get("encargos", [])),
                forma=(FL or {}).get("resumen"))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    def opcion(nombre, varias=False):
        if nombre not in sys.argv: return [] if varias else None
        v = []
        for a in sys.argv[sys.argv.index(nombre) + 1:]:
            if a.startswith("--") or (v and not varias): break
            v.append(a)
        return v if varias else (v[0] if v else None)
    forma_trabajo, videos = opcion("--forma"), opcion("--video", varias=True)
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != forma_trabajo and a not in videos]
    if "--comprobar" not in sys.argv and "--que-toca" not in sys.argv: print(ejecutar(args[0], args[1] if len(args) > 1 else None, args[2] if len(args) > 2 else None, forma_trabajo=forma_trabajo, videos=videos))
    if "--que-toca" in sys.argv:
        for q in que_toca(args[0]): print("  TOCA:" if q.get("herramienta") else "  PARADO:" if q.get("falta") else "  ·", q["texto"])
    else:
        for p in comprobar(args[0]): print("  NO CUADRA:", p)
