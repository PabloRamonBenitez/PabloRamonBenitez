"""Comparar el volumen con una foto BORDE CON BORDE, en la misma cámara. Sirve para cualquier edificio.

Poner dos imágenes una al lado de la otra y decir «se parecen» no sirve: cada una está encuadrada a su manera y las diferencias de
forma (un borde recto que en el volumen sale curvo, una punta que sale redonda) no se ven. Aquí:
  1. la CÁMARA de la foto sale de lo que hay en el suelo (proceso/camara.py: circunferencias de radio conocido, medidas en Google);
     el giro alrededor de su centro, que las circunferencias no dan, lo da la silueta del edificio (`ajustar_giro`);
  2. el volumen se dibuja con ESA cámara, y de ese dibujo se sacan sus aristas (silueta, pliegues, saltos);
  3. cada BORDE de la foto (un trazo pintado por Pablo, o marcado por el lector) se lee (proceso/bordes.py: recto o curvo, esquinas) y
     se empareja con la arista del volumen que tiene al lado; las diferencias se dicen en palabras y en píxeles;
  4. se dibuja todo encima de la foto: la foto, las aristas del volumen en color y los bordes de la foto.

Formato de los bordes marcados en fotos de un caso, con la cámara de cada foto (casos/<edificio>/bordes_fotos.json; las fotos NO se
guardan, solo sus puntos; «camaras.json» es otra cosa, del expediente):
  {foto: {"archivo", "tamano": [W, H] (del fotograma entero), "desplazamiento": [dx, dy] (de la imagen de trabajo al fotograma),
          "anillos": [{"radio", "z", "puntos": [[x, y]…]}], "centro": [x, y] (en metros del lugar), "par": [...], "giro": grados,
          "sin_alabeo", "centro_libre", "bordes": {nombre: {"puntos": [[x, y]…], "de": "quién lo marcó", "nota"}}}}
Uso (desde producto/): python -m proceso.comparar_foto casos/<edificio> FOTO --stl total.stl [--fotos CARPETA] [--salida CARPETA]
                       [--situar] (rehace la cámara con los anillos) [--girar] (busca otra vez el giro con la silueta)"""
import json, math, os, sys
import numpy as np

from . import camara as cm
from . import bordes as bd


def silueta(V, F, P, W, H):
    """Lo que ocupa el volumen en la imagen (verdadero/falso), sin sombrear: rápido, para buscar el giro."""
    import cv2
    u, d = cm.proyectar(P, V); ok = (d[F] > 0.1).all(1); M = np.zeros((H, W), np.uint8); pintar_triangulos(M, u[F[ok]]); return M.astype(bool)


def pintar_triangulos(M, T, valor=1):
    """Rellena cada triángulo (N, 3, 2 en píxeles) por separado. Con todos a la vez, OpenCV deja hueco donde se tapan dos (las caras de
    delante y de detrás de un sólido se anulan) y la silueta sale agujereada."""
    import cv2
    for t in np.round(np.asarray(T)).astype(np.int32):
        cv2.fillConvexPoly(M, t, valor)
    return M


def ajustar_giro(V, F, par, centro, W, H, mascara, zona=None, de=-180.0, a=180.0, paso=3.0):
    """El giro (grados, alrededor de la vertical del `centro`) que hace que la silueta del volumen coincida mejor con la `mascara` de la
    foto (verdadero donde está el edificio). zona: dónde se puede comparar (verdadero = la foto dice algo fiable). Devuelve (giro, iou)."""
    zona = np.ones((H, W), bool) if zona is None else zona
    def iou(g):
        S = silueta(V, F, cm.camara(cm.girar(par, centro, g), W, H), W, H) & zona; M = mascara & zona
        return float((S & M).sum() / max((S | M).sum(), 1))
    G = np.arange(de, a, paso); s = [iou(g) for g in G]; g0 = float(G[int(np.argmax(s))])
    fino = np.arange(g0 - paso, g0 + paso + 1e-9, paso / 16); s2 = [iou(g) for g in fino]; k = int(np.argmax(s2))
    return float(fino[k]), float(s2[k])


