"""Las COMPROBACIONES que tienen que pasar solas, sin que nadie mire, antes de enseñar un volumen. Sirve para cualquier edificio.

Cada comprobación nace de errores que Pablo tuvo que encontrar a ojo: proceso/correcciones.json los recoge (82, con cuántas veces los
dijo) y cada comprobación lleva los números de los que sale (C01…C82). La regla del proyecto (CLAUDE.md): un error que señala Pablo no se
arregla en el edificio; se convierte en una comprobación que corre en todos los edificios.

El volumen y las vistas
  alzados_devueltos    C28 C13 C50  el volumen, mirado desde cada vista, da lo trazado en esa vista (lo que sale de las fotos)
  barrido_entre_formas C18 C34      un barrido de una sección a otra distinta se inventa la superficie de en medio y dobla las rectas
  formas_inventadas    C02          trazos «construidos» o «supuestos» que ninguna foto ha visto
  partes_sin_volumen   C04          partes que las fotos enseñan y que no tienen ninguna pieza en el volumen
  apoyo                C67          una pieza encima de otra con parte de su base en el aire
  cuerpos_sueltos      C63          trozos que flotan o trocitos sueltos en el archivo 3D
  escalones_dudosos    C55          saltos de 5 a 30 cm entre superficies que se tocan (un escalón que nadie ha visto)
  angulos_por_defecto  C26          ángulos de 90° (o 45°, 60°) exactos en planta, que nadie ha medido
  vistas_sin_escala    C12 C02      una vista sin escala, sin decir de dónde sale su escala o sin decir de qué foto sale
  alturas_libres       C10          bajo una losa o un vuelo, entre 0,3 y 2,1 m libres: ni macizo ni se puede pasar
  archivo_entregado    C80          el STL que se entrega, leído otra vez, mide lo mismo que el sólido
Las fotos
  bordes_de_fotos      C18 C49      cada borde marcado en una foto con cámara, contra la arista del volumen en esa cámara
  lo_que_se_ve         C28 C13 X1   cada trazo de una foto con cámara contra el borde del volumen que se VE desde ella (lo tapado, tapado)
  fotos_independientes C54 X2       las medidas de una foto que da forma, comprobadas con otra hecha desde otro sitio y con su propia escala
  trazos_en_el_borde   C02 X3       un trazo que construye una pieza y llega al borde de la imagen: ese final no está medido
  supuestos_que_pesan  C02 C62 X4   cuánto volumen cuelga de algo supuesto (más del 10 %: falla); cada supuesto declarado, en los dos extremos de su rango
  supuestos_sin_declarar C02 X4     una clave con «supuest» en el nombre, o un supuesto usado, que no está declarado con su valor, rango y porqué (specs/E6)
  esquema              E6           el documento de tres vistas en formato 2 cumple el esquema (proceso/esquema.py)
  anillos_de_fotos     C54 X2       una foto inclinada situada por anillos mide radios y cotas con su cámara: se comparan con las piezas
  plantas_de_las_fotos C06          el algoritmo entrenado cuenta plantas, paso y huecos en cada fachada enderezada: el volumen los tiene
  foto_deformada       C64          una foto con un estiramiento («aspecto») escrito a mano, sin una forma conocida en la foto que lo mida
  bordes_a_ojo         C19          comparaciones hechas con una cámara puesta a ojo, sin situar
  cobertura_de_fotos   C01 C54      cada pieza se compara con TODAS las fotos que la ven, no con una
  escala_con_objetos   C12          medidas sacadas de personas o coches habiendo medidas de Google Earth
  fuentes_sin_fecha    C57          una vista sale de una foto o un plano que no dice de qué año es
Las medidas
  valores_sin_fuente   C62          números del volumen que nadie ha medido
  margen_por_defecto   C69          medidas sin margen propio
  cerradas             C54          cuántas variables están cerradas con dos fuentes independientes
El proceso
  peticiones_a_pablo   C03          se le pide a Pablo algo que ya dio (una medida de Google de una pieza que ya la tiene)
  huecos_iguales       C22          huecos de una misma fila con tamaños distintos sin que una foto lo diga
  detalle_antes_que_cuerpo  C56     detalles puestos sobre una pieza que todavía no devuelve sus alzados
  piezas_que_se_cruzan C09          dos piezas que se meten una en otra más de un 1 % de la menor (la línea de encuentro sale de una foto)
  textos_para_pablo    C14 C21      lo que se le enseña a Pablo lleva nombres internos, códigos de fotos o jerga
  fuente_elegida       C39          una vista trazada con otra foto que la que la cadena elige como mejor para esa pieza
  rotulos              C61          rótulos de la lámina que se pisan o se salen de la hoja
X1…X4 no salen de lo que dijo Pablo sino del examen (proceso/examen.py): fallos que el examen encontró y ninguna comprobación veía.
Cada una devuelve hallazgos {comprobacion, correcciones, pieza, vista, que, numero, gravedad: "falla" | "aviso"}.
Uso (desde producto/): python -m proceso.comprobaciones [casos/<edificio> …] [--con-legado]   (sin carpetas: todos los casos con tres_vistas.json).
Solo enseña: comprobaciones.json lo escribe la puerta (proceso/puerta.py), que es su único dueño."""
import json, os, sys
import numpy as np

MARGEN_TRAMO = 0.02                         # el margen de una medida de una foto: el 2 % del tramo desde su cero (specs/E5)
RES = 0.05                                  # metros por píxel al comparar una vista con lo trazado
TOLERANCIA = 0.30                           # metros: lo que puede salirse o quedarse corto un volumen de su trazo (además del 1,5 %)


def _lee(carpeta, nombre):
    r = os.path.join(carpeta, nombre); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else None


CORRECCIONES = dict(alzados_devueltos="C28 C13 C50", barrido_entre_formas="C18 C34", formas_inventadas="C02", partes_sin_volumen="C04", apoyo="C67",
                    cuerpos_sueltos="C63", escalones_dudosos="C55", angulos_por_defecto="C26", vistas_sin_escala="C12 C02", bordes_de_fotos="C18 C49",
                    bordes_a_ojo="C19", cobertura_de_fotos="C01 C54", escala_con_objetos="C12", valores_sin_fuente="C62", margen_por_defecto="C69",
                    cerradas="C54", peticiones_a_pablo="C03", huecos_iguales="C22", detalle_antes_que_cuerpo="C56", piezas_que_se_cruzan="C09",
                    textos_para_pablo="C14 C21", fuente_elegida="C39", rotulos="C61", archivo_3d="C63",
                    lo_que_se_ve="C28 C13 X1", fotos_independientes="C54 X2", trazos_en_el_borde="C02 X3", supuestos_que_pesan="C02 C62 X4",
                    anillos_de_fotos="C54 X2", piezas_comparadas_con_fotos="C01 C28", comprobaciones_del_documento="C54 X2", misma_profundidad="C13 C28 X5", alturas_libres="C10", archivo_entregado="C80", fuentes_sin_fecha="C57", supuestos_sin_declarar="C02 X4", esquema="E6", plantas_de_las_fotos="C06", foto_deformada="C64")
# X1…X4: errores que no encontró Pablo sino el examen (proceso/examen.py) y que ninguna comprobación veía (docs/CORRECCIONES_PABLO.md)


def _leer_documento(carpeta):
    """(el documento tal cual, el documento con cada supuesto en su valor), los dos con sus detalles (detalles.json). Si un supuesto
    no se puede poner (sin declarar), el segundo es None."""
    r = os.path.join(carpeta, "tres_vistas.json")
    if not os.path.exists(r): return None, None
    from .tres_vistas import leer, con_supuestos
    crudo = leer(r, supuestos=False)
    try: return crudo, con_supuestos(crudo)
    except ValueError: return crudo, None


def _hallazgo(comprobacion, que, gravedad="falla", **k): return dict(comprobacion=comprobacion, correcciones=CORRECCIONES.get(comprobacion, ""), que=que, gravedad=gravedad, **k)


def parte_de(p):
    """De qué parte del edificio es una pieza: una sola manera para todas las comprobaciones («parte» o, en los documentos antiguos, «tablero»)."""
    return p.get("parte") or p.get("tablero")


_MIRADO = {}                                 # cuántas cosas ha mirado cada comprobación en la última pasada (todas() lo devuelve)


def _mira(nombre, n): _MIRADO[nombre] = _MIRADO.get(nombre, 0) + int(n)


# ---------- el volumen devuelve sus propios alzados ----------
def _trazos_de_pieza(p):
    """Los contornos que la vista de la pieza tiene que dar: los que la construyen (recortes, guías, sección, el trazo de una extrusión) y
    los que declara para comprobarse ("contornos": lo que las fotos dicen de ella aunque no se use para construirla). Las bases de un cono
    no cuentan: son el borde de la pieza en un plano, no su contorno visto."""
    n = list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")]
    s = p.get("seccion"); n += [s] if isinstance(s, str) else [x["trazo"] for x in s or []]
    return [x for x in dict.fromkeys(n) if x]


def _malla_de(m):
    g = m.to_mesh(); return np.asarray(g.vert_properties, float)[:, :3], np.asarray(g.tri_verts, np.int64)


def _mascara(P, lo, n):
    import cv2
    M = np.zeros((n[1], n[0]), np.uint8); cv2.fillPoly(M, [np.round((np.asarray(P) - lo) / RES).astype(np.int32)], 1); return M.astype(bool)


