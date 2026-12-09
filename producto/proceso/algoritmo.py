"""El ALGORITMO ENTRENADO, dentro del camino (specs/A3_el_algoritmo.md). Sirve para cualquier edificio.

Una entrada y una salida: leer_fachada(imagen, m_por_px) recibe la cara ENDEREZADA de una fachada (vista de frente, las verticales
verticales y las horizontales horizontales) y cuántos metros mide un píxel, y devuelve lo que el modelo ve en ella:
  - si aplica y, si no, por qué (y entonces ningún número);
  - plantas {n, min, max}, paso entre plantas {px, m}, forjados (y en px), filas de huecos y huecos con su clase y su confianza;
  - la huella del modelo que lo ha leído (modelos/registro.json: un solo modelo vigente).

Cómo lo hace:
  1. RESOLUCIÓN. Si un metro de fachada mide menos de PX_POR_M_MIN píxeles, una ventana no llega a los píxeles que el modelo necesita y
     ampliar la foto no le da el detalle que no tiene: no aplica.
  2. ESCALA DE ENTRADA. El modelo reconoce ventanas de unos 10 a 26 px de alto (se entrenó con fachadas de CMP a 384 px; con ventanas de
     más de unos 30 px las toma por persianas). La cara se reescala para que un píxel mida M_ENTRADA metros y, después de una primera
     pasada, para que la ventana mediana llegue con VENTANA_ENTRADA px. Fotos grandes: en teselas solapadas. Cada imagen se lee también
     en espejo y se promedia (VOLTEO).
  3. HUECOS. Cada mancha de ventana (y de puerta y balcón) es un hueco, con la confianza media del modelo en ella. Una mancha que junta
     varios huecos (por un alféizar o una sombra) se parte por donde su cobertura cae (_partir).
  4. FILAS Y PLANTAS. Los huecos se agrupan en filas por su altura. Una fila con muchos menos huecos que las demás (la puerta de la planta
     baja) no es una planta. El paso se busca entre lo que puede medir una planta (PLANTA_M, con la escala dada): el que deja más filas
     cerca de una línea de la rejilla; las filas lejos de toda línea (barandillas, una escalera a media planta) no cuentan (_peine).
     Después la rejilla se ajusta por mínimos cuadrados con el centro de cada hueco. Después el paso se afina sobre la propia foto: su perfil vertical en las
     columnas de los huecos, comparado consigo mismo desplazado una planta (paso_fino); si no se repite bastante, se queda el de la
     rejilla. Una planta sin huecos entre dos que sí los tienen cuenta (la rejilla la deja ver); por encima, la fachada que queda hasta
     el cielo, y por debajo un bajo comercial, dan el máximo posible.
  4b. CONTADOR (proceso/contador.py, entrenado): una red pequeña lee las probabilidades y da cuántas filas de ventanas hay. Si está a
     una o menos de la rejilla, manda la rejilla; si no, el contador (CONTADOR_PLANTAS). En fotos reales, plantas a ±1: 0,58 -> 0,64.
  4c. UNA PLANTA ES UN NIVEL, no solo una fila de ventanas (_baja_y_cubierta): una planta más abajo de la última fila cuenta si el
     segmentador ve allí local, puerta o ventanas (la planta baja con escaparates); una más arriba de la primera, si ve huecos en dos sitios
     o más (buhardillas, mansarda). El paso se busca también alrededor de lo que separan las filas (PEINE_SIN_ESCALA), así que una
     escala mal dada no deja fuera el paso de verdad. En fotos reales: plantas exactas 0,294 -> 0,528, a ±1 0,638 -> 0,828.
  5. DICE QUE NO: sin huecos, con una sola fila, sin dos filas de FILA_HUECOS_MIN huecos, con filas que bajan o suben o que giran de
     arriba abajo (la cara no está enderezada; la pendiente de cada fila es la mediana entre pares de huecos) o con ventanas de menos de
     HUECO_PX_MIN px en la foto.
Lo que no hace: no endereza la foto (eso es proceso/detalles.py, enderezar); no mira fotos de lado ni en perspectiva.

En «leer» (A1), proponer_marcas() pasa lo leído a marcas (forjados y filas de huecos) para que el lector las confirme.
En «comprobar», proceso/comprobaciones.py (plantas_de_las_fotos) lo pasa por cada vista que declara "fachada" y lo compara con el volumen.
Uso (desde producto/): python -m proceso.algoritmo FOTO M_POR_PX [--json SALIDA]"""
import hashlib, json, math, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
MODELOS = os.path.join(AQUI, "..", "modelos")
CLASES = ["fondo", "fachada", "ventana", "puerta", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local"]
VENTANA, PUERTA, BALCON, FONDO = 2, 3, 6, 0
MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)

PX_POR_M_MIN = 8.0          # un metro de fachada tiene que medir al menos 8 px: una ventana de 1 m, 8 px (menos, el modelo no la ve)
HUECO_PX_MIN = 6.0          # alto mínimo de una ventana en la foto original
M_ENTRADA = 0.08            # metros por píxel de la primera pasada (una ventana de 1,5 m llega con unos 19 px)
VENTANA_ENTRADA = 18.0      # alto de ventana que se busca a la entrada del modelo
RANGO_ENTRADA = (10.0, 26.0)  # alto de ventana a la entrada que el modelo reconoce bien
AMPLIAR_MAX = 3.0           # nunca se amplía la foto más de esto
TESELA = 512                # lado de las teselas para caras grandes
INCLINACION_MAX = 3.0       # grados: filas más inclinadas = cara sin enderezar
GIRO_MAX = 6.0              # grados: si las filas giran más que esto de la de arriba a la de abajo, la cara está en perspectiva
VOLTEO = True               # la imagen se lee también en espejo y se promedia (CMP prueba: ventana +0,003; con escalas, más)
ESCALAS = (1.0,)            # escalas a las que se lee cada imagen (se promedian)
PARTIR = True               # separar manchas que juntan varios huecos (_partir)
JUNTAR = False              # juntar los trozos de un mismo hueco partido por un parteluz (_juntar_trozos): junta también ventanas
                            # gemelas separadas por una pilastra, que cuentan como dos (desarrollo: error al contar ventanas 0,20 -> 0,17)
