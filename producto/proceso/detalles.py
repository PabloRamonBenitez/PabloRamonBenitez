"""Más detalle: huecos, ventanas y puertas sobre un alzado ya puesto (el paso 4 de «de lo grande a lo pequeño»). Sirve para cualquier edificio.

Cuando una pieza ya tiene su volumen, su alzado tiene escala: cada píxel de la foto de esa vista sabe dónde cae en metros (o al revés,
si la vista está abatida). Entonces:
  1. se ENDEREZA la foto a ese alzado: una imagen nueva en la que cada píxel mide lo mismo (por defecto 5 cm) y las verticales son
     verticales, lo que pide el medidor entrenado (se entrenó con fachadas puestas de frente);
  2. el MEDIDOR DE FACHADAS (medir_fachada.py, entrenado con fachadas) marca ventanas, puertas y balcones; si no puede usarse (un dibujo
     de líneas, o sin el modelo), un lector de rectángulos busca los huecos cerrados por líneas;
  3. cada hueco pasa a METROS en los ejes de la vista y se queda solo lo que cae dentro del contorno de la pieza;
  4. se ESCRIBE en las tres vistas: cada hueco como trazo (se dibuja en el alzado) y, si se pide, como pieza «hueco» de poca profundidad
     (se resta del volumen), con la profundidad marcada como supuesta. Las plantas y el ritmo quedan como datos para comprobar.

Lo que no hace: no se inventa huecos que no ve; lo que tapa un árbol o un vuelo no sale. La profundidad de un hueco no se ve en un alzado:
es un supuesto hasta que una foto que mire a lo largo de la fachada la mida.
Uso (desde producto/): python -m proceso.detalles DOC.json VISTA FOTO [--pieza ID] [--restar] [--profundidad 0.15]"""
import json, math, os, sys
import numpy as np

PASO = 0.05                                        # metros por píxel del alzado enderezado