def alzados_devueltos(doc, tolerancia=TOLERANCIA):
    """Para cada pieza y cada vista en la que tiene contornos sacados de fotos (no construidos, no líneas sueltas): la vista del volumen
    de la pieza contra la intersección de sus contornos en esa vista. Devuelve los hallazgos (uno por pieza y vista que no cuadra) y la
    lista completa de lo medido."""
    import cv2
    from .tres_vistas import trazo, solido_de_pieza, marco_de_pieza, marco_de_vista, paso_de_marco, EJES, _tipo
    T = doc.get("trazos", {}); lineas = set(doc.get("lineas", [])); hallazgos, medido = [], []
    for p in doc.get("piezas", []):
        if p.get("copia_de"): continue
        por_vista = {}                                                           # (vista, grupo): los que construyen se cruzan; cada contorno va solo
        for n in _trazos_de_pieza(p):
            t = T.get(n)
            if not t or t.get("construido") or n in lineas or len(t.get("puntos", [])) < 3 or _tipo(doc, t["vista"]) == "foto": continue   # una foto con cámara la mira lo_que_se_ve
            por_vista.setdefault((t["vista"], "construyen"), []).append(n)
        for n in p.get("contornos", []):
            t = T.get(n)
            if t and len(t.get("puntos", [])) >= 3 and _tipo(doc, t["vista"]) != "foto": por_vista[(t["vista"], n)] = [n]
        if not por_vista: continue
        try: solido = solido_de_pieza(doc, p)
        except Exception as e:
            hallazgos.append(_hallazgo("alzados_devueltos", f"la pieza no se puede construir: {e}", pieza=p["id"])); continue
        for (vista, _), nombres in por_vista.items():
            tipo = _tipo(doc, vista); i, j = EJES[tipo]
            M = solido.transform(paso_de_marco(doc, marco_de_pieza(doc, p), marco_de_vista(doc, vista))); V, F = _malla_de(M)
            Q = [trazo(doc, n)[0] for n in nombres]; P2 = V[:, [i, j]]
            lo = np.minimum(P2.min(0), np.vstack(Q).min(0)) - 1.0; hi = np.maximum(P2.max(0), np.vstack(Q).max(0)) + 1.0
            n = np.ceil((hi - lo) / RES).astype(int) + 1
            if n[0] * n[1] > 4e7: continue
            from .comparar_foto import pintar_triangulos
            proy = pintar_triangulos(np.zeros((n[1], n[0]), np.uint8), (P2[F] - lo) / RES).astype(bool)
            traz = np.ones_like(proy)
            for q in Q: traz &= _mascara(q, lo, n)
            dentro_t = cv2.distanceTransform((~traz).astype(np.uint8), cv2.DIST_L2, 5) * RES        # distancia a lo trazado
            dentro_p = cv2.distanceTransform((~proy).astype(np.uint8), cv2.DIST_L2, 5) * RES        # distancia al volumen
            sale = float(dentro_t[proy & ~traz].max()) if (proy & ~traz).any() else 0.0
            falta = float(dentro_p[traz & ~proy].max()) if (traz & ~proy).any() else 0.0
            u = (proy | traz).sum(); iou = float((proy & traz).sum() / u) if u else 1.0
            tam = float(np.ptp(np.vstack(Q), axis=0).max()); tope = max(tolerancia, 0.015 * tam)
            r = dict(pieza=p["id"], vista=vista, trazos=nombres, solape=round(iou, 3), se_sale_m=round(sale, 2), no_llega_m=round(falta, 2)); medido.append(r)
            if sale > tope or falta > tope:
                def donde(mascara, dist):
                    ys, xs = np.nonzero(mascara); k = int(np.argmax(dist[ys, xs])); return [round(float(lo[0] + xs[k] * RES), 2), round(float(lo[1] + ys[k] * RES), 2)]
                partes = []
                if sale > tope: partes.append(f"el volumen se sale de lo trazado hasta {sale:.2f} m (en {donde(proy & ~traz, dentro_t)})")
                if falta > tope: partes.append(f"no llega a lo trazado por {falta:.2f} m (en {donde(traz & ~proy, dentro_p)})")
                hallazgos.append(_hallazgo("alzados_devueltos", "; ".join(partes) + f"; solape {iou * 100:.0f} %", pieza=p["id"], vista=vista, numero=round(max(sale, falta), 2),
                                           trazos=nombres))
    return hallazgos, medido


# ---------- reglas sobre cómo se construye ----------
def barrido_entre_formas(doc):
    out = []
    for p in doc.get("piezas", []):
        s = p.get("seccion")
        if p.get("modo") == "barrido" and isinstance(s, list) and len({x["trazo"] for x in s}) > 1:
            out.append(_hallazgo("barrido_entre_formas", "barrido que pasa de una sección a otra distinta: se inventa la superficie de en medio y dobla las rectas; "
                                 "si la pieza tiene bordes rectos, usar «cono» (del vértice a la base, rectas) o una sola sección", pieza=p["id"], gravedad="aviso"))
    return out


def formas_inventadas(doc):
    from .cadena import formas_inventadas as fi
    return [_hallazgo("formas_inventadas", f"usa formas que ninguna foto ha visto: {', '.join(f['trazos'])}", pieza=f["pieza"], gravedad="aviso") for f in fi(doc)]


def bordes_de_fotos(carpeta, doc):
    from .cadena import revisar_bordes
    return [_hallazgo("bordes_de_fotos", f"borde «{b['borde']}» de {b['foto']}: " + "; ".join(b["diferencias"]), vista=b["foto"]) for b in revisar_bordes(carpeta, doc) if b["diferencias"]]


def escala_con_objetos(carpeta):
    """Medidas sacadas de personas, coches o puertas cuando el edificio ya tiene medidas de Google Earth: la escala tiene que salir de ahí."""
    T = _lee(carpeta, "tablero.json") or {}; G = _lee(carpeta, "google_earth.json")
    if not G: return []
    m = [x for x in T.get("medidas", []) if "objeto" in str(x.get("metodo", "")) or "objetos" in str(x.get("fuente", ""))]
    return [_hallazgo("escala_con_objetos", f"{len(m)} medidas sacadas de objetos (personas, coches) habiendo medidas de Google Earth: la escala tiene que salir de Google",
                      numero=len(m))] if m else []


# ---------- el volumen como sólido ----------
def _construyen(p):
    """Los trazos con los que se construye una pieza (no los que solo la comprueban)."""
    out = list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")]
    s = p.get("seccion"); out += [s] if isinstance(s, str) else [x.get("trazo") for x in s or []]
    for b in (p.get("bases") or ([p["base"]] if p.get("base") else [])):
        if isinstance(b, dict): out += [v for k, v in b.items() if isinstance(v, str) and k != "z"]
        elif isinstance(b, list): out += [x for x in b if isinstance(x, str)]
    return [x for x in out if x]


def _vistas_con_camara(doc):
    from .tres_vistas import camara_de_vista
    return [n for n, v in (doc.get("vistas") or {}).items() if v.get("tamano") and camara_de_vista(doc, n) is not None]


def _lo_que_ve(doc, S, nombre, cache):
    """Lo que ve la cámara de una vista, calculado una sola vez por pasada."""
    from .tres_vistas import lo_que_ve_la_camara
    if cache is None: return lo_que_ve_la_camara(doc, S, nombre)
    if nombre not in cache: cache[nombre] = lo_que_ve_la_camara(doc, S, nombre)
    return cache[nombre]


def lo_que_se_ve(doc, S, cache=None):
    """Cada trazo marcado en una foto con cámara frente a los bordes que esa cámara ve del volumen, con lo tapado tapado
    (proceso/tres_vistas.py, trazos_contra_lo_que_se_ve). Desde abajo un peto tapa el pie de lo que hay detrás y una visera el arranque
    de lo de encima: si una pieza se ajusta a lo que se ve sin taparla, sale más baja de lo que es (X1). Para no engañarse (specs/E5):
      - un trazo pasa si al menos el 90 % de sus puntos caen dentro del margen (no basta la media);
      - si dice de qué pieza es, solo cuentan los bordes de esa pieza;
      - el margen es el mismo que en anillos_de_fotos: el 2 % del tramo desde el cero de la foto, con un mínimo en píxeles;
      - un trazo que repite las marcas con las que se situó la cámara no prueba nada; si no queda ninguno, la foto falla «sin comprobar»;
      - recto con recto y curvo con curvo: si el trazo es recto y el borde del volumen en esa cámara es curvo (o al revés), falla.
    Si hay fotos con cámara y no hay ningún trazo que mirar en ellas, falla: «no ha mirado nada» (E1)."""
    from .tres_vistas import trazos_contra_lo_que_se_ve, DENTRO_MINIMO
    from .bordes import comparar_trazo
    out = []; vistas = _vistas_con_camara(doc); mirados = 0; T = doc.get("trazos") or {}
    for nombre in vistas:
        X = trazos_contra_lo_que_se_ve(doc, S, nombre); prueban = [x for x in X if not x.get("calibra")]; mirados += len(prueban)
        for x in X:
            if x.get("calibra"):
                out.append(_hallazgo("lo_que_se_ve", f"el trazo «{x['trazo']}» repite las marcas con las que se situó la cámara: no cuenta como prueba de la foto",
                                     pieza=x.get("pieza"), vista=nombre, gravedad="aviso"))
        for x in prueban:
            if x["dentro"] < DENTRO_MINIMO:
                out.append(_hallazgo("lo_que_se_ve", f"el trazo «{x['trazo']}» tiene solo el {x['dentro'] * 100:.0f} % de sus puntos dentro del margen ({x['margen_px']:.1f} px; se pide el "
                                     f"{DENTRO_MINIMO * 100:.0f} %): queda a {x['media_px']:.1f} px de media (hasta {x['max_px']:.0f}) del borde "
                                     + (f"de «{x['pieza']}» " if x.get("pieza") else "") + "del volumen que se ve desde esa cámara"
                                     + (f"; el borde más cercano es de «{x['borde_de']}»" if x.get("borde_de") and x["borde_de"] != x.get("pieza") else ""),
                                     pieza=x.get("pieza"), vista=nombre, numero=x["media_px"]))
                continue
            R = _lo_que_ve(doc, S, nombre, cache)                      # recto con recto, curvo con curvo (solo si ya cabe en distancia)
            if R is None or len(T[x["trazo"]]["puntos"]) < 3: continue
            dif = [d for d in comparar_trazo(T[x["trazo"]]["puntos"], R["borde"])["diferencias"] if "RECTO" in d and "CURVO" in d]
            if dif:
                out.append(_hallazgo("lo_que_se_ve", f"el trazo «{x['trazo']}»: {dif[0].replace('RECTO', 'recto').replace('CURVO', 'curvo')}", pieza=x.get("pieza"), vista=nombre))
        if X and not prueban:
            out.append(_hallazgo("lo_que_se_ve", f"sin comprobar: todos los trazos de la foto repiten las marcas con las que se situó su cámara; hace falta al menos un borde "
                                 "marcado aparte que compare la foto con el volumen", vista=nombre))
    _mira("lo_que_se_ve", mirados)
    if vistas and not mirados and not any(h["que"].startswith("sin comprobar") for h in out):
        out.append(_hallazgo("lo_que_se_ve", f"no ha mirado nada: hay {len(vistas)} foto(s) con cámara ({', '.join(vistas)}) y ningún trazo marcado en ellas que comparar con el volumen"))
    return out