UMBRAL_VENTANA = None       # si se da, también es ventana el píxel con al menos esta probabilidad de ventana (aunque gane otra clase)
PARTIR_VALLE = 0.35         # una columna (o fila) con menos de esta parte de la cobertura máxima de la mancha la parte
FILA_HUECOS_MIN = 3         # hacen falta dos filas con al menos estos huecos (con 2, un trozo sin huecos «aplica» más a menudo)
DISCREPA = 2                # en «rescate_y_discrepa», la cabeza manda donde las reglas leen solo si se separa de ellas en esto o más
PLANTAS_CABEZA = "rescate"   # «no», «si_aplica», «amplia» o «rescate» (solo cuando las reglas dicen que no por inclinación o pocas filas) (_con_la_cabeza): contar las plantas desde la imagen con la cabeza entrenada
INCLINACION_CORREGIBLE = 0.0  # grados: hasta aquí la inclinación de las filas se corrige antes de contar (0: no se corrige)
COLUMNAS_ALINEADAS = 4      # con dos filas de menos de FILA_HUECOS_MIN huecos, basta con estos huecos alineados en columnas (0: no)
INCLINACION_ROBUSTA = True  # la inclinación de cada fila por la mediana de pendientes, y el giro entre filas por su tendencia
REJILLA_PEINE = True       # el paso entre plantas se busca dentro de lo que mide una planta (_peine)
PLANTA_M = (2.4, 5.5)       # metros que puede medir una planta, de forjado a forjado
PEINE_TOL = 0.2             # una fila a más de esta parte del paso de la línea más cercana no es de esa rejilla
CONTADOR = True             # con contador registrado, él cuenta plantas y ventanas (proceso/contador.py)
CONTADOR_PLANTAS = "mezcla"  # plantas: «solo» el contador; «media» de la rejilla y el contador; «mezcla»: la rejilla si el contador está a una o menos
CONTADOR_VENTANAS = False   # las ventanas, de los picos de la densidad del contador (con fotos reales cuenta peor que las manchas: error 0,21 -> 0,27)
FILAS_FUERA = False         # las filas de huecos que no caen en la rejilla, lejos de ella, cuentan como plantas (desarrollo: 0,55 -> 0,525; no se usa)
PEINE_SIN_ESCALA = True     # el peine busca también alrededor del paso entre filas: no depende de que la escala dada sea buena
PLANTAS_SIN_VENTANAS = True # cuenta la planta baja (locales, puertas) y la de cubierta (buhardillas) aunque no sean una fila de ventanas
CONTAR_BAJA = True          # la planta baja (en _baja_y_cubierta)
CONTAR_CUBIERTA = True      # la de cubierta (en _baja_y_cubierta)
BAJA_MIN = 0.15             # parte de la banda de la planta baja que tiene que ser local, puerta o ventana
CAMPOS = ("aplica", "por_que_no", "plantas", "paso", "forjados_px", "filas", "huecos", "modelo_sha256")

_CACHE = {}


# ---------------------------------------------------------------------------------------------------------------------------------
# El modelo registrado
# ---------------------------------------------------------------------------------------------------------------------------------
def registro():
    """modelos/registro.json: el modelo vigente (nombre, versión, archivo, huella, datos de entrenamiento)."""
    return json.load(open(os.path.join(MODELOS, "registro.json"), encoding="utf-8"))


def huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def modelo():
    """El modelo vigente, cargado una vez y comprobada su huella. Devuelve (modelo, sha256)."""
    if "modelo" not in _CACHE:
        import torch
        from transformers import SegformerForSemanticSegmentation
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        R = registro(); archivo = os.path.join(MODELOS, R["archivo"])
        sha = huella(archivo)
        if sha != R["sha256"]: raise RuntimeError(f"el archivo del modelo ({R['archivo']}) no tiene la huella del registro")
        from transformers.utils import logging as _log
        antes = _log.get_verbosity(); _log.set_verbosity_error()                     # los pesos «contador.*» del mismo archivo no son del segmentador
        try: _CACHE["modelo"] = (SegformerForSemanticSegmentation.from_pretrained(os.path.dirname(archivo)).float().eval(), sha)   # float16 guardado, float32 al calcular
        finally: _log.set_verbosity(antes)
    return _CACHE["modelo"]


