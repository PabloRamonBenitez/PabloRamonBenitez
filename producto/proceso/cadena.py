"""La cadena de mando: qué método usar para cada pieza de un edificio, con qué fuente y en qué orden. Sirve para cualquier edificio.

Junta las partes que ya existen y que hasta ahora trabajaban cada una por su lado:
  - elegir las fuentes (proceso/seleccion.py): para cada vista de cada pieza, la que mejor la enseña;
  - la planta de cubiertas con las medidas de Google Earth o de un plano acotado (la que no se deforma y da los metros);
  - los alzados: un plano acotado, una foto casi de frente (proceso/alzado.py) o una fachada en perspectiva abatida (proceso/abatir.py);
  - tres vistas → volumen (proceso/tres_vistas.py), con el modo que pide la forma de la pieza;
  - el buscaminas (proceso/buscaminas.py) para lo que queda: detalles por referencia y segundas fuentes;
  - las comprobaciones: cada medida del tablero que no se ha usado como escala se compara con el volumen;
  - las FORMAS INVENTADAS: las piezas que usan un trazo «construido» o «supuesto», que ninguna foto ha visto (se dicen para leerlas);
  - los BORDES de las fotos con cámara (bordes_fotos.json): cada borde marcado se compara con la arista del volumen en esa cámara (recto
    contra curvo, esquinas, separación; proceso/bordes.py), cada vez que se rehace la cadena y en todas las fotos, no solo en la que tocaba.

Se trabaja de lo grande a lo pequeño: primero las piezas que no dependen de otra, luego las que van dentro o encima, y los huecos y
detalles al final, sobre el alzado ya puesto. Las partes pueden ir solas, juntas o en cadena: si hay un plano acotado, manda; si no, la
foto casi de frente con la escala de la planta; si no la hay, el abatimiento; si falta la vista de lado, la extrusión con el fondo medido.

Lee: tablero.json y tablero_estado.json, fuentes.json, planos.json, google_earth.json, vistas_arriba.json, tres_vistas.json y bordes_fotos.json.
Escribe: cadena.json. Uso (desde producto/): python -m proceso.cadena casos/<edificio> [--detalle CARPETA_DE_FOTOS [--restar]]
  --detalle busca y ejecuta el siguiente nivel de detalle (ventanas y puertas sobre cada alzado con foto a mano)."""
import json, os, sys

VISTAS = ("planta", "frontal", "lateral")
EJES_DE = {"planta": ("X", "Y"), "frontal": ("X", "Z"), "lateral": ("Y", "Z")}
LADOS_DE = {"frontal": ("frente", "detras"), "lateral": ("costado",)}
NO_MIDEN = ("obra", "detalle", "interior", "recorrido", "texto")
DICHO = {"planta": "la planta de cubiertas", "frontal": "el alzado frontal", "lateral": "el alzado lateral"}


def _lee(carpeta, nombre):
    r = os.path.join(carpeta, nombre)
    if not os.path.exists(r): return None
    if nombre == "tres_vistas.json":                                     # con sus detalles (detalles.json) y los supuestos en su valor (specs/E6)
        from .tres_vistas import leer
        return leer(r)
    return json.load(open(r, encoding="utf-8"))


def _ve(im, pieza): return any(pieza in str(p).split("|") for p in im.get("partes", []))


def _ejes_plano(pl):
    e = pl.get("ejes") or {}; return {e.get("h"), e.get("v")} - {None}


