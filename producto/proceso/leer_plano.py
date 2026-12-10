"""Leer un plano acotado (planta, alzado o sección) de cualquier edificio: cotas, marcas de nivel y escala. Lector del ciclo, como el
de fotos y el de vistas aéreas: entrega medidas con su origen y con su comprobación.

No se fía de lo que lee. Cada número se comprueba contra la escala que sale del propio dibujo:
  1. Líneas de cota: líneas largas y finas con marcas que las cruzan. Entre cada dos marcas seguidas se lee el número que hay junto
     al tramo (recortado y ampliado: de una pasada sobre el plano entero no se leen los textos pequeños).
  2. Escala: metros por píxel de cada cota (valor / largo del tramo). La mediana es la escala del plano; la cota que se aparta de
     ella está mal leída o el dibujo no está a escala ahí, y se marca.
  3. Cadenas: si varias cotas seguidas cubren lo mismo que otra, tienen que sumar lo mismo.
  4. Niveles: marcas de altura (0,000 / +11,500…). Con la escala del plano, la distancia en píxeles entre dos marcas predice su
     diferencia; la marca que no cuadra se señala y se propone el valor que le correspondería.
  5. Con la escala se puede medir cualquier otra distancia del dibujo, con el margen que da la dispersión de las cotas.

Las cotas verticales se leen girando el plano un cuarto de vuelta. Unidades: un entero de 4 cifras o más se toma por milímetros (uso
de obra); un número con decimales, por metros. Queda anotado como supuesto en cada cota.
Requiere Tesseract (apt install tesseract-ocr) y pytesseract."""
import json, math, os, re, sys
import numpy as np, cv2

DIGITOS = "-c tessedit_char_whitelist=0123456789.,-+ "


def _tinta(g):
    fondo = float(np.median(g)); return (g < fondo - 18).astype(np.uint8)