def probabilidades(img):
    """Probabilidades de cada clase (12, alto, ancho) para una imagen RGB uint8, tal cual llega (sin reescalar). Si es grande, en teselas
    de TESELA px solapadas a la mitad, promediadas."""
    import torch
    m, _ = modelo(); H, W = img.shape[:2]

    def una(x):
        """La media de las probabilidades con la imagen tal cual y en espejo (si VOLTEO), a cada escala de ESCALAS."""
        t = torch.from_numpy(((x.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1).copy())[None]; P = 0; n = 0
        for s in ESCALAS:
            ts = t if s == 1 else torch.nn.functional.interpolate(t, scale_factor=s, mode="bilinear", align_corners=False)
            for v in ((False, True) if VOLTEO else (False,)):
                with torch.no_grad(): lg = m(pixel_values=ts.flip(3) if v else ts).logits
                if v: lg = lg.flip(3)
                P = P + torch.nn.functional.interpolate(lg, size=x.shape[:2], mode="bilinear", align_corners=False).softmax(1)[0]; n += 1
        return (P / n).numpy()
    if max(H, W) <= 1.5 * TESELA: return una(img)
    paso = TESELA // 2; P = np.zeros((len(CLASES), H, W), np.float32); n = np.zeros((H, W), np.float32)
    ys = sorted(set(list(range(0, max(H - TESELA, 0) + 1, paso)) + [max(H - TESELA, 0)]))
    xs = sorted(set(list(range(0, max(W - TESELA, 0) + 1, paso)) + [max(W - TESELA, 0)]))
    for y0 in ys:
        for x0 in xs:
            t = img[y0:y0 + TESELA, x0:x0 + TESELA]; P[:, y0:y0 + t.shape[0], x0:x0 + t.shape[1]] += una(t); n[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] += 1
    return P / np.maximum(n, 1)


def _reescala(img, s):
    import cv2
    H, W = img.shape[:2]; w, h = max(32, int(round(W * s))), max(32, int(round(H * s)))
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR), (w / W, h / H)


# ---------------------------------------------------------------------------------------------------------------------------------
# De la máscara a los huecos
# ---------------------------------------------------------------------------------------------------------------------------------
def huecos_de(P, escala, area_min=12):
    """Los huecos que ve el modelo: cada mancha de ventana, puerta o balcón. Devuelve [{clase, confianza, caja_px}] con la caja en
    píxeles de la foto original (escala = (sx, sy) de la original a la entrada)."""
    from scipy import ndimage as ndi
    M = P.argmax(0); conf = P.max(0); sx, sy = escala; out = []
    for c in (VENTANA, PUERTA, BALCON):
        mascara = (M == c) | ((P[VENTANA] >= UMBRAL_VENTANA) & (M != PUERTA) & (M != BALCON)) if c == VENTANA and UMBRAL_VENTANA else M == c
        L, n = ndi.label(mascara)
        for i, s in enumerate(ndi.find_objects(L), 1):
            if s is None: continue
            dentro = L[s] == i; a = int(dentro.sum())
            if a < area_min: continue
            for (y0, y1, x0, x1), d in (_partir(dentro, s[0].start, s[1].start) if PARTIR else [((s[0].start, s[0].stop, s[1].start, s[1].stop), dentro)]):
                if d.sum() < area_min: continue
                out.append(dict(clase=CLASES[c], confianza=round(float(conf[y0:y1, x0:x1][d].mean()), 3),
                                caja_px=[round(x0 / sx, 1), round(y0 / sy, 1), round(x1 / sx, 1), round(y1 / sy, 1)]))
    return out


def _tramos(cob, umbral, minimo=2):
    """Tramos seguidos donde la cobertura pasa del umbral (al menos «minimo» px)."""
    on = np.r_[False, cob >= umbral, False]; d = np.diff(on.astype(int)); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
    return [(i, j) for i, j in zip(a, b) if j - i >= minimo]


def _partir(dentro, y0, x0):
    """Separa una mancha que junta varios huecos (el modelo a veces los une por el alféizar o por una sombra): por columnas, donde la
    cobertura de la mancha cae por debajo de PARTIR_VALLE de su máximo (los trozos de un mismo hueco, partidos por un parteluz, los
    vuelve a juntar _juntar_trozos); y por filas solo si la mancha es mucho más alta que ancha (dos huecos de plantas seguidas).
    Devuelve [((y0, y1, x0, x1), máscara del trozo)]."""
    out = []
    H, W = dentro.shape
    cols = _tramos(dentro.mean(0), PARTIR_VALLE * dentro.mean(0).max()) if W > 1.3 * H else [(0, W)]
    for a, b in cols or [(0, W)]:
        d = dentro[:, a:b]; filas_d = np.nonzero(d.any(1))[0]
        if not len(filas_d): continue
        d = d[filas_d[0]:filas_d[-1] + 1]; ya = filas_d[0]; h, w = d.shape
        filas = _tramos(d.mean(1), PARTIR_VALLE * d.mean(1).max(), 3) if h > 2.6 * w else [(0, h)]
        for p, q in filas or [(0, h)]:
            e = d[p:q]; cs = np.nonzero(e.any(0))[0]
            if not len(cs): continue
            e = e[:, cs[0]:cs[-1] + 1]
            out.append(((y0 + ya + p, y0 + ya + q, x0 + a + cs[0], x0 + a + cs[-1] + 1), e))
    return out


def _juntar_trozos(H):
    """Junta los trozos de un mismo hueco: cajas de la misma clase que se solapan en alto casi del todo y entre las que queda un hueco
    menor que una cuarta parte de su ancho (un parteluz)."""
    H = sorted(H, key=lambda h: (h["clase"], h["caja_px"][0])); out = []
    for h in H:
        x0, y0, x1, y1 = h["caja_px"]
        for o in out:
            a0, b0, a1, b1 = o["caja_px"]
            if o["clase"] != h["clase"]: continue
            solape_v = min(y1, b1) - max(y0, b0); alto = min(y1 - y0, b1 - b0)
            hueco = max(x0, a0) - min(x1, a1); ancho = min(x1 - x0, a1 - a0)
            if alto > 0 and solape_v >= 0.8 * alto and hueco <= 0.25 * ancho:
                o["caja_px"] = [min(x0, a0), min(y0, b0), max(x1, a1), max(y1, b1)]; o["confianza"] = round((o["confianza"] + h["confianza"]) / 2, 3); break
        else: out.append(dict(h, caja_px=list(h["caja_px"])))
    return out