# ---------- 1. las fuentes de cada vista ----------
def fuentes_para_vista(fuentes, planos, pieza, vista, epoca=None):
    """Las fuentes que pueden dar una vista de una pieza, de la mejor a la peor, cada una con el método que pide y por qué.
    Un plano acotado manda; luego las fotos que miran esa vista de frente; luego las que la ven en escorzo (se abaten)."""
    from legado.proceso_antiguo.seleccion import finura, nombre_de
    eje = set(EJES_DE[vista]); out = []
    for pl in (planos or {}).get("planos", []):
        if _ejes_plano(pl) == eje and (pieza in (pl.get("piezas") or {}) or not pl.get("piezas")):
            out.append(dict(fuente=pl["id"], metodo="plano acotado", finura_m=0.05, porque=f"el plano «{pl.get('titulo', pl['id'])}» dibuja esa vista con sus cotas: la escala sale de ellas"))
    vistos = set()
    for im in (fuentes or {}).get("imagenes", []):
        if im.get("es_el_edificio") != "si" or im.get("vista") in NO_MIDEN or not _ve(im, pieza): continue
        if im["id"] in vistos or (im.get("misma_que") and im["misma_que"] in vistos): continue        # la misma imagen con dos nombres: una vez
        vistos.update({im["id"], im.get("misma_que")} - {None})
        f = [finura(im, e) for e in EJES_DE[vista]]
        if any(x is None for x in f): continue
        v, lado = im.get("vista"), im.get("lado")
        if vista == "planta":
            if v != "cenital": continue
            metodo, porque = "vista desde arriba", "se ve desde arriba: la planta de cubiertas tiene al menos un plano sin deformar"
        elif lado in LADOS_DE[vista] and v == "suelo":
            metodo, porque = "alzado casi de frente", f"está hecha desde {('delante' if lado == 'frente' else 'detrás') if vista == 'frontal' else 'el costado'}: se lee como alzado, con la escala de la planta"
        elif lado == "esquina" or v == "aerea_oblicua" or (lado in LADOS_DE[vista] and v != "suelo"):
            metodo, porque = "abatimiento", "ve la fachada en escorzo: se abate un rectángulo de ella con su ancho de la planta, y su alto sale de la perspectiva"
        elif lado is None and v == "suelo":
            metodo, porque = "por clasificar", "no se sabe todavía desde qué lado está hecha: hay que mirarla"
        else: continue
        propia = bool(epoca) and str(im.get("año") or im.get("epoca")) == str(epoca)
        out.append(dict(fuente=im["id"], metodo=metodo, finura_m=round(max(f), 2), de_la_epoca=propia, porque=f"{nombre_de(im)}: {porque}"))
    orden = {"plano acotado": 0, "vista desde arriba": 1, "alzado casi de frente": 1, "abatimiento": 2, "por clasificar": 3}
    out.sort(key=lambda c: (orden[c["metodo"]], c["finura_m"], not c.get("de_la_epoca")))
    return out


def planta_de_lugar(carpeta, fuentes):
    """De dónde sale la planta de cubiertas de todo el edificio: las capturas de Google Earth con medidas, si las hay; si no, la vista de
    satélite con su escala; si no, la vista cenital mejor. Todas las piezas grandes se trazan sobre la misma, cada una con su frente."""
    G = _lee(carpeta, "google_earth.json"); A = _lee(carpeta, "vistas_arriba.json")
    if G and G.get("medidas"): return dict(fuente="google_earth", metodo="captura de Google Earth con medidas", porque=f"{len(G['medidas'])} medidas de Google Earth hechas sobre la vista desde arriba: dan la escala")
    if A: return dict(fuente="vistas_arriba", metodo="vista de satélite con su escala", porque="la escala sale de la proyección del mapa (metros por píxel)")
    cen = [im for im in (fuentes or {}).get("imagenes", []) if im.get("vista") == "cenital" and im.get("es_el_edificio") == "si"]
    if cen: return dict(fuente=cen[0]["id"], metodo="vista cenital", porque="se ve desde arriba; falta una medida en metros para la escala")
    return dict(fuente=None, metodo="falta", porque="no hay vista desde arriba: hay que pedir una captura de Google Earth con una medida")


# ---------- 2. el modo de volumen de cada forma ----------
# formas geométricas generales (Pablo, C77: formas conocidas, no piezas a medida de un edificio)
REDONDAS = ("cilindro", "revolucion", "cono_recto", "esfera", "tambor", "disco")
REGLADAS = ("cono", "reglada", "tronco_arcos", "concha")         # superficies hechas de rectas (lo de «concha» y «tronco de arcos» se lee como esto)