def piezas_comparadas_con_fotos(doc, S, cache=None, alzados=None):
    """Cada pieza que se construye la compara alguna fuente. Si no la ve ninguna foto con cámara, al menos un alzado sacado de una fuente
    (una vista que dice de dónde sale); si no, falla «ninguna fuente la comprueba». Y se compara con al menos un borde medido en una foto con cámara que la ve (un trazo no «construido»
    que es de la pieza o la construye, o un anillo suyo que la foto mide o cuyo radio sale de otra fuente). Ser «construido» no la libra:
    si ninguna foto la compara, falla con su nombre (E1.3). Cada foto que la ve y no la compara queda como aviso (decisión D13: el lector
    no siempre marca todo lo que se ve; cobertura_de_fotos pide todas)."""
    T = doc.get("trazos") or {}; lineas = set(doc.get("lineas", [])); ven, comparan = {}, {}
    for nombre in _vistas_con_camara(doc):
        R = _lo_que_ve(doc, S, nombre, cache)
        if R is None: continue
        vistos = {R["ids"][int(i)] for i in np.unique(R["pieza"]) if i >= 0}
        anillos = (doc["vistas"][nombre].get("camara") or {}).get("anillos") or []
        for p in doc.get("piezas", []):
            if p.get("copia_de") or p.get("hueco") or p["id"] not in vistos: continue
            _mira("piezas_comparadas_con_fotos", 1); ven.setdefault(p["id"], []).append(nombre)
            suyos = set(_construyen(p)) | set(p.get("contornos", []))
            medidos = [n for n, t in T.items() if t.get("vista") == nombre and not t.get("construido") and n not in lineas and (t.get("pieza") == p["id"] or n in suyos)]
            medidos += [a for a in anillos if a.get("pieza") == p["id"] and (a.get("radio") is None or a.get("cota") is None or a.get("radio_de") not in (None, "escala"))]
            if medidos: comparan.setdefault(p["id"], []).append(nombre)
    out = []
    # una pieza que ninguna fuente compara (ni una foto con cámara, ni un alzado que dice de qué fuente sale) no se ha mirado: falla
    V = doc.get("vistas") or {}
    con_alzado = {a["pieza"] for a in (alzados or []) if (V.get(a.get("vista")) or {}).get("fuente")}
    for p in doc.get("piezas", []):
        if p.get("copia_de") or p.get("hueco") or p["id"] in ven or p["id"] in con_alzado: continue
        _mira("piezas_comparadas_con_fotos", 1)
        out.append(_hallazgo("piezas_comparadas_con_fotos", "ninguna fuente la comprueba: ninguna foto con cámara la ve y ningún alzado sacado de una fuente la mide; "
                             "así no se ha mirado", pieza=p["id"]))
    for pid, vistas in ven.items():
        if not comparan.get(pid):
            out.append(_hallazgo("piezas_comparadas_con_fotos", f"ningún borde de foto comparado: {len(vistas)} foto(s) con cámara la ven ({', '.join(vistas)}) y en ninguna hay un borde suyo medido",
                                 pieza=pid, vista=vistas[0]))
            continue
        for v in vistas:
            if v not in comparan[pid]:
                out.append(_hallazgo("piezas_comparadas_con_fotos", f"la foto «{v}» ve la pieza y no hay ningún borde suyo medido en ella (sí en {', '.join(comparan[pid])})",
                                     pieza=pid, vista=v, gravedad="aviso"))
    return out


def _es_redonda(P, tolerancia=0.05):
    """Un contorno en planta es redondo si tiene muchos puntos a la misma distancia de su centro."""
    P = np.asarray(P, float)
    if len(P) < 12: return False
    r = np.linalg.norm(P - P.mean(0), axis=1); return bool(r.mean() > 0 and r.std() / r.mean() < tolerancia)


def misma_profundidad(doc, S, umbral=0.01):
    """Cada medida a su profundidad (E4). En una foto lo cercano sale más grande: el frente de una torre redonda está más cerca que su
    silueta, y medido con la escala de la silueta sale demasiado alto (el error de los pisos medidos en el frente).
      - Una foto usada como alzado sin decir desde dónde está hecha («distancia») no puede construir una pieza redonda ni piezas a
        fondos que difieran más de 0,5 m: «necesita cámara».
      - Con cámara, cada trazo que construye una pieza se pasó a metros suponiendo un fondo (el que dice, o el del plano de la escala);
        se compara con el fondo real de lo que marca, el frente de la pieza vista desde esa cámara (o su silueta, si dice «silueta»).
        Si el error de tamaño pasa del 1 %, falla y dice el número en %."""
    from .tres_vistas import _tipo, camara_de_vista, trazo, paso_de_marco, marco_de_pieza, lugar, _fondo_numerico, _planta_de_pieza
    T = doc.get("trazos") or {}; V = doc.get("vistas") or {}; out = []
    por_vista = {}
    for p in doc.get("piezas", []):
        if p.get("copia_de"): continue
        for n in _construyen(p):
            t = T.get(n)
            if t and _tipo(doc, t["vista"]) in ("frontal", "lateral"): por_vista.setdefault(t["vista"], []).append((n, p))
    for vista, usos in por_vista.items():
        v = V[vista]
        if v.get("en_metros") or v.get("plano") or v.get("suelo"): continue
        _mira("misma_profundidad", len(usos))
        if not v.get("distancia"):
            piezas = {p["id"]: p for _, p in usos}; redondas = []
            fondos = {}
            for pid in piezas:
                Q, _ = _planta_de_pieza(doc, pid)
                if Q is not None and _es_redonda(Q): redondas.append(pid)
                if pid in S["piezas"] and not S["piezas"][pid].is_empty():
                    from .tres_vistas import MIRA
                    b = S["piezas"][pid].bounding_box(); fondos[pid] = b[MIRA[_tipo(doc, vista)]]      # lo más cercano, a lo largo de donde se mira
            dif = (max(fondos.values()) - min(fondos.values())) if len(fondos) > 1 else 0.0
            if redondas or dif > 0.5:
                por = (f"construye {len(redondas)} pieza(s) redonda(s) ({', '.join(redondas)})" if redondas else
                       f"construye piezas cuyo frente difiere {dif:.1f} m")
                out.append(_hallazgo("misma_profundidad", f"la foto «{vista}» se usa como alzado sin decir desde dónde está hecha y {por}: necesita cámara "
                                     "(«distancia» y «ojo»), porque lo que está más cerca sale más grande", vista=vista))
            continue
        P = camara_de_vista(doc, vista); D = float(v["distancia"])
        if P is None: continue
        f_escala = _fondo_numerico(v.get("escala") or {})
        for n, p in usos:
            t = T[n]
            if t.get("construido") or p["id"] not in S["piezas"] or S["piezas"][p["id"]].is_empty(): continue
            g = S["piezas"][p["id"]].to_mesh(); X = np.asarray(g.vert_properties, float)[:, :3]
            w = (P @ np.c_[X, np.ones(len(X))].T)[2]                       # 1 + fondo/D: la profundidad de cada punto de la pieza
            if t.get("fondo") == "silueta":
                u = (P @ np.c_[X, np.ones(len(X))].T); u = u[0] / u[2]
                real = D * (float((w[int(np.argmin(u))] + w[int(np.argmax(u))]) / 2.0) - 1.0)
            else: real = D * (float(w.min()) - 1.0)
            supuesto = _fondo_numerico(t)
            error = (D + supuesto) / (D + real) - 1.0
            if abs(error) > umbral:
                out.append(_hallazgo("misma_profundidad", f"el trazo «{n}» se pasó a metros como si estuviera a {supuesto:+.1f} m del plano de la foto y lo que marca de "
                                     f"«{p['id']}» está a {real:+.1f} m: sale un {abs(error) * 100:.1f} % {'más grande' if error > 0 else 'más pequeño'} "
                                     "(hay que decir su «fondo»: un número, «frente» o «silueta»)", pieza=p["id"], vista=vista, numero=round(abs(error) * 100, 1)))
    return out


def comprobaciones_del_documento(doc, S):
    """Las comprobaciones que trae el propio documento («comprobaciones»: lo que mide aquí el volumen frente a otra fuente) se juzgan:
    fuera de máx(0,30 m; 2 %) fallan, y comparar una medida con la misma fuente de la que sale no comprueba nada (E1.4)."""
    from .tres_vistas import medidas, EJES, _tipo
    C = doc.get("comprobaciones") or []
    if not C: return []
    M = medidas(doc, S)["comprobaciones"]; T = doc.get("trazos") or {}; V = doc.get("vistas") or {}; P = {p["id"]: p for p in doc.get("piezas", [])}
    letra = "XYZ"; out = []
    for c, m in zip(C, M):
        _mira("comprobaciones_del_documento", 1)
        k = letra.index(c["eje"]); propias = set()
        for pid in (c.get("piezas") or list(P)):
            for t in _construyen(P.get(pid, {})):
                if t not in T: continue
                vn = T[t]["vista"]; tipo = _tipo(doc, vn)
                if tipo in EJES and k in EJES[tipo]:
                    propias |= {f"vista:{vn}"} | ({str(V[vn]["fuente"])} if V[vn].get("fuente") else set())
        if c.get("de") in propias:
            out.append(_hallazgo("comprobaciones_del_documento", f"«{c['nombre']}» compara con su propia fuente ({c['de']}): la medida sale de ahí, así que no la comprueba"))
            continue
        if m["aqui"] is None or c.get("otra") is None:
            out.append(_hallazgo("comprobaciones_del_documento", f"«{c['nombre']}» no se puede medir en el volumen" if m["aqui"] is None else f"«{c['nombre']}» no dice cuánto mide según la otra fuente"))
            continue
        tope = max(0.30, 0.02 * abs(float(c["otra"]))); dif = m["aqui"] - float(c["otra"])
        if abs(dif) > tope:
            out.append(_hallazgo("comprobaciones_del_documento", f"«{c['nombre']}» se sale del margen: aquí {m['aqui']:.2f} m y {c['de']} dice {float(c['otra']):.2f} m "
                                 f"({dif:+.2f} m; se admiten {tope:.2f})", numero=round(abs(dif), 2)))
    return out


def _ids_de_vista(v):
    """Cómo se llama la foto de una vista: el nombre de su archivo y la primera palabra de su fuente."""
    out = set()
    if v.get("archivo"): out.add(os.path.splitext(os.path.basename(str(v["archivo"])))[0])
    if v.get("fuente"): out.add(str(v["fuente"]).split()[0].strip("(),:;«»\"'"))
    return {x for x in out if len(x) >= 2}


def _nombra(texto, ids):
    import re
    return any(re.search(r"(?<![\w])" + re.escape(i) + r"(?![\w])", str(texto or "")) for i in ids)