def _centro(h): x0, y0, x1, y1 = h["caja_px"]; return (x0 + x1) / 2, (y0 + y1) / 2


def paso_fino(img, filas, paso0, correlacion_min=0.6, margen=0.15):
    """El paso entre plantas afinado con la propia foto (no con la máscara del modelo, que a la entrada tiene pocos píxeles por hueco):
    el perfil vertical de la foto en las columnas de los huecos se compara consigo mismo desplazado; el desplazamiento que mejor lo
    repite, cerca de paso0, es el paso. Una fachada con plantas iguales se repite cada planta. Devuelve (paso, correlación) o
    (None, correlación) si no se repite bastante (menos de correlacion_min) o el mejor desplazamiento está en el borde del margen."""
    g = img.astype(np.float32).mean(2) if img.ndim == 3 else img.astype(np.float32)
    xs = sorted({int(x) for f in filas for h in f for x in range(int(h["caja_px"][0]), int(math.ceil(h["caja_px"][2])))})
    xs = [x for x in xs if 0 <= x < g.shape[1]]
    yc = [np.mean([_centro(h)[1] for h in f]) for f in filas]
    a, b = int(max(0, yc[0] - 0.5 * paso0)), int(min(g.shape[0], yc[-1] + 0.5 * paso0))
    if not xs or b - a < 2 * paso0: return None, 0.0
    perfil = g[a:b][:, xs].mean(1); perfil = perfil - perfil.mean()
    def ncc(p):                                                                          # correlación del perfil con él mismo movido p px
        y = np.arange(0, len(perfil) - p, 0.5); u = np.interp(y, np.arange(len(perfil)), perfil); v = np.interp(y + p, np.arange(len(perfil)), perfil)
        u, v = u - u.mean(), v - v.mean(); d = math.sqrt(float((u * u).sum() * (v * v).sum())); return float((u * v).sum() / d) if d > 0 else 0.0
    ps = np.arange((1 - margen) * paso0, (1 + margen) * paso0, 0.25); c = np.array([ncc(p) for p in ps]); i = int(np.argmax(c))
    if c[i] < correlacion_min or i in (0, len(ps) - 1): return None, float(c[i])
    den = c[i - 1] - 2 * c[i] + c[i + 1]; d = 0.5 * (c[i - 1] - c[i + 1]) / den if den < 0 else 0.0  # vértice de la parábola
    return float(ps[i] + d * 0.25), float(c[i])


def _peine(yc, pesos, m_por_px):
    """La rejilla de plantas que mejor explica las filas de huecos, buscando el paso dentro de lo que mide una planta de verdad
    (PLANTA_M, en metros; la escala la da m_por_px). Cada paso candidato se puntúa con las filas que caen cerca de una línea de la rejilla
    (pesadas por sus huecos); entre pasos casi igual de buenos gana el mayor (si no, la mitad del paso también explica todas las filas).
    Las filas lejos de toda línea (barandillas, una escalera a media planta) quedan fuera. Devuelve (k de cada fila, dentro) o (None, None)."""
    if len(yc) < 2 or not m_por_px: return None, None
    pmin, pmax = PLANTA_M[0] / m_por_px, PLANTA_M[1] / m_por_px
    if PEINE_SIN_ESCALA:                                                              # si la escala dada deja fuera el paso de las filas,
        d = np.diff(np.sort(yc)); d = d[d > 0]                                        # se busca también alrededor de lo que separa las filas
        if len(d): dm = float(np.median(d)); pmin, pmax = min(pmin, 0.7 * dm), max(pmax, 1.5 * dm)
    if pmax <= pmin: return None, None
    ps = np.exp(np.arange(math.log(pmin), math.log(pmax), 0.005)); mejor = []
    for p in ps:
        fase = np.angle(np.sum(pesos * np.exp(2j * math.pi * yc / p)))                   # media circular de las filas módulo el paso
        a = fase / (2 * math.pi) * p; r = (yc - a) / p; r = np.abs(r - np.round(r))
        mejor.append((float(np.sum(pesos * np.clip(1 - (r / PEINE_TOL) ** 2, 0, None))), p, a))
    top = max(s for s, _, _ in mejor)
    s, p, a = max((x for x in mejor if x[0] >= 0.97 * top), key=lambda x: x[1])
    k = np.round((yc - a) / p).astype(int); r = np.abs((yc - a) / p - k); dentro = r <= PEINE_TOL
    return k - k.min(), dentro


def _alineados(filas, w_med):
    """Cuántos huecos tienen otro en OTRA fila justo encima o debajo (centros a menos de media ventana en horizontal): una rejilla de
    fachada se alinea en columnas; unas manchas sueltas, no."""
    c = [(_centro(h)[0], k) for k, f in enumerate(filas) for h in f]
    return sum(any(k2 != k and abs(x2 - x) < 0.5 * w_med for x2, k2 in c) for x, k in c)


