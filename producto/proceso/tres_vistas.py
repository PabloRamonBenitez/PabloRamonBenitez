"""Tres vistas → volumen: la operación principal del producto (docs/AUDITORIA_5_2026-12-06.md, punto 6).

«Con un alzado lateral, un alzado frontal y una planta de cubiertas no hace falta más para sacar un volumen.» Es geometría descriptiva:
las tres vistas comparten los tres ejes y todo tiene que encajar.
    planta  dibuja (ancho X, fondo Y)  ·  frontal dibuja (ancho X, alto Z)  ·  lateral dibuja (fondo Y, alto Z)
X va por el frente, de izquierda a derecha mirando el edificio desde fuera; Y, hacia dentro; Z, hacia arriba.

Se trabaja por PIEZAS, de lo grande a lo pequeño. Cada pieza se hace con trazos: líneas marcadas sobre una foto, una captura desde
arriba o un plano, en píxeles. Cada vista dice cómo se pasa de sus píxeles a metros con tres cosas:
    escala  dos puntos y los metros que hay entre ellos (una medida compartida con otra vista, o medida en Google Earth)
    eje     dos puntos que dan la dirección del primer eje de la vista (por defecto, la horizontal de la imagen)
    ancla   un punto de la imagen y lo que vale en metros (por defecto, el primer punto del eje vale 0, 0)
Una vista con "en_metros": true ya está en metros (un alzado dibujado, unas medidas dadas a mano).

Dos maneras de sacar el volumen de una pieza:
    interseccion  lo que queda dentro de todos los contornos a la vez, cada uno llevado en la dirección desde la que se mira.
    barrido       una vista da la FORMA de la sección y las otras dos dicen cuánto mide esa sección en cada sitio: con "eje": "fondo",
                  el frontal da la forma, la planta el ancho a cada fondo y el lateral la altura a cada fondo. ("alto": la forma la da
                  la planta; "ancho": la da el lateral.) La sección puede cambiar de forma por el camino: varias secciones, cada una
                  con el sitio donde está, y entre ellas se pasa poco a poco de una a otra.
En los dos casos los "recortes" quitan lo que cae fuera de un contorno visto (un corte inclinado, por ejemplo).

Lo que da y lo que no: da el sólido que las tres vistas permiten. No ve lo que ninguna vista enseña (un interior, un patio). Una foto
no es un alzado: lo que está más lejos sale más pequeño, así que cada trazo vale para el plano en el que está, y lo que hay detrás se
mide con la planta y con el lateral. Nada depende del edificio.

Formato (tres_vistas.json):
  {"nombre", "vistas": {nombre: {"tipo": planta|frontal|lateral, "fuente", "tamano", "escala", "eje", "ancla"}},
   "trazos": {nombre: {"vista", "puntos": [[x, y]…], "simetrico": true|false, "nota"}},
   "piezas": [{"id", "nombre", "modo": "barrido", "eje": "fondo", "seccion": trazo | [{"en": metros, "trazo"}], "guias": [trazo, trazo],
               "recortes": [trazo…]}  |  {"id", "nombre", "modo": "interseccion", "recortes": [trazo, trazo…]}],
   "lineas": [trazo…]                 (solo se dibujan: una puerta, un despiece)
   "comprobaciones": [{"nombre", "eje": "X"|"Y"|"Z", "en": {"Y": 2.0, "Z": 1.0}, "otra": metros, "de": "quién lo dice"}]}
Un trazo "simetrico" es media figura: se completa con su reflejo respecto del eje (primera coordenada igual a 0).

Más maneras de hacer una pieza: "extrusion" ({"trazo", "desde", "hasta"}: un contorno llevado entre dos medidas) y "hueco" (igual,
pero se quita: un portón, una ventana). "cono" ({"vertice", "base" o "bases"}): del vértice a cada base, todo rectas; cada base es un
contorno cerrado en el espacio sacado de DOS vistas que comparten un eje ({"frontal": trazo, "lateral": trazo}: la forma en una y el
plano en el que está, visto de canto, en la otra), o un contorno de la planta a una altura ({"planta": trazo, "z": 0}). Cualquier pieza puede llevar "contornos": trazos de las fotos que su
volumen tiene que cumplir aunque no se usen para construirla (proceso/comprobaciones.py los compara). Es la pieza para una concha con un borde curvo y otro recto: un barrido entre dos
secciones distintas dobla las rectas (pasa poco a poco de una forma a otra) y en una foto la arista recta sale curva. Una vista con "plano" ({"esquinas", "ancho", "alto"?}) está ABATIDA: un rectángulo del edificio
visto en perspectiva se lleva a verdadera magnitud, y lo que haya en ese plano se mide en metros. Una vista con "suelo" mide el suelo de
una foto en perspectiva por dos circunferencias concéntricas de radio conocido (los anillos de una plataforma): sin saber la cámara. Varias plantas sobre la misma imagen de
arriba, cada una con su frente, sitúan varias piezas en el mismo lugar; {"copia_de", "marco", "espejo"} repite una pieza igual.

Una foto hecha desde cerca dice desde dónde está hecha: "distancia" (metros de la cámara al plano de sus trazos) y "ojo" (el punto de ese
plano, en metros, al que mira). Entonces cada trazo puede decir a qué "fondo" está (metros más lejos que ese plano; negativo, más cerca) y
se pasa a metros sin construirlo a mano; y el volumen se mira desde esa cámara con lo tapado tapado: un peto tapa el pie de lo que hay
detrás y una visera el arranque de lo de encima, así que lo que se compara con la foto es lo que se ve (lo_que_ve_la_camara,
trazos_contra_lo_que_se_ve: a cuántos píxeles queda cada trazo del borde del volumen que se ve).

Una foto hecha desde cualquier sitio, inclinada o desde arriba, es una vista "tipo": "foto" con su "camara": la matriz "P", los
parámetros "par" de proceso/camara.py, o "anillos" de un cuerpo redondo (proceso/revolucion.py: con un radio conocido —la escala, de
Google Earth— y una cota conocida —el cero— la propia foto mide el radio y la cota de los demás anillos, con su margen; "eje" y "rumbo"
la colocan en el lugar, y ajustar_rumbo busca el rumbo con lo que no es redondo). Sirve para comprobar con otra foto independiente
(lo_que_se_ve, y cada anillo contra su pieza) y para construir: un trazo con "plano" ({"z": altura}, {"y": …} o {"x": …}) se abate a ese
plano por su rayo y queda como un trazo de planta, de frontal o de lateral.

volumen: escribe SALIDA/lamina.png (planta, alzados y sección, acotados, y el volumen), un .stl por pieza, total.stl y medidas.json (con
"trazos_sobre_fotos": cada trazo de una foto con cámara frente al volumen); con --fotos, cada vista con el volumen dibujado encima de su
foto (sobre_<vista>.jpg; en una foto con cámara, solo lo que se ve, y en morado los trazos que se separan). Las fotos no se guardan nunca en el repositorio.
"""
import json, math, os, sys
import numpy as np

EJES = {"planta": (0, 1), "frontal": (0, 2), "lateral": (1, 2)}            # qué dos ejes del edificio dibuja cada tipo de vista
MIRA = {"planta": 2, "frontal": 1, "lateral": 0}                           # el eje a lo largo del cual se mira
NOMBRE_EJE = {"ancho": 0, "fondo": 1, "alto": 2}; LETRA = "XYZ"
NOMBRE_VISTA = {"planta": "Planta de cubiertas", "frontal": "Alzado frontal", "lateral": "Alzado lateral"}
LEJOS = 1000.0
PUNTA = 0.02


# ---------- de la imagen a metros ----------
def _tipo(doc, vista): return doc["vistas"][vista].get("tipo", vista)


def _marco(v, tipo):
    """Escala (m por píxel), los dos ejes de la vista en píxeles, y el punto de la imagen que vale `vale` en metros."""
    if v.get("en_metros"): return 1.0, np.array([1.0, 0.0]), np.array([0.0, 1.0]), np.zeros(2), np.zeros(2)
    e = v["escala"]; p0, p1 = _puntos_de_escala(e); largo = math.dist(p0, p1)
    if largo <= 0 or e["metros"] <= 0: raise ValueError("la escala necesita dos puntos distintos y una medida mayor que cero")
    j = v.get("eje") or {"de": [0, 0], "a": [1, 0]}; d = np.subtract(j["a"], j["de"]).astype(float); d /= np.linalg.norm(d)
    n = np.array([d[1], -d[0]])                                             # un cuarto de vuelta a la izquierda en pantalla: «arriba» si d va a la derecha
    if tipo != "planta" and n[1] > 0: n = -n                                # en un alzado el segundo eje es siempre hacia arriba, se mire desde el lado que se mire
    a = v.get("ancla") or {"punto": j["de"], "vale": [0, 0]}
    s = e["metros"] / largo
    f = _fondo_numerico(e)
    if f and v.get("distancia"): s *= float(v["distancia"]) / (float(v["distancia"]) + f)     # la escala medida más cerca o más lejos que el plano de los trazos (E4)
    return s, d, n, np.array(a["punto"], float), np.array(a["vale"], float)


def _puntos_de_escala(e):
    """Los dos puntos de la imagen entre los que se midió la escala: «puntos» (formato 2, specs/E6) o «de» y «a» (formato 1)."""
    if e.get("puntos"): return e["puntos"][0], e["puntos"][1]
    return e["de"], e["a"]


# ---------- supuestos declarados (specs/E6) ----------
def _es_uso(x): return isinstance(x, dict) and isinstance(x.get("supuesto"), str) and set(x) <= {"supuesto", "por", "mas"}


def tiene_supuestos(x):
    """Si en algún sitio de x se usa un supuesto ({"supuesto": nombre})."""
    if _es_uso(x): return True
    if isinstance(x, dict): return any(tiene_supuestos(v) for v in x.values())
    if isinstance(x, list): return any(tiene_supuestos(v) for v in x)
    return False


def valor_de_supuesto(doc, uso, valores=None):
    """Lo que vale un uso de un supuesto: {"supuesto": nombre, "por"?: factor, "mas"?: número o otro uso} → valor × por + mas.
    `valores` cambia el valor de algunos supuestos (sus extremos, en supuestos_que_pesan)."""
    S = doc.get("supuestos") or {}; n = uso["supuesto"]
    if n not in S: raise ValueError(f"supuesto sin declarar: «{n}» se usa y no está en «supuestos» (con su valor, su rango y por qué)")
    v = float((valores or {}).get(n, S[n]["valor"]))
    mas = uso.get("mas", 0.0); mas = valor_de_supuesto(doc, mas, valores) if _es_uso(mas) else float(mas)
    return round(v * float(uso.get("por", 1.0)) + mas, 9)


def con_supuestos(doc, valores=None):
    """El documento con cada supuesto puesto en su valor (o en el que diga `valores`): una copia; el original no cambia. Sin
    supuestos en uso, devuelve el mismo documento."""
    if not valores and not tiene_supuestos({k: doc.get(k) for k in ("piezas", "trazos", "vistas")}): return doc
    import copy

    def poner(x):
        if _es_uso(x): return valor_de_supuesto(doc, x, valores)
        if isinstance(x, dict): return {k: poner(v) for k, v in x.items()}
        if isinstance(x, list): return [poner(v) for v in x]
        return x
    out = copy.copy(doc)
    for k in ("piezas", "trazos", "vistas"):
        if k in doc: out[k] = poner(doc[k])
    return out