def fotos_independientes(doc, carpeta=None):
    """Las medidas de una foto que da forma al volumen tienen que comprobarse con OTRA foto independiente: hecha desde otro sitio y con
    su propia escala (de Google Earth, del satélite, de un plano), no con la escala sacada de la primera. Una postal o un escaneo pueden
    estar deformados, y una foto sola no lo dice: todas las alturas de una sola foto pueden salir mal a la vez sin que nada falle (X2).
    Un plano acotado (planos.json) manda en sus cotas: sin otra fuente queda como aviso."""
    from .esquema import depende_de
    V = doc.get("vistas") or {}; T = doc.get("trazos") or {}
    planos = {x.get("id") for x in ((_lee(carpeta, "planos.json") or {}).get("planos", []) if carpeta else [])} - {None}
    foto = {n: v for n, v in V.items() if (v.get("tipo", n) in ("frontal", "lateral") and not v.get("en_metros") and (v.get("escala") or v.get("plano") or v.get("suelo")))
            or (v.get("tipo") == "foto" and v.get("camara"))}
    dan_forma = ({T[t]["vista"] for p in doc.get("piezas", []) for t in _construyen(p) if t in T}
                 | {x for p in doc.get("piezas", []) for x in p.get("medido_en", [])}) & set(foto)     # las fotos de las que salen sus números
    comprueban = ({T[t]["vista"] for t in T if T[t].get("pieza")} | {c.get("de") for c in doc.get("comprobaciones", [])}
                  | {n for n, v in V.items() if any(a.get("pieza") for a in (v.get("camara") or {}).get("anillos", []))})   # una foto que mide anillos de las piezas
    out = []
    for a in sorted(dan_forma):
        ia = _ids_de_vista(V[a]); buenas, malas = [], []
        for b in sorted(set(foto) - {a}):
            vb = V[b]; ib = _ids_de_vista(vb); motivo = []
            cam = vb.get("camara") or {}
            dep = depende_de(V, b).get(a)                                            # siguiendo la cadena de procedencias (specs/E6)
            if dep == "escala" or _nombra((vb.get("escala") or {}).get("viene_de"), ia) or _nombra(cam.get("escala_de"), ia):
                motivo.append(f"toma la escala de {', '.join(sorted(ia))}")
            elif dep == "cero": motivo.append(f"toma el cero de {', '.join(sorted(ia))}")
            elif dep == "camara": motivo.append(f"su cámara se sitúa con {', '.join(sorted(ia))}")
            if vb.get("mismo_sitio_que") == a or (_nombra(vb.get("fuente"), ia) and vb.get("distancia") and V[a].get("distancia")
                                                  and abs(float(vb["distancia"]) - float(V[a]["distancia"])) <= 0.05 * float(V[a]["distancia"])):
                motivo.append("está hecha desde el mismo sitio")
            usa = b in dan_forma or b in comprueban or bool(ib & {str(x) for x in comprueban if x})
            if not usa: continue
            (malas if motivo else buenas).append((b, motivo))
        for b, motivo in malas:
            out.append(_hallazgo("fotos_independientes", f"«{b}» no comprueba a «{a}»: {' y '.join(motivo)}", vista=b, gravedad="aviso"))
            if "toma la escala" in " ".join(motivo) and (V[b].get("escala") or {}).get("mecanismo") in ("google_earth", "plano", "satelite"):
                out.append(_hallazgo("fotos_independientes", f"la escala de «{b}» dice venir de «{V[b]['escala']['mecanismo']}» pero sale de otra foto ({', '.join(sorted(ia))})", vista=b))
        if not buenas:
            es_plano = bool(ia & planos) or bool(V[a].get("es_plano"))
            out.append(_hallazgo("fotos_independientes", (f"las medidas de «{a}» salen de un solo plano acotado ({', '.join(sorted(ia & planos) or sorted(ia))}): manda en sus cotas, pero ninguna otra fuente lo comprueba"
                                  if es_plano else f"las medidas de «{a}» ({', '.join(sorted(ia))}) salen de una sola foto: ninguna otra foto, hecha desde otro sitio y con su propia escala, las comprueba")
                                 + (f" («{malas[0][0]}» no vale: {' y '.join(malas[0][1])})" if malas else ""), vista=a, gravedad="aviso" if es_plano else "falla"))
    return out


def anillos_de_fotos(doc, S):
    """Una foto situada por los anillos de un cuerpo redondo (vista «foto» con "camara": {"anillos"}) mide con su propia cámara el radio
    y la cota de cada anillo que no se le dio. Cada anillo que dice de qué pieza es y qué borde ("arriba" o "abajo") se compara con esa
    pieza del volumen: si se aparta más del 2 % del tramo medido desde el cero de esa foto (con un mínimo de dos veces lo que se
    equivoca quien señala, llevado a metros), falla; es el mismo margen que lo_que_se_ve (specs/E5). El margen ensanchado por lo que la
    foto podría estar estirada o recortada (specs/E3) no ablanda el veredicto: si la diferencia solo cabe en él, se dice como aviso. Es la comprobación independiente de una foto
    que da forma: otra foto, desde otro sitio, con su escala, que mide lo mismo (X2)."""
    from .tres_vistas import anillos_de_foto, _tipo
    out = []
    for nombre, v in (doc.get("vistas") or {}).items():
        c = v.get("camara") or {}
        if _tipo(doc, nombre) != "foto" or not c.get("anillos") or not v.get("tamano"): continue
        R = anillos_de_foto(v, margen=True); M = R.get("margen") or {}
        if R.get("imposible"):
            out.append(_hallazgo("anillos_de_fotos", f"los anillos marcados solo encajan con una cámara que no puede ser ({R['imposible']}): esta foto no mide nada; "
                                 "hay que revisar las marcas, las cotas y el radio que se le dan", vista=nombre)); continue
        if R.get("rumbo_sin_decir"):
            out.append(_hallazgo("anillos_de_fotos", "rumbo sin decir: los anillos están todos en el eje y no dicen de qué lado está hecha la foto, y la vista no da su "
                                 "\"rumbo\" (o \"rumbo_aprox\"); no se pone uno por defecto. Las cotas y los radios sí se comprueban", vista=nombre))
        if not M.get("aceptado", True) or R["error_px"] > max(3.0, 3 * float(c.get("error_px", 1.5))):
            out.append(_hallazgo("anillos_de_fotos", f"los anillos marcados no encajan con una cámara (se apartan {R['error_px']:.1f} px): esta foto no mide nada todavía", vista=nombre)); continue
        if R.get("ambigua"):
            out.append(_hallazgo("anillos_de_fotos", f"los anillos admiten dos cámaras, desde el rumbo {R['ambigua'][0]}° o desde el {R['ambigua'][1]}°: hay que decir de qué lado está hecha "
                                 "la foto (\"rumbo_aprox\", del satélite o de ajustar_rumbo con el cuerpo bajo)", vista=nombre)); continue
        z0 = float(c.get("z0", 0.0)); cero = z0 + float(next(a["cota"] for a in c["anillos"] if a.get("cota") is not None))
        minimo = 2.0 * float(c.get("error_px", 1.5)) * float(R["camara"]["distancia"]) / float(R["camara"]["focal"])   # el mínimo en píxeles, en metros
        def juzga(i, que, medido, volumen, tramo, mg, texto):
            tol = max(MARGEN_TRAMO * abs(tramo), minimo); dif = medido - volumen
            if abs(dif) <= tol: return
            m = (mg["max"] - mg["min"]) / 2 if mg else 0.0; d = mg.get("por_deformar", 0.0) if mg else 0.0
            out.append(_hallazgo("anillos_de_fotos", f"{texto}: difieren {dif:+.2f} m, más que el 2 % del tramo desde el cero ({tol:.2f} m)", pieza=i, vista=nombre, numero=round(dif, 2)))
            if d and abs(dif) <= m:
                out.append(_hallazgo("anillos_de_fotos", f"{texto}: los {dif:+.2f} m solo caben si la foto está estirada o recortada (±{d:.2f} m de los ±{m:.2f} de su margen); "
                                     "una forma conocida en la foto lo diría", pieza=i, vista=nombre, numero=round(dif, 2), gravedad="aviso"))
        for k, (a, x) in enumerate(zip(c["anillos"], R["anillos"])):
            i = a.get("pieza")
            if not i or i not in S["piezas"] or S["piezas"][i].is_empty(): continue
            b = np.array(S["piezas"][i].bounding_box()); arriba = a.get("borde", "arriba") == "arriba"; z = float(b[5] if arriba else b[2]); lado = "arriba" if arriba else "abajo"
            mg = (M.get("anillos") or [{}] * len(c["anillos"]))[k] if M.get("anillos") else {}
            if a.get("cota") is None:
                zf = float(x["cota"]) + z0
                juzga(i, "cota", zf, z, z - cero, mg.get("cota"), f"el borde de {lado} de «{i}» está a {z:.2f} m en el volumen y la foto lo mide a {zf:.2f} m")
            if a.get("radio") is None:
                zc = z - 0.05 if arriba else z + 0.05; sec = S["piezas"][i].slice(zc); rv = float(np.sqrt(sec.area() / np.pi)) if sec.area() > 0 else 0.0
                if rv: juzga(i, "radio", float(x["radio"]), rv, rv, mg.get("radio"), f"el radio de «{i}» (borde de {lado}) es {rv:.2f} m en el volumen y la foto lo mide en {float(x['radio']):.2f} m")
    return out


def _m_por_px_de(v):
    """Los metros por píxel de la cara de una fachada: los que declara, o los de la escala de la vista."""
    f = v.get("fachada") or {}
    if f.get("m_por_px"): return float(f["m_por_px"])
    e = v.get("escala") or {}
    if (e.get("puntos") or (isinstance(e.get("de"), list) and e.get("a"))) and e.get("metros"):
        from .esquema import puntos_de_escala
        p0, p1 = puntos_de_escala(e); d = float(np.hypot(*np.subtract(p1, p0))); return float(e["metros"]) / d if d > 0 else None
    return None


