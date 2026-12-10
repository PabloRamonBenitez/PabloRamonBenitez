"""Un solo comando por proyecto: lleva las fuentes al tablero, lee lo que dependa de él (volúmenes en esquina, piezas situadas, la
forma levantada con un vídeo), vuelve a resolver hasta que nada cambie, y escribe planos, peticiones y encargos. Sustituye a ejecutar
los pasos a mano y en orden.
Uso (desde producto/): python -m legado.proceso_antiguo.proyecto casos/<proyecto> [carpeta de imágenes] [carpeta de salida para lámina y volumen]
                       [--forma <carpeta de trabajo del vídeo>] [--video <archivo> ...]   (levantar y medir la forma: proceso/levantar_forma.py)
                       [--que-toca] [--comprobar]"""
import json, os, sys


CON_LECTOR = {"tablero_base.json", "representacion.json", "cotas.json", "lecturas.json", "evidencias.json", "planos.json", "textos.json", "vistas_arriba.json", "vistas_arriba_lecturas.json",
              "abatimientos.json", "cajas.json", "cajas_lecturas.json", "situaciones.json", "situar_lecturas.json", "anillos.json", "anillos_lecturas.json", "alzados.json", "alzados_lecturas.json", "fuentes.json", "seleccion.json", "edificio.json",
              "tablero.json", "tablero_estado.json", "planos_tablero.json", "jugadas.json", "encargos.json", "forma.json", "forma_lecturas.json", "diario.json",
              "clasificacion.json", "no_se_puede.json", "lecturas_proceso.json", "objetos.json", "google_earth.json", "tres_vistas.json", "tres_vistas_lecturas.json", "cadena.json"}                 # lecturas_proceso.json lo lee el expediente antiguo (expediente/formato.py) al construir el tablero
RESPONDE_EN = {"situar": "situaciones.json", "abatir": "abatimientos.json", "leer_cajas": "cajas.json", "medir_anillos": "anillos.json",     # dónde deja el agente lo que
               "leer_plano": "planos.json", "vista_arriba": "vistas_arriba.json", "clasificar": "clasificacion.json",                       # señala o contesta, por herramienta
               "objeto_de_escala": "objetos.json", "medir_en_google_earth": "google_earth.json", "leer_alzado": "alzados.json"}
ESQUINAS = "abajo a la izquierda, abajo a la derecha, arriba a la derecha, arriba a la izquierda"
SALIDAS = {"tablero.json", "tablero_estado.json", "planos_tablero.json", "jugadas.json", "encargos.json", "diario.json", "cajas_lecturas.json", "situar_lecturas.json",
           "anillos_lecturas.json", "alzados_lecturas.json", "forma_lecturas.json", "tres_vistas_lecturas.json", "cadena.json"}                # lo que escribe el propio comando: no cuenta como algo que llega


def huellas(carpeta):
    """Una huella por cada archivo de entrada del proyecto (fuentes, respuestas del agente, lo declarado): si cambia alguna, ha llegado
    algo que leer. Lo que escribe el propio comando no cuenta."""
    import hashlib
    out = {}
    for n in sorted(os.listdir(carpeta)):
        if n.endswith(".json") and n not in SALIDAS and (n in CON_LECTOR or n.startswith("plano_")):
            out[n] = hashlib.sha1(open(os.path.join(carpeta, n), "rb").read()).hexdigest()[:12]
    return out


def que_ha_llegado(carpeta):
    """Los archivos de entrada que han cambiado, aparecido o desaparecido desde la última vuelta (la huella se guarda en el diario)."""
    antes = (_lee(carpeta, "diario.json") or {}).get("entradas")
    if antes is None: return ["(primera vuelta)"]
    ahora = huellas(carpeta)
    return sorted([n for n in ahora if ahora[n] != antes.get(n)] + [f"{n} (quitado)" for n in antes if n not in ahora])


def si_hay_cambios(carpeta, dir_imagenes=None, **k):
    """Lanza una vuelta solo si ha llegado algo (una respuesta a un encargo, una fuente nueva, una clasificación): así la vuelta se
    lanza sola, desde `--vigilar` o desde cualquier tarea que lo llame cada cierto tiempo. Devuelve el resultado de la vuelta, o None."""
    llega = que_ha_llegado(carpeta)
    if not llega: return None
    return ejecutar(carpeta, dir_imagenes, disparador="llega: " + ", ".join(llega), **k)


def vigilar(carpeta, cada=20.0, dir_imagenes=None, veces=None, avisa=print):
    """Mira cada `cada` segundos si ha llegado algo y, si es así, lanza la vuelta y lo cuenta. `veces`: cuántas miradas (None: sin fin)."""
    import time
    n = 0
    while veces is None or n < veces:
        r = si_hay_cambios(carpeta, dir_imagenes)
        if r: avisa(f"vuelta lanzada ({r.get('disparador')}): {r}")
        n += 1
        if veces is None or n < veces: time.sleep(cada)
