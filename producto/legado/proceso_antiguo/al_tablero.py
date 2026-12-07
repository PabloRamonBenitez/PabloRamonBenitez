"""Llevar al tablero lo que dicen las fuentes de un proyecto (docs/DOCUMENTACION_PRODUCTO.md, paso 2). El mismo código para cualquier
edificio: lee lo que haya en la carpeta del proyecto y escribe `tablero.json` con el contrato de `proceso/tablero.py`.

Qué sabe leer hoy de la carpeta:
  - `representacion.json` + `cotas.json` + `lecturas.json`  → piezas, y una medida por cada lectura de una cota que alimenta directamente
    una variable de una pieza. Dos piezas que usan la misma cota quedan unidas por una regla (apoyo o igualdad).
  - `planos.json` (qué planos hay, su lectura con `proceso/leer_plano.py` y dónde cae cada pieza en el dibujo) → medidas escritas (cotas,
    niveles) y medidas tomadas a escala sobre el dibujo. Todas las de un mismo plano comparten mecanismo: es un solo dibujo.
  - `textos.json` (lo que dicen los documentos: número de plantas…) → rangos de partida, marcados como supuesto.
  - `vistas_arriba.json` y `vistas_arriba_lecturas.json` (círculos medidos en vistas de satélite y lecturas sobre la huella del mapa;
    y, en «alturas», sombras y desplomes señalados en una vista: con una pieza de altura conocida dan la de las demás, proceso/sombras.py).
  - `fuentes.json` (o, si no está, `seleccion.json`: los hechos cruzados entre fotos: «son simétricas», «apoya sobre», «está detrás de») → relaciones entre piezas. Solo
    entran los hechos cerrados (vistos por dos fuentes independientes). Son relaciones vistas, no medidas: propagan, pero no cierran un
    dato hasta que las medidas de los dos lados las comprueban; y si las medidas las desmienten, se dice.
  - `situar_lecturas.json` (dónde está una pieza respecto a otra, por recta y plano en una foto: proceso/situar.py).
  - `cajas_lecturas.json` (lo que `proceso/leer_cajas.py` mide en fotos reales de un volumen visto en esquina: su fondo).
  - `alzados_lecturas.json` (lo que `proceso/alzado.py` lee en fotos de frente o de lado, como alzados, con la escala de la planta).
  - `tres_vistas_lecturas.json` (lo que mide el volumen sacado de planta, alzado frontal y alzado lateral: proceso/tres_vistas.py).
  - `forma_lecturas.json` (lo que la forma levantada con un vídeo dice de una variable, ya contrastado con el propio tablero y
    apoyado en la medida que le dio la escala: proceso/levantar_forma.py).
  - `tablero_base.json` (piezas y reglas declaradas, cuando no hay representación).
  - `abatimientos.json` (caras abatidas en fotos, con los bordes de otras piezas señalados) → medidas por geometría descriptiva, tomando
    las esquinas conocidas del propio tablero (proceso/abatir.py). Cada entrada: {foto, pieza, cara_del_tablero, referencia_px (las cuatro
    esquinas en la foto), marcas: [{pieza, que, px}], error_al_senalar_px?, margen_extra_m?}. Es lo que contesta el agente a un encargo
    «abatir» de la pasada (proceso/proyecto.py).

Lo que NO hace todavía: decidir solo qué pieza es cada cosa. Dónde cae cada pieza en un plano se declara en `planos.json`.
Uso (desde producto/): python -m legado.proceso_antiguo.al_tablero casos/<proyecto>"""
import json, os, re, sys
from itertools import combinations

# variables propias de cada tipo de pieza del constructor de volúmenes: parámetro → (variable del tablero, eje)
PARAMETROS = {"z0": ("z", "Z"), "z1": ("zt", "Z"), "r": ("radio", "XY"), "a": ("semiancho", "XY"), "b": ("H", "Z"), "L": ("largo", "XY"), "k": ("razon_trasera", "Z")}
REDONDAS = ("cilindro", "revolucion")
ALTURA_DE_PLANTA = (2.6, 4.2)        # oficio: de vivienda a oficina o equipamiento, entre ejes de forjado. Rango de partida, declarado