def modo_de_volumen(forma, tiene_lateral):
    """Cómo se saca el volumen según la forma geométrica de la pieza y las vistas que hay. Formas generales: redonda (de revolución),
    reglada (de rectas: un cono, una concha con un borde recto), caja o prisma. Un barrido que pasa de una sección a otra distinta no se
    propone nunca: se inventa la superficie de en medio y dobla las rectas (C18, C34)."""
    if forma in REDONDAS: return "barrido por la altura", "es redonda: la planta da la forma (un círculo) y el alzado, cuánto mide a cada altura"
    if forma in REGLADAS:
        if tiene_lateral: return "cono (del vértice a sus bordes, todo rectas)", "es una superficie de rectas: sus bordes salen de dos vistas cada uno (la forma en una, su plano de canto en otra) y entre ellos todo son rectas"
        return "cono, con supuesto", "es una superficie de rectas, pero falta el lateral: el vértice queda supuesto en fondo y altura"
    if tiene_lateral: return "intersección de las tres vistas", "lo que las tres vistas permiten a la vez"
    return "extrusión del alzado", "un alzado y el fondo medido en la planta (un alzado y unas medidas → volumen)"


# ---------- 3. la cadena entera ----------
def _orden_de_piezas(T, E):
    """De lo grande a lo pequeño: por nivel del tablero, y si no lo hay, por cuántas piezas hay por encima (dentro de quién va)."""
    niv = {}
    for n in (E or {}).get("niveles", []) or []:
        if isinstance(n, dict): niv[n.get("pieza")] = n.get("nivel", 9)
    madre = {p["id"]: p.get("dentro_de") for p in T["piezas"]}
    def prof(i, k=0): return k if not madre.get(i) or k > 6 else prof(madre[i], k + 1)
    return sorted((p for p in T["piezas"] if p.get("forma") or p.get("dentro_de")), key=lambda p: (niv.get(p["id"], prof(p["id"])), p["id"]))


def _medidas_tres_vistas(carpeta):
    """De tres_vistas.json: qué piezas del tablero están ya trazadas, con qué vistas y fuentes, y lo que mide su volumen."""
    D = _lee(carpeta, "tres_vistas.json")
    if not D: return {}, None
    from .tres_vistas import construir, _caja, trazo
    try: S = construir(D)
    except Exception as e: return {}, f"las tres vistas no se pueden construir: {e}"
    por = {}
    for p in D["piezas"]:
        t = p.get("tablero")
        if not t or p["id"] not in S["piezas"]: continue
        nombres = list(p.get("guias", [])) + list(p.get("recortes", [])) + [p.get("trazo")] + ([p["seccion"]] if isinstance(p.get("seccion"), str) else [x["trazo"] for x in p.get("seccion") or []])
        vs = {trazo(D, n)[1]: D["vistas"][D["trazos"][n]["vista"]].get("fuente") for n in nombres if n in D.get("trazos", {})}
        import numpy as np
        from .tres_vistas import paso_de_marco, marco_de_pieza, lugar
        M = np.vstack([paso_de_marco(D, marco_de_pieza(D, p), lugar(D)), [0, 0, 0, 1]]); propio = S["piezas"][p["id"]].transform(np.linalg.inv(M)[:3])   # en los ejes de su frente
        a, b = _caja(propio); d = por.setdefault(t, dict(piezas=[], vistas={}, desde=[9e9] * 3, hasta=[-9e9] * 3))
        d["piezas"].append(p.get("nombre", p["id"])); d["vistas"].update(vs)
        d["desde"] = [min(x, float(y)) for x, y in zip(d["desde"], a)]; d["hasta"] = [max(x, float(y)) for x, y in zip(d["hasta"], b)]
    return por, None