def plantas_de_las_fotos(carpeta, doc, S, holgura=0.9):
    """C06: lo que se cuenta en una foto, el volumen lo tiene. Cada vista que declara "fachada" ({pieza, m_por_px}: su foto es la cara
    enderezada de esa pieza) se pasa por el algoritmo entrenado (proceso/algoritmo.py). Si aplica, cuenta las plantas y mide su paso
    en metros, una medida de la altura de un piso que no depende del volumen. Falla si:
      - el volumen es más bajo que las plantas que la foto ve (mín × paso, con un cuarto de planta de margen);
      - en el volumen cabe al menos otra planta entera (holgura: 0,9 de planta) por encima de las que la foto puede tener (máx × paso);
      - el volumen tiene otro número de huecos en esa vista que los que el algoritmo ve (detalles de la vista).
    Si la foto no está o el algoritmo no aplica, se dice como aviso: no se da por mirada."""
    out = []
    for nombre, v in (doc.get("vistas") or {}).items():
        f = v.get("fachada")
        if not f: continue
        pieza = f.get("pieza"); m = _m_por_px_de(v)
        ruta = v.get("archivo") and (v["archivo"] if os.path.isabs(v["archivo"]) else os.path.join(carpeta, v["archivo"]))
        if not ruta or not os.path.exists(ruta):
            out.append(_hallazgo("plantas_de_las_fotos", f"no se ha podido leer la fachada: falta su foto ({v.get('archivo')})", gravedad="aviso", pieza=pieza, vista=nombre)); continue
        if not m:
            out.append(_hallazgo("plantas_de_las_fotos", "no se ha podido leer la fachada: no tiene escala (metros por píxel)", gravedad="aviso", pieza=pieza, vista=nombre)); continue
        from .algoritmo import leer_fachada
        R = leer_fachada(ruta, m)
        if not R["aplica"]:
            out.append(_hallazgo("plantas_de_las_fotos", f"el algoritmo no puede leer esta fachada: {R['por_que_no']}", gravedad="aviso", pieza=pieza, vista=nombre)); continue
        solido = S["piezas"].get(pieza) if pieza else S["total"]
        if solido is None or solido.is_empty():
            out.append(_hallazgo("plantas_de_las_fotos", f"la fachada es de «{pieza}» y esa pieza no está en el volumen", pieza=pieza, vista=nombre)); continue
        b = solido.bounding_box(); alto = float(b[5] - b[2]); p = R["paso"]["m"]; n, mn, mx = R["plantas"]["n"], R["plantas"]["min"], R["plantas"]["max"]
        caben = alto / p
        cuenta = f"la foto cuenta {n} plantas de {p:.2f} m ({n * p:.1f} m" + (f"; puede haber hasta {mx}" if mx > n else "") + ")"
        if caben < mn - 0.25:
            out.append(_hallazgo("plantas_de_las_fotos", f"{cuenta} y el volumen mide {alto:.1f} m: no caben", pieza=pieza, vista=nombre, numero=round(alto - mn * p, 2)))
        elif caben >= mx + holgura:
            out.append(_hallazgo("plantas_de_las_fotos", f"{cuenta} y el volumen mide {alto:.1f} m: le caben {caben:.1f} plantas de esas, {caben - mx:.1f} más de las que tiene la foto",
                                 pieza=pieza, vista=nombre, numero=round(alto - mx * p, 2)))
        det = (doc.get("detalles") or {}).get(nombre)
        visto = sum(fl["huecos_vistos"] for fl in R["filas"])
        if det and det.get("huecos") is not None and int(det["huecos"]) != visto:
            out.append(_hallazgo("plantas_de_las_fotos", f"el volumen tiene {det['huecos']} huecos en esta vista y el algoritmo ve {visto} en {len(R['filas'])} filas "
                                 f"({', '.join(str(fl['huecos_vistos']) for fl in R['filas'])})", pieza=pieza, vista=nombre, numero=int(det["huecos"]) - visto))
    return out


def foto_deformada(doc):
    """Una foto escaneada o una captura puede estar estirada, pero eso no se supone: se mide (specs/E3). Un estiramiento vertical
    («aspecto», en la vista o en su cámara) solo vale si la propia foto lleva una forma conocida marcada («forma_conocida»: un círculo
    con su orientación), de la que el método lo calcula con su margen. Escrito a mano sin esa prueba: falla. Con forma conocida, si lo
    que se escribió no cabe en lo que mide la forma: falla también."""
    from .tres_vistas import anillos_de_foto
    out = []
    for nombre, v in (doc.get("vistas") or {}).items():
        c = v.get("camara") or {}; a = c.get("aspecto", v.get("aspecto"))
        if a is None or abs(float(a) - 1.0) < 1e-9: continue
        if not c.get("forma_conocida"):
            out.append(_hallazgo("foto_deformada", f"la foto dice que está estirada (aspecto {float(a):.3f}) sin ninguna forma conocida marcada en ella que lo mida: un "
                                 "estiramiento no se supone; hay que marcar un círculo o un cuadrado de la foto («forma_conocida») o quitarlo", vista=nombre, numero=float(a)))
            continue
        if c.get("anillos") and v.get("tamano"):
            m = anillos_de_foto(v)["aspecto"]
            if not m["min"] <= float(a) <= m["max"]:
                out.append(_hallazgo("foto_deformada", f"la foto dice aspecto {float(a):.3f}, pero su forma conocida mide {m['valor']:.3f} (entre {m['min']:.3f} y {m['max']:.3f})",
                                     vista=nombre, numero=float(a)))
    return out


def trazos_en_el_borde(doc, margen=0.025):
    """Un trazo que construye una pieza y llega al borde de la imagen (a menos del 2,5 % de su lado): la pieza puede seguir fuera de la
    foto y ese final no está medido (X3: «la cúpula era el borde de la postal»). Si el trazo dice de dónde sale el final que no se ve
    ("sigue_fuera": la fuente) o por qué ese borde es el final de verdad ("final_visto": qué se ve), queda como aviso."""
    V = doc.get("vistas") or {}; T = doc.get("trazos") or {}; out = []
    for p in doc.get("piezas", []):
        for t in _construyen(p):
            if t not in T or not V.get(T[t]["vista"], {}).get("tamano") or V[T[t]["vista"]].get("en_metros"): continue
            W, H = V[T[t]["vista"]]["tamano"]; m = margen * min(W, H); P = np.asarray(T[t]["puntos"], float)
            if not len(P): continue
            lados = [n for n, c in (("izquierdo", P[:, 0].min() < m), ("derecho", P[:, 0].max() > W - m), ("de arriba", P[:, 1].min() < m), ("de abajo", P[:, 1].max() > H - m)) if c]
            if lados:
                fuera, visto = T[t].get("sigue_fuera"), T[t].get("final_visto")
                out.append(_hallazgo("trazos_en_el_borde", f"el trazo «{t}» llega al borde {' y '.join(lados)} de la imagen ({W}×{H} px): la pieza puede seguir fuera y ese final no está medido"
                                     + (f"; dice que el final sale de: {fuera}" if fuera else "") + (f"; dice que ese final se ve: {visto}" if visto else ""),
                                     pieza=p["id"], vista=T[t]["vista"], gravedad="aviso" if (fuera or visto) else "falla"))
    return out


def supuestos_que_pesan(doc, S, umbral=0.10):
    """Cuánto volumen cuelga de algo supuesto. Dos maneras:
      - los supuestos declarados ("supuestos": {nombre: {valor, rango, por_que}}, usados con {"supuesto": nombre}, specs/E6): el
        volumen se reconstruye en los dos extremos del rango de cada uno, y lo que cambia, sobre el total, es su peso;
      - lo marcado a la antigua (una pieza con "fondo_supuesto"/"supuesto", o construida con un trazo supuesto): toda la pieza cuelga.
    Más del 10 % del total: falla; lo supuesto tiene que salir de otra foto, del satélite o de una medida antes de enseñarlo (X4).
    `doc` es el documento tal cual, con sus usos de supuestos sin poner (todas() se lo pasa así)."""
    T = doc.get("trazos") or {}; total = S["total"].volume(); L = []; out = []
    for p in doc.get("piezas", []):
        if p["id"] not in S["piezas"]: continue
        por = [k for k in ("fondo_supuesto", "supuesto") if p.get(k) is True]
        por += [t for t in _construyen(p) if t in T and (T[t].get("supuesto") is True or "SUPUEST" in str(T[t].get("nota", "")).upper())]
        if por: L.append((p["id"], S["piezas"][p["id"]].volume(), por))
    if L and total > 0:
        f = sum(v for _, v, _ in L) / total
        que = f"el {f * 100:.0f} % del volumen cuelga de algo supuesto: " + "; ".join(f"«{i}» ({', '.join(por)}; {v:.0f} m³)" for i, v, por in sorted(L, key=lambda x: -x[1]))
        out.append(_hallazgo("supuestos_que_pesan", que, numero=round(f, 3), gravedad="falla" if f > umbral else "aviso"))
    D = doc.get("supuestos") or {}
    if D and total > 0:
        from .tres_vistas import construir, con_supuestos
        from .esquema import usos_de_supuestos
        usados = {n for parte in ("piezas", "trazos", "vistas") for n, _ in usos_de_supuestos(doc.get(parte))[0]}
        extremos = {}
        for n, s in D.items():
            r = s.get("rango") if isinstance(s, dict) else None
            if not (isinstance(r, list) and len(r) == 2): continue
            if n not in usados:
                out.append(_hallazgo("supuestos_que_pesan", f"el supuesto «{n}» está declarado y no se usa en ninguna parte: no pesa nada en el volumen", gravedad="aviso")); continue
            V = [construir(con_supuestos(doc, {n: float(x)}))["total"].volume() for x in r]; extremos[n] = r
            f = abs(V[1] - V[0]) / total
            out.append(_hallazgo("supuestos_que_pesan", f"el supuesto «{n}» ({s.get('valor')}, entre {r[0]} y {r[1]}: {s.get('por_que', '')}) mueve el volumen "
                                 f"de {min(V):.0f} a {max(V):.0f} m³: un {f * 100:.0f} % del total ({total:.0f} m³)", numero=round(f, 3), gravedad="falla" if f > umbral else "aviso"))
        if len(extremos) > 1:
            V = [construir(con_supuestos(doc, {n: float(r[i]) for n, r in extremos.items()}))["total"].volume() for i in (0, 1)]
            f = abs(V[1] - V[0]) / total
            out.append(_hallazgo("supuestos_que_pesan", f"los {len(extremos)} supuestos juntos ({', '.join(sorted(extremos))}), todos en su mínimo y todos en su máximo, "
                                 f"mueven el volumen de {min(V):.0f} a {max(V):.0f} m³: un {f * 100:.0f} % del total", numero=round(f, 3), gravedad="falla" if f > umbral else "aviso"))
    return out


def supuestos_sin_declarar(doc):
    """Un supuesto se declara con su valor, su rango y por qué ("supuestos"), y donde se usa va {"supuesto": nombre}. Una clave con
    «supuest» en el nombre («alto_supuesto», «fondo_supuesto»…) o un uso de un supuesto que no está declarado: falla (specs/E6)."""
    from .esquema import sin_declarar
    return [_hallazgo("supuestos_sin_declarar", f"supuesto sin declarar: {que} en {donde} (se declara en «supuestos» con su valor, su rango y por qué)") for que, donde in sin_declarar(doc)]