def _lee(carpeta, nombre):
    p = os.path.join(carpeta, nombre); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def rechazadas(carpeta):
    """Las respuestas del agente que el algoritmo ha rechazado, con su motivo: [{fuente, piezas, herramienta, motivo}]. El buscaminas no
    vuelve a pedir lo mismo con esa fuente; se puede señalar otra vez con más cuidado (borrando la respuesta rechazada) o pasar a otra.
    Las de abatir se añaden al construir el tablero, porque se miden con él."""
    base = lambda f: os.path.splitext(str(f))[0]; out = []
    for l in (_lee(carpeta, "cajas_lecturas.json") or {}).get("lecturas", []):
        if l.get("error"): out.append(dict(fuente=base(l.get("foto")), piezas=[l.get("pieza")], herramienta="leer_cajas", motivo=l["error"]))
    for l in (_lee(carpeta, "alzados_lecturas.json") or {}).get("lecturas", []):
        if l.get("aceptado") is False: out.append(dict(fuente=base(l.get("foto")), piezas=str(l.get("pieza")).split("|"), herramienta="leer_alzado", motivo=l.get("motivo")))
    for archivo, lecturas, clave, herramienta in (("anillos.json", "anillos_lecturas.json", "lecturas", "medir_anillos"), ("situaciones.json", "situar_lecturas.json", "situaciones", "situar")):
        marcadas = {}                                                # qué piezas se señalaron en cada foto
        for a in (_lee(carpeta, archivo) or {}).get(clave, []):
            marcadas.setdefault(a.get("foto"), set()).update(x.get("pieza") for x in (a.get("conjunto") or a.get("anillos") or a.get("puntos") or []) if x.get("pieza"))
            if a.get("referencia"): marcadas[a.get("foto")].add(a["referencia"])
        for l in (_lee(carpeta, lecturas) or {}).get("lecturas", []):
            if l.get("aceptado") is False: out.append(dict(fuente=base(l.get("foto")), piezas=sorted(marcadas.get(l.get("foto"), set())), herramienta=herramienta, motivo=l.get("motivo")))
    return out


# ---------- del expediente que ya existe ----------
def desde_expediente(carpeta):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    from expediente.formato import cargar
    from representador.construir import construir
    ex = cargar(carpeta); _, piezas, cx = construir(carpeta); cotas = {c["id"]: c for c in ex.cotas}; por = {}
    for l in ex.lecturas: por.setdefault(l["cota"], []).append(l)
    P, M, usa, sin, centros = [], [], {}, [], {}
    for p in piezas:
        propias, tols = {}, {}
        for par, (var, eje) in PARAMETROS.items():
            o = cx.origen.get(f"{p['id']}.{par}")
            if not o: continue
            if var not in ("z", "zt", "H"): propias[var] = dict(eje=eje)
            m = re.fullmatch(r"(C\d+)(?: / (\d+(?:\.\d+)?))?(?! [+\-*×/])(?: .*)?", o[1]) if o[0] == "cota" else None      # «C06 + C13» es una cuenta, no una medida directa
            if not m:
                sin.append(f"{p['id']}.{par}: {o[0]} ({o[1][:60]})"); continue
            cid, div = m.group(1), float(m.group(2) or 1)
            if cid not in cotas: continue
            c = cotas[cid]; tols[var] = c["tolerancia"] / div; usa.setdefault((cid, div), []).append((p["id"], var, par)); ls = [l for l in por.get(cid, []) if l.get("base") != "interna"]
            for l in ls:
                f = "+".join(sorted(l["evidencias"])) or "sin_fuente"
                M.append(dict(id=f"{l['id']}>{p['id']}.{var}", pieza=p["id"], variable=var, valor=l["valor"] / div, margen=l.get("margen", c["tolerancia"]) / div,
                              fuente=f, metodo=l.get("base") or "lectura", lector=l.get("origen", "expediente"), mecanismo=f"evidencia@{f}"))
            if not ls:
                M.append(dict(id=f"{cid}>{p['id']}.{var}", pieza=p["id"], variable=var, valor=c["valor"] / div, margen=3 * c["tolerancia"] / div, fuente=None,
                              metodo="supuesto", lector="expediente", supuesto=True))
        # lo que el modelo usa sin una medida trazable (posiciones, cotas calculadas) entra como SUPUESTO: se ve, pero no puede cerrar nada
        con = {m["variable"] for m in M if m["pieza"] == p["id"]}; sueltos = {}
        if p.get("centro") is not None: sueltos.update(xc=p["centro"][0], yc=p["centro"][1])
        elif p.get("malla") is not None:                           # sin centro declarado: la caja que ocupa la pieza en planta
            from representador.construir import a_trimesh
            (x0, y0, _), (x1, y1, _) = a_trimesh(p["malla"]).bounds; sueltos.update(x=x0, y=y0, W=x1 - x0, D=y1 - y0)
        for par, (var, _) in PARAMETROS.items():                   # cualquier número de la pieza que no venga de una medida directa
            if isinstance(p.get(par), (int, float)) and var != "razon_trasera": sueltos[var] = p[par]
        par = next((q for q in (("xc", "yc"), ("x", "y")) if all(k in sueltos for k in q)), None)
        if not P and par:                                          # la primera pieza fija el origen de coordenadas: es un convenio, no una incógnita
            for var in par:
                M.append(dict(id=f"origen>{p['id']}.{var}", pieza=p["id"], variable=var, valor=float(sueltos.pop(var)), margen=0.0, fuente=None, metodo="origen_de_coordenadas", lector="expediente", convenio=True))
        centros.setdefault(str(cx.origen.get(f"{p['id']}.centro")), []).append(p["id"])
        for var, val in sueltos.items():
            if var not in con:
                M.append(dict(id=f"modelo>{p['id']}.{var}", pieza=p["id"], variable=var, valor=float(val), margen=max(0.5, 0.03 * abs(float(val))), fuente=None,
                              metodo="valor_del_modelo_sin_fuente", lector="expediente", supuesto=True))
        q = dict(id=p["id"], nombre=p.get("nombre") or p["id"].replace("_", " ").capitalize(), forma=p["tipo"], variables=propias, tolerancias=tols)
        az = p.get("azimut")
        if isinstance(az, (int, float)) and min(float(az) % 90, 90 - float(az) % 90) > 1.0: q["girada"] = round(float(az), 1)        # el tablero no gira piezas: se dice, para no pedir su huella en sus ejes
        P.append(q)
    R = []
    for (cid, div), usos in usa.items():                           # la misma cota en dos piezas: apoyo (base de una = coronación de otra) o igualdad
        for (pa, va, _), (pb, vb, _) in combinations(usos, 2):
            if {va, vb} == {"z", "zt"}:
                arriba, abajo = (pa, pb) if va == "z" else (pb, pa); R.append(dict(tipo="apoya_sobre", pieza=arriba, sobre=abajo))
            elif va == vb: R.append(dict(tipo="igual", a=[pa, va], b=[pb, vb]))
    for o, ps in centros.items():                                  # piezas cuyo centro el modelo saca del mismo sitio: mismo centro (relación declarada)
        if o != "None" and len(ps) > 1: R.append(dict(tipo="mismo_centro", piezas=ps))
    return dict(piezas=P, medidas=M, reglas=R, sin_trasladar=sin)