def _quitar_inclinacion(V, h_med, w_med):
    """Si la cara está algo inclinada o fuga en horizontal (una fachada vista un poco de lado, con las verticales ya derechas), los centros
    de los huecos se llevan a filas horizontales: la pendiente de cada fila, sacada de huecos vecinos casi a la misma altura, varía
    linealmente con la altura (mediana de pares, robusta); cada caja se sube o baja lo que su fila cae en ese punto. Hasta
    INCLINACION_CORREGIBLE grados; más, se deja como está (y la comprobación de enderezada dirá que no)."""
    c = np.array([_centro(h) for h in V]); n = len(c)
    if n < 4: return V
    i, j = np.triu_indices(n, 1); dx = c[j, 0] - c[i, 0]; dy = c[j, 1] - c[i, 1]
    ok = (np.abs(dx) > 0.6 * w_med) & (np.abs(dy) < 0.5 * h_med) & (np.abs(dx) < 4 * w_med)
    if ok.sum() < 3: return V
    pend = dy[ok] / dx[ok]; ym = (c[i, 1] + c[j, 1])[ok] / 2
    s0 = float(np.median(pend)); s1 = 0.0
    if ok.sum() >= 6 and np.ptp(ym) > 2 * h_med:                                       # la pendiente cambia con la altura (fuga horizontal)
        a, b = np.triu_indices(len(pend), 1); dyy = ym[b] - ym[a]; k = np.abs(dyy) > h_med
        if k.any(): s1 = float(np.median((pend[b] - pend[a])[k] / dyy[k]))
    y0 = float(np.median(c[:, 1])); xc = float(np.median(c[:, 0]))
    if max(abs(s0), abs(s0 + s1 * (c[:, 1].min() - y0)), abs(s0 + s1 * (c[:, 1].max() - y0))) > math.tan(math.radians(INCLINACION_CORREGIBLE)): return V
    out = []
    for h, (x, y) in zip(V, c):
        d = (s0 + s1 * (y - y0)) * (x - xc); x0_, y0_, x1_, y1_ = h["caja_px"]
        out.append(dict(h, caja_px=[x0_, y0_ - d, x1_, y1_ - d]))
    return out


def contar(huecos, m_por_px, alto_cara=None, img=None):
    """De los huecos (en px de la foto original) a las filas, las plantas y el paso. Es la parte que no depende del modelo: se puede
    pasar con huecos de cualquier lector. Con la foto (img), el paso se afina sobre ella (paso_fino). Devuelve el mismo diccionario
    que leer_fachada (sin la huella)."""
    R = dict(aplica=False, por_que_no=None, plantas=None, paso=None, forjados_px=None, filas=[], huecos=huecos, regular=None)
    V = [h for h in huecos if h["clase"] in ("ventana", "balcón")]
    if len(V) < 3: R["por_que_no"] = f"no se ven huecos en la fachada ({len(V)} manchas de ventana)"; return R
    altos = np.array([h["caja_px"][3] - h["caja_px"][1] for h in V]); anchos = np.array([h["caja_px"][2] - h["caja_px"][0] for h in V])
    h_med, w_med = float(np.median(altos)), float(np.median(anchos))
    if h_med < HUECO_PX_MIN:
        R["por_que_no"] = f"las ventanas miden {h_med:.0f} px de alto en la foto; hacen falta al menos {HUECO_PX_MIN:.0f}"; return R
    if INCLINACION_CORREGIBLE: V = _quitar_inclinacion(V, h_med, w_med)
    # filas: por la altura del centro (un salto de más de 0,6 alturas de ventana empieza una fila nueva)
    V = sorted(V, key=lambda h: _centro(h)[1]); filas = []
    for h in V:
        if filas and _centro(h)[1] - np.mean([_centro(k)[1] for k in filas[-1]]) < 0.6 * h_med: filas[-1].append(h)
        else: filas.append([h])
    cuentas = np.array([len(f) for f in filas]); minimo = max(2, int(math.ceil(0.4 * np.median(cuentas)))) if np.median(cuentas) >= 2 else 1
    filas = [f for f in filas if len(f) >= minimo]
    if len(filas) < 2:
        R["por_que_no"] = "solo se ve una fila de huecos: no hay paso entre plantas que medir"; return R
    if sum(len(f) >= FILA_HUECOS_MIN for f in filas) < 2 and not (COLUMNAS_ALINEADAS and _alineados(filas, w_med) >= COLUMNAS_ALINEADAS):
        R["por_que_no"] = f"no hay dos filas con {FILA_HUECOS_MIN} huecos o más: no se ve una rejilla de plantas"; return R
    # ¿enderezada? cada fila con tres huecos o más tiene que ser horizontal
    ang, y_ang = [], []
    for f in filas:
        if len(f) < 3: continue
        c = np.array([_centro(h) for h in f])
        if INCLINACION_ROBUSTA:                                                  # mediana de las pendientes entre pares (un hueco mal leído no la tuerce)
            i, j = np.triu_indices(len(c), 1); dx = c[j, 0] - c[i, 0]; ok = np.abs(dx) > 1e-6
            ang.append(math.degrees(math.atan(float(np.median((c[j, 1] - c[i, 1])[ok] / dx[ok]))))); y_ang.append(float(c[:, 1].mean()))
        else: ang.append(math.degrees(math.atan(np.polyfit(c[:, 0], c[:, 1], 1)[0])))
    if INCLINACION_ROBUSTA and len(ang) >= 3:                                     # una cara sin enderezar: las filas giran de arriba abajo
        a_, y_ = np.array(ang), np.array(y_ang); i, j = np.triu_indices(len(a_), 1); dy = y_[j] - y_[i]; ok = np.abs(dy) > 1e-6
        giro = abs(float(np.median((a_[j] - a_[i])[ok] / dy[ok]))) * float(np.ptp(y_)) if ok.any() else 0.0
    else: giro = float(np.ptp(ang)) if len(ang) >= 2 else 0.0
    if ang and (np.median(np.abs(ang)) > INCLINACION_MAX or giro > GIRO_MAX):
        R["por_que_no"] = (f"la cara no está enderezada: las filas de huecos se inclinan entre {min(ang):.1f}° y {max(ang):.1f}° "
                           f"(se admiten {INCLINACION_MAX:.0f}°)"); return R
    # la rejilla: y = a + paso·k, por mínimos cuadrados con el centro de cada hueco
    yc = np.array([np.mean([_centro(h)[1] for h in f]) for f in filas]); d = np.diff(yc)
    fuera = []
    if REJILLA_PEINE:
        k_fila, dentro = _peine(yc, np.array([len(f) for f in filas], float), m_por_px)
        if k_fila is not None and len(set(k_fila[dentro].tolist())) >= 2:
            fuera = [(float(y), len(f)) for f, y, ok in zip(filas, yc, dentro) if not ok]
            filas = [f for f, ok in zip(filas, dentro) if ok]; yc = yc[dentro]; k_fila = k_fila[dentro]; k_fila = k_fila - k_fila[0]
            p0 = None
        else: k_fila = None
    else: k_fila = None
    if k_fila is None:
        p0 = float(np.median(d)); k_fila = np.r_[0, np.cumsum(np.maximum(1, np.round(d / p0)))].astype(int)
    ys = np.concatenate([[_centro(h)[1] for h in f] for f in filas]); ks = np.concatenate([[k] * len(f) for k, f in zip(k_fila, filas)])
    paso, a = np.polyfit(ks, ys, 1); paso = float(paso); a = float(a); de, corr = "huecos del modelo", None
    if img is not None:
        pf, corr = paso_fino(img, filas, paso)
        if pf is not None and abs(pf / paso - 1) < 0.05:
            paso, de = pf, "la foto, fila contra fila"; a = float(np.mean(ys - paso * ks))
    resto = yc - (a + paso * k_fila); R["regular"] = bool(np.max(np.abs(resto)) <= 0.15 * paso)
    n = int(k_fila[-1]) + 1; vistas = len(filas)
    if FILAS_FUERA and REJILLA_PEINE and p0 is None and fuera:
        # una fila de huecos que no cae en la rejilla (entreplanta, buhardillas, una planta más baja) es otra planta si tiene huecos
        # bastantes y queda lejos de las filas de la rejilla; si no, era una barandilla o un trozo de la misma planta
        otras = [y for y, k in fuera if k >= FILA_HUECOS_MIN and min(abs(y - z) for z in yc) >= 0.45 * paso]
        otras = [y for i, y in enumerate(sorted(otras)) if i == 0 or y - sorted(otras)[i - 1] >= 0.45 * paso]
        n += len(otras); vistas += len(otras)
    forjados = [a + paso * (k - 0.5) for k in range(n + 1)]                          # a media altura entre filas (arriba → abajo)
    extra = 0
    if alto_cara is not None:                                                         # plantas sin huecos que caben en la fachada que queda
        arriba, abajo = alto_cara
        extra = int(max(0.0, (forjados[0] - arriba) / paso + 0.05)) + (int(max(0.0, (abajo - forjados[-1]) / paso + 0.05)) if abajo is not None else 0)
    R["plantas"] = dict(n=n, min=vistas, max=n + extra)
    R["paso"] = dict(px=round(paso, 2), m=round(paso * m_por_px, 3), de=de, correlacion=None if corr is None else round(corr, 3))
    R["forjados_px"] = [round(float(y), 1) for y in forjados]
    out = []
    for k, f in zip(k_fila, filas):
        xs = sorted(_centro(h)[0] for h in f)
        ritmo = float(np.median(np.diff(xs))) if len(xs) > 1 else None
        ancho = float(np.median([h["caja_px"][2] - h["caja_px"][0] for h in f])); alto = float(np.median([h["caja_px"][3] - h["caja_px"][1] for h in f]))
        out.append(dict(planta_desde_arriba=int(k), y_px=round(float(np.mean([_centro(h)[1] for h in f])), 1), huecos_vistos=len(f),
                        ritmo_px=None if ritmo is None else round(ritmo, 1), ancho_px=round(ancho, 1), alto_px=round(alto, 1),
                        ritmo_m=None if ritmo is None else round(ritmo * m_por_px, 2), ancho_m=round(ancho * m_por_px, 2), alto_m=round(alto * m_por_px, 2)))
    R["filas"] = out; R["aplica"] = True
    return R