def comprobar(var_tablero, trazada):
    """Lo que dice el tablero de una pieza frente a lo que mide su volumen de tres vistas: ancho, fondo y alto. Solo lo que el tablero
    sabe con alguna fuente (acotado o cerrado); un supuesto no comprueba nada."""
    if not trazada: return []
    tam = [h - d for d, h in zip(trazada["desde"], trazada["hasta"])]; out = []
    sabe = lambda var: (var_tablero.get(var) or {}).get("estado") in ("acotada", "cerrada") and (var_tablero.get(var) or {}).get("min") is not None
    altura = ("zt", 2, "coronación", trazada["hasta"][2]) if sabe("zt") and sabe("z") and (var_tablero["z"]["max"] > 1.0) else ("H", 2, "alto", tam[2])     # si la pieza no arranca del suelo, se compara su coronación
    for var, k, nombre, aqui in (("W", 0, "ancho", tam[0]), ("D", 1, "fondo", tam[1]), altura):
        v = var_tablero.get(var)
        if not sabe(var): continue
        lo, hi = v["min"], v["max"]; holgura = max(0.5, 0.05 * aqui)
        out.append(dict(que=nombre, tres_vistas=round(aqui, 2), tablero=[round(lo, 2), round(hi, 2)], cuadra=lo - holgura <= aqui <= hi + holgura))
    return out


def cadena(carpeta):
    """La decisión entera para un edificio. Devuelve un diccionario: el lugar, y por cada pieza (de lo grande a lo pequeño) sus tres
    vistas con la fuente y el método elegidos, el modo de volumen, si ya está trazada, lo que comprueba y lo siguiente que toca."""
    from legado.proceso_antiguo.tablero import resolver
    T = _lee(carpeta, "tablero.json")
    if not T: raise ValueError(f"{carpeta}: no hay tablero.json; ejecuta antes  python -m legado.proceso_antiguo.proyecto {carpeta}")
    E = _lee(carpeta, "tablero_estado.json") or resolver(T).informe(); F = _lee(carpeta, "fuentes.json") or {}; P = _lee(carpeta, "planos.json") or {}
    epoca = (T.get("epoca") or {}).get("valor") if isinstance(T.get("epoca"), dict) else T.get("epoca")
    V = {}
    for v in E.get("variables", []): V.setdefault(v["pieza"], {})[v["variable"]] = v
    trazadas, aviso = _medidas_tres_vistas(carpeta)
    siguiente = {}
    try:
        from legado.proceso_antiguo.buscaminas import jugadas, por_pieza
        D, ctx = jugadas(T, E, F); siguiente = {x["pieza"]: x for x in por_pieza(D, ctx)}
    except Exception as e: aviso = (aviso + "; " if aviso else "") + f"el buscaminas no ha podido decidir: {e}"
    lugar = planta_de_lugar(carpeta, F); piezas = []
    for p in _orden_de_piezas(T, E):
        i = p["id"]; vistas = {}
        for vista in VISTAS:
            c = fuentes_para_vista(F, P, i, vista, epoca)
            vistas[vista] = dict(elegida=c[0] if c else None, otras=[x["fuente"] for x in c[1:4]], para_comprobar=c[1]["fuente"] if len(c) > 1 else None)
        if lugar["fuente"] and (not vistas["planta"]["elegida"] or lugar["fuente"] == "google_earth"):     # con medidas de Google Earth, la planta sale de ahí; la vista de satélite, para comprobar
            antes = vistas["planta"]["elegida"]; vistas["planta"]["elegida"] = dict(fuente=lugar["fuente"], metodo=lugar["metodo"], porque=lugar["porque"])
            if antes: vistas["planta"]["para_comprobar"] = antes["fuente"]
        dentro = p.get("dentro_de") and p.get("cara")
        if dentro:
            modo, porque_modo = "hueco o detalle en el alzado de su pieza madre", f"está en la cara {p['cara']} de {p['dentro_de']}: se coloca por referencia sobre ese alzado (buscaminas y medidor de fachadas)"
        else: modo, porque_modo = modo_de_volumen(p.get("forma"), bool(vistas["lateral"]["elegida"]))
        tr = trazadas.get(i); falta = [v for v in VISTAS if not vistas[v]["elegida"]]
        if tr: estado = "trazada"
        elif dentro: estado = "detalle por colocar"
        elif falta: estado = "le falta una vista"
        else: estado = "por trazar"
        sig = siguiente.get(i) or {}
        nd = nivel_de_detalle(D3 := (_lee(carpeta, "tres_vistas.json") or {}), i)
        piezas.append(dict(id=i, nivel_de_detalle=nd, nivel_dicho=NIVELES[nd - 1] if nd else "sin volumen", siguiente_nivel=NIVELES[nd] if nd < len(NIVELES) else None, forma=p.get("forma"), dentro_de=p.get("dentro_de"), cara=p.get("cara"), vistas=vistas, modo=modo, porque_modo=porque_modo, estado=estado,
                           trazada=dict(piezas=tr["piezas"], vistas=tr["vistas"]) if tr else None, comprobaciones=comprobar(V.get(i, {}), tr),
                           falta=falta, siguiente=sig.get("texto") if isinstance(sig, dict) else None))
    D3 = _lee(carpeta, "tres_vistas.json") or {}
    sin_tablero = [p.get("nombre", p["id"]) for p in D3.get("piezas", []) if not p.get("tablero") and p.get("modo") != "hueco" and not p.get("copia_de")]
    inventadas = formas_inventadas(D3)
    try:
        from .comprobaciones import alzados_devueltos
        no_devuelve = alzados_devueltos(D3)[0] if D3 else []
    except Exception as e: no_devuelve = []; aviso = (aviso + "; " if aviso else "") + f"no se ha podido comprobar que el volumen devuelve sus alzados: {e}"
    try: bordes = revisar_bordes(carpeta, D3)
    except Exception as e: bordes = []; aviso = (aviso + "; " if aviso else "") + f"no se han podido revisar los bordes de las fotos: {e}"
    return dict(formato=1, lugar=lugar, piezas=piezas, sin_tablero=sin_tablero, aviso=aviso, formas_inventadas=inventadas, bordes=bordes, no_devuelve_alzados=no_devuelve,
                resumen=dict(piezas=len(piezas), trazadas=sum(p["estado"] == "trazada" for p in piezas), por_trazar=sum(p["estado"] == "por trazar" for p in piezas),
                             detalles=sum(p["estado"] == "detalle por colocar" for p in piezas), sin_vista=sum(p["estado"] == "le falta una vista" for p in piezas),
                             comprobaciones=sum(len(p["comprobaciones"]) for p in piezas), no_cuadran=sum(not c["cuadra"] for p in piezas for c in p["comprobaciones"])))