# ---------- de un plano leído ----------
def _vertical(plano):
    """Niveles que cuadran → función y ↦ (min, max) en metros, con el margen que da la dispersión de la escala entre niveles."""
    N = [n for n in plano.get("niveles", []) if n.get("estado") == "cuadra"]
    if len(N) < 2: return None, N
    s = [abs(a["valor_m"] - b["valor_m"]) / abs(a["y"] - b["y"]) for a, b in combinations(N, 2) if a["y"] != b["y"]]
    s += [plano["escala"]["m_px"]] if plano.get("misma_escala_en_los_dos_ejes") else []
    smin, smax = min(s), max(s)
    def f(y):
        r = min(N, key=lambda n: abs(n["y"] - y)); d = r["y"] - y
        a, b = sorted((r["valor_m"] + d * smin, r["valor_m"] + d * smax)); return a - smax, b + smax          # ± 1 píxel
    return f, N


def desde_plano(pl, plano, tol_px=5):
    """pl: la entrada de planos.json ({id, ejes:{h, v}, proyecto, piezas:{pieza: [x0, y0, x1, y1]}}); plano: lo que devolvió leer_plano."""
    M, P, R = [], [], []; E = plano["escala"]; mpx = E["m_px"]; disp = E.get("dispersion") or 0.02
    eh = pl.get("ejes", {}).get("h", "X"); ancho = {"X": "W", "Y": "D"}[eh]; pos = {"X": "x", "Y": "y"}[eh]
    mec = ("proyecto:" if pl.get("proyecto") else "") + f"plano@{pl['id']}"; base = dict(fuente=pl["id"], lector="leer_plano", mecanismo=mec)
    H = [c for c in plano["cotas"] if c["eje"] == "horizontal" and c["estado"] == "cuadra"]; fv, N = _vertical(plano)
    # Desde dónde mira el dibujo: un alzado trasero enseña el ancho al revés (lo que en el papel está a la izquierda es lo de mayor x).
    # El origen lo fija una pieza de referencia (la declarada, o la primera por ese lado): su posición es un convenio, no una medida.
    detras = pl.get("mira_desde") == "detras"; x_ref = (max(b[2] for b in pl["piezas"].values()) if detras else min(b[0] for b in pl["piezas"].values()))
    ref = pl.get("referencia") or next(p for p, b in pl["piezas"].items() if (b[2] if detras else b[0]) == x_ref)
    for pid, (x0, y0, x1, y1) in pl["piezas"].items():
        c = next((c for c in H if abs(min(c["p0"][0], c["p1"][0]) - x0) <= tol_px and abs(max(c["p0"][0], c["p1"][0]) - x1) <= tol_px), None)
        if c: M.append(dict(base, id=f"{pl['id']}:{pid}.{ancho}", pieza=pid, variable=ancho, valor=c["valor_m"], margen=0.02, metodo="cota_escrita"))
        else: M.append(dict(base, id=f"{pl['id']}:{pid}.{ancho}", pieza=pid, variable=ancho, valor=(x1 - x0) * mpx, margen=(x1 - x0) * mpx * disp + 2 * mpx, metodo="medido_a_escala"))
        d = (x_ref - x1) if detras else (x0 - x_ref)
        if pid == ref and d == 0: M.append(dict(id=f"origen:{pid}.{pos}", pieza=pid, variable=pos, valor=0.0, margen=0.0, fuente=None, metodo="origen_de_coordenadas", lector="leer_plano", convenio=True))
        else: M.append(dict(base, id=f"{pl['id']}:{pid}.{pos}", pieza=pid, variable=pos, valor=d * mpx, margen=d * mpx * disp + 2 * mpx, metodo="medido_a_escala"))
        if pl.get("ejes", {}).get("v", "Z") != "Z": continue
        for var, y in (("zt", y0), ("z", y1)):
            if y is None: continue                                 # ese borde no se ve en el plano (lo tapa otra pieza)
            n = next((n for n in N if abs(n["y"] - y) <= tol_px), None)
            if n: M.append(dict(base, id=f"{pl['id']}:{pid}.{var}", pieza=pid, variable=var, valor=n["valor_m"], margen=0.05, metodo="nivel_escrito"))
            elif fv:
                a, b = fv(y); M.append(dict(base, id=f"{pl['id']}:{pid}.{var}", pieza=pid, variable=var, min=a, max=b, valor=(a + b) / 2, metodo="medido_a_escala"))
        if not fv and y0 is not None and y1 is not None: M.append(dict(base, id=f"{pl['id']}:{pid}.H", pieza=pid, variable="H", valor=(y1 - y0) * mpx, margen=(y1 - y0) * mpx * 0.08 + 2 * mpx, metodo="medido_a_escala"))
    hechas = set()                                                 # una misma cadena de cotas solo se pasa una vez: otra pieza del mismo ancho ya tiene la cota total
    for pid, (x0, y0, x1, y1) in pl["piezas"].items():           # cadena: tramos acotados que cubren el ancho de una pieza
        tr = sorted([c for c in H if min(c["p0"][0], c["p1"][0]) >= x0 - tol_px and max(c["p0"][0], c["p1"][0]) <= x1 + tol_px and c["largo_px"] < (x1 - x0) - tol_px], key=lambda c: min(c["p0"][0], c["p1"][0]))
        filas = {}
        for c in tr: filas.setdefault(c["p0"][1], []).append(c)
        for y, cs in filas.items():
            clave = tuple((min(c["p0"][0], c["p1"][0]), max(c["p0"][0], c["p1"][0]), c["p0"][1]) for c in cs)
            if len(cs) >= 2 and abs(sum(c["largo_px"] for c in cs) - (x1 - x0)) <= tol_px * len(cs) and clave not in hechas:
                hechas.add(clave); partes = []
                for k, c in enumerate(cs):
                    tid = f"{pl['id']}_{pid}_tramo{k + 1}"; P.append(dict(id=tid, nombre=f"Tramo {k + 1} de {pid.replace('_', ' ')}", solo=[ancho]))
                    M.append(dict(base, id=f"{tid}.{ancho}", pieza=tid, variable=ancho, valor=c["valor_m"], margen=0.02, metodo="cota_escrita")); partes.append([tid, ancho])
                R.append(dict(tipo="cadena", partes=partes, total=[pid, ancho], margen=0.05))
    return dict(piezas=P, medidas=M, reglas=R)