def _alto_de_la_cara(P, escala, huecos):
    """Hasta dónde puede haber plantas sin huecos por encima y por debajo de las filas (y en px de la original), en las columnas donde
    hay huecos. Arriba: hasta donde acaba lo que no es fondo (el cielo). Abajo: solo hasta donde el modelo ve un bajo comercial
    («local»); la acera y el zócalo los toma por fachada, así que sin local no se cuenta nada por debajo. (arriba, abajo o None)."""
    M = P.argmax(0); sx, sy = escala
    xs = [h["caja_px"][0] for h in huecos] + [h["caja_px"][2] for h in huecos]
    x0, x1 = int(min(xs) * sx), int(math.ceil(max(xs) * sx))
    filas = np.nonzero((M[:, x0:x1] != FONDO).mean(1) > 0.5)[0]
    local = np.nonzero((M[:, x0:x1] == CLASES.index("local")).mean(1) > 0.2)[0]
    if not len(filas): return None
    return float(filas[0] / sy), (float((local[-1] + 1) / sy) if len(local) else None)


# ---------------------------------------------------------------------------------------------------------------------------------
# La entrada única
# ---------------------------------------------------------------------------------------------------------------------------------
def mapa(img, m_por_px):
    """Las probabilidades del modelo a la escala de entrada (pasos 2 y 3): la cara reescalada para que un píxel mida M_ENTRADA metros y,
    tras una primera pasada, para que la ventana mediana llegue con VENTANA_ENTRADA px. Devuelve (P (12, alto, ancho), escala (sx, sy)
    de la foto a la entrada, huecos en px de la foto)."""
    s = min(AMPLIAR_MAX, m_por_px / M_ENTRADA)
    for vuelta in range(2):
        E, escala = _reescala(img, s); P = probabilidades(E); H = huecos_de(P, escala); H = _juntar_trozos(H) if JUNTAR else H
        V = [h for h in H if h["clase"] == "ventana"]
        if vuelta or len(V) < 3: break
        h_in = float(np.median([h["caja_px"][3] - h["caja_px"][1] for h in V])) * escala[1]
        if RANGO_ENTRADA[0] <= h_in <= RANGO_ENTRADA[1]: break
        s2 = min(AMPLIAR_MAX, s * VENTANA_ENTRADA / h_in)
        if abs(s2 - s) < 0.05 * s: break
        s = s2
    return P, escala, H