# ---------- los detalles, en su propio archivo (specs/E6) ----------
def separar_detalles(doc, prefijo="det"):
    """(el documento sin detalles, los detalles): las vistas de detalle («detalle_de»), los trazos, líneas y piezas que empiezan por
    «det_» y "detalles". Los detalles van en detalles.json, al lado de tres_vistas.json."""
    import copy
    d = copy.deepcopy(doc); es = lambda n: str(n).startswith(prefijo + "_")
    D = dict(formato=2, nota="Detalles (huecos leídos de una fachada) del documento de tres vistas de esta carpeta: van aparte para que regenerar tres_vistas.json no los pierda.",
             vistas={n: v for n, v in d.get("vistas", {}).items() if v.get("detalle_de")}, trazos={n: t for n, t in d.get("trazos", {}).items() if es(n)},
             lineas=[n for n in d.get("lineas", []) if es(n)], piezas=[p for p in d.get("piezas", []) if es(p.get("id"))], detalles=d.pop("detalles", {}))
    d["vistas"] = {n: v for n, v in d.get("vistas", {}).items() if n not in D["vistas"]}
    d["trazos"] = {n: t for n, t in d.get("trazos", {}).items() if n not in D["trazos"]}
    if "lineas" in d: d["lineas"] = [n for n in d["lineas"] if not es(n)]
    d["piezas"] = [p for p in d.get("piezas", []) if not es(p.get("id"))]
    return d, D


def con_detalles(doc, D):
    """El documento con sus detalles (detalles.json) juntos, como si estuvieran dentro: una copia."""
    if not D: return doc
    d = dict(doc); d["vistas"] = {**doc.get("vistas", {}), **(D.get("vistas") or {})}; d["trazos"] = {**doc.get("trazos", {}), **(D.get("trazos") or {})}
    d["lineas"] = list(doc.get("lineas", [])) + [n for n in D.get("lineas", []) if n not in doc.get("lineas", [])]
    d["piezas"] = list(doc.get("piezas", [])) + list(D.get("piezas") or []); d["detalles"] = {**(doc.get("detalles") or {}), **(D.get("detalles") or {})}
    return d


def leer(ruta, supuestos=True):
    """Un documento de tres vistas, con los detalles de su carpeta (detalles.json) y, si `supuestos`, con cada supuesto en su valor."""
    doc = json.load(open(ruta, encoding="utf-8")); r = os.path.join(os.path.dirname(os.path.abspath(ruta)), "detalles.json")
    if os.path.exists(r): doc = con_detalles(doc, json.load(open(r, encoding="utf-8")))
    return con_supuestos(doc) if supuestos else doc


def _fondo_numerico(x):
    """El fondo de un trazo o de una escala en metros: el número que dice, el que el método calculó para «frente» o «silueta»
    («fondo_m»), o 0 si no dice nada."""
    if x.get("fondo_m") is not None: return float(x["fondo_m"])
    f = x.get("fondo")
    return float(f) if isinstance(f, (int, float)) else 0.0


def abatimiento(v):
    """La correspondencia foto → plano de una vista abatida: un rectángulo del edificio visto en perspectiva, con sus cuatro esquinas
    señaladas (abajo-izq, abajo-der, arriba-der, arriba-izq) y su ancho en metros (de la planta, de Google Earth o de una cota).
    Si no se da su alto, sale de la propia perspectiva (proceso/abatir.py: el rectángulo tiene ángulos rectos y la foto no está recortada).
    Devuelve (matriz foto → metros, alto en metros, cómo se ha sacado el alto)."""
    from proceso.abatir import abatir, proporcion_de_rectangulo
    pl = v["plano"]; E = np.asarray(pl["esquinas"], float); W = float(pl["ancho"]); u0, v0 = pl.get("vale", [0.0, 0.0])
    if pl.get("alto"): H, de = float(pl["alto"]), "dado"
    else:
        if not v.get("tamano"): raise ValueError("una vista abatida sin su alto necesita el tamaño de la foto (\"tamano\"): el alto sale de la perspectiva, que depende del centro de la imagen")
        r, _ = proporcion_de_rectangulo(E, tuple(v["tamano"])); H, de = W / r, "sacado de la perspectiva"
    M, _ = abatir(E, [[u0, v0], [u0 + W, v0], [u0 + W, v0 + H], [u0, v0 + H]]); return M, H, de


def suelo_por_circulos(v):
    """Una foto (o un fotograma de vídeo) que ve el suelo en perspectiva: dos circunferencias concéntricas del suelo de radio conocido
    (los anillos de una plataforma, el borde de una plaza; los radios salen de la planta) dan los metros sobre el suelo sin saber nada
    de la cámara (proceso/abatir.py: plano_por_circulos). "suelo": {"circulos": [{"puntos", "radio"}, {"puntos", "radio"}],
    "eje": [p, q] (opcional), "vale": [u, v] (dónde cae el centro común en los ejes de la planta)}. Devuelve la matriz foto → metros."""
    from proceso.abatir import plano_por_circulos
    s = v["suelo"]; H, _ = plano_por_circulos([c["puntos"] for c in s["circulos"]], [c["radio"] for c in s["circulos"]], s.get("eje"))
    u0, v0 = s.get("vale", [0.0, 0.0]); return np.array([[1, 0, u0], [0, 1, v0], [0, 0, 1.0]]) @ H


def a_metros(v, puntos, tipo="frontal"):
    if v.get("suelo"):
        from proceso.abatir import a_plano
        return a_plano(suelo_por_circulos(v), np.asarray(puntos, float).reshape(-1, 2))
    if v.get("plano"):
        from proceso.abatir import a_plano
        return a_plano(abatimiento(v)[0], np.asarray(puntos, float).reshape(-1, 2))
    s, d, n, p0, v0 = _marco(v, tipo); Q = np.asarray(puntos, float).reshape(-1, 2) - p0; return v0 + s * np.c_[Q @ d, Q @ n]


def a_pixeles(v, uv, tipo="frontal"):
    if v.get("suelo"):
        from proceso.abatir import a_plano
        return a_plano(np.linalg.inv(suelo_por_circulos(v)), np.asarray(uv, float).reshape(-1, 2))
    if v.get("plano"):
        from proceso.abatir import a_plano
        return a_plano(np.linalg.inv(abatimiento(v)[0]), np.asarray(uv, float).reshape(-1, 2))
    s, d, n, p0, v0 = _marco(v, tipo); W = (np.asarray(uv, float).reshape(-1, 2) - v0) / s; return p0 + W[:, :1] * d + W[:, 1:] * n


def a_su_fondo(v, U, fondo):
    """Lo que en una foto hecha desde cerca ("distancia", "ojo") está `fondo` metros más lejos que el plano de los trazos (negativo: más
    cerca), llevado a su verdadera magnitud: en la foto lo lejano sale más pequeño y lo cercano más grande, así que en metros de su plano
    se estira o se encoge alrededor del punto al que mira la cámara. `fondo`: un número o uno por punto."""
    D = float(v["distancia"]); o = np.array(v.get("ojo", [0, 0]), float); U = np.asarray(U, float); f = np.asarray(fondo, float).reshape(-1)
    if len(f) == 1: f = np.full(len(U), f[0])
    elif len(f) != len(U): raise ValueError(f"«fondo» tiene que ser un número o uno por punto ({len(U)})")
    return o + (U - o) * ((D + f) / D)[:, None]


FONDOS = ("frente", "silueta")


def _planta_de_pieza(doc, pid):
    """El contorno en planta de una pieza (metros, en los ejes de la planta) y el nombre de su vista, o (None, None)."""
    for p in doc.get("piezas", []):
        if p.get("id") != pid: continue
        for n in list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")]:
            t = doc.get("trazos", {}).get(n) if n else None
            if t and _tipo(doc, t["vista"]) == "planta" and not isinstance(t.get("fondo"), str):
                return trazo(doc, n)[0], t["vista"]
    return None, None


def fondo_desde_la_planta(doc, vista, pid, como, ancho=None):
    """A qué fondo (metros más lejos que el plano de los trazos de la foto; negativo, más cerca) está lo que marca un trazo de la pieza
    `pid` en una foto hecha desde cerca: «frente», lo más cercano de su planta; «silueta», donde el contorno toca la silueta vista desde
    la cámara (los dos puntos de tangencia; su media). Para una escala medida de silueta a silueta (`ancho`: sus metros), el fondo al que
    los dos rayos de la silueta están a esos metros. Sale de la planta, no se pone a mano (E4)."""
    v = doc["vistas"][vista]; tipo = _tipo(doc, vista)
    if not v.get("distancia"): raise ValueError(f"un trazo de «{vista}» dice «{como}», pero la vista no dice desde dónde está hecha la foto (\"distancia\")")
    Q, vp = _planta_de_pieza(doc, pid)
    if Q is None: raise ValueError(f"«{como}»: la pieza «{pid}» no tiene un contorno en planta del que sacar su fondo")
    X = np.c_[Q, np.zeros(len(Q))]; T = paso_de_marco(doc, marco_de_vista(doc, vp), marco_de_vista(doc, vista))
    Y = (T[:, :3] @ X.T).T + T[:, 3]
    k = MIRA[tipo]; i = EJES[tipo][0]; sg = _sentido(v) if tipo == "frontal" else -_sentido(v)
    prof = sg * Y[:, k]                                                    # metros más lejos que el plano de los trazos
    if como == "frente": return float(prof.min())
    D = float(v["distancia"]); o = float((v.get("ojo") or [0, 0])[0])
    ang = (Y[:, i] - o) / (D + prof)                                       # dirección desde la cámara, en planta
    if ancho: return float(ancho) / float(ang.max() - ang.min()) - D        # una escala: donde los dos rayos de la silueta están a `ancho` metros
    return float((prof[int(np.argmin(ang))] + prof[int(np.argmax(ang))]) / 2.0)