# ---------- de los textos ----------
def desde_textos(textos):
    M = []
    for t in textos:
        for h in t.get("hechos", []):
            if h.get("tipo") == "plantas":
                n = h["valor"]; M.append(dict(id=f"{t['id']}:{h['pieza']}.H", pieza=h["pieza"], variable="H", min=n * ALTURA_DE_PLANTA[0], max=n * ALTURA_DE_PLANTA[1],
                                              valor=n * sum(ALTURA_DE_PLANTA) / 2, fuente=t["id"], metodo="plantas_por_altura_de_planta", lector="lectura", supuesto=True))
    return M


def desde_vistas_arriba(decl, lect):
    """Vistas desde arriba: círculos medidos por `proceso/vista_arriba.py` (solo los fiables) y lecturas declaradas sobre la huella del mapa.
    Cada proveedor de imagen es un mecanismo. La huella del mapa suele estar trazada sobre una de esas imágenes: si se declara de cuál
    depende, comparte su mecanismo y no cuenta como fuente aparte."""
    M = []; ep = (decl or {}).get("epoca")
    for l in (lect or {}).get("lecturas", []):
        if not l.get("fiable"): continue
        f = l["factor"]; M.append(dict(id=f"satelite_{l['proveedor']}:{l['pieza']}.{l['variable']}", pieza=l["pieza"], variable=l["variable"], valor=f * l["radio_m"],
                                       margen=f * (l["ajuste_m"] + 2 * l["m_px"]), fuente=f"satelite_{l['proveedor']}", metodo="circulo_en_vista_de_satelite", lector="vista_arriba",
                                       mecanismo=f"satelite@{l['proveedor']}", epoca=ep))
    for l in (decl or {}).get("lecturas_declaradas", []):
        M.append(dict(id=f"{l['fuente']}:{l['pieza']}.{l['variable']}", pieza=l["pieza"], variable=l["variable"], valor=l["valor"], margen=l["margen"], fuente=l["fuente"],
                      metodo=l.get("metodo", "huella_del_mapa"), lector=l.get("lector", "lectura"), mecanismo=(f"satelite@{l['depende_de']}" if l.get("depende_de") else f"huella@{l['fuente']}"), epoca=ep))
    return M