VISTA_DE_TIPO = {"satelite": "cenital", "ortofoto": "cenital", "mapa": "cenital", "plano": "dibujo", "dibujo": "dibujo", "maqueta": "maqueta", "foto": "suelo", "video": "recorrido",
                 "usuario": "texto", "documento": "texto"}          # lo que dijo una persona o un documento es un texto, no una foto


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


def aplicar_clasificacion(carpeta):
    """Si alguien ha contestado el encargo de clasificar (`clasificacion.json`: {quien, respuestas: [{id, es_el_edificio, vista, lado,
    partes}]}), se mete en la lista de fuentes (proceso/seleccion.aplicar_clasificacion: solo valores del vocabulario y piezas que
    existen) y se anota en el propio archivo qué entró, qué no y por qué. Unas respuestas ya aplicadas no se vuelven a aplicar.
    Devuelve una frase para el diario, o None si no había nada nuevo."""
    import hashlib, datetime
    from legado.proceso_antiguo.seleccion import aplicar_clasificacion as aplicar
    C, F = _lee(carpeta, "clasificacion.json"), _lee(carpeta, "fuentes.json")
    if not C or not F or not C.get("respuestas"): return None
    huella = hashlib.sha1(json.dumps(C["respuestas"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    if (C.get("aplicada") or {}).get("huella") == huella: return None
    ok, mal, dis = aplicar(F, C["respuestas"], C.get("quien") or "quien las miró")
    json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    C["aplicada"] = dict(huella=huella, fecha=datetime.datetime.now().isoformat(timespec="seconds"), aceptadas=ok, rechazadas=mal, discrepancias=dis)
    json.dump(C, open(os.path.join(carpeta, "clasificacion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return (f"Clasificación de {C.get('quien') or 'quien las miró'}: {ok} fuente{'s' if ok != 1 else ''} clasificada{'s' if ok != 1 else ''}"
            + (f"; {len(mal)} rechazada{'s' if len(mal) != 1 else ''} ({'; '.join(str(m['id']) + ': ' + m['motivo'] for m in mal[:3])})" if mal else "")
            + (f"; {len(dis)} no coincide{'n' if len(dis) != 1 else ''} con lo que ya se sabía ({'; '.join(d['id'] + ': ' + d['texto'] for d in dis[:3])})" if dis else "") + ".")


def aplicar_no_se_puede(carpeta):
    """Si quien mira una imagen contesta a un encargo que ahí no se puede (`no_se_puede.json`: {quien, respuestas: [{fuente, pieza,
    variables?, motivo}]}), se apunta en esa fuente de la lista (`no_sirve`), y el buscaminas ya no la propone para eso: pasa a la
    siguiente fuente, o pide buscar otra. Solo se aceptan fuentes y piezas que existen, y siempre con un motivo. Unas respuestas ya
    aplicadas no se vuelven a aplicar. Devuelve una frase para el diario, o None."""
    import hashlib, datetime
    C, F, T = _lee(carpeta, "no_se_puede.json"), _lee(carpeta, "fuentes.json"), _lee(carpeta, "tablero.json") or _lee(carpeta, "tablero_base.json") or {}
    if not C or not F or not C.get("respuestas"): return None
    huella = hashlib.sha1(json.dumps(C["respuestas"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    if (C.get("aplicada") or {}).get("huella") == huella: return None
    por = {im["id"]: im for im in F["imagenes"]}; piezas = {p["id"] for p in T.get("piezas", [])} | set(F.get("partes", [])); ok, mal = [], []
    for r in C["respuestas"]:
        im = por.get(r.get("fuente"))
        if not im or r.get("pieza") not in piezas or not str(r.get("motivo") or "").strip(): mal.append(dict(r, rechazo="fuente o pieza que no existe, o sin motivo")); continue
        n = dict(pieza=r["pieza"], variables=list(r.get("variables") or []), motivo=r["motivo"].strip(), quien=C.get("quien") or "quien la miró")
        if r.get("herramienta"): n["herramienta"] = r["herramienta"]   # no se puede con esa herramienta; con otra, quizá sí
        clave = lambda x: (x.get("pieza"), x.get("herramienta"), x.get("motivo"), tuple(x.get("variables") or []))      # quién lo firma no la hace otra
        if not any(clave(x) == clave(n) for x in im.setdefault("no_sirve", [])): im["no_sirve"].append(n); ok.append(r)        # en el diario, solo lo que entra ahora
    json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    C["aplicada"] = dict(huella=huella, fecha=datetime.datetime.now().isoformat(timespec="seconds"), aceptadas=len(C["respuestas"]) - len(mal), rechazadas=mal)
    json.dump(C, open(os.path.join(carpeta, "no_se_puede.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not ok: return f"Respuestas «no se puede» rechazadas: {len(mal)} (fuente o pieza que no existe, o sin motivo)." if mal else None
    return ("No se puede, según " + (C.get("quien") or "quien las miró") + ": " + "; ".join(f"{r['pieza']} en «{r['fuente']}» ({r['motivo'].strip()})" for r in ok[:4])
            + (f"; y {len(ok) - 4} más" if len(ok) > 4 else "") + (f". Rechazadas: {len(mal)}" if mal else "") + ".")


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
        sin_partes = [im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si" and not im.get("partes") and im.get("vista") not in ("texto", "recorrido")]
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
        if m["pieza"] not in {p["id"] for p in T["piezas"]}: P.append(f"medida {m.get('id')} de una pieza que no existe")
    E = _lee(carpeta, "tablero_estado.json") or {}; neg = [f"{v['pieza']}.{v['variable']}" for v in E.get("variables", []) if v["variable"] in ("W", "D", "H") and v["min"] is not None and v["min"] < -1e-6]
    if neg: P.append("tamaños que pueden salir negativos con lo que se sabe: " + ", ".join(neg))
    huerfanos = sorted(f for f in os.listdir(carpeta) if f.endswith(".json") and f not in CON_LECTOR and not f.startswith("plano_"))
    if huerfanos: P.append(f"{len(huerfanos)} archivos que el sistema actual no lee: " + ", ".join(huerfanos))
    return P


def que_toca(carpeta):
    """La pasada: lo que toca ya, en palabras. Primero lo de todo el proyecto (clasificar fuentes, levantar la forma si hay vídeo) y lo
    que se contradice; después, pieza a pieza y de lo grande a lo pequeño, la jugada que decide el buscaminas (proceso/buscaminas.py):
    con qué fuente y con qué herramienta, o dónde se para y por qué. Cada paso lleva `herramienta`, o `falta`, o `espera_a`."""
    T, E, F = _lee(carpeta, "tablero.json"), _lee(carpeta, "tablero_estado.json"), _lee(carpeta, "fuentes.json")
    from legado.proceso_antiguo.seleccion import pendiente
    sin_clasificar = sum(1 for im in (F or {}).get("imagenes", []) if pendiente(im))
    pasos = []
    if not F or not F.get("imagenes"): return [dict(pieza=None, falta="una lista de fuentes", texto="No hay lista de fuentes: lo primero es reunirlas.")]
    if sin_clasificar: pasos.append(dict(pieza=None, herramienta="clasificar", texto=f"Clasificar {sin_clasificar} fuentes (qué vista son y qué piezas enseñan): sin eso no se pueden elegir."))
    rec = [im for im in F["imagenes"] if im.get("vista") == "recorrido" and im.get("es_el_edificio") == "si"]; FJ = _lee(carpeta, "forma.json") or {}; FL = _lee(carpeta, "forma_lecturas.json") or {}
    for im in rec:                                                  # un vídeo alrededor del edificio: con él se levanta la forma (proceso/levantar_forma.py)
        if FJ.get("fuente") != im["id"]: pasos.append(dict(pieza=None, falta="cómo preparar el vídeo", fuente=im["id"], texto=f"Hay un vídeo «{im['id']}», pero forma.json no dice cómo prepararlo (qué parte del fotograma es imagen y qué rótulos tapar): sin eso no se puede levantar la forma."))
        elif FL.get("fuente") != im["id"] or "en_unidades" not in (FL.get("medido") or {}): pasos.append(dict(pieza=None, herramienta="levantar_forma", fuente=im["id"], texto=f"Levantar la forma con el vídeo «{im['id']}» y contrastarla con el tablero (python -m legado.proceso_antiguo.proyecto <proyecto> --forma <carpeta de trabajo> --video <archivos>)."))
        elif (FL.get("contraste") or {}).get("estado") == "no_cuadra": pasos.append(dict(pieza=None, falta="decidir", fuente=im["id"], texto="La forma levantada no cuadra con el tablero: " + " ".join(a["texto"] for a in FL.get("avisos", []) if a["tipo"] == "no_cuadra")))
        else: pasos.append(dict(pieza=None, fuente=im["id"], texto=f"Forma levantada con «{im['id']}»: {FL.get('resumen', '')}."))
    from legado.proceso_antiguo.buscaminas import jugadas as jugadas_del_buscaminas, por_pieza
    D, ctx = jugadas_del_buscaminas(T, E, F)
    pasos += [dict(pieza=None, falta="decidir", texto=d["texto"].rstrip(". ") + ". Hay que " + d["accion"] + ".") for d in D if d["tipo"] == "resolver"]
    return pasos + por_pieza(D, ctx)


def pasos_google_earth(T, pieza, variables):
    """Qué medir exactamente en Google Earth para cada variable que falta, dicho como lo hace quien mide, y cómo pasa su número al tablero:
    lo que va al tablero es `factor` × lo medido (de lado a lado se mide el ancho entero; el tablero guarda la mitad). Una pieza redonda
    se mide por su diámetro, una sola vez aunque falten su ancho, su fondo y su radio. Lo que va sobre otra pieza empieza donde acaba la de
    debajo: se mide el alto de esa."""
    P = {p["id"]: p for p in T["piezas"]}; p = P.get(pieza, {}); nom = p.get("nombre", pieza)
    redonda = p.get("forma") in ("cilindro", "revolucion")
    debajo = next((r["sobre"] for r in T.get("reglas", []) if r.get("tipo") == "apoya_sobre" and r.get("pieza") == pieza and r.get("sobre") in P), None)
    out, hechas = [], set()
    for v in variables:
        if v == "H":
            x = dict(variable="H", pide=f"el alto de {nom}", como=f"en 3D, con la regla: un punto al pie de {nom} y otro en su borde de arriba, justo encima; la distancia es el alto")
        elif v == "zt":
            x = dict(variable="zt", pide=f"la altura de lo más alto de {nom} sobre el terreno", como=f"en 3D, con la regla: un punto en el terreno junto al edificio y otro en lo más alto de {nom}, justo encima")
        elif v == "z" and debajo:                                         # empieza donde acaba la de debajo: se mide el alto de esa
            nd = P[debajo].get("nombre", debajo)
            x = dict(variable="H", pieza=debajo, pide=f"el alto de {nd}", como=f"en 3D, con la regla: un punto al pie de {nd} y otro en su borde de arriba, justo al lado de {nom} (de ahí arranca {nom})")
        elif v == "z":
            x = dict(variable="z", pide=f"a qué altura empieza {nom}", como=f"la altura del pie de {nom} sobre el terreno de alrededor (0 si arranca del suelo)")
        elif v in ("W", "D", "radio") and redonda:
            if "diametro" in hechas: continue
            hechas.add("diametro"); x = dict(variable="W", pide=f"el diámetro de {nom}", como=f"desde arriba, con la regla: de borde a borde de {nom}, pasando por el centro")
        elif v == "W": x = dict(variable="W", pide=f"el ancho de {nom}", como=f"desde arriba, con la regla: lo largo de su fachada principal, de esquina a esquina")
        elif v == "D": x = dict(variable="D", pide=f"el fondo de {nom}", como=f"desde arriba, con la regla: de su fachada principal a la de atrás, en perpendicular")
        elif v == "semiancho": x = dict(variable="semiancho", factor=0.5, pide=f"el ancho de {nom} de lado a lado", como=f"desde arriba, con la regla: de un lado a otro por su parte más ancha, en perpendicular a hacia donde mira (el modelo guarda la mitad)")
        elif v == "largo": x = dict(variable="largo", pide=f"el largo de {nom}", como=f"desde arriba, con la regla: de su frente a su punta de atrás, por el centro")
        else: continue
        x.setdefault("factor", 1.0); x.setdefault("pieza", pieza); x["id"] = f"{x['pieza']}.{x['variable']}"
        if x["id"] not in hechas: hechas.add(x["id"]); out.append(x)
    return out


def encargos(carpeta, T, E, F):
    """Todo lo que el algoritmo le pide al agente (una persona en la pantalla o un modelo que mira la imagen), en una lista. Sale de la
    pasada, es decir, del buscaminas (proceso/buscaminas.py): un encargo por cada paso que TOCA con una herramienta que necesita que
    alguien mire una imagen; nada de lo que la pasada no pide. Cada encargo dice en qué imagen, qué señalar exactamente, en qué archivo
    del proyecto se deja la respuesta (`responde_en`) y con qué forma (`respuesta`); la vuelta siguiente del comando del proyecto la lee.
    Lo que se para (falta una fuente, una pieza de referencia o una herramienta) no es un encargo: lo dice la pasada, y lo que hay que
    buscar va en las peticiones al buscador (jugadas.json)."""
    from legado.proceso_antiguo import situar
    from legado.proceso_antiguo.seleccion import encargo_de_clasificar
    from legado.proceso_antiguo.jugadas import CARA_DICHA
    nombre = {p["id"]: p.get("nombre", p["id"]) for p in T["piezas"]}; forma = {p["id"]: p.get("forma") for p in T["piezas"]}
    detalle = {(e["pieza"], e["referencia"]): e for e in situar.encargos(T, E, F) if e.get("referencia")}      # lo que hay que señalar para situar, dicho en detalle
    out = []
    for q in que_toca(carpeta):
        h = q.get("herramienta")
        if h == "clasificar":
            c = encargo_de_clasificar(T, E, F)
            out.append(dict(id="clasificar", herramienta=h, fuentes=c["pendientes"], piezas=c["piezas"], preguntas=c["preguntas"], texto=q["texto"], responde_en=RESPONDE_EN[h],
                            marcar=["de cada imagen: si es el edificio, qué tipo de vista es, desde qué lado, y cuáles de estas piezas se ven (aunque sea en parte)"],
                            respuesta=dict(quien="quién las ha mirado (una persona o un modelo)", respuestas="[{id, es_el_edificio, vista, lado, partes: [ids de piezas]}]")))
            continue
        if not h and q.get("google_earth") and q.get("pieza"):           # se para: siempre queda medirlo en Google Earth (lo hace quien usa el sistema, con su regla)
            de_fachada = next((p.get("cara") for p in T["piezas"] if p["id"] == q["pieza"] and p.get("dentro_de")), None) in ("frente", "lado")
            vs = [] if de_fachada else [v for v in q.get("variables", []) if v in ("H", "W", "D", "largo", "semiancho", "radio", "z", "zt")]      # lo de una fachada no se ve desde arriba
            pasos = pasos_google_earth(T, q["pieza"], vs) if vs else []
            if pasos:
                i = q["pieza"]; nom = nombre.get(i, i); que = " y ".join(x["pide"] for x in pasos)
                out.append(dict(id=f"medir_en_google_earth:{i}", herramienta="medir_en_google_earth", pieza=i, foto=None, texto=f"{nom}: medir en Google Earth {que}.", responde_en=RESPONDE_EN["medir_en_google_earth"],
                                marcar=[f"{x['pide']}: {x['como']}" for x in pasos], pasos=pasos,
                                respuesta=dict(quien="quién ha medido", medidas="[{pieza y variable de cada paso, valor: metros (lo medido × factor del paso), margen: metros (lo que dudas), como: en una frase}]"),
                                si_no_se_puede=dict(responde_en="no_se_puede.json", respuesta=dict(fuente="google_earth", pieza=i, variables=[x["variable"] for x in pasos], motivo="por qué no se puede, en una frase"))))
            continue
        if h not in RESPONDE_EN or not q.get("pieza"): continue
        i, ref, f = q["pieza"], q.get("referencia"), q.get("fuente"); nom, nref = nombre.get(i, i), nombre.get(ref, ref)
        e = dict(id=f"{h}:{i}" + (f":{ref}" if ref else ""), herramienta=h, pieza=i, foto=f, referencia=ref, texto=q["texto"], responde_en=RESPONDE_EN[h])
        if h == "abatir":
            e.update(cara=q["cara"], mide=q["mide"], marcar=[f"las cuatro esquinas de {CARA_DICHA[q['cara']]} de {nref}, en este orden: {ESQUINAS}",
                                                        f"de {nom}: sus bordes izquierdo y derecho y, si se ven, el de abajo y el de arriba (si no se ven los bordes, su centro)"],
                     respuesta=dict(foto=f, pieza=ref, cara_del_tablero=q["cara"], referencia_px="[[x, y] × 4, en ese orden]", marcas=f"[{{pieza: {i}, que: izquierda | derecha | abajo | arriba | centro, px: [x, y]}}]"))
        elif h == "situar":
            d = detalle.get((i, ref)) or {}
            e.update(marcar=d.get("marcar") or [f"las dos caras de {nref} que se ven en esquina, a grandes rasgos (cuatro esquinas cada una)", f"el pie de su esquina de delante a la izquierda de {nom}, o la esquina de su pie que se vea"],
                     aviso=d.get("aviso"), respuesta=dict(foto=f, referencia=ref, frente_px=f"[las cuatro esquinas de la cara de frente de {nref}: {ESQUINAS}]", lado_px="[ídem, las de la cara del costado]",
                                                           puntos=f"[{{pieza: {i}, punto: pie_delante_izq | pie_delante_der | pie_detras_izq | pie_detras_der, px: [x, y], nivel: {{pieza: …, variable: z | zt}}}}]"))
        elif h == "leer_cajas":
            e.update(marcar=[f"las dos caras de {nom} que se ven en esquina: las cuatro esquinas de cada una, en este orden: {ESQUINAS}"],
                     respuesta=dict(foto=f, pieza=i, frente_px="[[x, y] × 4]", lado_px="[[x, y] × 4]", pie_oculto="true si su pie no se ve", escala="ancho"))
        elif h == "medir_anillos":
            e.update(marcar=[f"de {nref} (la referencia) y de {nom}: los extremos izquierdo y derecho de su borde de abajo o del de arriba y, si se ve, su punto más cercano"],
                     respuesta=dict(foto=f, tamano="[ancho, alto] de la foto en píxeles", conjunto=f"[{{pieza: {ref} o {i}, borde: arriba | abajo, marcas: {{izq: [x, y], der: [x, y], cerca?: [x, y]}}}}]"))
        elif h == "leer_alzado":
            from legado.proceso_antiguo.tablero import NOMBRE as NV
            k = q.get("escala_de"); fac = 2 if k in ("semiancho", "radio") else 1
            redonda = forma.get(i) in ("cilindro", "revolucion")
            dicho = "su diámetro" if k == "radio" or (k == "W" and redonda) else {"semiancho": "su ancho de lado a lado"}.get(k, NV.get(k, k))
            lateral = q.get("vista_de") == "costado"
            e.update(marcar=[f"los dos pies de {nom}, sobre su línea de suelo: los extremos de {dicho}, que la planta ya da y hace de escala",
                             f"lo más alto de {nom} en ese mismo plano" + (", su frente y su fondo por separado (para ver cuánto baja hacia atrás)" if lateral else " (la cima del arco, si es un arco)")
                             + (": al ser redonda, los pies y lo alto se toman en sus bordes izquierdo y derecho, no en el centro" if redonda else ""),
                             "si se ven, dos verticales (marcos, juntas, aristas) y dos horizontales (la línea del suelo, un dintel): sirven para comprobar que la foto está de frente",
                             "todo lo señalado tiene que estar en el mismo plano que la escala; lo que esté más cerca o más lejos sale a otra escala"],
                     respuesta=dict(foto=f, pieza=i, vista="frente | costado | detras", tamano="[ancho, alto] de la foto en píxeles", escala=dict(variable=k, factor=fac),
                                    base="[[x, y], [x, y]]", puntos="[{variable: H, punto: [x, y]}" + (", {variable: H_trasera, punto: [x, y]}]" if lateral else "]"),
                                    simetrica="true si es un arco simétrico", verticales="[[x0, y0, x1, y1], …]", horizontales="[[x0, y0, x1, y1], …]"))
        elif h == "leer_plano":
            e.update(marcar=[f"en el dibujo, el rectángulo que ocupa {nom}: sus bordes izquierdo, de arriba, derecho y de abajo, en píxeles del dibujo (el que no se vea, vacío)"],
                     respuesta=dict(plano=f, piezas={i: "[izquierda, arriba, derecha, abajo]"}))
        elif h == "objeto_de_escala":
            from legado.proceso_antiguo.tablero import NOMBRE as NV
            vs = [v for v in q.get("variables") or [] if v in ("H", "W", "D", "largo", "semiancho", "radio")]
            e.update(marcar=[f"los dos extremos de cada {('objeto de tamaño conocido')} que se vea junto a {nom} (de una persona, el pie y la cabeza; de un coche o una furgoneta, el suelo y el techo), y qué es (de qué modelo, si se reconoce)",
                             f"los dos extremos de lo que se mide de {nom} ({' y '.join(NV.get(v, v) for v in vs)}): si es un alto, su base y su punto más alto"],
                     respuesta=dict(foto=f, pieza=i, que=" | ".join(vs), pieza_px="[[x, y], [x, y]]", objetos="[{objeto: persona_adulta | turismo_alto | furgoneta_techo_alto | puerta_paso | …, px: [[x, y], [x, y]]}]",
                                    profundidad="junto | delante | detras (dónde está el objeto respecto a lo que se mide)"))
        elif h == "vista_arriba":
            vs = q.get("variables") or ["x", "W", "y", "D"]; k = next((v for v in vs if v in ("radio", "W", "D")), None)      # de un círculo sale su diámetro: vale para el ancho, el fondo o el radio
            redonda = forma.get(i) in ("cilindro", "revolucion") and k is not None                                          # su posición, en cambio, se lee como cualquier otra
            e.update(marcar=["en la vista desde arriba, " + (f"tres puntos o más del borde de {nom}" + ("" if redonda else ", para leer dónde está su centro") if forma.get(i) in ("cilindro", "revolucion") else f"las cuatro esquinas de la planta de {nom}")],
                     respuesta=dict(circulos=f"[{{pieza: {i}, variable: {k}, factor: {1 if k == 'radio' else 2}, pista: {{centro_m: [x, y], radio_m: r}}}}]") if redonda
                               else dict(lecturas_declaradas=f"[{{pieza: {i}, variable: {' | '.join(vs)}, valor: metros, margen: metros, fuente: {f}}}]"))
        e["si_no_se_puede"] = dict(responde_en="no_se_puede.json", respuesta=dict(fuente=f, pieza=i, variables=q.get("variables") or [], herramienta=h, motivo="por qué no se puede, en una frase"))
        out.append(e)
    return out


def diario(carpeta, antes, E, T, notas=(), disparador="proyecto"):
    """El diario del buscaminas: qué ha cambiado en esta pasada respecto a la anterior, en frases (qué dato pasa a saberse o a cerrarse,
    qué contradicción aparece o se resuelve, qué medidas nuevas han entrado y de qué lector). Se añade a `diario.json`; si no ha cambiado
    nada y la última vuelta tampoco cambió nada, solo se actualiza su fecha."""
    import datetime
    from legado.proceso_antiguo.tablero import NOMBRE as NV
    D = _lee(carpeta, "diario.json") or dict(formato=1, vueltas=[]); frases = []
    viejo = {(v["pieza"], v["variable"]): v for v in ((antes or {}).get("estado") or {}).get("variables", [])}; nombre = {p["id"]: p.get("nombre", p["id"]) for p in T["piezas"]}
    ancho = lambda v: (v["max"] - v["min"]) if v and v.get("min") is not None else None; por = {}
    girada = {p["id"] for p in T["piezas"] if p.get("girada")}            # de una pieza girada, el ancho, el fondo y la posición en los ejes del tablero no son suyos: no se cuentan
    for v in E["variables"]:
        if v["variable"] in ("xc", "yc") and v["pieza"] in nombre and v["estado"] == "niebla": continue
        if v["pieza"] in girada and v["variable"] in ("x", "y", "W", "D"): continue
        k = (v["pieza"], v["variable"]); a = viejo.get(k); que = NV.get(v["variable"], v["variable"])
        if a is None and viejo: por.setdefault(v["pieza"], []).append(f"aparece {que} ({v['estado']})")
        elif a and a["estado"] != v["estado"]: por.setdefault(v["pieza"], []).append(f"{que}: de {a['estado']} a {v['estado']}" + (f" ({v['min']:.2f}–{v['max']:.2f} m)" if v.get("min") is not None else ""))
        elif a and ancho(a) and ancho(v) is not None and ancho(v) < 0.75 * ancho(a): por.setdefault(v["pieza"], []).append(f"{que} se estrecha de {ancho(a):.2f} a {ancho(v):.2f} m")
    frases += [n for n in notas if n]                                # lo que ha entrado por otra vía (una clasificación contestada)
    for p, cs in por.items(): frases.append(f"{nombre.get(p, p)}: " + "; ".join(cs) + ".")
    clave = lambda m: (m.get("tipo"), m.get("pieza"), m.get("variable"), json.dumps(m.get("variables")), m.get("regla"))      # una contradicción es la misma aunque cambie cómo se cuenta
    mv = {clave(m): m["texto"] for m in ((antes or {}).get("estado") or {}).get("minas", [])}; mn = {clave(m): m["texto"] for m in E.get("minas", [])}
    frases += [f"Nueva contradicción: {mn[k]}" for k in sorted(set(mn) - set(mv), key=str)] + [f"Ya no se contradicen: {mv[k]}" for k in sorted(set(mv) - set(mn), key=str)]
    ids = {m.get("id") for m in ((antes or {}).get("tablero") or {}).get("medidas", [])}; nuevas = {}
    for m in T["medidas"]:
        if m.get("id") not in ids: nuevas[m.get("lector") or m.get("metodo") or "?"] = nuevas.get(m.get("lector") or m.get("metodo") or "?", 0) + 1
    if antes and antes.get("tablero") and nuevas: frases.append("Medidas nuevas: " + ", ".join(f"{n} de {l}" for l, n in sorted(nuevas.items())) + ".")
    clave_r = lambda r: (r.get("fuente"), tuple(r.get("piezas", [])), r.get("herramienta"), r.get("motivo"))
    ya_r = {clave_r(r) for r in ((antes or {}).get("tablero") or {}).get("rechazadas", [])}
    for r in T.get("rechazadas", []):
        if antes and antes.get("tablero") is not None and clave_r(r) not in ya_r:
            frases.append(f"Respuesta rechazada por el algoritmo ({r.get('herramienta')}, {', '.join(nombre.get(q, q) for q in r.get('piezas', []))} en «{r.get('fuente')}»): {r.get('motivo')}.")
    fa, fn = ((antes or {}).get("forma") or {}).get("contraste", {}).get("estado"), (_lee(carpeta, "forma_lecturas.json") or {}).get("contraste", {}).get("estado")
    if fn and fa != fn: frases.append(f"La forma levantada con vídeo pasa a: {fn.replace('_', ' ')}.")
    resumen = f"{', '.join(f'{n} {k}' for k, n in sorted(E['resumen'].items()))}; {len(E.get('minas', []))} contradicciones"
    if not antes or not antes.get("estado"): frases = [f"Primera pasada: {resumen}."]
    elif not D.get("vueltas"): frases = [f"Empieza el diario: {resumen}."] + frases
    ahora = datetime.datetime.now().isoformat(timespec="seconds"); V = D.setdefault("vueltas", [])
    if not frases:
        if V and V[-1].get("frases") == ["Nada nuevo: el tablero sigue igual."]: V[-1].update(fecha=ahora, disparador=disparador)
        else: V.append(dict(fecha=ahora, disparador=disparador, frases=["Nada nuevo: el tablero sigue igual."]))
    else: V.append(dict(fecha=ahora, disparador=disparador, frases=frases))
    D["vueltas"] = V[-60:]; D["entradas"] = huellas(carpeta)                # la huella de las entradas: para saber, la próxima vez, si ha llegado algo
    json.dump(D, open(os.path.join(carpeta, "diario.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return V[-1]


def ejecutar(carpeta, dir_imagenes=None, salida=None, vueltas=4, forma_trabajo=None, videos=(), disparador="proyecto"):
    """forma_trabajo: carpeta de trabajo de la forma (fuera del repositorio). Con vídeos, o con fotos ya preparadas y sin nube, se
    levanta la forma (lo caro); con la nube, se mide. Haya o no carpeta de trabajo, lo medido se contrasta en cada vuelta con el tablero."""
    unificar_fuentes(carpeta); clasificada = aplicar_clasificacion(carpeta); no_se_puede = aplicar_no_se_puede(carpeta)
    antes_de_empezar = dict(estado=_lee(carpeta, "tablero_estado.json"), tablero=_lee(carpeta, "tablero.json"), forma=_lee(carpeta, "forma_lecturas.json"))
    from legado.proceso_antiguo import al_tablero, leer_cajas, situar, jugadas, planos_tablero, levantar_forma, alzado
    from proceso import revolucion, tres_vistas
    from legado.proceso_antiguo.tablero import resolver
    try: tres_vistas.leer_proyecto(carpeta)                         # lo que dicen las tres vistas (planta, frontal y lateral) no depende del tablero: se lee una vez
    except Exception as e: print(f"  las tres vistas no se han podido leer: {e}")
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
        alzado.leer_proyecto(carpeta)                               # fotos leídas como alzados, con la escala de una medida de la planta
        levantar_forma.al_dia(carpeta)                              # lo medido en la forma, contrastado con el tablero de esta vuelta
    P = planos_tablero.dibujables(T, E); escribe("planos_tablero.json", P)
    escribe("encargos.json", dict(formato=1, encargos=encargos(carpeta, T, E, lee("fuentes.json"))))
    diario(carpeta, antes_de_empezar, E, T, notas=[clasificada, no_se_puede], disparador=disparador)
    from proceso import cadena
    try: cadena.escribir(carpeta)                                   # la cadena de mando: qué método, con qué fuente y en qué orden, pieza a pieza
    except Exception as e: print(f"  la cadena no se ha podido decidir: {e}")
    ed = lee("edificio.json") or {}; FL = lee("forma_lecturas.json"); J = jugadas.peticiones(T, E, lee("fuentes.json"), nombres=[ed["nombre"]] if ed.get("nombre") else []) + jugadas.de_la_forma(FL)
    escribe("jugadas.json", dict(formato=1, resumen=jugadas.resumen(J), caras_para_abatir=jugadas.caras_listas(E, T["piezas"]), peticiones=J, en_espera=jugadas.en_espera(E),
                                 forma=dict(resumen=FL.get("resumen"), avisos=FL.get("avisos", [])) if FL else None))
    if salida:
        os.makedirs(salida, exist_ok=True); nombre = os.path.basename(os.path.normpath(carpeta)); planos_tablero.dibujar(P, os.path.join(salida, nombre + ".png"))
        m, _ = planos_tablero.volumen(T, E)
        if m is not None: m.export(os.path.join(salida, nombre + ".stl"))
    return dict(disparador=disparador, vueltas=vuelta + 1, resumen=E["resumen"], peticiones=jugadas.resumen(J), minas=len(E["minas"]), encargos=len((lee("encargos.json") or {}).get("encargos", [])),
                forma=(FL or {}).get("resumen"))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    def opcion(nombre, varias=False):
        if nombre not in sys.argv: return [] if varias else None
        v = []
        for a in sys.argv[sys.argv.index(nombre) + 1:]:
            if a.startswith("--") or (v and not varias): break
            v.append(a)
        return v if varias else (v[0] if v else None)
    forma_trabajo, videos = opcion("--forma"), opcion("--video", varias=True)
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != forma_trabajo and a not in videos]
    if "--vigilar" in sys.argv:                                     # se queda mirando: cada vez que llega una respuesta o una fuente, lanza la vuelta
        cada = opcion("--vigilar"); vigilar(args[0], float(cada) if cada and cada.replace(".", "", 1).isdigit() else 20.0, args[1] if len(args) > 1 and args[1] != cada else None); sys.exit(0)
    if "--si-hay-cambios" in sys.argv:
        r = si_hay_cambios(args[0], args[1] if len(args) > 1 else None); print(r if r else "Nada nuevo que leer: no se lanza la vuelta."); sys.exit(0)
    if "--comprobar" not in sys.argv and "--que-toca" not in sys.argv: print(ejecutar(args[0], args[1] if len(args) > 1 else None, args[2] if len(args) > 2 else None, forma_trabajo=forma_trabajo, videos=videos))
    if "--que-toca" in sys.argv:
        for q in que_toca(args[0]): print("  TOCA:" if q.get("herramienta") else "  PARADO:" if q.get("falta") else "  ·", q["texto"])
    else:
        for p in comprobar(args[0]): print("  NO CUADRA:", p)