def resolver_fondos(doc):
    """Pone en «fondo_m» el fondo en metros de cada trazo y de cada escala que dice «frente» o «silueta». Una escala con «silueta» es la de
    la pieza que dice («pieza»), o la de la única pieza redonda o la única pieza que construye esa vista."""
    T = doc.get("trazos", {})
    for n, t in T.items():
        if isinstance(t.get("fondo"), str) and t.get("fondo_m") is None:
            if t["fondo"] not in FONDOS: raise ValueError(f"«{n}»: «fondo» es un número o «frente»/«silueta», no «{t['fondo']}»")
            pid = t.get("pieza") or next((p["id"] for p in doc.get("piezas", []) if n in list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")]), None)
            t["fondo_m"] = fondo_desde_la_planta(doc, t["vista"], pid, t["fondo"])
    for nombre, v in doc.get("vistas", {}).items():
        e = v.get("escala") or {}
        if isinstance(e.get("fondo"), str) and e.get("fondo_m") is None:
            pid = e.get("pieza")
            if not pid:
                usan = [p["id"] for p in doc.get("piezas", []) if any((T.get(x) or {}).get("vista") == nombre for x in list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")] if x)]
                if len(usan) != 1: raise ValueError(f"la escala de «{nombre}» dice «{e['fondo']}» y no dice de qué pieza es (\"pieza\")")
                pid = usan[0]
            e["fondo_m"] = fondo_desde_la_planta(doc, nombre, pid, e["fondo"], ancho=e.get("metros") if e["fondo"] == "silueta" else None)
    return doc


# ---------- fotos hechas desde cualquier sitio (inclinadas, desde arriba): vistas «foto» con su cámara ----------
_CAMARAS = {}


def anillos_de_foto(v, margen=False):
    """La cámara y los anillos de una vista «foto» situada por los anillos de un cuerpo redondo (proceso/revolucion.py, ajustar_conjunto):
    "camara": {"anillos": [{"pieza", "borde": "arriba"|"abajo", "radio": metros o null, "cota": metros o null, "marcas": {"izq", "der",
    "cerca"?, "puntos"?, "lejos"?}}], "eje": [x, y] del eje en el lugar, "rumbo": hacia dónde está la cámara vista desde el eje (grados
    desde +X hacia +Y), "z0": a qué altura del lugar está la cota 0 de los anillos, "escala_de": de dónde sale el radio conocido}.
    "izq" y "der" son donde el borde toca la silueta; "cerca" y "puntos", puntos cualesquiera del arco que se ve.
    Un anillo que no está en el eje (una visera corrida) lleva "centro": [dx, dy] (cuánto está corrido, en los ejes del lugar, p. ej. del
    satélite) y entonces el rumbo sale del propio ajuste; con "centro": "libre" lo corrido lo mide la foto. Un anillo corrido puede dejar
    dos cámaras que ven lo mismo (con lo corrido hacia la cámara o hacia atrás): "rumbo_aprox" (de qué lado está hecha la foto, del
    satélite o de ajustar_rumbo) elige; sin él, el resultado dice "ambigua" con los dos rumbos. Sin anillo corrido, los anillos no dicen
    de qué lado está hecha la foto: si la vista no da "rumbo" (ni "rumbo_aprox"), el resultado dice "rumbo_sin_decir" y no se inventa uno.
    Hace falta al menos un radio conocido (la escala, de Google Earth o del satélite) y una cota conocida (el cero); lo demás lo mide la
    propia foto, con su cámara inclinada. Una cámara fuera de los límites físicos (revolucion.LIMITES) deja "imposible" con el porqué.
    La cámara se ajusta una sola vez por foto y se guarda: con margen=True, el margen de cada radio y cota sale de ese mismo ajuste (del
    error que queda, contando las incógnitas; nunca más estrecho que el "error_px" que dice quien señala)."""
    from . import revolucion
    c = v["camara"]; tam = tuple(v["tamano"])
    corrido = any(isinstance(a.get("centro"), (list, tuple)) and any(abs(float(x)) > 1e-9 for x in a["centro"]) for a in c["anillos"])
    giro = None if (c.get("rumbo") is None or not corrido) else 270.0 - float(c["rumbo"])   # el rumbo solo cambia el ajuste con un anillo corrido
    forma = c.get("forma_conocida"); z0 = float(c.get("z0", 0.0))
    clave = json.dumps([c["anillos"], v["tamano"], giro, z0, forma], sort_keys=True, default=str)
    A = [dict(radio=a.get("radio"), cota=a.get("cota"), marcas=a["marcas"], **({"centro": a["centro"]} if a.get("centro") is not None else {})) for a in c["anillos"]]
    if clave not in _CAMARAS: _CAMARAS[clave] = revolucion.ajustar_conjunto(A, tam, giro=giro, z0=z0, forma=forma)
    R = dict(_CAMARAS[clave]); S = R.get("soluciones") or [R]
    if len(S) > 1:                                                                      # dos cámaras ven lo mismo: decide de qué lado está hecha la foto
        if c.get("rumbo_aprox") is not None:
            lejos = lambda x: abs(((270.0 - x["giro"]) - float(c["rumbo_aprox"]) + 180) % 360 - 180)
            R = dict(min(S, key=lejos), soluciones=S)
        else: R["ambigua"] = [round((270.0 - x["giro"]) % 360, 1) for x in S]
    if c.get("rumbo") is not None: R["rumbo"] = float(c["rumbo"])
    elif corrido: R["rumbo"] = (270.0 - R["giro"]) % 360
    elif c.get("rumbo_aprox") is not None: R["rumbo"] = float(c["rumbo_aprox"])
    else: R["rumbo"] = None; R["rumbo_sin_decir"] = True
    error_px = float(c.get("error_px", 1.5))
    # ---- el estiramiento: solo si sale de una forma conocida y su margen excluye 1,00 (specs/E3) ----
    if R["ajuste"].get("aspecto_en") is not None:
        a = revolucion.margen_de_ajuste(R, error_px=error_px, indices=[R["ajuste"]["aspecto_en"]])[0]
        aplicado = a["min"] > 1.0 or a["max"] < 1.0
        R["aspecto"] = dict(a, aplicado=aplicado, de=f"de la forma conocida ({forma.get('tipo')}) marcada en la foto")
        if not aplicado:                                                                # dudoso: no se aplica; la cámara, sin estirar
            k = (clave, "sin_estirar", round(R["giro"], 3))
            if k not in _CAMARAS: _CAMARAS[k] = revolucion.ajustar_conjunto(A, tam, arranques=R["q"][:R["ajuste"]["base"]], giro=giro, z0=z0)
            R = dict(_CAMARAS[k], aspecto=R["aspecto"], soluciones=R.get("soluciones"), **{x: R[x] for x in ("rumbo", "ambigua", "rumbo_sin_decir") if x in R})
    else:
        R["aspecto"] = dict(valor=1.0, min=1.0 - ESTIRAMIENTO_POSIBLE, max=1.0 + ESTIRAMIENTO_POSIBLE, aplicado=False,
                            de="sin forma conocida: no se puede medir; el estiramiento posible va al margen")
        if c.get("aspecto") is not None: R["aspecto_a_mano"] = c["aspecto"]           # escrito a mano, sin prueba: no se aplica (foto_deformada falla)
    if margen:
        R["margen"] = revolucion.margen_de_ajuste(R, error_px=error_px)
        k = (clave, "deformaciones", round(R["giro"], 3), R["aspecto"]["aplicado"])
        if k not in _CAMARAS: _CAMARAS[k] = _lo_que_mueve_deformar(A, tam, R, giro, z0)
        D = _CAMARAS[k]; R["margen"]["deformaciones"] = D["de"]
        for m, d in zip(R["margen"]["anillos"], D["anillos"]):
            for x in ("radio", "cota"): m[x]["min"] -= d[x]; m[x]["max"] += d[x]; m[x]["por_deformar"] = d[x]
    return R


ESTIRAMIENTO_POSIBLE = 0.03     # lo que puede estar estirada en vertical una foto escaneada o una captura sin que se pueda ver (specs/E3)
RECORTE_POSIBLE = 0.10          # lo que puede estar corrido el centro óptico de una foto recortada, en fracción de su tamaño (specs/E3)


def _lo_que_mueve_deformar(A, tam, R, giro, z0):
    """Cuánto se mueve cada radio y cota de una foto situada por anillos con lo que los anillos no pueden ver: el estiramiento vertical
    (si no se ha medido y aplicado: entre lo que dice la forma conocida y 1,00, o ±3 % sin ella) y el recorte (el centro óptico corrido
    ±10 % del alto y del ancho). Se reajusta la cámara con cada uno puesto (desde la cámara ya ajustada) y se suma lo que más se aparta
    cada medida por cada causa. Devuelve {"de": [causas], "anillos": [{"radio": m, "cota": m}]}."""
    from . import revolucion
    q = R["q"][:R["ajuste"]["base"]]; a0 = R["aspecto"]["valor"] if R["aspecto"]["aplicado"] else 1.0; W, H = tam
    causas = {"recorte vertical": [dict(aspecto=a0, centro=(0.0, s * RECORTE_POSIBLE * H)) for s in (-1, 1)],
              "recorte horizontal": [dict(aspecto=a0, centro=(s * RECORTE_POSIBLE * W, 0.0)) for s in (-1, 1)]}
    if not R["aspecto"]["aplicado"]:
        lo, hi = min(R["aspecto"]["min"], 1.0), max(R["aspecto"]["max"], 1.0); causas["estiramiento"] = [dict(aspecto=lo), dict(aspecto=hi)]
    out = [dict(radio=0.0, cota=0.0) for _ in R["anillos"]]
    for variantes in causas.values():
        peor = [dict(radio=0.0, cota=0.0) for _ in R["anillos"]]
        for k in variantes:
            try: V = revolucion.ajustar_conjunto(A, tam, arranques=q, giro=giro, z0=z0, **k)["anillos"]
            except ValueError: continue
            for p, v, x in zip(peor, V, R["anillos"]):
                for c in ("radio", "cota"): p[c] = max(p[c], abs(v[c] - x[c]))
        for o, p in zip(out, peor):
            for c in ("radio", "cota"): o[c] += p[c]
    return dict(de=list(causas), anillos=out)


def camara_de_foto(v):
    """La cámara (3 × 4, en los ejes del lugar) de una vista «foto». "camara": {"P": matriz 3 × 4} | {"par": [f, x, y, z, guiñada,
    cabeceo, alabeo(, cx, cy)]} (proceso/camara.py) | {"anillos": …, "eje", "rumbo", "z0"} (anillos_de_foto)."""
    c = v.get("camara") or {}; W, H = v["tamano"]
    if c.get("P") is not None: return np.asarray(c["P"], float)
    if c.get("par") is not None:
        from .camara import camara
        return camara(c["par"], W, H)
    if c.get("anillos"):
        from .camara import _K, _R
        A = anillos_de_foto(v); q = A["q"]; C = np.array([0.0, -abs(q[0]), q[1]]); R = _R(q[2], q[3], q[4]); K = _K(abs(q[5]), (W, H))
        if A["aspecto"]["aplicado"]: K[1, 1] *= A["aspecto"]["valor"]                     # la foto está estirada: medido con una forma conocida
        Pe = K @ np.c_[R, -R @ C]
        if A.get("imposible"): raise ValueError(f"no se mide con esta foto: {A['imposible']}")
        if A.get("rumbo") is None: raise ValueError("rumbo sin decir: los anillos no dicen de qué lado está hecha la foto y la vista no da su \"rumbo\"")
        rumbo = A["rumbo"]
        a = math.radians(270.0 - rumbo); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        e = np.array([*map(float, c.get("eje", [0.0, 0.0])), float(c.get("z0", 0.0))]); return Pe @ np.vstack([np.c_[Rz, -Rz @ e], [0, 0, 0, 1]])
    raise ValueError("una vista «foto» necesita su cámara: \"P\", \"par\" o \"anillos\"")


def _de_foto(doc, nombre, t, v):
    """Un trazo de una vista «foto» llevado por su rayo al plano que dice ("plano": {"z": altura} → planta; {"y": fondo} → frontal;
    {"x": ancho} → lateral): abatir con la cámara de la foto. Devuelve (puntos N×2, tipo de vista)."""
    pl = t.get("plano") or {}; k = next((k for k in ("z", "y", "x") if k in pl), None)
    if k is None: raise ValueError(f"«{nombre}» es de una foto con cámara: para construir con él hay que decir en qué plano está (\"plano\": {{\"z\": altura}}, {{\"y\": …}} o {{\"x\": …}})")
    from .camara import al_plano
    i = "xyz".index(k); punto = np.zeros(3); punto[i] = float(pl[k]); normal = np.zeros(3); normal[i] = 1.0
    X = al_plano(camara_de_foto(v), np.asarray(t["puntos"], float), punto, normal)
    return X[:, [j for j in range(3) if j != i]], {"z": "planta", "y": "frontal", "x": "lateral"}[k]


def trazo(doc, nombre):
    """Un trazo en metros, en los ejes de su vista. Devuelve (puntos N×2, tipo de vista).
    Un trazo de una foto hecha desde cerca puede decir a qué "fondo" está (metros más lejos que el plano de los trazos; negativo, más
    cerca): una fachada por delante del eje, la punta de una visera corrida hacia la cámara. Se pasa a metros en su plano, sin construirlo a mano.
    Un trazo de una vista «foto» (con cámara inclinada) dice en qué "plano" está y se abate a él por su rayo."""
    if nombre not in doc.get("trazos", {}): raise ValueError(f"no existe el trazo «{nombre}»")
    t = doc["trazos"][nombre]; v = doc["vistas"][t["vista"]]; tipo = _tipo(doc, t["vista"])
    if tipo == "foto": return _de_foto(doc, nombre, t, v)
    if (isinstance(t.get("fondo"), str) and t.get("fondo_m") is None) or (isinstance((v.get("escala") or {}).get("fondo"), str) and (v.get("escala") or {}).get("fondo_m") is None):
        resolver_fondos(doc)
    U = a_metros(v, t["puntos"], tipo)
    if t.get("fondo") is not None:
        if not v.get("distancia"): raise ValueError(f"«{nombre}» dice a qué fondo está, pero su vista no dice desde dónde está hecha la foto (\"distancia\", \"ojo\")")
        U = a_su_fondo(v, U, t["fondo_m"] if t.get("fondo_m") is not None else t["fondo"])
    if t.get("simetrico"):
        if tipo == "lateral": raise ValueError(f"«{nombre}»: un trazo simétrico tiene que estar en la planta o en el frontal")
        U = np.vstack([U, (U * [-1, 1])[::-1]])
    return U, tipo


def _contorno(P):
    """Un contorno cerrado y limpio, recorrido a izquierdas, sin repetir el primer punto."""
    from shapely.geometry import Polygon
    g = Polygon(np.asarray(P, float)).buffer(0)
    if g.is_empty: raise ValueError("el contorno no encierra superficie")
    if g.geom_type != "Polygon": g = max(g.geoms, key=lambda x: x.area)
    Q = np.array(g.exterior.coords)[:-1]; x, y = Q[:, 0], Q[:, 1]
    return Q if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else Q[::-1]


# ---------- sólidos ----------
def _solido(V, F):
    import manifold3d as m3
    V = np.asarray(V, float); F = np.asarray(F, np.int64); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0: F = F[:, ::-1]      # las caras, mirando hacia fuera
    m = m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32)))
    if m.status() != m3.Error.NoError or m.is_empty(): raise ValueError(f"el sólido no cierra ({m.status()})")
    return m


def arista(doc, vistas):
    """Una ARISTA en el espacio sacada de dos vistas que comparten un eje (geometría descriptiva): {"frontal": trazo, "lateral": trazo}
    → puntos (N, 3) en metros. El primer trazo da la forma; del segundo se toma, a la misma medida del eje común, la coordenada que le
    falta al primero (el segundo tiene que ir siempre hacia el mismo lado en el eje común: una recta, un plano visto de canto)."""
    (ta, na), (tb, nb) = list(vistas.items())[:2]; A, tipo_a = trazo(doc, na); B, tipo_b = trazo(doc, nb)
    ea, eb = EJES[tipo_a], EJES[tipo_b]; comun = set(ea) & set(eb)
    if tipo_a == tipo_b or len(comun) != 1: raise ValueError(f"una arista necesita dos vistas distintas que compartan un eje («{na}», «{nb}»)")
    s = comun.pop(); m = next(e for e in eb if e != s)
    bs, bm = B[:, eb.index(s)], B[:, eb.index(m)]; o = np.argsort(bs)
    X = np.zeros((len(A), 3)); X[:, ea[0]], X[:, ea[1]] = A[:, 0], A[:, 1]; X[:, m] = np.interp(A[:, ea.index(s)], bs[o], bm[o]); return X


def _punto(doc, v):
    """Un punto en metros: [X, Y, Z], o {"vistas": {vista: trazo, otra: trazo}, "indice": i} (el punto i de la arista de esas dos vistas)."""
    if isinstance(v, dict): return arista(doc, v["vistas"])[int(v.get("indice", -1))]
    return np.asarray(v, float)


def _base(doc, b):
    """La base de un cono: {vista: trazo, otra: trazo} (dos vistas), {"planta": trazo, "z": metros} (un contorno del suelo o de una
    altura fija) o una lista de puntos [X, Y, Z]."""
    if isinstance(b, dict) and "z" in b:
        U, t = trazo(doc, b["planta"])
        if t != "planta": raise ValueError(f"«{b['planta']}»: una base a una altura fija se dibuja en la planta")
        return np.c_[U, np.full(len(U), float(b["z"]))]
    return arista(doc, b) if isinstance(b, dict) else np.asarray(b, float)


def cono(vertice, base):
    """El sólido entre un VÉRTICE y un contorno cerrado y plano (la base): todo lo que va del vértice al contorno son rectas, así que sus
    aristas y su silueta, se mire desde donde se mire, son rectas que pasan por el vértice (y el propio contorno)."""
    A = np.asarray(vertice, float); B = np.asarray(base, float)
    if np.allclose(B[0], B[-1]): B = B[:-1]
    c = B.mean(0); n = np.linalg.svd(B - c)[2][-1]
    if n @ (c - A) < 0: n = -n                                               # la normal de la base, hacia fuera (lejos del vértice)
    u = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
    Q = np.c_[(B - c) @ u, (B - c) @ v]
    if 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]) < 0: B, Q = B[::-1], Q[::-1]
    import manifold3d as m3
    T = np.asarray(m3.triangulate([Q]), np.int64); n_ = len(B); i = np.arange(n_)
    F = np.vstack([T, np.c_[np.full(n_, n_), (i + 1) % n_, i]]); return _solido(np.vstack([B, A]), F)