# ---------- de objetos de tamaño conocido que salen en las fotos ----------
PROFUNDIDAD = {"junto": 0.02, "delante": 0.05, "detras": 0.05}           # lo que se aparta la escala si el objeto no está justo en el plano de lo que se mide
TAMANOS_OBJETO = ("H", "W", "D", "largo", "semiancho", "radio")


def desde_objetos(decl):
    """`objetos.json`: {"lecturas": [{foto, pieza, que (H, W, D, largo…), pieza_px: [[x, y], [x, y]] (los dos extremos de lo que se
    mide), objetos: [{objeto (del catálogo de expediente/escala.py), px: [[x, y], [x, y]] (los dos extremos de su medida)}],
    profundidad: junto | delante | detras, error_al_senalar_px?}]}. Con cada objeto sale una escala (píxeles por metro) a esa distancia
    de la cámara; se combinan, y lo que se mide sale de ella, con el margen del objeto, el de señalar y el de no estar justo en el mismo
    plano. Solo para tamaños (un alto, un ancho, un largo): no da posiciones."""
    from expediente.escala import OBJETOS
    import math
    M = []
    for l in (decl or {}).get("lecturas", []):
        if l.get("que") not in TAMANOS_OBJETO or not l.get("objetos") or l.get("profundidad", "junto") not in PROFUNDIDAD: continue
        dist = lambda P: math.hypot(P[1][0] - P[0][0], P[1][1] - P[0][1]); err = float(l.get("error_al_senalar_px", 2.0)); esc = []
        for o in l["objetos"]:
            if o.get("objeto") not in OBJETOS: continue
            med, sig, _, _ = OBJETOS[o["objeto"]]; px = dist(o["px"])
            if px <= 2 * err: continue                                  # un objeto de pocos píxeles no da escala
            e = px / med; esc.append((e, e * math.sqrt((sig / med) ** 2 + (err / px) ** 2)))
        if not esc: continue
        w = [1 / s_ ** 2 for _, s_ in esc]; e = sum(x * wi for (x, _), wi in zip(esc, w)) / sum(w); se = math.sqrt(1 / sum(w))
        px = dist(l["pieza_px"]); v = px / e
        rel = math.sqrt((se / e) ** 2 + (err / px) ** 2 + PROFUNDIDAD[l.get("profundidad", "junto")] ** 2)
        fu = os.path.splitext(str(l["foto"]))[0]
        M.append(dict(id=f"{fu}:{l['pieza']}.{l['que']}:objetos", pieza=l["pieza"], variable=l["que"], valor=round(v, 2), margen=round(v * rel, 2), fuente=fu, metodo="objeto_de_tamano_conocido",
                      lector="objetos", mecanismo=f"objeto@{fu}", epoca=l.get("epoca"), nota=", ".join(sorted({o["objeto"] for o in l["objetos"] if o.get("objeto") in OBJETOS}))))
    return M