def esquema_del_documento(doc, carpeta):
    """El documento de tres vistas en formato 2 cumple el esquema (proceso/esquema.py), tal como está en tres_vistas.json (sin sus
    detalles, que van aparte). Uno del formato 1 (sin «formato» o con 1): aviso."""
    from .esquema import validar, FORMATO
    crudo = _lee(carpeta, "tres_vistas.json") if carpeta else None
    doc = crudo if crudo is not None else doc
    if doc.get("formato") in (None, 1):
        return [_hallazgo("esquema", "el documento es del formato 1: sus escalas, ceros y cámaras no dicen de dónde salen con estructura (specs/E6)", gravedad="aviso")]
    if doc.get("formato") != FORMATO: return [_hallazgo("esquema", f"«formato» {doc['formato']!r}: este programa lee el formato {FORMATO}")]
    return [_hallazgo("esquema", e) for e in validar(doc, carpeta)]


def partes_sin_volumen(carpeta, doc):
    """Las partes que las fotos enseñan (fuentes.json, «partes») y que no tienen ninguna pieza en el volumen."""
    F = _lee(carpeta, "fuentes.json") or {}; partes = list(F.get("partes", []))
    if not partes or not doc: return []
    hechas = {parte_de(p) or p.get("tablero_hueco") for p in doc.get("piezas", [])} | {p.get("tablero") for p in doc.get("piezas", [])} | {x for p in doc.get("piezas", []) for x in p.get("partes", [])}
    faltan = [x for x in partes if x not in hechas]
    return [_hallazgo("partes_sin_volumen", f"las fotos enseñan {len(faltan)} parte(s) que no están en el volumen: {', '.join(faltan)}", numero=len(faltan))] if faltan else []


def apoyo(S, doc, tolerancia=0.9):
    """Cada pieza que no arranca del suelo tiene que apoyar en lo que hay debajo (al menos un 90 % de su base), salvo un vuelo declarado."""
    import manifold3d as m3
    P = S["piezas"]; out = []; vuelo = {p["id"] for p in doc.get("piezas", []) if p.get("vuelo")}
    for i, m in P.items():
        z0 = m.bounding_box()[2]
        if z0 <= 0.1 or i in vuelo: continue
        base = m.slice(z0 + 0.03); a = base.area(); otros = [P[j] for j in P if j != i]
        if a <= 0 or not otros: continue
        debajo = m3.Manifold.batch_boolean(otros, m3.OpType.Add).slice(z0 - 0.03)
        if debajo.area() <= 0: continue                                  # no hay nada debajo: si todo flota, lo dice cuerpos_sueltos
        c = (base ^ debajo).area() / a
        if c < tolerancia: out.append(_hallazgo("apoyo", f"solo el {c * 100:.0f} % de su base (a {z0:.2f} m) apoya en lo de debajo; el resto queda en el aire", pieza=i, numero=round(1 - c, 2)))
    return out


def cuerpos_sueltos(S):
    """Trozos que no tocan el suelo ni otra pieza (flotan) y trocitos de menos del 0,1 % del volumen; y que el archivo 3D que se guarda
    cierre (C63)."""
    from .tres_vistas import malla
    total = S["total"]; vt = total.volume(); out = []
    g = malla(total)
    if not g.is_watertight: out.append(_hallazgo("archivo_3d", "el archivo 3D que se guarda no cierra (tiene aristas abiertas)"))
    for c in total.decompose():
        b = c.bounding_box(); v = c.volume(); centro = [round((b[0] + b[3]) / 2, 1), round((b[1] + b[4]) / 2, 1)]
        if b[2] > 0.05: out.append(_hallazgo("cuerpos_sueltos", f"un trozo de {v:.1f} m³ flota: no toca el suelo (está a {b[2]:.2f} m) ni ninguna otra pieza (centro en planta {centro})", numero=round(b[2], 2)))
        elif v < 0.001 * vt: out.append(_hallazgo("cuerpos_sueltos", f"trocito suelto de {v:.2f} m³ (menos del 0,1 % del volumen), con el centro en {centro}", numero=round(v, 2)))
    return out


def escalones_dudosos(S, paso=0.1, de=0.05, a=0.30, minimo=1.0):
    """Saltos de entre 5 y 30 cm entre superficies horizontales que se tocan en planta: un escalón así necesita una foto que lo vea."""
    import cv2
    V, F = _malla_de(S["total"]); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    T = F[n[:, 2] > 0.99]
    if not len(T): return []
    lo = V[:, :2].min(0) - paso; k = np.ceil((V[:, :2].max(0) - lo) / paso).astype(int) + 2
    if k[0] * k[1] > 3e7: return []
    Z = np.full((k[1], k[0]), np.nan, np.float32); z = V[T].mean(1)[:, 2]
    for t, zz in sorted(zip(V[T][:, :, :2], z), key=lambda x: x[1]): cv2.fillConvexPoly(Z, np.round((t - lo) / paso).astype(np.int32), float(zz))
    with np.errstate(invalid="ignore"):
        dx = np.abs(np.diff(Z, axis=1)); dy = np.abs(np.diff(Z, axis=0))
        bx = (dx > de) & (dx < a); by = (dy > de) & (dy < a)
    largo = (bx.sum() + by.sum()) * paso
    if largo < minimo: return []
    ys, xs = np.nonzero(bx) if bx.any() else np.nonzero(by); c = [round(float(lo[0] + np.median(xs) * paso), 1), round(float(lo[1] + np.median(ys) * paso), 1)]
    saltos = np.r_[dx[bx], dy[by]]
    return [_hallazgo("escalones_dudosos", f"{largo:.0f} m de bordes con saltos de entre {saltos.min() * 100:.0f} y {saltos.max() * 100:.0f} cm entre superficies que se tocan (alrededor de {c})",
                      numero=round(float(largo), 1), gravedad="aviso")]


def angulos_por_defecto(carpeta, doc):
    """Ángulos de 90°, 45° o 60° exactos (±0,5°) entre tramos de un metro o más en los trazos de planta: un ángulo se mide; si no, es un supuesto."""
    from .tres_vistas import trazo, _tipo
    G = _lee(carpeta, "google_earth.json") or {}
    if any("angulo" in str(m.get("variable", "")) for m in G.get("medidas", [])): return []
    out = []
    for nombre, t in (doc.get("trazos") or {}).items():
        if _tipo(doc, t["vista"]) != "planta" or len(t.get("puntos", [])) < 3: continue
        U = trazo(doc, nombre)[0]; d = np.diff(U, axis=0); L = np.linalg.norm(d, axis=1); c = 0
        for a, b, la, lb in zip(d[:-1], d[1:], L[:-1], L[1:]):
            if la < 1.0 or lb < 1.0: continue
            ang = np.degrees(np.arccos(np.clip(a @ b / (la * lb), -1, 1)))
            if any(abs(ang - x) < 0.5 for x in (90.0, 45.0, 60.0, 135.0, 120.0)): c += 1
        if c: out.append(_hallazgo("angulos_por_defecto", f"{c} ángulo(s) exactos (90°, 45° o 60°) en «{nombre}» sin ninguna medida de ángulo que los apoye", vista=t["vista"], numero=c, gravedad="aviso"))
    return out


def vistas_sin_escala(doc):
    out = []
    for nombre, v in (doc.get("vistas") or {}).items():
        if v.get("detalle_de"): continue
        c = v.get("camara") or {}
        if c.get("anillos") and any(a.get("radio") is not None for a in c["anillos"]):     # la escala la lleva su cámara: un radio conocido (specs/E5)
            if not c.get("escala_de"):
                out.append(_hallazgo("vistas_sin_escala", "la cámara de la foto sale de un radio conocido, pero no dice de dónde sale («escala_de»: Google Earth, satélite…)", vista=nombre, gravedad="aviso"))
        elif not (v.get("en_metros") or v.get("plano") or v.get("suelo") or v.get("escala")):
            out.append(_hallazgo("vistas_sin_escala", "la vista no tiene escala: lo que se mida en ella no tiene metros", vista=nombre))
        elif v.get("escala") and not (v["escala"].get("viene_de") or v["escala"].get("mecanismo") or isinstance(v["escala"].get("de"), str)):
            out.append(_hallazgo("vistas_sin_escala", "la escala no dice de dónde sale (una medida de Google Earth, un plano acotado u otra vista)", vista=nombre, gravedad="aviso"))
        if not v.get("fuente") and not v.get("en_metros"):
            out.append(_hallazgo("vistas_sin_escala", "la vista no dice de qué foto o plano sale", vista=nombre, gravedad="aviso"))
    return out


# ---------- las fotos ----------
def bordes_a_ojo(carpeta):
    B = _lee(carpeta, "bordes_fotos.json") or {}
    return [_hallazgo("bordes_a_ojo", "la comparación con esta foto se hace con una cámara puesta a ojo, sin situar: vale para recto contra curvo, no para medir", vista=f, gravedad="aviso")
            for f, c in B.items() if "OJO" in str(c.get("camara_dicha", "")).upper()]