def prisma(tipo, P, a=-LEJOS, b=LEJOS):
    """El contorno de una vista llevado de a a b a lo largo de la dirección desde la que se mira."""
    import manifold3d as m3
    i, j = EJES[tipo]; k = MIRA[tipo]; M = np.zeros((3, 4)); M[i, 0] = M[j, 1] = M[k, 2] = 1; M[k, 3] = a
    return m3.Manifold.extrude(m3.CrossSection([_contorno(P)]), b - a).transform(M)


def _a_su_caja(P, n):
    """La forma de una sección, sin tamaño: n puntos repartidos por su contorno, empezando abajo a la izquierda, en una caja de 1 × 1."""
    P = _contorno(P); lo, hi = P.min(0), P.max(0); Q = (P - lo) / np.maximum(hi - lo, 1e-12)
    Q = np.roll(Q, -int(np.argmin(Q[:, 0] ** 2 + Q[:, 1] ** 2)), axis=0); C = np.vstack([Q, Q[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, C[:, 0]), np.interp(t, s, C[:, 1])]


def _tramo(G, w):
    """Entre qué dos valores queda un contorno (columnas: medida, sitio) en cada sitio w. Devuelve (mínimos, máximos); nan donde no llega."""
    G = np.asarray(G, float); A, B = G, np.roll(G, -1, axis=0); lo = np.full(len(w), np.inf); hi = np.full(len(w), -np.inf)
    for (a0, a1), (b0, b1) in zip(A, B):
        if a1 == b1: toca = np.isclose(w, a1); v0 = np.where(toca, min(a0, b0), np.inf); v1 = np.where(toca, max(a0, b0), -np.inf)
        else:
            f = (w - a1) / (b1 - a1); dentro = (f >= -1e-12) & (f <= 1 + 1e-12); v = a0 + f * (b0 - a0)
            v0 = np.where(dentro, v, np.inf); v1 = np.where(dentro, v, -np.inf)
        lo = np.minimum(lo, v0); hi = np.maximum(hi, v1)
    mal = ~np.isfinite(lo) | ~np.isfinite(hi); lo[mal] = np.nan; hi[mal] = np.nan
    return lo, hi


def barrido(secciones, guia_u, guia_v, eje="fondo", pasos=64, puntos=128):
    """Una sección que recorre un eje cambiando de tamaño.
    secciones: [(sitio, contorno)] en los ejes de la vista que se mira a lo largo del eje (una sola: la misma forma en todo el recorrido).
    guia_u, guia_v: contornos con columnas (medida, sitio): cuánto ocupa la sección, en su primer y en su segundo eje, en cada sitio."""
    import manifold3d as m3
    k = NOMBRE_EJE[eje]; i, j = [e for e in range(3) if e != k]
    S = sorted(((float(s), _a_su_caja(P, puntos)) for s, P in secciones), key=lambda x: x[0])
    gu, gv = np.asarray(guia_u, float), np.asarray(guia_v, float); w0 = max(gu[:, 1].min(), gv[:, 1].min()); w1 = min(gu[:, 1].max(), gv[:, 1].max())
    if not w1 > w0: raise ValueError("las dos guías no coinciden en ningún tramo del eje")
    q = np.r_[gu[:, 1], gv[:, 1], [s for s, _ in S]]; fino = 1e-6 * (w1 - w0)
    w = np.unique(np.r_[np.linspace(w0, w1, pasos + 1), q[(q > w0) & (q < w1)]]); w[0] += fino; w[-1] -= fino
    u0, u1 = _tramo(gu, w); v0, v1 = _tramo(gv, w); ok = ~(np.isnan(u0) | np.isnan(v0)); w, u0, u1, v0, v1 = w[ok], u0[ok], u1[ok], v0[ok], v1[ok]
    if len(w) < 2: raise ValueError("las guías no dejan sitio a la sección")
    u1 = np.maximum(u1, u0 + PUNTA); v1 = np.maximum(v1, v0 + PUNTA)           # una punta no se cierra del todo: se deja en dos centímetros, para que la malla no tenga caras de tamaño cero
    sitios = np.array([s for s, _ in S]); formas = np.array([f for _, f in S]); V = []
    for t, a0, a1, b0, b1 in zip(w, u0, u1, v0, v1):
        if len(S) == 1 or t <= sitios[0]: f = formas[0]
        elif t >= sitios[-1]: f = formas[-1]
        else: h = int(np.searchsorted(sitios, t)); r = (t - sitios[h - 1]) / (sitios[h] - sitios[h - 1]); f = (1 - r) * formas[h - 1] + r * formas[h]
        P = np.zeros((puntos, 3)); P[:, i] = a0 + f[:, 0] * (a1 - a0); P[:, j] = b0 + f[:, 1] * (b1 - b0); P[:, k] = t; V.append(P)
    n = puntos; K = len(V); V = np.vstack(V); a = np.arange(n); b = (a + 1) % n; F = []
    for c in range(K - 1): F += [np.c_[c * n + a, c * n + b, (c + 1) * n + b], np.c_[c * n + a, (c + 1) * n + b, (c + 1) * n + a]]
    for c in (0, K - 1):                                                       # las dos tapas
        T = np.asarray(m3.triangulate([V[c * n:(c + 1) * n][:, [i, j]]]), np.int64) + c * n; F.append(T[:, ::-1] if c == 0 else T)
    return _solido(V, np.vstack(F))


def _de(doc, nombres, tipo):
    """El trazo de ese tipo de vista entre los nombrados."""
    for nombre in nombres:
        U, t = trazo(doc, nombre)
        if t == tipo: return U
    raise ValueError(f"falta un trazo de {tipo} entre {list(nombres)}")


def solido_de_pieza(doc, pieza):
    import manifold3d as m3
    modo = pieza.get("modo", "interseccion"); cortes = [prisma(t, U) for U, t in (trazo(doc, r) for r in pieza.get("recortes", []))]
    if modo == "barrido":
        eje = pieza.get("eje", "fondo"); k = NOMBRE_EJE[eje]; de_seccion = next(t for t, m in MIRA.items() if m == k)
        sec = pieza["seccion"]; sec = [{"en": 0.0, "trazo": sec}] if isinstance(sec, str) else sec; S = []
        for s in sec:
            U, t = trazo(doc, s["trazo"])
            if t != de_seccion: raise ValueError(f"{pieza['id']}: con el eje «{eje}» la sección tiene que ser un trazo de {de_seccion}, y «{s['trazo']}» es de {t}")
            S.append((s["en"], U))
        i, j = EJES[de_seccion]; guias = []
        for e in (i, j):                                                    # la guía de cada eje de la sección: la vista que dibuja ese eje junto con el del recorrido
            tipo = next(t for t, (a, b) in EJES.items() if {a, b} == {e, k}); U = _de(doc, pieza["guias"], tipo)
            guias.append(U if EJES[tipo] == (e, k) else U[:, ::-1])
        m = barrido(S, guias[0], guias[1], eje, pieza.get("pasos", 64))
    elif modo in ("extrusion", "hueco"):
        U, t = trazo(doc, pieza["trazo"]); m = prisma(t, U, float(pieza["desde"]), float(pieza["hasta"]))
    elif modo == "cono":
        A = _punto(doc, pieza["vertice"]); bases = pieza.get("bases") or [pieza["base"]]
        m = m3.Manifold.batch_boolean([cono(A, _base(doc, b)) for b in bases], m3.OpType.Add)
    elif modo == "interseccion":
        if len({t for _, t in (trazo(doc, r) for r in pieza.get("recortes", []))}) < 2: raise ValueError(f"{pieza['id']}: la intersección necesita contornos de dos vistas distintas, por lo menos")
        m, cortes = cortes[0], cortes[1:]
    else: raise ValueError(f"{pieza['id']}: no conozco el modo «{modo}»")
    for c in cortes: m = m ^ c
    if m.is_empty(): raise ValueError(f"{pieza['id']}: las vistas no dejan ningún volumen en común")
    return m


# ---------- varias piezas en el mismo lugar ----------
def lugar(doc):
    """La planta que hace de lugar: la nombrada en "lugar" o la primera vista de planta. None si no hay ninguna."""
    if doc.get("lugar"): return doc["lugar"]
    return next((n for n, v in doc.get("vistas", {}).items() if v.get("tipo", n) == "planta"), None)


def marco_de_vista(doc, nombre):
    v = doc["vistas"][nombre]; return nombre if v.get("tipo", nombre) == "planta" else v.get("marco") or lugar(doc)


def marco_de_pieza(doc, pieza):
    """En qué ejes está dibujada una pieza: los de la planta que la dibuja (cada pieza tiene su frente), o los del lugar."""
    if pieza.get("marco"): return pieza["marco"]
    nombres = list(pieza.get("guias", [])) + list(pieza.get("recortes", [])) + [pieza.get("trazo")] + ([pieza["seccion"]] if isinstance(pieza.get("seccion"), str) else [x["trazo"] for x in pieza.get("seccion") or []])
    for n in nombres:
        if n in doc.get("trazos", {}): return marco_de_vista(doc, doc["trazos"][n]["vista"])
    return lugar(doc)


def paso_de_marco(doc, de, a):
    """La matriz 3×4 que lleva lo dibujado en los ejes de la planta `de` a los ejes de la planta `a` (las dos sobre la misma imagen de arriba)."""
    M = np.eye(4)[:3]
    if not de or not a or de == a: return M
    vd, va = doc["vistas"][de], doc["vistas"][a]; P = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    Q = a_metros(va, a_pixeles(vd, P, "planta"), "planta"); M[:2, :2] = np.c_[Q[1] - Q[0], Q[2] - Q[0]]; M[:2, 3] = Q[0]; return M


def construir(doc):
    """Los sólidos de todas las piezas, cada una en su sitio del lugar, y su unión sin los huecos.
    Una pieza {"copia_de": id, "marco": planta, "espejo": true} es otra igual dibujada con otro frente (dos salas iguales).
    Devuelve {"piezas": {id: sólido}, "huecos": {id: sólido}, "total": sólido}. Los supuestos van en su valor (con_supuestos)."""
    doc = con_supuestos(doc)
    resolver_fondos(doc)
    import manifold3d as m3
    L = lugar(doc); locales, P, Hu, modos = {}, {}, {}, {}
    for p in doc["piezas"]:
        modos[p["id"]] = p.get("modo") or modos.get(p.get("copia_de"), "interseccion")
        if p.get("copia_de"):
            if p["copia_de"] not in locales: raise ValueError(f"{p['id']}: «{p['copia_de']}» tiene que ir antes en la lista de piezas")
            m = locales[p["copia_de"]]; m = m.mirror((1, 0, 0)) if p.get("espejo") else m
        else: m = solido_de_pieza(doc, p)
        locales[p["id"]] = m; m = m.transform(paso_de_marco(doc, marco_de_pieza(doc, p), L))
        (Hu if modos[p["id"]] == "hueco" else P)[p["id"]] = m
    if not P: raise ValueError("no hay ninguna pieza que no sea un hueco")
    if Hu:
        quita = m3.Manifold.batch_boolean(list(Hu.values()), m3.OpType.Add); P = {i: m - quita for i, m in P.items()}
    return dict(piezas=P, huecos=Hu, total=m3.Manifold.batch_boolean(list(P.values()), m3.OpType.Add))


def _cerrada(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); return bool((np.unique(e, axis=0, return_counts=True)[1] == 2).all())


def malla(m, fino=0.005, rejilla=0.001):
    """La malla de un sólido, para guardarla o enseñarla. fino: lo que puede moverse la superficie al quitar caras que no aportan (metros).
    rejilla: los vértices se llevan a una rejilla de ese paso y se quitan las caras que se quedan sin superficie (astillas que dejan los
    cortes); si con eso la malla dejara de cerrar, se deja como estaba."""
    import trimesh
    g = (m.simplify(fino) if fino else m).to_mesh(); V = np.asarray(g.vert_properties, float)[:, :3]; F = np.asarray(g.tri_verts, np.int64)
    if rejilla:
        U, inv = np.unique(np.round(V / rejilla).astype(np.int64), axis=0, return_inverse=True); G = inv.reshape(-1)[F]
        G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]
        if len(G) and _cerrada(G): V, F = U * rejilla, G
    return trimesh.Trimesh(V, F, process=False)