def desde_google_earth(decl):
    """`google_earth.json`: {quien, medidas: [{pieza, variable, valor, margen, como}]}: lo que quien usa el sistema ha medido con la regla
    de Google Earth (o de Google Maps). Es una fuente que existe siempre, de cualquier edificio; enseña el edificio de hoy."""
    M = []
    for k, l in enumerate((decl or {}).get("medidas", [])):
        if l.get("valor") is None or l.get("margen") is None: continue
        M.append(dict(id=f"google_earth:{l['pieza']}.{l['variable']}:{k}", pieza=l["pieza"], variable=l["variable"], valor=float(l["valor"]), margen=float(l["margen"]), fuente="google_earth",
                      metodo="regla_de_google_earth", lector=(decl or {}).get("quien") or "quien usa el sistema", mecanismo="google_earth", epoca="hoy", nota=l.get("como")))
    return M


# ---------- de los hechos cruzados entre fotos ----------
TAMANOS = ("W", "D", "H")
SIN_ECUACION = {"paralelo": "en esta capa todas las piezas van alineadas con los ejes: no añade nada", "perpendicular": "en esta capa todas las piezas van alineadas con los ejes: no añade nada"}


def _a_lo_largo(p, eje):
    """Dónde empieza, dónde acaba y dónde está el centro de una pieza a lo largo de un eje de la planta, como suma de sus variables.
    Vale para cualquier forma: el tablero sitúa todas igual (borde, tamaño y centro)."""
    pos, tam, cen = {"X": ("x", "W", "xc"), "Y": ("y", "D", "yc")}[eje]; i = p["id"]
    if p.get("solo"): return None
    return dict(ini=[[[i, pos], 1]], fin=[[[i, pos], 1], [[i, tam], 1]], centro=[[[i, cen], 1]])


def _menos(A, B): return A + [[v, -k] for v, k in B]


def desde_hechos(sel, piezas):
    """sel: el contenido de seleccion.json (proceso/fuentes.py); piezas: {id: pieza} del tablero. Devuelve las reglas y lo que no ha entrado.
    El fondo (Y) crece hacia atrás y el ancho (X) hacia la derecha mirando el edificio de frente."""
    from legado.proceso_antiguo.fuentes import frase
    from legado.proceso_antiguo.tablero import NOMBRE
    R, fuera = [], []
    for h in (sel or {}).get("hechos", []):
        k = h["clave"]
        if k[0] != "relacion": continue
        rel, entre = k[1], list(k[2]); eje = k[3] if len(k) > 3 else h.get("eje") or h.get("hecho", {}).get("eje"); txt = frase(h)
        if h["estado"] != "cerrado":
            fuera.append(f"{txt}: " + ("lo ha visto una sola fuente" if h["estado"] == "abierto" else "las fuentes se contradicen")); continue
        if any(x not in piezas for x in entre) or len(entre) != 2:
            fuera.append(f"{txt}: no son piezas del tablero"); continue
        if rel in SIN_ECUACION:
            fuera.append(f"{txt}: {SIN_ECUACION[rel]}"); continue
        a, b = entre; pa, pb = piezas[a], piezas[b]; n = len(R)
        marca = dict(grupo=txt[0].upper() + txt[1:], respaldo=dict(fuentes=h["fuentes"], fotos=len(set(h.get("fotos", [])))), origen="hecho_visto")
        igual = lambda va, vb=None, que=None: R.append(dict(marca, tipo="igual", a=[a, va], b=[b, vb or va], que=que or NOMBRE.get(va, va)))
        lineal = lambda terminos, que, **kw: R.append(dict(marca, tipo="lineal", terminos=terminos, texto=f"{marca['grupo']} ({que})", que=que, **kw))
        comunes = [v for v in (pa.get("variables") or {}) if v in (pb.get("variables") or {})]
        if rel in ("simetria", "igual"):
            for v in TAMANOS: igual(v)
            for v in comunes: igual(v)
            if rel == "simetria":
                igual("z")
                if eje in ("X", "Y"):                              # una es el reflejo de la otra a lo largo de ese eje: en el otro están a la misma altura
                    otro = "Y" if eje == "X" else "X"; ga, gb = _a_lo_largo(pa, otro), _a_lo_largo(pb, otro)
                    if ga and gb: lineal(_menos(ga["centro"], gb["centro"]), "alineadas " + ("en fondo" if otro == "Y" else "a lo ancho"))
        elif rel == "concentrico":
            for e in ("X", "Y"):
                ga, gb = _a_lo_largo(pa, e), _a_lo_largo(pb, e)
                if ga and gb: lineal(_menos(ga["centro"], gb["centro"]), "centro " + ("a lo ancho" if e == "X" else "en fondo"))
        elif rel == "apoya_sobre": R.append(dict(marca, tipo="apoya_sobre", pieza=a, sobre=b, que="la base de una es la cota superior de la otra"))
        elif rel == "encima_de": lineal([[[a, "z"], 1], [[b, "zt"], -1]], "la base de una no baja de la cota superior de la otra", min=0)
        elif rel in ("mas_alto_que", "mas_bajo_que"):
            u, v = (a, b) if rel == "mas_alto_que" else (b, a); lineal([[[u, "zt"], 1], [[v, "zt"], -1]], "cota superior", min=0)
        elif rel in ("detras_de", "delante_de"):
            u, v = (a, b) if rel == "detras_de" else (b, a); gu, gv = _a_lo_largo(piezas[u], "Y"), _a_lo_largo(piezas[v], "Y")
            if gu and gv: lineal(_menos(gu["ini"], gv["fin"]), "posición en fondo", min=0)
        elif rel == "sobresale" and eje in ("X", "Y"):
            ga, gb = _a_lo_largo(pa, eje), _a_lo_largo(pb, eje)
            if ga and gb:
                lineal(_menos(gb["ini"], ga["ini"]), "por delante" if eje == "Y" else "por la izquierda", min=0); lineal(_menos(ga["fin"], gb["fin"]), "por detrás" if eje == "Y" else "por la derecha", min=0)
        if len(R) == n:
            conocida = rel in ("simetria", "igual", "concentrico", "apoya_sobre", "encima_de", "mas_alto_que", "mas_bajo_que", "detras_de", "delante_de", "sobresale")
            fuera.append(f"{txt}: " + ("el tablero no conoce esta relación" if not conocida else "falta saber en qué dirección" if rel == "sobresale" and eje not in ("X", "Y")
                                       else "todavía no se sabe pasar a números para piezas de esta forma"))
    return dict(reglas=R, fuera=fuera)