NIVELES = ("volumen fundamental", "volúmenes secundarios", "huecos y salientes", "ventanas y puertas", "carpinterías")


def nivel_de_detalle(D, tablero_id):
    """Hasta dónde ha llegado una pieza en el orden de Pablo (de lo grande a lo pequeño), mirando su documento de tres vistas."""
    ps = [p for p in D.get("piezas", []) if p.get("tablero") == tablero_id]
    if not ps: return 0
    n = 1 + (len(ps) > 1)                                                                  # varias piezas: ya tiene secundarios
    if any(p.get("tablero_hueco") == tablero_id for p in D.get("piezas", [])): n = max(n, 3)     # un hueco suyo (un portón) ya restado
    ids = {p["id"] for p in ps}
    if any(set(d.get("piezas", [])) & ids and d.get("huecos") for d in (D.get("detalles") or {}).values()): n = max(n, 4)
    return n


def subir_detalle(carpeta, dir_fotos, restar=False):
    """Busca y ejecuta el siguiente nivel de detalle: para cada pieza trazada, en cada alzado suyo con foto (o plano) a mano y sin huecos
    leídos todavía, lee ventanas y puertas (proceso/detalles.py) y las escribe en sus tres vistas. Devuelve lo que ha hecho."""
    from . import detalles
    from .tres_vistas import leer, separar_detalles
    ruta = os.path.join(carpeta, "tres_vistas.json"); hecho = []
    if not os.path.exists(ruta): return hecho
    D = leer(ruta, supuestos=False)
    for nombre, v in list(D["vistas"].items()):
        if v.get("tipo", nombre) not in ("frontal", "lateral") or v.get("detalle_de") or nombre in (D.get("detalles") or {}): continue
        foto = os.path.join(dir_fotos, v.get("archivo", "")) if v.get("archivo") else None
        if not foto or not os.path.exists(foto): hecho.append(dict(vista=nombre, hecho=False, motivo="la foto de esa vista no está a mano")); continue
        piezas = [p for p in D["piezas"] if p.get("tablero") and any(D["trazos"].get(n, {}).get("vista") == nombre for n in list(p.get("recortes", [])) + [p.get("trazo")] + ([p["seccion"]] if isinstance(p.get("seccion"), str) else []))]
        R = dict(huecos=[], plantas=0, filas_m=[], metodo=None)
        for p in piezas or [None]:
            r = detalles.detallar(D, nombre, foto, pieza=p["id"] if p else None)
            R["huecos"] += r["huecos"]; R["metodo"] = r["metodo"]
        unicos = []
        for h in R["huecos"]:                                                   # el mismo hueco leído desde dos piezas que comparten la foto: una vez
            if not any(abs(h["desde"][0] - u["desde"][0]) < 0.1 and abs(h["desde"][1] - u["desde"][1]) < 0.1 and abs(h["hasta"][0] - u["hasta"][0]) < 0.1 for u in unicos): unicos.append(h)
        R["huecos"] = unicos; R["plantas"] = len({round(h["desde"][1], 0) for h in R["huecos"]})
        n = detalles.escribir(D, nombre, R, restar=restar); D["detalles"][nombre]["piezas"] = [p["id"] for p in piezas]; hecho.append(dict(vista=nombre, hecho=True, huecos=n, metodo=R["metodo"], piezas=[p["id"] for p in piezas]))
    json.dump(separar_detalles(D)[1], open(os.path.join(carpeta, "detalles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # los detalles, en su propio archivo:
    return hecho                                                                                   # tres_vistas.json solo lo escribe el guion del edificio (specs/E6)


def formas_inventadas(D3):
    """Las piezas que usan una forma que NO sale de ninguna foto: trazos marcados «construido» o con «SUPUESTO» en su nota (una media
    elipse puesta a ojo, un triángulo supuesto). Una forma así nunca se dibuja encima de una foto (proceso/tres_vistas.superponer se la
    salta), así que nada la compara con nada: aquí se dice, pieza a pieza, para que se lea de una foto que la vea."""
    inventados = {n for n, t in (D3.get("trazos") or {}).items() if t.get("construido") or "SUPUESTO" in str(t.get("nota", ""))}
    out = []
    for p in D3.get("piezas", []):
        usa = set(p.get("guias", [])) | set(p.get("recortes", [])) | {p.get("trazo")}
        sec = p.get("seccion"); usa |= {sec} if isinstance(sec, str) else {x["trazo"] for x in sec or []}
        for b in (p.get("bases") or ([p["base"]] if p.get("base") else [])):
            if isinstance(b, dict): usa |= {v for k, v in b.items() if k != "z"}
        n = sorted(x for x in usa & inventados if x)
        if n: out.append(dict(pieza=p["id"], trazos=n, notas={x: D3["trazos"][x].get("nota", "") for x in n},
                              que_hacer="leer ese borde de una foto que lo vea de frente o de perfil, o situar la cámara de una foto que lo vea y abatirlo sobre su plano"))
    return out


def revisar_bordes(carpeta, D3=None):
    """Cada borde marcado en una foto que tiene cámara (bordes_fotos.json: un trazo de Pablo, uno del lector) contra las aristas del volumen
    dibujado con ESA cámara: recto contra curvo, esquinas, separación. Así cada vez que se rehace la cadena se mira el volumen contra
    todas las fotos que tienen bordes marcados, y no solo contra la que tocaba mirar."""
    Cm = _lee(carpeta, "bordes_fotos.json"); D3 = D3 or _lee(carpeta, "tres_vistas.json")
    if not Cm or not D3: return []
    import numpy as np
    from .tres_vistas import construir, malla
    from . import comparar_foto as cf, camara as cm, bordes as bd
    g = malla(construir(D3)["total"]); V, F = np.asarray(g.vertices), np.asarray(g.faces); out = []
    for foto, c in Cm.items():
        if not c.get("bordes"): continue
        W, H = c["tamano"]
        if c.get("P"): P = np.asarray(c["P"], float)
        elif c.get("par"): P = cm.camara(cm.girar(c["par"], c["centro"], c.get("giro", 0.0)), W, H)
        else: continue
        res, _ = cf.comparar(V, F, P, W, H, {k: v["puntos"] for k, v in c["bordes"].items()}, buscar=c.get("buscar", 18))
        for k, r in res.items():
            out.append(dict(foto=foto, borde=k, de=c["bordes"][k].get("de"), camara=c.get("camara_dicha", ""), foto_dice=bd.describir(r["foto"]),
                            volumen_dice=bd.describir(r["modelo"]) if r.get("modelo") else "sin arista al lado", diferencias=r["diferencias"]))
    return out


def frases(C):
    """La cadena en palabras, pieza a pieza."""
    r = C["resumen"]; out = [f"Planta de cubiertas del lugar: {C['lugar']['metodo']} ({C['lugar']['porque']}).",
                             f"{r['piezas']} piezas: {r['trazadas']} trazadas, {r['por_trazar']} por trazar, {r['detalles']} detalles por colocar, {r['sin_vista']} a las que les falta una vista. "
                             f"{r['comprobaciones']} comprobaciones con el tablero, {r['no_cuadran']} no cuadran."]
    for p in C["piezas"]:
        out.append(f"· {p['id']} ({p['estado']}; detalle: {p['nivel_dicho']}" + (f", lo siguiente: {p['siguiente_nivel']}" if p.get("siguiente_nivel") and p["nivel_de_detalle"] else "") + f"): {p['modo']}.")
        for v in VISTAS:
            e = p["vistas"][v]["elegida"]
            out.append(f"    {DICHO[v]}: " + (f"{e['metodo']}, con «{e['fuente']}»" + (f"; para comprobar, «{p['vistas'][v]['para_comprobar']}»" if p["vistas"][v]["para_comprobar"] else "") if e else "no hay ninguna fuente"))
        for c in p["comprobaciones"]:
            out.append(f"    {c['que']}: tres vistas {c['tres_vistas']} m, tablero {c['tablero'][0]}–{c['tablero'][1]} m → {'cuadra' if c['cuadra'] else 'NO CUADRA'}")
        if p["siguiente"] and p["estado"] != "trazada": out.append(f"    lo siguiente: {p['siguiente']}")
    for h in C.get("no_devuelve_alzados", []):
        out.append(f"El volumen no devuelve su alzado: {h['pieza']} vista desde {h['vista']}: {h['que']}.")
    for f in C.get("formas_inventadas", []):
        out.append(f"Forma inventada en {f['pieza']}: " + ", ".join(f["trazos"]) + f" no sale de ninguna foto → {f['que_hacer']}.")
    for b in C.get("bordes", []):
        out.append(f"Borde «{b['borde']}» de {b['foto']}" + (f" (marcado por {b['de']})" if b.get("de") else "") + f": foto {b['foto_dice']}; volumen {b['volumen_dice']}. "
                   + ("; ".join(b["diferencias"]) if b["diferencias"] else "Coinciden.") + (f" [{b['camara']}]" if b.get("camara") else ""))
    if C["sin_tablero"]: out.append("Piezas dibujadas que el tablero todavía no tiene: " + ", ".join(C["sin_tablero"]) + ".")
    if C.get("aviso"): out.append("Aviso: " + C["aviso"])
    return out


def escribir(carpeta):
    C = cadena(carpeta); json.dump(C, open(os.path.join(carpeta, "cadena.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return C


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    if len(sys.argv) < 2: sys.exit(__doc__)
    if "--detalle" in sys.argv:                                            # buscar y ejecutar el siguiente nivel de detalle con las fotos de esa carpeta
        for h in subir_detalle(sys.argv[1], sys.argv[sys.argv.index("--detalle") + 1], restar="--restar" in sys.argv): print("  detalle:", h)
    print("\n".join(frases(escribir(sys.argv[1]))))