# ---------- medidas y comprobaciones ----------
def _caja(m):
    b = np.array(m.bounding_box()); return b[:3], b[3:]


def extension(m, eje, en, grosor=0.05):
    """Cuánto mide el sólido a lo largo de un eje (X, Y o Z) por la recta que fijan las otras dos coordenadas. Devuelve (desde, hasta) o None."""
    import manifold3d as m3
    k = LETRA.index(eje); lo = np.full(3, -grosor / 2); hi = np.full(3, grosor / 2)
    for letra, valor in en.items(): lo[LETRA.index(letra)] += valor; hi[LETRA.index(letra)] += valor
    lo[k], hi[k] = -LEJOS, LEJOS; c = m ^ m3.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))
    if c.is_empty(): return None
    a, b = _caja(c); return float(a[k]), float(b[k])


def medidas(doc, S):
    """De cada pieza y del conjunto: ancho, fondo, alto y volumen. Y cada comprobación: lo que sale aquí frente a lo que dice otra fuente."""
    def una(m): a, b = _caja(m); return dict(ancho=round(float(b[0] - a[0]), 2), fondo=round(float(b[1] - a[1]), 2), alto=round(float(b[2] - a[2]), 2), desde=[round(float(x), 2) for x in a], hasta=[round(float(x), 2) for x in b], volumen=round(float(m.volume()), 1))
    out = dict(piezas={p["id"]: dict(nombre=p.get("nombre", p["id"]), **una(S["piezas"][p["id"]])) for p in doc["piezas"] if p["id"] in S["piezas"] and not S["piezas"][p["id"]].is_empty()},
               total=una(S["total"]), comprobaciones=[])
    for c in doc.get("comprobaciones", []):
        import manifold3d as m3
        sol = m3.Manifold.batch_boolean([S["piezas"][i] for i in c["piezas"]], m3.OpType.Add) if c.get("piezas") else S["total"]      # "piezas": medir solo esas
        if c.get("en"): e = extension(sol, c["eje"], c["en"])
        else: a, b = _caja(sol); k = LETRA.index(c["eje"]); e = (float(a[k]), float(b[k]))            # sin "en": lo que mide entero a lo largo de ese eje
        aqui = None if e is None else round(e[1] - e[0], 2)
        out["comprobaciones"].append(dict(nombre=c["nombre"], aqui=aqui, otra=c.get("otra"), de=c.get("de", ""), diferencia=None if aqui is None or c.get("otra") is None else round(aqui - c["otra"], 2)))
    return out


# ---------- dibujos ----------
_GIRO = {"planta": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], "frontal": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], "lateral": [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]}


def _sentido(v):
    """+1 si el primer eje de la vista va hacia la derecha de la imagen (se mira desde delante, o desde el costado derecho); −1 si va al revés."""
    j = (v or {}).get("eje"); return 1.0 if not j or j["a"][0] >= j["de"][0] else -1.0


def silueta(m, tipo, vista=None):
    """El contorno de un sólido visto en una vista: lista de polígonos en los ejes de la vista.
    Si la vista dice desde dónde está hecha la foto ("distancia" en metros hasta el plano de sus trazos y "ojo": a qué punto de ese
    plano apunta), el contorno sale en perspectiva: lo que está más lejos que ese plano, más pequeño, como en la foto."""
    import manifold3d as m3
    if vista and vista.get("distancia"):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        g = m.to_mesh(); P = np.asarray(g.vert_properties, float)[:, :3]; F = np.asarray(g.tri_verts); i, j = EJES[tipo]; k = MIRA[tipo]
        lejos = P[:, k] * (_sentido(vista) if tipo == "frontal" else -_sentido(vista)); D = float(vista["distancia"]); o = np.array(vista.get("ojo", [0, 0]), float)
        Q = o + (P[:, [i, j]] - o) * (D / np.maximum(D + lejos, 1e-6))[:, None]; T = [Polygon(Q[f]) for f in F]
        u = unary_union([t.buffer(0) for t in T if t.area > 1e-9]); partes = [u] if u.geom_type == "Polygon" else list(u.geoms)
        return [np.array(q.exterior.coords)[:-1] for q in partes if q.area > 0.02]
    c = m.transform(np.array(_GIRO[tipo], float)).project(); c = m3.CrossSection(c.to_polygons(), m3.FillRule.Positive)
    def area(p): return 0.5 * abs(float((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum()))
    return [p for p in (np.asarray(q) for q in c.to_polygons()) if area(p) > 0.02]


def camara_de_vista(doc, vista):
    """La cámara (3 × 4) de una foto hecha desde cerca ("distancia" y "ojo"): lleva un punto del lugar, en metros, a sus píxeles con la
    perspectiva de la foto (la misma que usa silueta). None si la vista no dice desde dónde está hecha la foto."""
    v = doc["vistas"][vista]; tipo = _tipo(doc, vista)
    if tipo == "foto": return camara_de_foto(v) if v.get("tamano") and v.get("camara") else None      # ya en los ejes del lugar
    if not v.get("distancia") or v.get("plano") or v.get("suelo") or v.get("en_metros"): return None
    s, d, n, p0, v0 = _marco(v, tipo); A = np.c_[d, n] / s; K = np.eye(3); K[:2, :2] = A; K[:2, 2] = p0 - A @ v0
    i, j = EJES[tipo]; k = MIRA[tipo]; sg = _sentido(v) if tipo == "frontal" else -_sentido(v); D = float(v["distancia"]); o = np.array(v.get("ojo", [0, 0]), float)
    M = np.zeros((3, 4)); M[0, i] = 1; M[0, k] = sg * o[0] / D; M[1, j] = 1; M[1, k] = sg * o[1] / D; M[2, k] = sg / D; M[2, 3] = 1
    vuelta = paso_de_marco(doc, marco_de_vista(doc, vista), lugar(doc)); vuelta = np.linalg.inv(np.vstack([vuelta, [0, 0, 0, 1]]))
    return K @ M @ vuelta


def lo_que_ve_la_camara(doc, S, vista, tam=None):
    """El volumen visto desde la cámara de una foto, con lo que tapa cada pieza tapado: qué pieza se ve en cada píxel y dónde hay un
    borde que se ve (silueta, aristas, el encuentro entre dos piezas). Desde abajo, un peto tapa el pie de lo que hay detrás y una visera
    tapa el arranque de lo de encima: lo que se compara con la foto es lo que se ve, no la figura entera de cada pieza.
    Devuelve {"pieza": índice por píxel (-1: nada), "ids", "borde", "z"} o None si la vista no tiene cámara o tamaño."""
    P = camara_de_vista(doc, vista); tam = tam or doc["vistas"][vista].get("tamano")
    if P is None or not tam: return None
    from .vista3d import render
    ids = [i for i, m in S["piezas"].items() if not m.is_empty()]; V, F, de, base = [], [], [], 0
    for q, i in enumerate(ids):
        g = S["piezas"][i].to_mesh(); Vi = np.asarray(g.vert_properties, float)[:, :3]; Fi = np.asarray(g.tri_verts, np.int64)
        V.append(Vi); F.append(Fi + base); de.append(np.full(len(Fi), q)); base += len(Vi)
    R = render(np.vstack(V), np.vstack(F), P, (int(tam[0]), int(tam[1])), aristas=25.0); de = np.concatenate(de)
    pz = np.where(R["cara"] >= 0, de[np.maximum(R["cara"], 0)], -1); b = R["borde"].copy()
    b[:, :-1] |= pz[:, :-1] != pz[:, 1:]; b[:-1, :] |= pz[:-1, :] != pz[1:, :]
    return dict(pieza=pz, ids=ids, borde=b, z=R["z"])


def _cada(P, paso):
    """Una polilínea remuestreada cada `paso` (en sus unidades)."""
    P = np.asarray(P, float)
    if len(P) < 2: return P
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if L[-1] <= 0: return P[:1]
    t = np.linspace(0, L[-1], max(2, int(L[-1] / paso) + 1)); return np.c_[np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])]