def _ocr(g, x0, y0, x1, y1, fx=5):
    import pytesseract
    H, W = g.shape; x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
    if x1 - x0 < 6 or y1 - y0 < 5: return ""
    c = cv2.resize(g[y0:y1, x0:x1], None, fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC)
    c = cv2.copyMakeBorder(cv2.normalize(c, None, 0, 255, cv2.NORM_MINMAX), 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    return pytesseract.image_to_string(c, config="--psm 7 " + DIGITOS).strip()


def interpretar(txt):
    """Texto leído → (valor en metros, unidad supuesta) o None."""
    t = txt.strip().replace(" ", "")
    if not re.fullmatch(r"[+-]?\d+([.,]\d+)?", t): return None
    if re.search(r"[.,]", t): return float(t.replace(",", ".")), "m"
    if len(t.lstrip("+-")) >= 4: return int(t) / 1000.0, "mm"
    return None                                                   # un entero corto suelto no se toma por cota


def lineas_largas(tinta, largo_min):
    """Líneas horizontales finas y largas: [(y, x0, x1)]."""
    h = cv2.morphologyEx(tinta, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(largo_min), 1)))
    n, _, st, _ = cv2.connectedComponentsWithStats(h, connectivity=8); out = []
    for i in range(1, n):
        x, y, w, hh, _ = st[i]
        if hh <= 4 and w >= largo_min: out.append((int(y + hh // 2), int(x), int(x + w - 1)))
    return out


def marcas(tinta, y, x0, x1, medio=7, banda=18):
    """Posiciones x de las marcas de una línea de cota. Dos formas de dibujarlas: un trazo corto que CRUZA la línea (tinta a los dos
    lados), o una línea de referencia que LLEGA a ella y termina (un trazo continuo, más alto que el texto, a un solo lado)."""
    H, W = tinta.shape; x0, x1 = max(0, x0 - 3), min(W - 1, x1 + 3)        # la marca del extremo puede quedar un píxel fuera de la línea
    def lado(arriba, n):
        z = tinta[max(0, y - n):max(0, y - 1), x0:x1 + 1] if arriba else tinta[min(H, y + 2):min(H, y + n + 1), x0:x1 + 1]
        return z.sum(0), max(1, z.shape[0])
    (a, _), (b, _) = lado(True, medio), lado(False, medio); (A, nA), (B, nB) = lado(True, banda), lado(False, banda)
    ok = ((a >= 3) & (b >= 3)) | (A >= 0.85 * nA) | (B >= 0.85 * nB); xs = []; i = 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j + 1 < len(ok) and ok[j + 1]: j += 1
            if j - i <= 5: xs.append(x0 + (i + j) // 2)
            i = j + 1
        else: i += 1
    return xs


def cotas_horizontales(g, alto_texto=None):
    H, W = g.shape; tinta = _tinta(g); banda = int(alto_texto or max(12, 0.02 * H)); out = []
    for y, x0, x1 in lineas_largas(tinta, max(40, 0.04 * W)):
        xs = marcas(tinta, y, x0, x1, banda=banda)
        if not (2 <= len(xs) <= 40): continue
        for a, b in zip(xs, xs[1:]):
            if b - a < 2.5 * banda: continue
            m = (a + b) / 2; medio = min((b - a) / 2 - 2, 4.5 * banda)
            z = tinta[max(0, y - banda - 2):y - 1, int(m - medio):int(m + medio)]
            if z.size == 0 or not (0.01 < z.mean() < 0.45): continue
            v = interpretar(_ocr(g, m - medio, y - banda - 3, m + medio, y - 1))
            if v and v[0] > 0: out.append(dict(valor_m=v[0], unidad_supuesta=v[1], p0=[int(a), int(y)], p1=[int(b), int(y)], largo_px=int(b - a)))
    return out


def _girar(g): return cv2.rotate(g, cv2.ROTATE_90_CLOCKWISE)


def cotas(g):
    """Cotas horizontales y verticales (estas, girando el plano). Coordenadas siempre en la imagen original."""
    H, W = g.shape; C = [dict(c, eje="horizontal") for c in cotas_horizontales(g)]
    for c in cotas_horizontales(_girar(g)):                       # punto (x', y') de la girada ↔ original (y', H - 1 - x')
        f = lambda p: [int(p[1]), int(H - 1 - p[0])]
        C.append(dict(c, p0=f(c["p0"]), p1=f(c["p1"]), eje="vertical"))
    return C


def escala(C, tol=0.02):
    """Escala del plano (m/px) = mediana; marca cada cota según cuadre o no."""
    if not C: return None
    r = np.array([c["valor_m"] / c["largo_px"] for c in C]); med = float(np.median(r))
    for c, x in zip(C, r):
        c["m_px"] = round(float(x), 5); c["desvio"] = round(float(x / med - 1), 3); c["estado"] = "cuadra" if abs(x / med - 1) <= tol else "no_cuadra"
    bien = r[np.abs(r / med - 1) <= tol]
    return dict(m_px=round(med, 5), cotas_que_cuadran=int(len(bien)), de=len(C), dispersion=round(float(bien.std() / med), 4) if len(bien) > 1 else None)


def cadenas(C, tol_px=4, tol=0.01):
    """Cotas que cubren el mismo tramo que una suma de otras seguidas sobre otra línea: deben sumar lo mismo."""
    out = []
    for eje, k in (("horizontal", 0), ("vertical", 1)):
        D = [c for c in C if c["eje"] == eje]
        for t in D:
            a, b = sorted((t["p0"][k], t["p1"][k]))
            partes = sorted([c for c in D if c is not t and c["p0"][1 - k] != t["p0"][1 - k] and min(c["p0"][k], c["p1"][k]) >= a - tol_px and max(c["p0"][k], c["p1"][k]) <= b + tol_px],
                            key=lambda c: min(c["p0"][k], c["p1"][k]))
            if len(partes) < 2: continue
            cubre = sum(c["largo_px"] for c in partes)
            if abs(cubre - (b - a)) > tol_px * len(partes): continue
            s = sum(c["valor_m"] for c in partes)
            out.append(dict(total_m=t["valor_m"], suma_m=round(s, 3), partes=len(partes), eje=eje, estado="suma" if abs(s - t["valor_m"]) <= tol * t["valor_m"] else "no_suma"))
    return out


def niveles(g, m_px, tol_m=None):
    """Marcas de nivel: números con tres decimales y un trazo horizontal corto debajo. Se comprueban con la escala del plano."""
    import pytesseract
    fx = 2; b = cv2.resize(g, None, fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC); tinta = _tinta(g); H, W = g.shape
    d = pytesseract.image_to_data(b, config="--psm 11 " + DIGITOS, output_type=pytesseract.Output.DICT); N = []
    for i, t in enumerate(d["text"]):
        if not re.fullmatch(r"[+-]?\d+[.,]\d{3}", t.strip()): continue
        x, y, w, h = (d[k][i] // fx for k in ("left", "top", "width", "height"))
        trazos = [q for q in range(y + h, min(H, y + h + 18)) if tinta[q, max(0, x - 2):x + w + 2].mean() > 0.7]
        if not trazos: continue
        yy = trazos[-1]                                           # bajo el texto puede haber un subrayado y, más abajo, la línea del nivel: vale la última
        N.append(dict(texto=t.strip(), valor_m=float(t.strip().replace(",", ".")), y=int(yy), x=int(x)))
    N.sort(key=lambda n: n["y"])
    if m_px and len(N) >= 2:
        tol_m = tol_m or max(0.5, 0.035 * abs(N[0]["y"] - N[-1]["y"]) * m_px)
        for n in N:                                              # cada marca, predicha desde cada una de las otras: la que falla con todas, no cuadra
            pred = [o["valor_m"] + (o["y"] - n["y"]) * m_px for o in N if o is not n]
            fallos = sum(abs(p - n["valor_m"]) > tol_m for p in pred)
            n["estado"] = "cuadra" if fallos < len(pred) or len(pred) == 0 else "no_cuadra"
        buenas = [n for n in N if n["estado"] == "cuadra"]
        for n in N:
            if n["estado"] == "no_cuadra" and buenas:
                n["deberia_ser_m"] = round(float(np.median([o["valor_m"] + (o["y"] - n["y"]) * m_px for o in buenas])), 2)
        if len(buenas) < 2:                                       # con dos marcas que se contradicen no se sabe cuál falla
            for n in N: n["estado"] = "sin_comprobar" if len(N) < 3 else n["estado"]
    return N


def leer(ruta):
    g = cv2.imread(ruta, cv2.IMREAD_GRAYSCALE)
    if g is None: raise SystemExit(f"No se puede abrir {ruta}")
    C = cotas(g); E = escala(C); K = cadenas(C); N = niveles(g, E["m_px"] if E else None)
    v = None
    bien = [n for n in N if n.get("estado") == "cuadra"]
    if len(bien) >= 2:                                           # escala vertical que dan los niveles, para compararla con la de las cotas
        a, b = bien[0], bien[-1]; v = abs(a["valor_m"] - b["valor_m"]) / max(1, abs(a["y"] - b["y"]))
    return dict(formato=1, imagen=os.path.basename(ruta), tamano_px=[int(g.shape[1]), int(g.shape[0])], escala=E, cotas=C, cadenas=K, niveles=N,
                escala_vertical_por_niveles=round(v, 5) if v else None,
                misma_escala_en_los_dos_ejes=(abs(v / E["m_px"] - 1) < 0.08) if (v and E) else None)


def medir(plano, p0, p1):
    """Distancia entre dos puntos del dibujo, en metros, con su margen (dispersión de la escala y medio píxel en cada extremo)."""
    E = plano["escala"]; L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); m = E["m_px"]
    return round(L * m, 2), round(L * m * (E["dispersion"] or 0.02) + 1.0 * m, 2)


def frases(plano):
    """Lo leído, en palabras."""
    E, out = plano["escala"], []
    if not E: return ["No se ha encontrado ninguna cota legible."]
    out.append(f"Se leen {E['de']} cotas; {E['cotas_que_cuadran']} cuadran con una misma escala: 1 píxel = {E['m_px'] * 100:.1f} cm.")
    for c in plano["cotas"]:
        if c["estado"] == "no_cuadra": out.append(f"La cota de {c['valor_m']:.3f} m no cuadra con la escala (se aparta un {abs(c['desvio']) * 100:.0f} %): mal leída o dibujo sin escala en ese tramo.")
    for k in plano["cadenas"]:
        out.append(f"{k['partes']} cotas seguidas suman {k['suma_m']:.3f} m y el total acotado es {k['total_m']:.3f} m: " + ("coincide." if k["estado"] == "suma" else "NO coincide."))
    for n in plano["niveles"]:
        if n.get("estado") == "no_cuadra":
            out.append(f"La marca de nivel «{n['texto']}» no cuadra con las demás" + (f"; por la escala debería ser {n['deberia_ser_m']:.2f} m." if "deberia_ser_m" in n else "."))
    if plano["misma_escala_en_los_dos_ejes"] is False: out.append("Las alturas y las longitudes no están dibujadas a la misma escala.")
    return out


def dibujar(ruta, plano, salida):
    im = cv2.imread(ruta); col = {"cuadra": (60, 170, 60), "no_cuadra": (40, 40, 220), "sin_comprobar": (0, 150, 230)}
    for c in plano["cotas"]:
        k = col[c["estado"]]; cv2.line(im, tuple(c["p0"]), tuple(c["p1"]), k, 2)
        for p in (c["p0"], c["p1"]): cv2.circle(im, tuple(p), 4, k, -1)
        m = ((c["p0"][0] + c["p1"][0]) // 2 - 28, (c["p0"][1] + c["p1"][1]) // 2 + 18); cv2.putText(im, f"{c['valor_m']:.2f}", m, cv2.FONT_HERSHEY_SIMPLEX, 0.5, k, 1, cv2.LINE_AA)
    for n in plano["niveles"]:
        k = col.get(n.get("estado"), col["sin_comprobar"]); cv2.line(im, (n["x"] - 40, n["y"]), (n["x"] + 40, n["y"]), k, 2)
        cv2.putText(im, f"{n['valor_m']:.2f}" + (f" -> {n['deberia_ser_m']:.2f}" if "deberia_ser_m" in n else ""), (n["x"] - 150, n["y"] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, k, 1, cv2.LINE_AA)
    cv2.imwrite(salida, im)


if __name__ == "__main__":
    P = leer(sys.argv[1])
    if len(sys.argv) > 2: json.dump(P, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if len(sys.argv) > 3: dibujar(sys.argv[1], P, sys.argv[3])
    print("\n".join(frases(P)))