def comparar(V, F, P, W, H, bordes_foto, buscar=14):
    """Cada borde de la foto contra las aristas del volumen dibujado con la cámara P. Devuelve ({nombre: resultado}, render)."""
    from .vista3d import render
    R = render(V, F, P, (W, H)); out = {}
    for nombre, b in bordes_foto.items():
        out[nombre] = bd.comparar_trazo(np.asarray(b["puntos"] if isinstance(b, dict) else b, float), R["borde"], buscar)
    return out, R


def dibujar(foto_rgb, R, bordes_foto, resultados, desplazamiento=(0, 0), colores=None):
    """La foto con las aristas del volumen encima (amarillo) y los bordes de la foto (su color), cada uno con su lectura."""
    import cv2
    img = foto_rgb.copy(); H, W = img.shape[:2]; dx, dy = desplazamiento
    B = R["borde"][dy:dy + H, dx:dx + W]; img[B] = (0.25 * img[B] + 0.75 * np.array([255, 225, 0])).astype(np.uint8)
    colores = colores or {}
    for k, (nombre, b) in enumerate(bordes_foto.items()):
        P = np.asarray(b["puntos"] if isinstance(b, dict) else b, float) - [dx, dy]; col = colores.get(nombre, (255, 60, 60))
        cv2.polylines(img, [np.round(P).astype(np.int32)], False, col, 2, cv2.LINE_AA)
        r = resultados.get(nombre)
        if r: cv2.putText(img, f"{nombre}: foto {r['foto']['tramos'][0]['tipo'] if r['foto']['tramos'] else '-'} / volumen {r['modelo']['tramos'][0]['tipo'] if r.get('modelo') and r['modelo']['tramos'] else 'sin arista'}",
                          (8, 18 + 18 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)
    return img


def frases(resultados):
    """Las diferencias en palabras, borde por borde."""
    out = []
    for nombre, r in resultados.items():
        lectura = bd.describir(r["foto"]); vol = bd.describir(r["modelo"]) if r.get("modelo") else "sin arista al lado"
        d = "; ".join(r["diferencias"]) if r["diferencias"] else "coinciden (mismo tipo de borde y a menos de 4 px)"
        out.append(f"{nombre} — foto: {lectura}; volumen: {vol}. {d}.")
    return out


def _malla(ruta):
    import trimesh
    m = trimesh.load(ruta); return np.asarray(m.vertices, float), np.asarray(m.faces)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    carpeta, foto = a[0], a[1]; ruta = os.path.join(carpeta, "bordes_fotos.json"); C = json.load(open(ruta, encoding="utf-8")); c = C[foto]
    V, F = _malla(op("--stl")); W, H = c["tamano"]
    if "--situar" in a or not c.get("par"):
        an = [(x["radio"], x.get("z", 0.0), np.asarray(x["puntos"], float) + c.get("desplazamiento", [0, 0])) for x in c["anillos"]]
        par, rms = cm.situar_por_circunferencias(an, c["centro"], W, H, sin_alabeo=c.get("sin_alabeo", False), centro_libre=c.get("centro_libre", False))
        c["par"], c["residuo_px"] = [round(v, 4) for v in par], round(rms, 2); print(f"cámara: residuo {rms:.2f} px, focal {par[0]:.0f} px")
    P = cm.camara(cm.girar(c["par"], c["centro"], c.get("giro", 0.0)), W, H)
    dx, dy = c.get("desplazamiento", [0, 0]); bordes = {k: dict(puntos=(np.asarray(v["puntos"], float) + [dx, dy]).tolist()) for k, v in c.get("bordes", {}).items()}
    res, R = comparar(V, F, P, W, H, bordes)
    for f in frases(res): print(f)
    c["comparacion"] = {k: dict(diferencias=v["diferencias"], desvio_medio=v["desvio_medio"], cubierto=v["cubierto"]) for k, v in res.items()}
    json.dump(C, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if op("--fotos"):
        import cv2
        im = cv2.cvtColor(cv2.imread(os.path.join(op("--fotos"), c["archivo"])), cv2.COLOR_BGR2RGB); sal = op("--salida", ".")
        os.makedirs(sal, exist_ok=True); o = dibujar(im, R, bordes, res, (dx, dy))
        cv2.imwrite(os.path.join(sal, f"bordes_{foto}.jpg"), cv2.cvtColor(o, cv2.COLOR_RGB2BGR)); print(os.path.join(sal, f"bordes_{foto}.jpg"))