def tolerancia_px(tam):
    """Lo que puede separarse un trazo del borde que se ve del volumen: 3 píxeles, o el 0,4 % de la diagonal en una foto grande."""
    return max(3.0, 0.004 * math.hypot(*tam))


MARGEN_TRAMO = 0.02             # lo que puede apartarse una medida de una foto: el 2 % del tramo medido desde su cero (specs/E5)
DENTRO_MINIMO = 0.90            # un trazo pasa si al menos el 90 % de sus puntos caen dentro del margen (specs/E5)


def _aristas_finas(doc, S, vista, caja, px_max=4.0e6, k_max=4):
    """Las aristas que se ven del volumen desde la cámara de una foto, con precisión de fracción de píxel: se dibuja solo la `caja`
    (x0, y0, x1, y1, en píxeles de la foto) hasta k_max veces más fina y cada arista se pone ENTRE los dos píxeles que separa (no en uno
    de ellos). Devuelve (puntos M × 2 en píxeles de la foto, pieza de cada punto (índice en ids), ids, altura de cada punto en el lugar
    (m), píxeles que ocupa allí un metro en vertical). Una arista entre dos piezas está en las dos; la silueta, en la pieza que tapa el
    fondo."""
    from .vista3d import render
    P = camara_de_vista(doc, vista); x0, y0, x1, y1 = caja
    k = int(max(1, min(k_max, math.floor(math.sqrt(px_max / max((x1 - x0) * (y1 - y0), 1.0))))))
    Pc = np.array([[k, 0, -k * x0], [0, k, -k * y0], [0, 0, 1.0]]) @ P; tam = (int(math.ceil((x1 - x0) * k)), int(math.ceil((y1 - y0) * k)))
    ids = [i for i, m in S["piezas"].items() if not m.is_empty()]; V, F, de, base = [], [], [], 0
    for q, i in enumerate(ids):
        g = S["piezas"][i].to_mesh(); Vi = np.asarray(g.vert_properties, float)[:, :3]; Fi = np.asarray(g.tri_verts, np.int64)
        V.append(Vi); F.append(Fi + base); de.append(np.full(len(Fi), q)); base += len(Vi)
    V = np.vstack(V); F = np.vstack(F); de = np.concatenate(de)
    R = render(V, F, Pc, tam, aristas=None); cara, zb = R["cara"], R["z"]; pz = np.where(cara >= 0, de[np.maximum(cara, 0)], -1)
    M = Pc[:, :3]; ojo = -np.linalg.solve(M, Pc[:, 3]); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); n[np.einsum("ij,ij->i", n, ojo - V[F].mean(1)) < 0] *= -1; N = np.vstack([n, [0, 0, 0]])
    cos = math.cos(math.radians(25.0)); pts, lab, prof = [], [], []
    for dy, dx in ((0, 1), (1, 0)):
        H, W = cara.shape; a1, a2 = cara[:H - dy, :W - dx], cara[dy:, dx:]; p1, p2 = pz[:H - dy, :W - dx], pz[dy:, dx:]; z1, z2 = zb[:H - dy, :W - dx], zb[dy:, dx:]
        dobla = (a1 >= 0) & (a2 >= 0) & (np.einsum("ijk,ijk->ij", N[a1], N[a2]) < cos)
        with np.errstate(invalid="ignore"): salto = np.isfinite(z1) & np.isfinite(z2) & (np.abs(z1 - z2) > 0.004 * np.minimum(z1, z2))
        yy, xx = np.nonzero((p1 != p2) | dobla | salto)
        X = np.c_[x0 + (xx + (1.0 if dx else 0.5)) / k, y0 + (yy + (1.0 if dy else 0.5)) / k]
        for a, z in ((p1[yy, xx], z1[yy, xx]), (p2[yy, xx], z2[yy, xx])):
            ok = a >= 0; pts.append(X[ok]); lab.append(a[ok]); prof.append(z[ok])
    if not pts: return np.zeros((0, 2)), np.zeros(0, int), ids, np.zeros(0), np.zeros(0)
    X = np.vstack(pts); w = np.concatenate(prof)
    Xw = np.linalg.solve(P[:, :3], (np.c_[X, np.ones(len(X))] * w[:, None] - P[:, 3]).T).T              # el punto del lugar que se ve ahí
    pr = lambda Y: (lambda h: h[:, :2] / h[:, 2:])(np.c_[Y, np.ones(len(Y))] @ P.T)
    por_metro = np.linalg.norm(pr(Xw + [0.0, 0.0, 1.0]) - pr(Xw), axis=1)
    return X, np.concatenate(lab), ids, Xw[:, 2], por_metro


def marco_de_foto(doc, vista):
    """Lo que hace falta para juzgar una foto con cámara: el margen de cada punto y las marcas que situaron la cámara.
    Con anillos: el cero es el anillo de cota conocida; el margen de un punto es el 2 % de su tramo hasta el cero (en píxeles, en
    vertical), con un mínimo de dos veces lo que se equivoca quien señala ("error_px"); y las marcas de los anillos situaron la cámara.
    Sin anillos (una foto con "distancia" y "ojo", o con su P), no hay cero: el margen es tolerancia_px. Devuelve dict(cero_z: altura del
    cero en el lugar o None, minimo_px, calibra: marcas N × 2)."""
    v = doc["vistas"][vista]; c = v.get("camara") or {}
    if _tipo(doc, vista) != "foto" or not c.get("anillos"): return dict(cero_z=None, minimo_px=tolerancia_px(v["tamano"]), calibra=np.zeros((0, 2)))
    a = next((x for x in c["anillos"] if x.get("cota") is not None), None); cero = float(c.get("z0", 0.0)) + float(a["cota"])
    marcas = [m for x in c["anillos"] for k, m in x["marcas"].items() for m in (m if k == "puntos" else [m])]
    return dict(cero_z=cero, minimo_px=2.0 * float(c.get("error_px", 1.5)), calibra=np.asarray(marcas, float).reshape(-1, 2))


def trazos_contra_lo_que_se_ve(doc, S, vista, R=None):
    """Cada trazo marcado en una foto con cámara frente a los bordes que esa cámara ve del volumen (lo tapado, tapado), con precisión
    de fracción de píxel (_aristas_finas). Si el trazo dice de qué pieza es ("pieza"), solo cuentan los bordes de esa pieza. De cada
    trazo: a cuántos píxeles queda de media, en el peor 10 % y como mucho; qué parte de sus puntos cae dentro del margen (marco_de_foto:
    el 2 % del tramo desde el cero, con un mínimo); la pieza cuyo borde tiene más cerca; y si repite las marcas que situaron la cámara
    ("calibra": entonces no prueba nada). Es «el volumen devuelve sus alzados» en una foto en perspectiva. No cuentan los trazos
    construidos ni las líneas que solo se dibujan. R (lo_que_ve_la_camara) ya no hace falta; se acepta por compatibilidad."""
    from scipy.spatial import cKDTree
    v = doc["vistas"][vista]; tam = v.get("tamano")
    if camara_de_vista(doc, vista) is None or not tam: return []
    W, H = tam; lineas = set(doc.get("lineas", [])); T = {n: t for n, t in doc.get("trazos", {}).items() if t["vista"] == vista and not t.get("construido") and n not in lineas}
    # se miden los puntos marcados (unirlos con rectas se sale del arco que marcan); un trazo de menos de 5 puntos son tramos rectos: se reparte
    Q = {n: (np.asarray(t["puntos"], float) if len(t["puntos"]) >= 5 else _cada(t["puntos"], 2.0)) for n, t in T.items()}
    Q = {n: q[(q[:, 0] >= 0) & (q[:, 0] < W) & (q[:, 1] >= 0) & (q[:, 1] < H)] for n, q in Q.items()}
    Q = {n: q for n, q in Q.items() if len(q)}
    if not Q: return []
    todo = np.vstack(list(Q.values())); g = 30.0
    caja = (max(0.0, math.floor(todo[:, 0].min() - g)), max(0.0, math.floor(todo[:, 1].min() - g)), min(float(W), math.ceil(todo[:, 0].max() + g)), min(float(H), math.ceil(todo[:, 1].max() + g)))
    E, L, ids, Z, PM = _aristas_finas(doc, S, vista, caja); mk = marco_de_foto(doc, vista); out = []
    if not len(E): return [dict(trazo=n, pieza=T[n].get("pieza"), borde_de=None, media_px=float("inf"), p90_px=float("inf"), max_px=float("inf"), puntos=len(q), dentro=0.0, calibra=False) for n, q in Q.items()]
    arbol = {None: cKDTree(E)}; cal = cKDTree(mk["calibra"]) if len(mk["calibra"]) else None
    for nombre, q in Q.items():
        t = T[nombre]; p = t.get("pieza"); k = ids.index(p) if p in ids else None
        if k is not None and k not in arbol: arbol[k] = cKDTree(E[L == k]) if (L == k).any() else None
        A = arbol.get(k) if k is not None else arbol[None]
        if A is None: dd, jj = np.full(len(q), float("inf")), None
        else: dd, jj = A.query(q)
        _, j = arbol[None].query(q); cerca = ids[int(np.bincount(L[j]).argmax())]
        if mk["cero_z"] is None or jj is None: margen = np.full(len(q), mk["minimo_px"])
        else:                                                         # el 2 % del tramo desde el cero, en metros, llevado a píxeles donde está el borde
            sel = np.nonzero(L == k)[0] if k is not None else np.arange(len(E)); e = sel[jj]
            margen = np.maximum(mk["minimo_px"], MARGEN_TRAMO * np.abs(Z[e] - mk["cero_z"]) * PM[e])
        calibra = bool(cal is not None and np.all(cal.query(np.asarray(t["puntos"], float))[0] < 1.0))
        out.append(dict(trazo=nombre, pieza=p, borde_de=cerca, media_px=round(float(dd.mean()), 1), p90_px=round(float(np.percentile(dd, 90)), 1),
                        max_px=round(float(dd.max()), 1), puntos=int(len(q)), dentro=round(float(np.mean(dd <= margen)), 3),
                        margen_px=round(float(np.median(margen)), 2), calibra=calibra))
    return out


def ajustar_rumbo(doc, S, vista, paso=5.0):
    """Para una vista «foto» situada por anillos: desde qué lado se hizo la foto. Un cuerpo redondo es igual por todos lados; lo dice lo
    que no es redondo (el cuerpo bajo). Prueba el rumbo cada `paso` grados y afina, buscando el que deja los trazos más cerca de lo que se
    ve. Devuelve (rumbo en grados, distancia media en píxeles)."""
    import copy
    def coste(r):
        d = copy.deepcopy(doc); d["vistas"][vista]["camara"]["rumbo"] = float(r); X = trazos_contra_lo_que_se_ve(d, S, vista)
        return float(np.mean([x["media_px"] for x in X])) if X else float("inf")
    C = [(coste(r), r) for r in np.arange(0, 360, paso)]; c0, r0 = min(C)
    F = [(coste(r), r) for r in np.arange(r0 - paso, r0 + paso + 1e-9, paso / 5)]; c1, r1 = min(F + [(c0, r0)])
    return float(r1 % 360), round(c1, 2)


def seccion(m, en=0.0):
    """El corte del sólido por el plano vertical X = en (por el eje, si es 0), visto desde el costado: polígonos en (fondo Y, alto Z)."""
    c = m.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -en]], float)).slice(0.0)
    return [np.asarray(q) for q in c.to_polygons() if len(q) >= 3]


def _cota(ax, p, q, texto, fuera, color="#555"):
    """Una cota entre dos puntos, desplazada `fuera` (en metros) en perpendicular."""
    p, q = np.array(p, float), np.array(q, float); d = q - p; n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9); a, b = p + n * fuera, q + n * fuera; lado = 1.0 if fuera >= 0 else -1.0
    for x, y in ((p, a), (q, b)): ax.plot([x[0], y[0] + n[0] * 0.3 * lado], [x[1], y[1] + n[1] * 0.3 * lado], color=color, lw=0.4)
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=color, lw=0.6, shrinkA=0, shrinkB=0)); c = (a + b) / 2 + n * 0.5 * lado
    giro = math.degrees(math.atan2(d[1], d[0])); giro = giro - 180 if giro > 90 else giro + 180 if giro < -90 else giro
    ax.text(c[0], c[1], texto, ha="center", va="center", fontsize=7, color="#222", rotation=giro, rotation_mode="anchor")