def enderezar(doc, vista, imagen, caja=None, paso=PASO):
    """La foto de una vista llevada a su alzado en metros. caja: (u0, v0, u1, v1) en metros; por defecto, todos los trazos de la vista.
    Devuelve (imagen enderezada RGB, función metros→píxel del alzado, función píxel del alzado→metros)."""
    import cv2
    from .tres_vistas import a_pixeles, a_metros, _tipo
    v = doc["vistas"][vista]; tipo = _tipo(doc, vista)
    if caja is None:
        P = np.vstack([a_metros(v, t["puntos"], tipo) for t in doc["trazos"].values() if t["vista"] == vista]); caja = (*P.min(0), *P.max(0))
    u0, v0, u1, v1 = caja; W = int(math.ceil((u1 - u0) / paso)); H = int(math.ceil((v1 - v0) / paso))
    if W * H > 6e7: raise ValueError("el alzado sale demasiado grande para ese paso: pide un paso mayor")
    uu, vv = np.meshgrid(u0 + (np.arange(W) + 0.5) * paso, v1 - (np.arange(H) + 0.5) * paso)                # fila 0 = lo más alto
    px = a_pixeles(v, np.c_[uu.ravel(), vv.ravel()], tipo).reshape(H, W, 2).astype(np.float32)
    I = cv2.cvtColor(cv2.imread(imagen), cv2.COLOR_BGR2RGB)
    R = cv2.remap(I, px[..., 0], px[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    a_px = lambda U: np.c_[(np.asarray(U)[:, 0] - u0) / paso, (v1 - np.asarray(U)[:, 1]) / paso]
    a_m = lambda Q: np.c_[u0 + np.asarray(Q)[:, 0] * paso, v1 - np.asarray(Q)[:, 1] * paso]
    return R, a_px, a_m


def huecos_por_medidor(R, minimo_px=6):
    """Ventanas, puertas y balcones con el medidor entrenado. Devuelve [(clase, x0, y0, x1, y1)] en píxeles del alzado enderezado."""
    from PIL import Image
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from medir_fachada import segmenta, VENT, PUERTA, BALC
    from scipy import ndimage as ndi
    M = segmenta(Image.fromarray(R)); out = []
    for clase, nombre in ((VENT, "ventana"), (PUERTA, "puerta"), (BALC, "balcón")):
        L, n = ndi.label(M == clase)
        for s in ndi.find_objects(L):
            if s is None: continue
            y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
            if min(x1 - x0, y1 - y0) >= minimo_px: out.append((nombre, x0, y0, x1, y1))
    return out


def huecos_por_lineas(R, minimo_px=8, maximo=0.25):
    """En un dibujo de líneas (un alzado de proyecto): los rectángulos cerrados por líneas que no son el fondo. Devuelve como arriba."""
    import cv2
    g = cv2.cvtColor(R, cv2.COLOR_RGB2GRAY); tinta = (g < 150).astype(np.uint8)
    tinta = cv2.dilate(tinta, np.ones((2, 2), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(1 - tinta, connectivity=4)
    H, W = g.shape; out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if min(w, h) < minimo_px or w * h > maximo * W * H or x == 0 or y == 0 or x + w >= W or y + h >= H: continue
        if a < 0.8 * w * h: continue                                                   # no es un rectángulo lleno
        out.append(("hueco", int(x), int(y), int(x + w), int(y + h)))
    return out


def detallar(doc, vista, imagen, pieza=None, metodo=None, paso=PASO, min_m=0.4, max_m=8.0):
    """Los huecos de una vista, en metros, dentro del contorno de la pieza (o de todos los trazos de la vista).
    metodo: "medidor" (fotos), "lineas" (dibujos) o None (dibujo si la vista sale de un plano; foto si no).
    Devuelve dict(huecos=[{clase, desde:[u, v], hasta:[u, v]}], plantas, metodo, paso)."""
    from shapely.geometry import Polygon, box
    from .tres_vistas import trazo
    v = doc["vistas"][vista]
    contorno = None
    if pieza:
        p = next(x for x in doc["piezas"] if x["id"] == pieza); nombres = list(p.get("recortes", [])) + [p.get("trazo")] + ([p["seccion"]] if isinstance(p.get("seccion"), str) else [])
        for n in nombres:
            if n in doc.get("trazos", {}) and doc["trazos"][n]["vista"] == vista: contorno = Polygon(trazo(doc, n)[0]).buffer(0); break
    caja = contorno.bounds if contorno is not None else None
    R, a_px, a_m = enderezar(doc, vista, imagen, caja, paso)
    metodo = metodo or ("lineas" if "plano" in str(v.get("fuente", "")) or v.get("dibujo") else "medidor")
    cajas = huecos_por_lineas(R) if metodo == "lineas" else huecos_por_medidor(R)
    H = []
    for clase, x0, y0, x1, y1 in cajas:
        (a, b), (c, d) = a_m([[x0, y1], [x1, y0]]); w, h = c - a, d - b
        if not (min_m <= w <= max_m and min_m <= h <= max_m): continue
        if contorno is not None and not contorno.buffer(-0.05).contains(box(a, b, c, d)): continue
        H.append(dict(clase=clase, desde=[round(float(a), 2), round(float(b), 2)], hasta=[round(float(c), 2), round(float(d), 2)]))
    area = lambda a: (a["hasta"][0] - a["desde"][0]) * (a["hasta"][1] - a["desde"][1])
    def dentro(a, b):                                                                     # a cae casi entero (60 %) dentro de b, que es mayor
        if a is b or area(b) <= area(a): return False
        w = min(a["hasta"][0], b["hasta"][0]) - max(a["desde"][0], b["desde"][0]); h = min(a["hasta"][1], b["hasta"][1]) - max(a["desde"][1], b["desde"][1])
        return w > 0 and h > 0 and w * h >= 0.6 * area(a)
    H = [h for h in H if not any(dentro(h, o) for o in H)]                              # un trozo dentro de otro hueco es el mismo hueco
    filas = sorted({round(h["desde"][1], 0) for h in H})                                 # plantas: filas de huecos a la misma altura
    return dict(huecos=H, plantas=len(filas), filas_m=filas, metodo=metodo, paso=paso, enderezada=R)


def escribir(doc, vista, R, pieza=None, restar=False, profundidad=0.15, desde_fondo=0.0, prefijo="det"):
    """Mete los huecos en el documento de tres vistas: un trazo por hueco (en metros, en una vista en metros con los mismos ejes) y, si
    `restar`, una pieza «hueco» de esa profundidad (supuesta). Devuelve cuántos ha escrito. Lo que había de antes con ese prefijo se quita."""
    tipo = doc["vistas"][vista].get("tipo", vista); vm = f"{prefijo}_{vista}"
    doc["vistas"][vm] = dict(tipo=tipo, en_metros=True, marco=doc["vistas"][vista].get("marco"), fuente=doc["vistas"][vista].get("fuente"), detalle_de=vista)
    if not doc["vistas"][vm]["marco"]: doc["vistas"][vm].pop("marco")
    doc["trazos"] = {k: t for k, t in doc["trazos"].items() if not k.startswith(prefijo + "_" + vista + "_")}
    doc["piezas"] = [p for p in doc["piezas"] if not str(p["id"]).startswith(prefijo + "_" + vista + "_")]
    doc["lineas"] = [n for n in doc.get("lineas", []) if not n.startswith(prefijo + "_" + vista + "_")]
    for k, h in enumerate(R["huecos"]):
        (a, b), (c, d) = h["desde"], h["hasta"]; n = f"{prefijo}_{vista}_{k}"
        doc["trazos"][n] = dict(vista=vm, puntos=[[a, b], [c, b], [c, d], [a, d], [a, b]], nota=f"{h['clase']} leído por {('el medidor de fachadas' if R['metodo'] == 'medidor' else 'el lector de rectángulos')}")
        doc["lineas"].append(n)
        if restar: doc["piezas"].append(dict(id=n, nombre=f"{h['clase']} {k + 1}", modo="hueco", trazo=n, desde=desde_fondo - 0.5, hasta=desde_fondo + profundidad, profundidad_supuesta=True,
                                             **({"marco": doc["vistas"][vm]["marco"]} if doc["vistas"][vm].get("marco") else {})))
    doc.setdefault("detalles", {})[vista] = dict(huecos=len(R["huecos"]), plantas=R["plantas"], metodo=R["metodo"], profundidad=profundidad if restar else None)
    return len(R["huecos"])


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    a = sys.argv[1:]
    if len(a) < 3: sys.exit(__doc__)
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    doc = json.load(open(a[0], encoding="utf-8")); R = detallar(doc, a[1], a[2], pieza=op("--pieza"), metodo=op("--metodo"))
    n = escribir(doc, a[1], R, pieza=op("--pieza"), restar="--restar" in a, profundidad=float(op("--profundidad", 0.15)))
    json.dump(doc, open(a[0], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} huecos ({R['metodo']}), {R['plantas']} filas a distinta altura: {R['filas_m']}")