def leer_fachada(imagen, m_por_px):
    """Lo que el modelo registrado ve en la cara enderezada de una fachada. imagen: ruta o RGB uint8 (alto, ancho, 3). m_por_px: metros
    que mide un píxel de esa cara. Devuelve {aplica, por_que_no, plantas {n, min, max}, paso {px, m}, forjados_px, filas, huecos,
    modelo_sha256, entrada {escala, ventana_px}}; si no aplica, plantas, paso y forjados son None."""
    if isinstance(imagen, (str, os.PathLike)):
        import cv2
        I = cv2.imread(str(imagen), cv2.IMREAD_COLOR)
        if I is None: raise FileNotFoundError(f"no se puede leer la imagen {imagen}")
        imagen = cv2.cvtColor(I, cv2.COLOR_BGR2RGB)
    img = np.ascontiguousarray(np.asarray(imagen)[..., :3]).astype(np.uint8)
    _, sha = modelo()
    vacio = dict(aplica=False, por_que_no=None, plantas=None, paso=None, forjados_px=None, filas=[], huecos=[], modelo_sha256=sha, entrada=None)
    if not m_por_px or m_por_px <= 0:
        return dict(vacio, por_que_no="falta la escala de la cara (metros por píxel)")
    if 1.0 / m_por_px < PX_POR_M_MIN:
        return dict(vacio, por_que_no=f"la foto no tiene detalle: un metro de fachada mide {1.0 / m_por_px:.1f} px y hacen falta al menos "
                                      f"{PX_POR_M_MIN:.0f} para ver una ventana (ampliarla no lo da)")
    P, escala, H = mapa(img, m_por_px)
    V = [h for h in H if h["clase"] in ("ventana", "balcón")]
    R = contar(H, m_por_px, _alto_de_la_cara(P, escala, V) if V else None, img=img)
    R["modelo_sha256"] = sha
    R["entrada"] = dict(escala=round(float(escala[0]), 4), ventana_px=round(float(np.median([(h["caja_px"][3] - h["caja_px"][1]) * escala[1] for h in V])), 1) if V else None)
    if not R["aplica"]: R.update(plantas=None, paso=None, forjados_px=None)
    elif CONTADOR: _con_el_contador(R, P, escala)
    if R["aplica"] and PLANTAS_SIN_VENTANAS: _baja_y_cubierta(R, P, escala)
    if PLANTAS_CABEZA != "no": _con_la_cabeza(R, img, m_por_px)
    return R


def _con_la_cabeza(R, img, m_por_px):
    """Contar desde la imagen (proceso/contador.py, plantas_imagen): la cabeza entrenada da las plantas de la foto entera. «si_aplica»:
    cuando las reglas leen la fachada, el número es el de la cabeza. «amplia»: también cuando las reglas solo dicen que no porque las
    filas se inclinan o porque hay pocas filas o pocos huecos por fila (no cuando no hay huecos o falta detalle); entonces el paso es el
    alto de la foto entre las plantas."""
    from proceso import contador as C
    motivo = R["por_que_no"] or ""
    amplia = PLANTAS_CABEZA in ("amplia", "rescate", "rescate_y_discrepa") and not R["aplica"] and (motivo.startswith("la cara no está enderezada") or motivo.startswith("no hay dos filas")
                                                                    or motivo.startswith("solo se ve una fila"))
    if not ((R["aplica"] and PLANTAS_CABEZA not in ("rescate",)) or amplia): return
    m, _ = modelo(); r = C.plantas_imagen(m.segformer, img, MEAN, STD)
    if r is None: return
    n, v = r
    if n < 1 or (amplia and n < 2): return                                       # la cabeza no ve fachada que contar: se queda el «no aplica»
    if R["aplica"] and PLANTAS_CABEZA == "rescate_y_discrepa" and abs(n - R["plantas"]["n"]) < DISCREPA: return   # cerca: mandan las reglas
    if R["aplica"]:
        R["plantas"] = dict(R["plantas"], n=n, min=min(n, R["plantas"]["min"]), max=max(n, R["plantas"]["max"]), de="cabeza (contar desde la imagen)", rejilla=R["plantas"]["n"])
    else:
        paso = img.shape[0] / n
        R.update(aplica=True, por_que_no=None, plantas=dict(n=n, min=n, max=n, de="cabeza (contar desde la imagen)", reglas=motivo),
                 paso=dict(px=round(paso, 2), m=round(paso * m_por_px, 3), de="alto de la foto entre las plantas de la cabeza", correlacion=None),
                 forjados_px=[round(paso * k, 1) for k in range(n + 1)])