def _cotas_pedidas(doc, ejes):
    """Las cotas que pide el documento. De un trazo: {"trazo", "que": "ancho"|"alto", "fuera", "en"} (lo que mide en su vista); entre dos
    puntos en metros: {"vista", "de", "a", "fuera"}. "texto" va delante de la medida."""
    for c in doc.get("cotas", []):
        if "trazo" in c:
            U, tipo = trazo(doc, c["trazo"]); lo, hi = U.min(0), U.max(0)
            if c.get("que", "ancho") == "ancho": v = c.get("en", lo[1]); p, q = (lo[0], v), (hi[0], v)
            else: u = c.get("en", hi[0]); p, q = (u, lo[1]), (u, hi[1])
        else: tipo = _tipo(doc, c["vista"]); p, q = c["de"], c["a"]
        _cota(ejes[tipo], p, q, (c["texto"] + " " if c.get("texto") else "") + f"{math.dist(p, q):.2f}", c.get("fuera", -1.2))


def rotulos_que_se_pisan(fig, minimo=0.15):
    """Los rótulos de una lámina que se pisan entre sí (más de un 15 % del menor) o que se salen de la hoja (C61). Devuelve
    (pares que se pisan, rótulos que se salen)."""
    fig.canvas.draw(); r = fig.canvas.get_renderer(); W, H = fig.canvas.get_width_height()
    T = [t for t in list(fig.texts) + [t for ax in fig.axes for t in ax.texts] if t.get_visible() and t.get_text().strip()]
    B = [t.get_window_extent(r) for t in T]; pisan, salen = [], []
    for a in range(len(T)):
        ba = B[a]
        if ba.x0 < -1 or ba.y0 < -1 or ba.x1 > W + 1 or ba.y1 > H + 1: salen.append(T[a].get_text()[:40])
        for b in range(a + 1, len(T)):
            bb = B[b]; w = min(ba.x1, bb.x1) - max(ba.x0, bb.x0); h = min(ba.y1, bb.y1) - max(ba.y0, bb.y0)
            if w > 0 and h > 0 and w * h > minimo * min(ba.width * ba.height, bb.width * bb.height): pisan.append((T[a].get_text()[:40], T[b].get_text()[:40]))
    return pisan, salen


def lamina(doc, S, salida, titulo=None):
    """Las tres vistas a la misma escala y colocadas como en un plano (frontal arriba, planta debajo con el frente abajo, lateral al lado),
    con las cotas generales, la altura de cada pieza y las cotas que pida el documento; al lado, el volumen y las comprobaciones."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    lo, hi = _caja(S["total"]); m = 4.5; ancho, fondo, alto = hi - lo; M = medidas(doc, S)
    W = (ancho + 2 * m) + 2 * (fondo + 2 * m); H = (alto + 2 * m) + (fondo + 2 * m); k = min(0.19, 36.0 / W); pie = 0.5     # k: pulgadas por metro (un edificio largo se dibuja más pequeño, para que los textos se lean)
    fig = plt.figure(figsize=(W * k, H * k + pie)); ejes = {}; fy = (H * k) / (H * k + pie); y0 = pie / (H * k + pie)
    cajas = {"frontal": (0, fondo + 2 * m, ancho + 2 * m, alto + 2 * m, lo[0], lo[2]), "lateral": (ancho + 2 * m, fondo + 2 * m, fondo + 2 * m, alto + 2 * m, lo[1], lo[2]), "planta": (0, 0, ancho + 2 * m, fondo + 2 * m, lo[0], lo[1])}
    # la sección por el eje: lo cortado, relleno y con línea gruesa; lo que se ve detrás, con línea fina (las normas de representación de los planos)
    x_s = (doc.get("seccion") or {}).get("en", 0.0)
    ax = fig.add_axes([(ancho + 2 * m + fondo + 2 * m) / W, y0 + (fondo + 2 * m) / H * fy, (fondo + 2 * m) / W, (alto + 2 * m) / H * fy])
    ax.set_xlim(lo[1] - m, hi[1] + m); ax.set_ylim(lo[2] - m, hi[2] + m); ax.set_aspect("equal"); ax.axis("off"); ejes["seccion"] = ax
    for c in silueta(S["total"], "lateral"): ax.plot(*np.vstack([c, c[:1]]).T, color="#555", lw=0.5)
    for c in seccion(S["total"], x_s): ax.fill(*c.T, facecolor="#d9d9d9", edgecolor="k", lw=1.8)
    ax.plot([lo[1] - m * 0.6, hi[1] + m * 0.6], [0, 0], color="k", lw=0.9)
    ax.text(lo[1] - m * 0.85, hi[2] + m * 0.7, ("SECCIÓN POR EL EJE" if not x_s else f"SECCIÓN POR X = {x_s:.2f}"), fontsize=8.5, fontweight="bold", va="center")
    for tipo, (x, y, w, h, a0, b0) in cajas.items():
        ax = fig.add_axes([x / W, y0 + y / H * fy, w / W, h / H * fy]); ax.set_xlim(a0 - m, a0 - m + w); ax.set_ylim(b0 - m, b0 - m + h); ax.set_aspect("equal"); ax.axis("off"); ejes[tipo] = ax
        for sol in S["piezas"].values():
            for c in silueta(sol, tipo): ax.plot(*np.vstack([c, c[:1]]).T, color="#333", lw=0.7)
        for c in silueta(S["total"], tipo): ax.plot(*np.vstack([c, c[:1]]).T, color="k", lw=1.6)
        for nombre in doc.get("lineas", []):
            U, t = trazo(doc, nombre); mv = marco_de_vista(doc, doc["trazos"][nombre]["vista"])
            if t != tipo or (mv != lugar(doc) and t != "planta"): continue          # una línea de un alzado con otro frente no se ve de frente aquí
            A = paso_de_marco(doc, mv, lugar(doc)); U = U @ A[:2, :2].T + A[:2, 3] if t == "planta" else U
            ax.plot(*U.T, color="#333", lw=0.5)
        if tipo != "planta": ax.plot([a0 - m * 0.6, a0 + w - m * 1.4], [0, 0], color="k", lw=0.9)
        ax.text(a0 - m * 0.85, b0 - m + h - m * 0.3, NOMBRE_VISTA[tipo].upper(), fontsize=8.5, fontweight="bold", va="center")
    f, l, p = ejes["frontal"], ejes["lateral"], ejes["planta"]
    _cota(f, (lo[0], 0), (hi[0], 0), f"{ancho:.2f}", -2.8); _cota(l, (lo[1], 0), (hi[1], 0), f"{fondo:.2f}", -1.6)
    _cota(p, (lo[0], lo[1]), (hi[0], lo[1]), f"{ancho:.2f}", -2.8); _cota(p, (hi[0], lo[1]), (hi[0], hi[1]), f"{fondo:.2f}", -1.8)
    vistos = []
    for pz in sorted((q for q in doc["piezas"] if q["id"] in S["piezas"]), key=lambda q: -_caja(S["piezas"][q["id"]])[1][2]):                    # la altura de cada pieza, en el lateral; la mayor, también en el frontal
        a, b = _caja(S["piezas"][pz["id"]])
        if any(abs(b[2] - v) < 0.3 for v in vistos): continue
        vistos.append(b[2]); _cota(l, (hi[1], 0), (hi[1], b[2]), f"{b[2]:.2f}", -(1.4 + 1.3 * (len(vistos) - 1)))
        l.plot([a[1], hi[1] + 0.3], [b[2], b[2]], color="#999", lw=0.3, ls=(0, (4, 3)))
        if len(vistos) == 1: _cota(f, (lo[0], 0), (lo[0], b[2]), f"{b[2]:.2f}", 1.6)
    _cotas_pedidas(doc, ejes)
    # el volumen, visto desde delante y desde detrás, y las comprobaciones
    x, y, w, h = ancho + 2 * m, 0, 2 * (fondo + 2 * m), fondo + 2 * m; g = malla(S["total"])
    for n, (giro, rotulo) in enumerate(((-58, "desde delante"), (128, "desde detrás"))):
        v3 = fig.add_axes([(x + w * (0.01 + 0.5 * n)) / W, y0 + (y + h * 0.36) / H * fy, w * 0.5 / W, h * 0.54 / H * fy], projection="3d")
        v3.plot_trisurf(g.vertices[:, 0], g.vertices[:, 1], g.vertices[:, 2], triangles=g.faces, color=(0.86, 0.86, 0.84), linewidth=0, antialiased=False, shade=True)
        v3.set_box_aspect((ancho, fondo, alto), zoom=1.12); v3.set_xlim(lo[0], hi[0]); v3.set_ylim(lo[1], hi[1]); v3.set_zlim(lo[2], hi[2]); v3.view_init(elev=18, azim=giro); v3.set_axis_off()
        fig.text((x + w * (0.26 + 0.5 * n)) / W, y0 + (y + h * 0.37) / H * fy, rotulo, fontsize=6.6, ha="center", color="#444")
    fig.text(x / W + 0.012, y0 + (y + h - m * 0.3) / H * fy, "VOLUMEN", fontsize=8.5, fontweight="bold", va="center")
    lineas = [f"{q['nombre']}: {q['ancho']:.2f} × {q['fondo']:.2f} × {q['alto']:.2f} m (ancho × fondo × alto)" for q in M["piezas"].values()]
    if M["comprobaciones"]: lineas += ["", "Comprobaciones con otras fuentes:"] + [f"· {c['nombre']}: aquí {c['aqui']:.2f} m; {c['de']}: {c['otra']:.2f} m" for c in M["comprobaciones"] if c["aqui"] is not None and c["otra"] is not None]
    import textwrap
    fig.text(x / W + 0.012, y0 + (y + h * 0.33) / H * fy, "\n".join(sum((textwrap.wrap(t, 150, subsequent_indent="   ") or [""] for t in lineas), [])), fontsize=6.4, va="top", linespacing=1.45, color="#222")
    fig.text(0.012, 0.012, (titulo or doc.get("nombre", "")) + " · tres vistas y el volumen que sale de ellas · medidas en metros", fontsize=8)
    barra = fig.add_axes([0.56, 0.006, 12 / W, 0.02]); barra.set_xlim(-1, 11); barra.set_ylim(0, 1); barra.axis("off")
    for t in range(0, 10, 2): barra.add_patch(plt.Rectangle((t, 0.5), 1, 0.3, color="k")); barra.add_patch(plt.Rectangle((t + 1, 0.5), 1, 0.3, fill=False, lw=0.5))
    barra.text(0, 0, "0", fontsize=6, ha="center"); barra.text(10, 0, "10 m", fontsize=6, ha="center")
    pisan, salen = rotulos_que_se_pisan(fig)
    json.dump(dict(se_pisan=pisan, se_salen=salen), open(os.path.splitext(salida)[0] + "_rotulos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fig.savefig(salida, dpi=170, facecolor="white"); plt.close(fig); return salida


def superponer(doc, S, vista, imagen, salida):
    """La foto de una vista con sus trazos (amarillo) y el contorno del volumen (rojo, y cada pieza en azul) dibujados encima, para comprobar
    a ojo. Si la vista dice desde dónde está hecha la foto, el volumen se dibuja en perspectiva; si no, como alzado (y entonces lo que en
    la foto está más lejos que el plano de los trazos sale más pequeño que el dibujo)."""
    from PIL import Image, ImageDraw
    v = doc["vistas"][vista]; tipo = _tipo(doc, vista); im = Image.open(imagen).convert("RGB"); d = ImageDraw.Draw(im)
    vuelta = paso_de_marco(doc, marco_de_vista(doc, vista), lugar(doc)); vuelta = np.linalg.inv(np.vstack([vuelta, [0, 0, 0, 1]]))[:3]      # del lugar a los ejes de esta vista
    def linea(U, color, grosor, cerrar=True):
        P = [tuple(x) for x in a_pixeles(v, U, tipo)]; d.line(P + P[:1] if cerrar else P, fill=color, width=grosor)
    R = lo_que_ve_la_camara(doc, S, vista, im.size)
    if R is not None:                                                       # foto con cámara: solo lo que se ve, con lo tapado tapado
        A = np.asarray(im).copy(); fuera = R["pieza"] < 0; sil = np.zeros_like(fuera)
        sil[:, :-1] |= fuera[:, :-1] != fuera[:, 1:]; sil[:-1, :] |= fuera[:-1, :] != fuera[1:, :]
        A[R["borde"] & ~sil] = (60, 140, 255); A[sil] = (255, 40, 40); im = Image.fromarray(A); d = ImageDraw.Draw(im)
        malos = {x["trazo"]: x for x in trazos_contra_lo_que_se_ve(doc, S, vista, R) if x["media_px"] > tolerancia_px(im.size)}
    else:
        malos = {}
        for m in S["piezas"].values():
            for c in silueta(m.transform(vuelta), tipo, v): linea(c, (60, 140, 255), 1)
        for c in silueta(S["total"].transform(vuelta), tipo, v): linea(c, (255, 40, 40), 2)
    for nombre, t in doc.get("trazos", {}).items():
        if t["vista"] == vista and not t.get("construido"):
            P = [tuple(x) for x in np.asarray(t["puntos"], float)]
            d.line(P, fill=(255, 0, 255) if nombre in malos else (255, 230, 0), width=2 if nombre in malos else 1)
            if nombre in malos: d.text(P[0], f"{nombre}: {malos[nombre]['media_px']:.0f} px", fill=(255, 0, 255))
    im.save(salida, quality=90); return salida


def leer_proyecto(carpeta):
    """Lo que las tres vistas dicen al tablero: de tres_vistas.json, las medidas pedidas en "al_tablero"
    ([{"pieza", "variable", "eje", "en", "margen", "apoyada_en", "nota"}]: cuánto mide el volumen por esa recta) pasan a
    tres_vistas_lecturas.json. El mecanismo lleva las fotos de las vistas: es independiente de lo que se lea en otras fotos."""
    ruta = os.path.join(carpeta, "tres_vistas.json")
    if not os.path.exists(ruta): return []
    doc = leer(ruta); pedidas = doc.get("al_tablero", []); M = []
    if pedidas:
        S = construir(doc); fotos = sorted({str(v["fuente"]) for v in doc["vistas"].values() if v.get("tipo") != "planta" and v.get("fuente")}); mec = "tres_vistas@" + "+".join(fotos)
        apoyos = sorted({(v.get("escala") or {}).get("mecanismo") for v in doc["vistas"].values()} - {None})   # de qué medidas sale la escala de cada vista: no es independiente de ellas
        for q in pedidas:
            import manifold3d as m3
            sol = m3.Manifold.batch_boolean([S["piezas"][i] for i in q["piezas"]], m3.OpType.Add) if q.get("piezas") else S["total"]
            e = extension(sol, q["eje"], q["en"])
            if e is None: continue
            valor = round(e[1] - e[0], 2); mg = float(q.get("margen", 0.05 * valor))
            M.append(dict(id=f"tres_vistas:{q['pieza']}.{q['variable']}", pieza=q["pieza"], variable=q["variable"], valor=valor, min=round(valor - mg, 2), max=round(valor + mg, 2), fuente=fotos[0] if fotos else None,
                          metodo="tres_vistas", lector="tres_vistas", mecanismo=mec, apoyada_en=sorted(set(q.get("apoyada_en", [])) | set(apoyos)), epoca=q.get("epoca"), nota=q.get("nota", "")))
    json.dump(dict(formato=1, medidas=M), open(os.path.join(carpeta, "tres_vistas_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return M


def hacer(ruta, salida, fotos=None):
    doc = leer(ruta); S, M = _volumen(doc, salida, fotos); return doc, S, M


def dibujo_de_vista(doc, vista, salida):
    """Una sola vista en metros, como se dibujaría a mano sobre la foto (foto → alzado, foto → lateral, vista de arriba → planta): sus
    trazos, el ancho y el alto de cada uno, y la escala de la que salen. Las líneas construidas, a trazos."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    v = doc["vistas"][vista]; tipo = _tipo(doc, vista); T = [(n, t) for n, t in doc.get("trazos", {}).items() if t["vista"] == vista]
    if tipo == "foto": raise ValueError(f"«{vista}» es una foto con su cámara: no se dibuja en metros, se mira sobre la foto (sobre_{vista}.jpg)")
    if not T: raise ValueError(f"la vista «{vista}» no tiene trazos")
    U = {n: trazo(doc, n)[0] for n, _ in T}; P = np.vstack(list(U.values())); lo, hi = P.min(0), P.max(0); m = 3.0; k = 0.25
    fig = plt.figure(figsize=((hi[0] - lo[0] + 2 * m) * k, (hi[1] - lo[1] + 2 * m) * k + 0.6)); ax = fig.add_axes([0, 0.6 / ((hi[1] - lo[1] + 2 * m) * k + 0.6), 1, 1 - 0.6 / ((hi[1] - lo[1] + 2 * m) * k + 0.6)])
    ax.set_xlim(lo[0] - m, hi[0] + m); ax.set_ylim(lo[1] - m, hi[1] + m); ax.set_aspect("equal"); ax.axis("off")
    for n, t in T:
        Q = U[n]; ax.plot(*Q.T, color="k", lw=0.6 if t.get("construido") else 1.2, ls=(0, (5, 3)) if t.get("construido") else "-")
    _cota(ax, (lo[0], lo[1]), (hi[0], lo[1]), f"{hi[0] - lo[0]:.2f}", -1.6); _cota(ax, (hi[0], lo[1]), (hi[0], hi[1]), f"{hi[1] - lo[1]:.2f}", -1.6)
    if tipo != "planta": ax.plot([lo[0] - m * 0.7, hi[0] + m * 0.7], [0, 0], color="k", lw=0.8)
    if v.get("plano"): _, H, de = abatimiento(v); escala = f"abatida: {v['plano']['ancho']:.2f} m de ancho, alto {H:.2f} m ({de})"
    elif v.get("en_metros"): escala = "dibujada en metros"
    else:
        de = v["escala"].get("nota") or v["escala"].get("viene_de") or (v["escala"]["de"] if isinstance(v["escala"].get("de"), str) else "")
        escala = f"escala: {v['escala']['metros']:.2f} m entre dos puntos" + (f" ({de})" if de else "")
    fig.text(0.01, 0.01, f"{NOMBRE_VISTA.get(tipo, tipo)} · {doc.get('nombre', '')} · {escala} · medidas en metros", fontsize=7)
    fig.savefig(salida, dpi=170, facecolor="white"); plt.close(fig); return salida