def construir(carpeta):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    piezas, medidas, reglas, notas = {}, [], [], []
    base = _lee(carpeta, "tablero_base.json") or {}
    for p in base.get("piezas", []): piezas[p["id"]] = p
    reglas += base.get("reglas", []); medidas += base.get("medidas_declaradas", [])
    if os.path.exists(os.path.join(carpeta, "representacion.json")):
        d = desde_expediente(carpeta); medidas += d["medidas"]; reglas += d["reglas"]; notas += d["sin_trasladar"]
        for p in d["piezas"]: piezas.setdefault(p["id"], p)
    for pl in (_lee(carpeta, "planos.json") or {}).get("planos", []):
        d = desde_plano(pl, _lee(carpeta, pl["lectura"])); medidas += d["medidas"]; reglas += d["reglas"]
        for p in d["piezas"]: piezas[p["id"]] = p
    medidas += desde_textos((_lee(carpeta, "textos.json") or {}).get("textos", []))
    medidas += desde_vistas_arriba(_lee(carpeta, "vistas_arriba.json"), _lee(carpeta, "vistas_arriba_lecturas.json"))
    ge = desde_google_earth(_lee(carpeta, "google_earth.json"))       # lo medido con la regla de Google Earth: una fuente que existe siempre
    if ge:                                                             # con medidas de Google la escala sale de ahí, no de personas ni coches (Pablo, 06/12)
        if os.path.exists(os.path.join(carpeta, "objetos.json")): notas.append("objetos.json no se usa: hay medidas de Google Earth y la escala sale de ellas, no de personas ni coches")
    else: medidas += desde_objetos(_lee(carpeta, "objetos.json"))     # sin medidas de Google: tamaños medidos con personas, coches, puertas… que salen al lado
    medidas += ge
    medidas += (_lee(carpeta, "situar_lecturas.json") or {}).get("medidas", [])      # piezas situadas respecto a otra en una foto (proceso/situar.py)
    medidas += (_lee(carpeta, "anillos_lecturas.json") or {}).get("medidas", [])     # radios y cotas de cuerpos redondos, por su contorno (proceso/revolucion.py)
    medidas += (_lee(carpeta, "alzados_lecturas.json") or {}).get("medidas", [])     # altos leídos en fotos de frente o de lado, con la escala de la planta (proceso/alzado.py)
    medidas += (_lee(carpeta, "tres_vistas_lecturas.json") or {}).get("medidas", [])  # lo que mide el volumen sacado de las tres vistas (proceso/tres_vistas.py)
    medidas += (_lee(carpeta, "cajas_lecturas.json") or {}).get("medidas", [])      # volúmenes medidos en esquina en fotos reales (proceso/leer_cajas.py)
    medidas += (_lee(carpeta, "forma_lecturas.json") or {}).get("medidas", [])      # lo que la forma levantada con un vídeo dice de una variable (proceso/levantar_forma.py)
    medidas = [m for m in medidas if m["pieza"] in piezas]
    if os.path.exists(os.path.join(carpeta, "fuentes.json")):      # los hechos se cruzan de nuevo desde la lista de fuentes: así no dependen de una selección antigua
        from legado.proceso_antiguo.fuentes import cargar as cargar_fuentes, hechos as cruzar_hechos
        vistos = desde_hechos(dict(hechos=cruzar_hechos(cargar_fuentes(carpeta))), piezas)
    else: vistos = desde_hechos(_lee(carpeta, "seleccion.json"), piezas)
    reglas += vistos["reglas"]
    for p in piezas.values():                                      # un cuerpo redondo mide lo mismo de ancho que de fondo: es su definición
        if p.get("forma") in REDONDAS and not p.get("solo"): reglas.append(dict(tipo="igual", a=[p["id"], "W"], b=[p["id"], "D"], comprobada=True))
    T = dict(formato=1, piezas=list(piezas.values()), medidas=medidas, reglas=reglas, sin_trasladar=notas, rechazadas=rechazadas(carpeta))
    if vistos["fuera"]: T["hechos_que_no_entran"] = vistos["fuera"]
    if base.get("epoca"): T["epoca"] = base["epoca"]                # la época del proyecto: las medidas de otra época no se cruzan a ciegas
    # lo que se mide apoyándose en lo que el tablero ya sabe (una cara abatida, una altura por sombra) va en una segunda pasada, con el tablero resuelto
    ab = [a for a in (_lee(carpeta, "abatimientos.json") or {}).get("abatimientos", []) if a.get("marcas") and a.get("cara_del_tablero")]
    al = (_lee(carpeta, "vistas_arriba.json") or {}).get("alturas", [])
    if ab or al:
        from legado.proceso_antiguo.tablero import resolver
        from proceso.abatir import medidas_para_el_tablero
        from legado.proceso_antiguo.sombras import medidas_para_el_tablero as alturas_para_el_tablero
        E = resolver(T).informe(); nuevas_todas = []
        for a in ab:
            nuevas, nota = medidas_para_el_tablero(E, a["foto"], a["pieza"], a["cara_del_tablero"], a["referencia_px"], a["marcas"], a.get("error_al_senalar_px", 2.0), formas={p["id"]: p.get("forma") for p in piezas.values()},
                                                   en_cara={p["id"]: (p.get("dentro_de"), p.get("cara")) for p in piezas.values() if p.get("dentro_de")}, margen_extra_m=a.get("margen_extra_m"))
            nuevas_todas += nuevas; T.setdefault("notas_de_abatimiento", []).append(f"{a['foto']}: {nota}")
            if not nuevas: T.setdefault("rechazadas", []).append(dict(fuente=os.path.splitext(a["foto"])[0], piezas=sorted({m["pieza"] for m in a["marcas"]}), herramienta="abatir", motivo=nota))
        for v in al:                                               # alturas por sombra o por desplome, en una vista desde arriba
            nuevas, notas_v = alturas_para_el_tablero(E, dict(v, epoca=v.get("epoca", (_lee(carpeta, "vistas_arriba.json") or {}).get("epoca"))))
            nuevas_todas += nuevas; T.setdefault("notas_de_alturas", []).extend(f"{v['id']}: {n}" for n in notas_v)
        T["medidas"] += [m for m in nuevas_todas if m["pieza"] in piezas]
    return T


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    from legado.proceso_antiguo.tablero import resolver
    carpeta = sys.argv[1]; T = construir(carpeta)
    json.dump(T, open(os.path.join(carpeta, "tablero.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    I = resolver(T).informe(); json.dump(I, open(os.path.join(carpeta, "tablero_estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(T['piezas'])} piezas, {len(T['medidas'])} medidas, {len(T['reglas'])} reglas →", I["resumen"], "| niebla por eje:", I["libres"]["niebla"])
    if T["sin_trasladar"]: print(f"  {len(T['sin_trasladar'])} variables del modelo no vienen de una medida directa (derivadas o supuestas) y no se han trasladado")
    for r in I["relaciones_vistas"]: print(f"  visto en {r['respaldo']['fuentes']} fuentes: {r['texto']} → {r['estado']}" + (f" ({r['detalle']})" if r.get("detalle") else ""))
    for f in T.get("hechos_que_no_entran", []): print("  no entra:", f)
    for c in I["cascada"][:6]: print("  cascada:", c["texto"])
    for m in I["minas"]: print("  MINA:", m["texto"])
    for j in [j for j in I["jugadas"] if j["tipo"] != "mina"][:6]: print("  jugada:", j["texto"])