def _baja_y_cubierta(R, P, escala):
    """Una planta es un nivel del edificio, no solo una fila de ventanas. Con la rejilla ya puesta (paso y filas), se mira una planta más
    abajo de la última fila y otra más arriba de la primera, en las columnas de los huecos:
      - abajo, la PLANTA BAJA: cuenta si en esa banda hay local, puerta, escaparate o ventanas (al menos BAJA_MIN de la banda);
      - arriba, la CUBIERTA: cuenta si en esa banda el segmentador ve huecos (ventana, persiana o balcón: buhardillas, mansarda) en dos
        sitios separados o más.
    Si cuentan, se suman a las plantas (y la cuenta dice de dónde sale)."""
    from scipy import ndimage as ndi
    M = P.argmax(0); sx, sy = escala; Hh, Ww = M.shape; paso = R["paso"]["px"] * sy
    if not R["filas"] or paso <= 0: return
    ys = [f["y_px"] * sy for f in R["filas"]]
    xs = [h["caja_px"][0] * sx for h in R["huecos"]] + [h["caja_px"][2] * sx for h in R["huecos"]]
    x0, x1 = max(0, int(min(xs))), min(Ww, int(math.ceil(max(xs))))
    if x1 - x0 < 4: return
    def banda(yc):
        a, b = int(yc - 0.35 * paso), int(yc + 0.35 * paso)
        if a < 0 or b > Hh: return None
        return M[a:b, x0:x1]
    extra = dict(baja=0, cubierta=0)
    B = banda(max(ys) + paso) if CONTAR_BAJA else None
    if B is not None and np.isin(B, [CLASES.index("local"), PUERTA, VENTANA]).mean() >= BAJA_MIN: extra["baja"] = 1
    T = banda(min(ys) - paso) if CONTAR_CUBIERTA else None
    if T is not None:
        hueco = np.isin(T, [VENTANA, CLASES.index("persiana"), BALCON]); L, n = ndi.label(hueco)
        if n:
            areas = ndi.sum(hueco, L, range(1, n + 1)); n = int((areas >= max(6, 0.15 * paso * paso * 0.1)).sum())
        if n >= 2: extra["cubierta"] = 1
    k = extra["baja"] + extra["cubierta"]
    if k:
        R["plantas"] = dict(R["plantas"], n=R["plantas"]["n"] + k, max=max(R["plantas"]["max"], R["plantas"]["n"] + k), sin_ventanas=extra)


def _con_el_contador(R, P, escala):
    """Si hay contador registrado (proceso/contador.py), él da el número de plantas con huecos y el de ventanas: las ventanas pasan a ser
    los picos de su densidad (tantos como su suma), con la caja de la ventana mediana. Las reglas siguen decidiendo si aplica, y la
    rejilla (paso, forjados) sigue saliendo de las filas."""
    from proceso import contador as C
    if C.cargar() is None: return
    c = C.contar_mapa(P); sx, sy = escala
    n = max(2, int(round(c["filas"]))); n_rejilla = R["plantas"]["n"]
    if CONTADOR_PLANTAS == "media": n, de = max(2, int(round((n_rejilla + c["filas"]) / 2))), "media de la rejilla y el contador"
    elif CONTADOR_PLANTAS == "mezcla" and abs(n_rejilla - n) <= 1: n, de = n_rejilla, "rejilla (el contador está a una o menos)"
    else: de = "contador"
    R["plantas"] = dict(n=n, min=min(n, R["plantas"]["min"]), max=max(n, R["plantas"]["max"]), de=de, contador=round(c["filas"], 2), rejilla=n_rejilla)
    if not CONTADOR_VENTANAS: return
    V = [h for h in R["huecos"] if h["clase"] == "ventana"]
    k = int(round(c["ventanas"]))
    if not V or k <= 0: return
    w = float(np.median([h["caja_px"][2] - h["caja_px"][0] for h in V])); h_ = float(np.median([h["caja_px"][3] - h["caja_px"][1] for h in V]))
    nuevos = [dict(clase="ventana", confianza=round(float(P[VENTANA, y, x]), 3), caja_px=[round(x / sx - w / 2, 1), round(y / sy - h_ / 2, 1),
              round(x / sx + w / 2, 1), round(y / sy + h_ / 2, 1)], de="contador") for y, x in C.picos_2d(c["densidad"], k)]
    R["huecos"] = [h for h in R["huecos"] if h["clase"] != "ventana"] + nuevos
    R["ventanas"] = dict(n=len(nuevos), suma=round(c["ventanas"], 2), de="contador")


def proponer_marcas(R, m_por_px=None):
    """Lo leído, como marcas para que el lector las confirme (etapa «leer» de A1): una línea por forjado y una caja por hueco, en px
    de la cara. Las marcas van «propuestas»: no cuentan hasta que el lector las da por buenas."""
    if not R.get("aplica"): return dict(propuestas=[], por_que_no=R.get("por_que_no"), modelo_sha256=R.get("modelo_sha256"))
    M = [dict(tipo="forjado", y_px=y, estado="propuesta") for y in R["forjados_px"]]
    M += [dict(tipo="fila_de_huecos", y_px=f["y_px"], huecos=f["huecos_vistos"], ritmo_px=f["ritmo_px"], estado="propuesta") for f in R["filas"]]
    M += [dict(tipo="hueco", clase=h["clase"], caja_px=h["caja_px"], confianza=h["confianza"], estado="propuesta") for h in R["huecos"]]
    return dict(propuestas=M, plantas=R["plantas"], paso=R["paso"], modelo_sha256=R["modelo_sha256"], de="proceso/algoritmo.py")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    R = leer_fachada(a[0], float(a[1])); s = json.dumps(R, ensure_ascii=False, indent=1)
    if "--json" in a: open(a[a.index("--json") + 1], "w", encoding="utf-8").write(s)
    if R["aplica"]: print(f"{R['plantas']['n']} plantas (entre {R['plantas']['min']} y {R['plantas']['max']}), paso {R['paso']['px']} px = {R['paso']['m']} m, {len(R['huecos'])} huecos")
    else: print(f"no aplica: {R['por_que_no']}")