def proponer_contorno(imagen, caja, puntos=60, pasadas=5):
    """Un contorno propuesto para trazar, sin hacerlo todo a ojo: dentro de la caja (x0, y0, x1, y1) se separa la pieza de su fondo por
    color (GrabCut) y se simplifica el borde. Es una propuesta: se mira sobre la foto y se corrige. Devuelve puntos en píxeles."""
    import cv2
    I = cv2.imread(imagen); x0, y0, x1, y1 = [int(round(c)) for c in caja]; M = np.zeros(I.shape[:2], np.uint8)
    cv2.grabCut(I, M, (x0, y0, x1 - x0, y1 - y0), np.zeros((1, 65)), np.zeros((1, 65)), pasadas, cv2.GC_INIT_WITH_RECT)
    F = np.isin(M, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8); C, _ = cv2.findContours(F, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not C: raise ValueError("no se ha separado nada de su fondo dentro de esa caja")
    c = max(C, key=cv2.contourArea); eps = 0.5
    while True:
        a = cv2.approxPolyDP(c, eps, True)
        if len(a) <= puntos: return a.reshape(-1, 2).tolist()
        eps *= 1.4


def extruir(doc, nombre_trazo, desde, hasta):
    """Un alzado (o una planta) y una medida → volumen: el contorno llevado de `desde` a `hasta` en la dirección desde la que se mira."""
    d = dict(doc); d["piezas"] = [dict(id="extrusion", nombre=f"{nombre_trazo} extruido", modo="extrusion", trazo=nombre_trazo, desde=desde, hasta=hasta)]
    d["comprobaciones"] = []; d["al_tablero"] = []; return d


ORDENES = """Órdenes (desde producto/):
  python -m proceso.tres_vistas volumen DOC.json SALIDA [--fotos CARPETA]   tres vistas → volumen: lámina, STL por pieza, medidas, comprobación sobre fotos
  python -m proceso.tres_vistas vista DOC.json VISTA SALIDA.png            foto → alzado (o lateral, o planta acotada): una vista sola, en metros
  python -m proceso.tres_vistas extruir DOC.json TRAZO DESDE HASTA SALIDA   un alzado y unas medidas → volumen
  python -m proceso.tres_vistas contorno FOTO X0 Y0 X1 Y1                   propone el contorno de lo que hay dentro de la caja, para trazar"""


def _volumen(doc, salida, fotos=None):
    S = construir(doc); os.makedirs(salida, exist_ok=True); M = medidas(doc, S); lamina(doc, S, os.path.join(salida, "lamina.png"))
    M["trazos_sobre_fotos"] = {n: trazos_contra_lo_que_se_ve(doc, S, n) for n in doc["vistas"] if camara_de_vista(doc, n) is not None and doc["vistas"][n].get("tamano")}
    M["anillos_de_fotos"] = {n: dict(error_px=R["error_px"], camara=R["camara"], anillos=[dict(pieza=a.get("pieza"), borde=a.get("borde"), radio=round(float(x["radio"]), 2), cota=round(float(x["cota"]), 2))
                                                                                  for a, x in zip(v["camara"]["anillos"], R["anillos"])])
                             for n, v in doc["vistas"].items() if _tipo(doc, n) == "foto" and (v.get("camara") or {}).get("anillos") for R in [anillos_de_foto(v)]}
    for i, m in list(S["piezas"].items()) + [("total", S["total"])]: malla(m).export(os.path.join(salida, i + ".stl"))
    json.dump(M, open(os.path.join(salida, "medidas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for nombre, v in doc["vistas"].items() if fotos else []:
        f = os.path.join(fotos, v.get("archivo", ""))
        if v.get("archivo") and os.path.exists(f): superponer(doc, S, nombre, f, os.path.join(salida, f"sobre_{nombre}.jpg"))
    return S, M


def _resumen(doc, M):
    t = M["total"]; print(f"{doc.get('nombre', '')}: {t['ancho']} de ancho × {t['fondo']} de fondo × {t['alto']} de alto (m) · {t['volumen']} m³")
    for p in M["piezas"].values(): print(f"  {p['nombre']}: {p['ancho']} × {p['fondo']} × {p['alto']} m")
    for c in M["comprobaciones"]: print(f"  {c['nombre']}: aquí {c['aqui']} m · {c['de']}: {c['otra']} m · diferencia {c['diferencia']} m")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:]]; fotos = a[a.index("--fotos") + 1] if "--fotos" in a else None
    a = [x for i, x in enumerate(a) if x != "--fotos" and (i == 0 or a[i - 1] != "--fotos")]
    if a and a[0].endswith(".json"): a = ["volumen"] + a                                          # como antes: DOC SALIDA
    lee = leer
    if len(a) >= 3 and a[0] == "volumen": d = lee(a[1]); _resumen(d, _volumen(d, a[2], fotos)[1])
    elif len(a) >= 4 and a[0] == "vista": print(dibujo_de_vista(lee(a[1]), a[2], a[3]))
    elif len(a) >= 6 and a[0] == "extruir": d = extruir(lee(a[1]), a[2], float(a[3]), float(a[4])); _resumen(d, _volumen(d, a[5])[1])
    elif len(a) >= 6 and a[0] == "contorno": print(json.dumps(proponer_contorno(a[1], [float(x) for x in a[2:6]])))
    else: sys.exit(ORDENES)