def cobertura_de_fotos(carpeta, doc):
    """Cada pieza del volumen tiene que compararse con todas las fotos del edificio que la ven (fuentes.json: es_el_edificio «si» y la pieza
    en «partes»): como vista trazada o con bordes marcados. Dice cuántas de cuántas."""
    F = _lee(carpeta, "fuentes.json") or {}; B = _lee(carpeta, "bordes_fotos.json") or {}
    if not doc or not F.get("imagenes"): return []
    usadas = set()
    for v in doc.get("vistas", {}).values():
        for k in ("fuente", "archivo"):
            if v.get(k): usadas.add(os.path.splitext(str(v[k]))[0])
    usadas |= {os.path.splitext(str(c.get("archivo", f)))[0] for f, c in B.items()} | set(B)
    out = []
    for pieza in sorted({parte_de(p) for p in doc.get("piezas", []) if parte_de(p)}):
        _mira("cobertura_de_fotos", 1)
        ven = [im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si" and pieza in im.get("partes", [])]
        if not ven: continue
        hechas = [x for x in ven if x in usadas]
        if len(hechas) < len(ven):
            out.append(_hallazgo("cobertura_de_fotos", f"comparada con {len(hechas)} de las {len(ven)} fotos que la ven ({len(hechas) / len(ven) * 100:.0f} %); tiene que ser con todas",
                                 pieza=pieza, numero=round(len(hechas) / len(ven), 2)))
    return out


# ---------- las medidas ----------
def valores_sin_fuente(carpeta):
    T = _lee(carpeta, "tablero.json") or {}; por = {}
    for m in T.get("medidas", []):
        if "sin_fuente" in str(m.get("metodo", "")) or (str(m.get("fuente")) in ("None", "") and m.get("metodo") not in ("origen_de_coordenadas", "convenio")):
            por.setdefault(m.get("pieza"), []).append(m.get("variable"))
    return [_hallazgo("valores_sin_fuente", f"{len(v)} número(s) sin fuente ni método: {', '.join(sorted(set(v)))}", pieza=p, numero=len(v)) for p, v in sorted(por.items())]


def margen_por_defecto(carpeta):
    T = _lee(carpeta, "tablero.json") or {}
    sin = [m for m in T.get("medidas", []) if m.get("margen") is None and m.get("min") is None and m.get("max") is None and m.get("metodo") not in ("origen_de_coordenadas", "convenio")]
    return [_hallazgo("margen_por_defecto", f"{len(sin)} medida(s) sin margen propio: el margen tiene que salir de cómo se leyó", numero=len(sin), gravedad="aviso")] if sin else []


def cerradas(carpeta):
    E = _lee(carpeta, "tablero_estado.json") or {}; V = E.get("variables", [])
    if not V: return []
    c = sum(v.get("estado") == "cerrada" for v in V)
    return [_hallazgo("cerradas", f"solo {c} de {len(V)} variables ({c / len(V) * 100:.0f} %) están cerradas con dos fuentes independientes", numero=round(c / len(V), 2), gravedad="aviso")]


# ---------- el proceso ----------
def peticiones_a_pablo(carpeta, doc):
    """Pasos que le piden a Pablo una medida de Google Earth de una pieza que ya la tiene (en google_earth.json, o con su planta trazada
    sobre una captura suya de Google): se leen de ahí, no se le piden."""
    from legado.proceso_antiguo.proyecto import que_toca
    G = _lee(carpeta, "google_earth.json") or {}; con_google = {m.get("pieza") for m in G.get("medidas", [])}
    if doc:
        plantas_google = {n for n, v in doc.get("vistas", {}).items() if v.get("tipo", n) == "planta" and str((v.get("escala") or {}).get("mecanismo")) == "google_earth"}
        for p in doc.get("piezas", []):
            if any((doc["trazos"].get(t) or {}).get("vista") in plantas_google for t in _trazos_de_pieza(p) + list(p.get("contornos", []))): con_google.add(parte_de(p))
    try: Q = que_toca(carpeta)
    except Exception: return []
    return [_hallazgo("peticiones_a_pablo", f"se le pide una medida de Google Earth de «{q['pieza']}», que ya tiene medidas de Google suyas: hay que leerlas, no pedirlas", pieza=q["pieza"])
            for q in Q if q.get("google_earth") and q.get("pieza") in con_google]


def huecos_iguales(doc, tolerancia=0.05):
    """Los huecos de una misma fila (detalles leídos de una fachada) tienen el mismo ancho y alto salvo que una foto diga otra cosa (±5 %)."""
    filas = {}
    for n, t in (doc.get("trazos") or {}).items():
        if not n.startswith("det_") or len(t.get("puntos", [])) < 4: continue
        P = np.asarray(t["puntos"], float); filas.setdefault((t["vista"], round(float(P[:, 1].min()) / 0.5) * 0.5), []).append(np.ptp(P, axis=0))
    out = []
    for (vista, z), L in filas.items():
        if len(L) < 3: continue
        L = np.asarray(L); m = L.mean(0); d = np.abs(L - m).max(0) / np.maximum(m, 1e-6)
        if (d > tolerancia).any(): out.append(_hallazgo("huecos_iguales", f"fila de {len(L)} huecos a {z:.1f} m con anchos de {L[:, 0].min():.2f} a {L[:, 0].max():.2f} m y altos de {L[:, 1].min():.2f} a {L[:, 1].max():.2f} m",
                                                        vista=vista, numero=round(float(d.max()), 2), gravedad="aviso"))
    return out


def detalle_antes_que_cuerpo(doc, fallan):
    """Detalles (huecos leídos de una fachada) sobre vistas en las que alguna pieza todavía no devuelve su alzado."""
    malas = {(h.get("vista")) for h in fallan if h["comprobacion"] == "alzados_devueltos"}
    return [_hallazgo("detalle_antes_que_cuerpo", f"hay detalles puestos en la vista «{v}» y el cuerpo de esa vista todavía no devuelve su alzado: primero el cuerpo", vista=v, gravedad="aviso")
            for v in (doc.get("detalles") or {}) if v in malas]


def piezas_que_se_cruzan(S, doc, umbral=0.01):
    """Dos piezas que se meten una en otra más de un 1 % del volumen de la menor: donde se tocan dos cuerpos, la línea de encuentro sale de
    las fotos que la ven, y ninguno atraviesa al otro (C09). Aviso: a veces se solapan a propósito para que la unión cierre."""
    P = [(i, m) for i, m in S["piezas"].items()]; out = []
    for a in range(len(P)):
        for b in range(a + 1, len(P)):
            (i, A), (j, B) = P[a], P[b]; c = (A ^ B).volume(); menor = min(A.volume(), B.volume())
            if menor > 0 and c > umbral * menor:
                out.append(_hallazgo("piezas_que_se_cruzan", f"«{i}» y «{j}» se meten una en otra {c:.0f} m³ ({c / menor * 100:.0f} % de la menor): su línea de encuentro tiene que salir de una foto",
                                     pieza=f"{i}+{j}", numero=round(c / menor, 2), gravedad="aviso"))
    return out


def textos_para_pablo(carpeta):
    """Lo que se le enseña a Pablo (qué le queda a cada pieza) no lleva códigos de fotos, nombres internos con guiones bajos ni jerga."""
    import re
    from legado.proceso_antiguo.que_le_queda import que_le_queda
    try: Q = que_le_queda(carpeta)
    except Exception: return []
    textos = []
    def recoger(x):
        if isinstance(x, str): textos.append(x)
        elif isinstance(x, dict):
            for k, v in x.items():
                if k not in ("id", "pieza", "fuente", "foto", "variables", "clave", "quien", "encargo", "herramienta", "responde_en", "tipo", "estado", "referencia", "cara"): recoger(v)
        elif isinstance(x, list):
            for v in x: recoger(v)
    recoger(Q); malos = set()
    for t in textos:
        malos |= set(re.findall(r"\b[0-9a-f]{12,}\b", t)) | set(re.findall(r"\b[a-z]+_[a-z_]+\b", t)) | set(re.findall(r"\b\w+\.(?:json|py|stl)\b", t))
    return [_hallazgo("textos_para_pablo", f"lo que se le enseña lleva {len(malos)} nombre(s) internos o códigos: {', '.join(sorted(malos)[:8])}", numero=len(malos), gravedad="aviso")] if malos else []


def fuente_elegida(carpeta, doc):
    """Cada vista de una pieza se traza con la fuente que la cadena elige como mejor (plano acotado › foto casi de frente › abatida), o esa
    mejor fuente también se ha leído (C39)."""
    C = _lee(carpeta, "cadena.json") or {}; elegida = {}
    for p in C.get("piezas", []):
        for tipo, v in (p.get("vistas") or {}).items():
            if v.get("elegida"): elegida[(p["id"], tipo)] = v["elegida"]
    usadas = {}
    for p in doc.get("piezas", []):
        for t in _trazos_de_pieza(p) + list(p.get("contornos", [])):
            tr = doc["trazos"].get(t)
            if not tr: continue
            v = doc["vistas"][tr["vista"]]; tipo = v.get("tipo", tr["vista"])
            usadas.setdefault((parte_de(p), tipo), set()).update({os.path.splitext(str(v.get(k, "")))[0] for k in ("fuente", "archivo")} | ({"google_earth"} if str((v.get("escala") or {}).get("mecanismo")) == "google_earth" else set()))
    out = []
    for (pieza, tipo), u in usadas.items():
        e = elegida.get((pieza, tipo))
        if e and e.get("fuente") and e["fuente"] not in u:
            con = ", ".join(sorted(x for x in u if x)); con = f"con «{con}»" if con else "sin decir con qué fuente"
            out.append(_hallazgo("fuente_elegida", f"la vista {tipo} se trazó {con} y la mejor fuente según la cadena es «{e['fuente']}» ({e.get('metodo', '')})", pieza=pieza, vista=tipo, gravedad="aviso"))
    return out


def rotulos(doc, S):
    """La lámina se dibuja en un archivo de paso y se miran sus rótulos: ninguno pisa a otro ni se sale de la hoja."""
    import tempfile
    from .tres_vistas import lamina
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "lamina.png"); lamina(doc, S, ruta); R = json.load(open(os.path.join(d, "lamina_rotulos.json"), encoding="utf-8"))
    out = []
    if R["se_pisan"]: out.append(_hallazgo("rotulos", f"{len(R['se_pisan'])} pareja(s) de rótulos se pisan en la lámina; por ejemplo «{R['se_pisan'][0][0]}» con «{R['se_pisan'][0][1]}»", numero=len(R["se_pisan"])))
    if R["se_salen"]: out.append(_hallazgo("rotulos", f"{len(R['se_salen'])} rótulo(s) se salen de la hoja; por ejemplo «{R['se_salen'][0]}»", numero=len(R["se_salen"])))
    return out


def alturas_libres(S, paso=0.25, de=0.3, a=2.1, minimo=2.0):
    """Debajo de una cara horizontal que mira hacia abajo (la de debajo de una losa, un vuelo, una visera), el espacio libre hasta la
    superficie de debajo (otra pieza o el suelo) no puede quedarse entre 0,3 y 2,1 m en más de 2 m²: no es macizo ni sirve para pasar
    (un paso de 1,5 m bajo una losa, un bar de un metro). Aviso: algo está mal medido o mal interpretado, o lo tiene que ver una foto (C10)."""
    import cv2
    V, F = _malla_de(S["total"]); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    arriba, abajo = F[n[:, 2] > 0.99], F[n[:, 2] < -0.99]
    if not len(abajo): return []
    lo = V[:, :2].min(0) - paso; k = np.ceil((V[:, :2].max(0) - lo) / paso).astype(int) + 2
    if k[0] * k[1] > 3e7: return []
    def capas(T):                                                        # cota → dónde está esa cara en planta
        out = {}
        for t in T:
            z = round(float(V[t, 2].mean()) / 0.02) * 0.02; M = out.setdefault(z, np.zeros((k[1], k[0]), np.uint8))
            cv2.fillConvexPoly(M, np.round((V[t, :2] - lo) / paso).astype(np.int32), 1)
        return out
    suelos = sorted(capas(arriba).items()); out = []
    for zc, M in sorted(capas(abajo).items()):
        if zc <= de: continue
        debajo = np.zeros(M.shape, float)                                # la superficie más alta por debajo de esa cara (o el suelo, 0)
        for zu, U in suelos:
            if zu < zc - 0.01: debajo = np.where(U > 0, np.maximum(debajo, zu), debajo)
        libre = zc - debajo; malo = ((M > 0) & (libre > de) & (libre < a)).astype(np.uint8)
        malo = cv2.erode(malo, np.ones((3, 3), np.uint8))               # tiras de una celda (bordes que no casan) no cuentan
        area = float(malo.sum()) * paso * paso
        if area >= minimo:
            ys, xs = np.nonzero(malo); c = [round(float(lo[0] + np.median(xs) * paso), 1), round(float(lo[1] + np.median(ys) * paso), 1)]; h = libre[malo > 0]
            out.append(_hallazgo("alturas_libres", f"{area:.0f} m² bajo una cara a {zc:.2f} m con solo {h.min():.2f} a {h.max():.2f} m libres hasta lo de debajo (alrededor de {c}): "
                                 "ni macizo ni se puede pasar", numero=round(float(h.min()), 2), gravedad="aviso"))
    return out


