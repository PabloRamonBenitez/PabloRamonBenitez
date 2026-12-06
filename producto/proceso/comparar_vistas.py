"""Comparar las formas de la planta entre varias vistas desde arriba (docs/SPEC_FUSION_FUENTES.md, paso D). Sirve para cualquier edificio.

Una forma sacada de UNA vista no es todavía planta: puede ser una sombra, una cara inclinada o un error de trazado. Aquí cada forma se
saca por separado de cada vista y se compara:

  1. Encaje del suelo: las familias de anillos concéntricos de las dos vistas (están en el suelo) dan el desfase entre ellas.
  2. Manchas (regiones claras): se busca en la otra vista la misma mancha, dejando que se desplace. Si coincide sin moverse, es planta
     (algo bajo o plano). Si coincide desplazada, es un elemento ALTO e inclinado: lo que se ve es su cara, no su huella.
  3. Líneas trazadas: cada tramo se comprueba contra los bordes de cada vista. Un tramo con borde en dos vistas es firme; en una,
     dudoso; en ninguna, sin apoyo (se trazó sin que haya nada).

El resultado se guarda en comparacion_vistas.json y se dibuja: es lo que decide qué líneas de la planta se pueden dar por buenas."""
import json, math, os, sys
import numpy as np, cv2

PASO = 0.25                                       # rejilla de comparación de manchas, en metros


def desfase_suelo(inv_a, inv_b, mpx, tol_m=3.0):
    """Desfase (m) entre dos vistas según sus familias de anillos concéntricos: la pareja de centros más cercana con algún radio común."""
    mejor = None
    for a in inv_a:
        for b in inv_b:
            ca, cb = np.array(a["geom_px"]["centro"]), np.array(b["geom_px"]["centro"]); d = np.linalg.norm(ca - cb) * mpx
            comun = sum(1 for ra in a["geom_px"]["anillos"] for rb in b["geom_px"]["anillos"] if abs(ra - rb) * mpx < 0.8)
            if d < tol_m and comun and (mejor is None or comun > mejor[0] or (comun == mejor[0] and d < mejor[1])):
                mejor = (comun, d, ((cb - ca) * mpx * np.array([1, -1])).round(2).tolist())
    return dict(anillos_comunes=mejor[0], distancia_m=round(mejor[1], 2), vector_m=mejor[2]) if mejor else None


def _mascara(m, zm):
    nx, ny = int((zm[2] - zm[0]) / PASO), int((zm[3] - zm[1]) / PASO); M = np.zeros((ny, nx), np.uint8)
    cv2.fillPoly(M, [np.array([[(x - zm[0]) / PASO, (zm[3] - y) / PASO] for x, y in m], np.int32)], 1); return M.astype(bool)


def _iou(A, B): return float((A & B).sum() / max((A | B).sum(), 1))


def emparejar_mancha(m_a, manchas_b, zm, rango_m=8.0, paso_m=0.5):
    """La mancha de la otra vista que mejor coincide con m_a dejando que se desplace. Devuelve (id, iou sin mover, iou mejor, desplazamiento)."""
    A = _mascara(m_a, zm); mejor = None; k = int(rango_m / PASO); s = max(1, int(paso_m / PASO))
    for e in manchas_b:
        B = _mascara(e["m"], zm); i0 = _iou(A, B); top = (i0, 0, 0)
        for dy in range(-k, k + 1, s):
            for dx in range(-k, k + 1, s):
                i = _iou(A, np.roll(np.roll(B, dy, 0), dx, 1))
                if i > top[0] + 1e-9: top = (i, dx, dy)
        if mejor is None or top[0] > mejor[2]:
            mejor = (e["id"], round(i0, 2), round(top[0], 2), [round(-top[1] * PASO, 2), round(top[2] * PASO, 2)])     # cuánto se ha movido B respecto a A (x este, y norte)
    return mejor


def juicio_mancha(i0, i1, despl, firme=0.5, quieto_m=1.0, movido_m=1.5):
    d = math.hypot(*despl)
    if i1 < firme: return "distinta", "no hay una forma parecida en la otra vista"
    if d <= quieto_m: return "planta", "misma forma en el mismo sitio en las dos vistas: es planta"
    if d >= movido_m: return "alto", f"misma forma pero desplazada {d:.1f} m entre vistas: es un elemento alto e inclinado; lo que se ve es su cara, no su huella"
    return "dudoso", f"se mueve {d:.1f} m: no basta para decidir"