def archivo_entregado(S, tolerancia=0.03):
    """Se mide el archivo 3D que se entrega, no el sólido del que sale: cada pieza y el total se guardan como STL igual que al entregarlos
    (tres_vistas.malla), se vuelven a leer y su ancho, fondo y alto tienen que ser los del sólido a ±0,03 m (0,1 mm a 1:300) (C80)."""
    import io, trimesh
    from .tres_vistas import malla
    out = []
    for i, m in list(S["piezas"].items()) + [("total", S["total"])]:
        if m.is_empty(): continue
        g = trimesh.load(io.BytesIO(malla(m).export(file_type="stl")), file_type="stl"); b = np.array(m.bounding_box())
        d = np.abs(g.bounds - b.reshape(2, 3)).max()
        if d > tolerancia: out.append(_hallazgo("archivo_entregado", f"el archivo STL de «{i}» se aparta {d:.3f} m del sólido en su caja (se admiten {tolerancia:.2f})", pieza=i, numero=round(float(d), 3)))
    return out


def fuentes_sin_fecha(carpeta, doc):
    """Cada foto o plano del que sale una vista dice de qué año es (fuentes.json, «año» o «epoca»): lo de otra época que la modelada no
    puede dar forma ni cerrar nada, y sin año no se sabe (C57)."""
    F = _lee(carpeta, "fuentes.json") or {}; im = {x.get("id"): x for x in F.get("imagenes", []) if x.get("id")}
    if not im or not doc: return []
    out = []
    for nombre, v in (doc.get("vistas") or {}).items():
        sin = sorted(i for i in _ids_de_vista(v) if i in im and im[i].get("es_el_edificio") != "no" and im[i].get("año") in (None, "") and not im[i].get("epoca"))
        if sin: out.append(_hallazgo("fuentes_sin_fecha", f"sale de {', '.join(sin)}, que no dice de qué año es: si es de otra época que la modelada, no puede dar forma", vista=nombre, gravedad="aviso"))
    return out


# Las comprobaciones del proceso antiguo (el tablero, la cadena, los bordes a ojo): no miran el volumen, así que no bloquean la puerta;
# van en un informe aparte (E1.7). Las que necesitan módulos del legado (el buscaminas, lo que le queda) solo corren si se piden.
DEL_PROCESO = ("bordes_a_ojo", "escala_con_objetos", "valores_sin_fuente", "margen_por_defecto", "cerradas", "fuente_elegida")
DEL_PROCESO_CON_LEGADO = ("peticiones_a_pablo", "textos_para_pablo")


def _corre(H, nombre, f, *a):
    """Corre una comprobación. Si se rompe, es una falla: «no se ha podido comprobar», con el error (E1.2)."""
    try: H += f(*a)
    except Exception as e: H.append(_hallazgo(nombre, f"no se ha podido comprobar: {type(e).__name__}: {e}"))


def del_proceso(carpeta, doc=None, con_legado=False):
    """El informe del proceso: lo que dicen el tablero antiguo, la cadena y los bordes a ojo. No bloquea la puerta."""
    doc = doc if doc is not None else _leer_documento(carpeta)[1]; H = []
    _corre(H, "bordes_a_ojo", bordes_a_ojo, carpeta); _corre(H, "escala_con_objetos", escala_con_objetos, carpeta)
    _corre(H, "valores_sin_fuente", valores_sin_fuente, carpeta); _corre(H, "margen_por_defecto", margen_por_defecto, carpeta)
    _corre(H, "cerradas", cerradas, carpeta)
    if doc: _corre(H, "fuente_elegida", fuente_elegida, carpeta, doc)
    if con_legado:
        _corre(H, "peticiones_a_pablo", peticiones_a_pablo, carpeta, doc); _corre(H, "textos_para_pablo", textos_para_pablo, carpeta)
    return H


def todas(carpeta, con_legado=False):
    """Todas las comprobaciones del volumen de un caso. Devuelve {"hallazgos": [...], "alzados": [lo medido por pieza y vista],
    "examinados": {comprobación: cuántas cosas ha mirado}, "informe_del_proceso": [lo del proceso antiguo, que no bloquea], "resumen"}.
    Una comprobación que se rompe no tapa a las demás, y es una falla."""
    crudo, doc = _leer_documento(carpeta); H, A = [], []; _MIRADO.clear(); cache = {}
    if doc is None and crudo is not None:                                                 # un supuesto que no se puede poner: lo dicen sus comprobaciones
        _corre(H, "supuestos_sin_declarar", supuestos_sin_declarar, crudo); _corre(H, "esquema", esquema_del_documento, crudo, carpeta)
        H.append(_hallazgo("cuerpos_sueltos", "el volumen no se puede construir: hay supuestos usados sin declarar"))
    if doc:
        try:
            h, A = alzados_devueltos(doc); _mira("alzados_devueltos", len(A))
        except Exception as e: h = [_hallazgo("alzados_devueltos", f"no se ha podido comprobar: {type(e).__name__}: {e}")]
        H += h
        S = None
        try:
            from .tres_vistas import construir
            S = construir(doc)
        except Exception as e: H.append(_hallazgo("cuerpos_sueltos", f"el volumen no se puede construir: {e}"))
        n_piezas = len([p for p in doc.get("piezas", []) if not p.get("copia_de")])
        _corre(H, "barrido_entre_formas", barrido_entre_formas, doc); _corre(H, "formas_inventadas", formas_inventadas, doc)
        _corre(H, "partes_sin_volumen", partes_sin_volumen, carpeta, doc)
        if S is not None:
            for n, f in (("apoyo", apoyo), ("cuerpos_sueltos", cuerpos_sueltos), ("escalones_dudosos", escalones_dudosos)):
                _corre(H, n, f, *((S, doc) if n == "apoyo" else (S,))); _mira(n, n_piezas)
        _corre(H, "angulos_por_defecto", angulos_por_defecto, carpeta, doc); _corre(H, "vistas_sin_escala", vistas_sin_escala, doc)
        _mira("vistas_sin_escala", len(doc.get("vistas") or {}))
        _corre(H, "bordes_de_fotos", bordes_de_fotos, carpeta, doc); _corre(H, "cobertura_de_fotos", cobertura_de_fotos, carpeta, doc)
        _corre(H, "huecos_iguales", huecos_iguales, doc); _corre(H, "detalle_antes_que_cuerpo", detalle_antes_que_cuerpo, doc, h)
        if S is not None:
            _corre(H, "piezas_que_se_cruzan", piezas_que_se_cruzan, S, doc); _mira("piezas_que_se_cruzan", n_piezas)
            _corre(H, "rotulos", rotulos, doc, S)
            _corre(H, "lo_que_se_ve", lo_que_se_ve, doc, S, cache); _corre(H, "piezas_comparadas_con_fotos", piezas_comparadas_con_fotos, doc, S, cache, A)
            _corre(H, "supuestos_que_pesan", supuestos_que_pesan, crudo, S); _corre(H, "comprobaciones_del_documento", comprobaciones_del_documento, doc, S)
            _corre(H, "misma_profundidad", misma_profundidad, doc, S)
            _corre(H, "anillos_de_fotos", anillos_de_fotos, doc, S)
            _corre(H, "plantas_de_las_fotos", plantas_de_las_fotos, carpeta, doc, S)
            _corre(H, "alturas_libres", alturas_libres, S); _corre(H, "archivo_entregado", archivo_entregado, S)
        _corre(H, "fotos_independientes", fotos_independientes, doc, carpeta); _corre(H, "trazos_en_el_borde", trazos_en_el_borde, doc)
        _corre(H, "foto_deformada", foto_deformada, doc); _mira("foto_deformada", len(doc.get("vistas") or {}))
        _mira("trazos_en_el_borde", len(doc.get("trazos") or {}))
        _corre(H, "fuentes_sin_fecha", fuentes_sin_fecha, carpeta, doc)
        _corre(H, "supuestos_sin_declarar", supuestos_sin_declarar, crudo); _mira("supuestos_sin_declarar", len(crudo.get("piezas") or []))
        _corre(H, "esquema", esquema_del_documento, crudo, carpeta); _mira("esquema", 1)
    I = del_proceso(carpeta, doc, con_legado)
    return dict(hallazgos=H, alzados=A, examinados=dict(_MIRADO), informe_del_proceso=I,
                resumen=dict(fallan=sum(h["gravedad"] == "falla" for h in H), avisos=sum(h["gravedad"] == "aviso" for h in H)))


def frases(nombre, R):
    out = [f"{nombre}: {R['resumen']['fallan']} fallan, {R['resumen']['avisos']} avisos."]
    for h in R["hallazgos"] + [dict(x, gravedad="proceso, no bloquea") for x in R.get("informe_del_proceso", [])]:
        out.append(f"  [{h['gravedad']}] {h['comprobacion']} ({h.get('correcciones', '')})" + (f" · {h['pieza']}" if h.get("pieza") else "") + (f" · {h['vista']}" if h.get("vista") else "") + f": {h['que']}")
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpetas = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(os.path.join("casos", c) for c in os.listdir("casos") if os.path.exists(os.path.join("casos", c, "tres_vistas.json")))
    for c in carpetas:
        R = todas(c, con_legado="--con-legado" in sys.argv)          # solo enseña: comprobaciones.json lo escribe la puerta, su único dueño
        for f in frases(os.path.basename(c.rstrip("/")), R): print(f)