def bordes(img, mpx, radio_m=0.8):
    """Gradiente de la imagen (gx, gy), el umbral de «borde fuerte» (percentil 85 del módulo) y el radio de búsqueda en píxeles."""
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return gx, gy, max(40.0, float(np.percentile(np.hypot(gx, gy), 85))), max(1, int(round(radio_m / mpx)))


def apoyo_tramos(px, cerrado, B, paso_px=2.0):
    """Para cada tramo del trazado, fracción de sus puntos con un borde FUERTE que CRUZA el tramo (el gradiente va perpendicular a él),
    buscando a un lado y a otro hasta el radio. Un borde cualquiera cerca no cuenta: tiene que ir en la dirección del tramo."""
    gx, gy, umbral, r = B; H, W = gx.shape
    P = [tuple(p) for p in px]; pares = list(zip(P, P[1:] + (P[:1] if cerrado else [])))[: len(P) if cerrado else len(P) - 1]; out = []
    for (x0, y0), (x1, y1) in pares:
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-6: out.append(0.0); continue
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L; n = max(2, int(L / paso_px)); ok = 0
        for t in np.linspace(0, 1, n):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; mejor = 0.0
            for k in range(-r, r + 1):
                xi, yi = int(round(x + nx * k)), int(round(y + ny * k))
                if 0 <= xi < W and 0 <= yi < H: mejor = max(mejor, abs(gx[yi, xi] * nx + gy[yi, xi] * ny))
            ok += mejor >= umbral
        out.append(round(ok / n, 2))
    return out


def comparar(carpeta, vistas, zona_m=None, apoyo_min=0.5):
    """vistas: {id de evidencia: ruta de la imagen}, la primera es la de referencia de la planta. Todas en la misma rejilla (m_px y origen)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from expediente.formato import cargar
    from proceso.planta_cubiertas import automaticos, a_metros
    ex = cargar(carpeta); ids = list(vistas); P = json.load(open(os.path.join(carpeta, "planta_cubiertas.json"), encoding="utf-8"))
    zm = zona_m or P["zona_m"]; ev = {e["id"]: e["en_bruto"] for e in ex.evidencias}
    mpx, o = ev[ids[0]]["m_px"], ev[ids[0]]["origen_modelo_px"]
    zona = [int(o[0] + zm[0] / mpx), int(o[1] - zm[3] / mpx), int(o[0] + zm[2] / mpx), int(o[1] - zm[1] / mpx)]
    img = {i: cv2.imread(vistas[i]) for i in ids}
    man = {i: [a_metros(e, mpx, o) for e in automaticos(img[i], zona, mpx) if e["tipo"] == "cubierta"] for i in ids}
    B = {i: bordes(img[i], mpx) for i in ids}
    inv = json.load(open(os.path.join(carpeta, "elementos.json"), encoding="utf-8"))["inventarios"] if os.path.exists(os.path.join(carpeta, "elementos.json")) else {}
    fam = lambda i: [x for x in inv.get(i, {}).get("elementos", []) if x["clase"] == "familia_concentrica"]
    ref = ids[0]; out = dict(formato=1, referencia=ref, vistas=ids, suelo={}, manchas=[], tramos=[])
    for i in ids[1:]:
        out["suelo"][i] = desfase_suelo(fam(ref), fam(i), mpx)
        for e in man[ref]:
            m = emparejar_mancha(e["m"], man[i], zm)
            if m:
                s = (out["suelo"][i] or {}).get("vector_m", [0, 0]); d = [round(m[3][0] - s[0], 2), round(m[3][1] - s[1], 2)]
                j, frase = juicio_mancha(m[1], m[2], d)
                out["manchas"].append(dict(id=e["id"], vista=i, pareja=m[0], iou_sin_mover=m[1], iou_mejor=m[2], desplazamiento_m=d, juicio=j, frase=frase))
    for e in P["elementos"]:
        if e.get("origen") != "trazado" or "px" not in e: continue
        ap = {i: apoyo_tramos(e["px"], e["cerrado"], B[i]) for i in ids}
        for k in range(len(ap[ref])):
            n = sum(1 for i in ids if ap[i][k] >= apoyo_min)
            out["tramos"].append(dict(elemento=e["id"], tramo=k, apoyo={i: ap[i][k] for i in ids}, vistas_que_lo_ven=n,
                                      juicio="firme" if n >= 2 else ("dudoso" if n == 1 else "sin_apoyo")))
    T = out["tramos"]; out["resumen"] = dict(tramos=len(T), firmes=sum(t["juicio"] == "firme" for t in T), dudosos=sum(t["juicio"] == "dudoso" for t in T),
                                             sin_apoyo=sum(t["juicio"] == "sin_apoyo" for t in T))
    return out, man


def dibujar(carpeta, vistas, C, man, salida):
    """Una lámina por vista: el trazado coloreado por tramo (verde firme, ámbar dudoso, rojo sin apoyo) y las manchas con su juicio."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from PIL import Image
    P = json.load(open(os.path.join(carpeta, "planta_cubiertas.json"), encoding="utf-8")); zm, mpx, o = P["zona_m"], P["m_px"], P["origen_px"]
    ids = list(vistas); fig, axs = plt.subplots(1, len(ids), figsize=(7.4 * len(ids), 7.8)); axs = np.atleast_1d(axs)
    col = {"firme": "#39d07a", "dudoso": "#ffb020", "sin_apoyo": "#ff4d3d"}; E = {e["id"]: e for e in P["elementos"]}
    for ax, i in zip(axs, ids):
        im = Image.open(vistas[i]); W, H = im.size; ax.imshow(im, extent=[-o[0] * mpx, (W - o[0]) * mpx, -(H - o[1]) * mpx, o[1] * mpx])
        for t in C["tramos"]:
            m = E[t["elemento"]]["m"]; a, b = m[t["tramo"]], m[(t["tramo"] + 1) % len(m)]
            ax.plot([a[0], b[0]], [a[1], b[1]], color=col[t["juicio"]], lw=3, solid_capstyle="round")
        for e in man[i]:
            q = np.array(e["m"] + [e["m"][0]]); ax.plot(q[:, 0], q[:, 1], color="#4db8ff", lw=1.6)
        if i == C["referencia"]:
            for mch in C["manchas"]:
                e = next(x for x in man[i] if x["id"] == mch["id"]); c = np.mean(np.array(e["m"]), 0); d = mch["desplazamiento_m"]
                if mch["juicio"] == "alto": ax.annotate("", xy=(c[0] + d[0], c[1] + d[1]), xytext=(c[0], c[1]), arrowprops=dict(arrowstyle="->", color="#ff4d3d", lw=2.5))
                ax.text(c[0], c[1] - 3, {"alto": f"ALTO: se mueve {math.hypot(*d):.1f} m", "planta": "en planta", "dudoso": "dudoso", "distinta": "solo en esta vista"}[mch["juicio"]],
                        color="white", fontsize=9, ha="center", bbox=dict(boxstyle="round,pad=.2", fc="#000000aa", ec="none"))
        ax.set_xlim(zm[0], zm[2]); ax.set_ylim(zm[1], zm[3]); ax.set_aspect("equal"); ax.set_title(f"Vista «{i}»", fontsize=11); ax.tick_params(labelsize=8)
    r = C["resumen"]
    fig.text(0.5, 0.02, f"Trazado comprobado en {len(ids)} vistas — verde: el tramo tiene borde en dos vistas ({r['firmes']}); ámbar: solo en una ({r['dudosos']}); rojo: en ninguna ({r['sin_apoyo']}). "
             "Azul: manchas claras que el programa saca solo de cada vista.", ha="center", fontsize=9.5)
    plt.tight_layout(rect=(0, .04, 1, 1)); plt.savefig(salida, dpi=105); plt.close(fig)


if __name__ == "__main__":
    carpeta, salida = sys.argv[1], sys.argv[2]; vistas = dict(a.split("=", 1) for a in sys.argv[3:])
    C, man = comparar(carpeta, vistas)
    json.dump(C, open(os.path.join(carpeta, "comparacion_vistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dibujar(carpeta, vistas, C, man, salida)
    print("suelo:", C["suelo"]); print("resumen:", C["resumen"])
    for m in C["manchas"]: print(" mancha", m["id"], "→", m["pareja"], m["juicio"], m["desplazamiento_m"], m["iou_sin_mover"], m["iou_mejor"])
    for el in sorted({t["elemento"] for t in C["tramos"]}):
        ts = [t for t in C["tramos"] if t["elemento"] == el]; print(" ", el, "".join({"firme": "F", "dudoso": "d", "sin_apoyo": "x"}[t["juicio"]] for t in ts))
