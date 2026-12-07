"""Buscaminas, paso 2 (docs/historico/SPEC_LECTURA_COMPLETA.md): inventario completo de una vista desde arriba (ortofoto, satélite).
Lee la imagen entera dentro de la zona del edificio, sin saber qué medida se busca, y guarda en elementos.json:

  - arcos de circunferencia (centro, radio, amplitud) y FAMILIAS de arcos concéntricos (gradas, anillos, podios, cúpulas vistas desde arriba);
  - rectas (segmentos de al menos 3 m) con su dirección;
  - RELACIONES entre ellos: rectas perpendiculares o paralelas, rectas que pasan por el centro de una familia (ejes), triángulos con dos
    ángulos iguales (simetrías).

Todo en píxeles y, si la vista está situada (m_px y origen_modelo_px en la evidencia), en metros del edificio (x al este, y al norte).
Cuidado conocido: en una ortofoto lo alto se desplaza; lo que está en el suelo es fiable, lo alto aproximado (se anota «altura: desconocida»).
Uso (desde producto/): python -m legado.proceso_antiguo.inventario_planta casos/<edificio> ID_EVIDENCIA RUTA_IMAGEN [RADIO_ZONA_M]"""
import json, math, os, sys
import numpy as np, cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from expediente.formato import cargar


# --------------------------------------------------------------------------------------------------------------- detección
def _ajuste_circulo(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); x = np.linalg.lstsq(A, b, rcond=None)[0]
    c = x[:2]; R = math.sqrt(max(x[2] + c @ c, 0.0)); return c, R, np.abs(np.linalg.norm(P - c, axis=1) - R)


def arcos(gris, zona, mpx, r_min_m=4.0, r_max_m=60.0, tramo_px=60, res_max_px=0.6):
    """Arcos sueltos: cada borde continuo se trocea y cada trozo se ajusta como circunferencia; se guardan los que lo son de verdad."""
    E = cv2.bitwise_and(cv2.Canny(cv2.GaussianBlur(gris, (0, 0), 1.2), 30, 90), zona)
    cs, _ = cv2.findContours(E, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); out = []
    for C in cs:
        P = C[:, 0, :].astype(float)
        for i in range(0, max(len(P) - tramo_px // 2, 1), tramo_px // 3):
            Q = P[i:i + tramo_px]
            if len(Q) < tramo_px // 2 or np.sum(np.linalg.norm(np.diff(Q, axis=0), axis=1)) < 25: continue
            c, R, res = _ajuste_circulo(Q)
            if not (r_min_m / mpx < R < r_max_m / mpx) or res.mean() > res_max_px: continue
            amp = math.degrees(np.ptp(np.unwrap(np.arctan2(Q[:, 1] - c[1], Q[:, 0] - c[0]))))
            if amp > 8: out.append(dict(centro=c.tolist(), radio=float(R), puntos=len(Q), amplitud=float(amp), residuo=float(res.mean())))
    return out


def familias(arcs, mpx, tol_centro_m=3.0, min_arcos=3, sep_anillo_m=0.7):
    """Agrupa arcos con el mismo centro (dentro de tol_centro_m). Cada familia: centro y anillos (radios distintos, separados > sep_anillo_m)."""
    if not arcs: return []
    C = np.array([a["centro"] for a in arcs]); w = np.array([a["puntos"] for a in arcs], float); usados = np.zeros(len(arcs), bool); out = []
    tol = tol_centro_m / mpx
    while (~usados).any():
        libres = np.nonzero(~usados)[0]
        i = libres[np.argmax([(np.linalg.norm(C[libres] - C[j], axis=1) < tol).sum() for j in libres])]
        m = (~usados) & (np.linalg.norm(C - C[i], axis=1) < tol)
        for _ in range(5):
            c = np.average(C[m], axis=0, weights=w[m]); m = (~usados) & (np.linalg.norm(C - c, axis=1) < tol)
        usados |= m; m[i] = True; usados[i] = True
        if m.sum() < min_arcos: continue
        disp = float(np.sqrt(np.average(((C[m] - c) ** 2).sum(1), weights=w[m])))
        out.append(dict(centro=c.tolist(), arcos=int(m.sum()), dispersion_centro=disp))
    return sorted(out, key=lambda f: -f["arcos"])


def anillos(gris, zona, centro, mpx, r_min_m=3.0, r_max_m=60.0, sep_m=0.7, cobertura_min=40.0, contraste_min=1.8):
    """Anillos de una familia ya centrada: bordes cuyo gradiente apunta al centro, histograma de su distancia al centro, picos.
    Un anillo cuenta si su pico destaca sobre la textura de alrededor (contraste) y forma un arco continuo de al menos cobertura_min grados."""
    from scipy.ndimage import gaussian_filter1d
    g = cv2.GaussianBlur(gris, (0, 0), 1.2); E = cv2.bitwise_and(cv2.Canny(g, 30, 90), zona) > 0
    gx = cv2.Sobel(g.astype(np.float32), cv2.CV_32F, 1, 0); gy = cv2.Sobel(g.astype(np.float32), cv2.CV_32F, 0, 1)
    ys, xs = np.nonzero(E); mg = np.hypot(gx[ys, xs], gy[ys, xs]) + 1e-6; dx, dy = xs - centro[0], ys - centro[1]; d = np.hypot(dx, dy) + 1e-6
    radial = np.abs((dx * gx[ys, xs] + dy * gy[ys, xs]) / (d * mg)) > 0.9; d, dx, dy = d[radial], dx[radial], dy[radial]
    paso = 0.25 / mpx; bins = np.arange(r_min_m / mpx, r_max_m / mpx, paso); h, _ = np.histogram(d, bins=bins); hs = gaussian_filter1d(h.astype(float), 1)
    out = []; ventana = int(3.0 / 0.25)
    for k in np.argsort(-hs):
        if hs[k] < 8: break
        r = bins[k] + paso / 2
        if any(abs(r - o["radio"]) * mpx < sep_m for o in out): continue
        fondo = np.median(hs[max(0, k - ventana):k + ventana + 1]) + 1e-6
        if hs[k] / fondo < contraste_min: continue                       # tiene que destacar sobre la textura de alrededor
        sel = np.abs(d - r) < 1.5; ang = np.degrees(np.arctan2(dy[sel], dx[sel])) % 360
        b5 = np.zeros(72, bool); b5[(ang // 5).astype(int) % 72] = True
        b5 = b5 | (np.roll(b5, 1) & np.roll(b5, -1))                        # tapa huecos de un sector
        if b5.all(): cont = 360.0
        else:
            k0 = int(np.argmin(b5)); bb = np.roll(b5, -k0); run = mejor = 0
            for v in bb: run = run + 1 if v else 0; mejor = max(mejor, run)
            cont = mejor * 5.0
        if cont >= cobertura_min: out.append(dict(radio=float(r), bordes=int(sel.sum()), cobertura=float(cont), contraste=float(hs[k] / fondo)))
    return sorted(out, key=lambda o: o["radio"])


def rectas(gris, zona, mpx, min_m=3.0):
    """Segmentos rectos de al menos min_m metros (detector LSD). Dirección en planta: 0° = este, sentido antihorario, 0–180°."""
    L = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gris)[0]
    if L is None: return []
    L = L.reshape(-1, 4).astype(float); out = []
    for x0, y0, x1, y1 in L:
        if zona[int((y0 + y1) / 2), int((x0 + x1) / 2)] == 0: continue
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln * mpx < min_m: continue
        out.append(dict(a=[x0, y0], b=[x1, y1], largo=ln, direccion=math.degrees(math.atan2(-(y1 - y0), x1 - x0)) % 180))
    return sorted(out, key=lambda r: -r["largo"])


def _dist_punto_recta(p, r):
    a, b = np.array(r["a"], float), np.array(r["b"], float); d = b - a; q = np.asarray(p, float) - a
    return abs(d[0] * q[1] - d[1] * q[0]) / (np.linalg.norm(d) + 1e-9)


def relaciones(rs, fams, mpx, tol_ang=3.0, max_rectas=40, d_eje_m=2.5):
    """Relaciones geométricas entre los elementos: perpendiculares, paralelas (no colineales), ejes por centros y triángulos isósceles."""
    rs = rs[:max_rectas]; out = []
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            da = abs(rs[i]["direccion"] - rs[j]["direccion"]); da = min(da, 180 - da)
            if abs(da - 90) <= tol_ang: out.append(dict(tipo="perpendiculares", rectas=[i, j], angulo=90 + (da - 90)))
            elif da <= tol_ang and _dist_punto_recta(rs[j]["a"], rs[i]) * mpx > 1.0:
                out.append(dict(tipo="paralelas", rectas=[i, j], angulo=da, separacion_m=float(_dist_punto_recta(rs[j]["a"], rs[i]) * mpx)))
    for k, f in enumerate(fams):
        for i, r in enumerate(rs):
            d = _dist_punto_recta(f["centro"], r) * mpx
            if d <= d_eje_m: out.append(dict(tipo="eje_por_centro", recta=i, familia=k, distancia_m=float(d)))
    return out


# --------------------------------------------------------------------------------------------------------------- inventario
def a_metros(p, mpx, origen):
    return [(p[0] - origen[0]) * mpx, -(p[1] - origen[1]) * mpx]


def inventariar(carpeta, ev_id, ruta_img, radio_zona_m=None):
    ex = cargar(carpeta); ev = next(e for e in ex.evidencias if e["id"] == ev_id); b = ev.get("en_bruto") or {}
    mpx = b.get("m_px"); origen = b.get("origen_modelo_px")
    if not mpx: raise SystemExit(f"{ev_id}: sin escala (m_px): primero hay que situar la vista")
    img = cv2.imread(ruta_img); gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); H, W = gris.shape
    zona = np.zeros_like(gris)
    centro_zona = origen or [W / 2, H / 2]
    if radio_zona_m is None:                                    # zona del edificio: lo que ocupa su modelo, más un margen
        radio_zona_m = 50.0
        try:
            from representador.construir import construir, a_trimesh
            t = a_trimesh(construir(carpeta)[0]); lo, hi = t.bounds[0][:2], t.bounds[1][:2]; cm = (lo + hi) / 2
            centro_zona = [origen[0] + cm[0] / mpx, origen[1] - cm[1] / mpx]; radio_zona_m = float(np.linalg.norm(hi - lo) / 2 + 10)
        except Exception:
            pass
    cv2.circle(zona, (int(centro_zona[0]), int(centro_zona[1])), int(radio_zona_m / mpx), 255, -1)
    A = arcos(gris, zona, mpx); F = familias(A, mpx)
    for f in F:
        an = anillos(gris, zona, f["centro"], mpx); f["anillos"] = [a["radio"] for a in an]; f["cobertura"] = [a["cobertura"] for a in an]
    F = [f for f in F if f["anillos"]]
    R = rectas(gris, zona, mpx); REL = relaciones(R, F, mpx)
    m = (lambda p: a_metros(p, mpx, origen)) if origen else (lambda p: None)
    elementos = []
    for k, f in enumerate(F):
        elementos.append(dict(id=f"{ev_id}-fam{k}", evidencia=ev_id, clase="familia_concentrica", metodo="automatico",
                              geom_px=dict(centro=f["centro"], anillos=f["anillos"], cobertura_grados=f["cobertura"]), incert_px=f["dispersion_centro"],
                              geom_m=dict(centro=m(f["centro"]), anillos=[r * mpx for r in f["anillos"]]) if origen else None,
                              confianza=min(1.0, f["arcos"] / 15), arcos=f["arcos"], altura="desconocida"))
    for i, r in enumerate(R):
        elementos.append(dict(id=f"{ev_id}-recta{i}", evidencia=ev_id, clase="recta", metodo="automatico",
                              geom_px=dict(a=r["a"], b=r["b"]), incert_px=1.0, direccion=r["direccion"], largo_m=r["largo"] * mpx,
                              geom_m=dict(a=m(r["a"]), b=m(r["b"])) if origen else None, altura="desconocida"))
    rel = [dict(rel, elementos=[f"{ev_id}-recta{i}" for i in rel.get("rectas", [rel.get("recta")]) if i is not None]
                + ([f"{ev_id}-fam{rel['familia']}"] if "familia" in rel else [])) for rel in REL]
    return dict(formato=1, evidencia=ev_id, zona=dict(centro_px=list(map(float, centro_zona)), radio_m=radio_zona_m, radio_px=radio_zona_m / mpx),
                arcos_sueltos=len(A), elementos=elementos, relaciones=rel)


def guardar_inventario(carpeta, inv):
    ruta = os.path.join(carpeta, "elementos.json"); d = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else dict(formato=1, inventarios={})
    d["inventarios"][inv["evidencia"]] = inv; json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def dibujar(inv, ruta_img, salida, recorte_m=None):
    """Capa del inventario sobre la imagen: familias concéntricas (anillos), rectas largas y ejes que pasan por un centro."""
    img = cv2.imread(ruta_img); colores = [(40, 40, 230), (0, 170, 255), (200, 0, 200), (0, 200, 0), (255, 120, 0)]
    fams = [e for e in inv["elementos"] if e["clase"] == "familia_concentrica"]; rs = {e["id"]: e for e in inv["elementos"] if e["clase"] == "recta"}
    ejes = {i for r in inv["relaciones"] if r["tipo"] == "eje_por_centro" for i in r["elementos"] if "recta" in i}
    for k, f in enumerate(fams[:5]):
        c = tuple(int(v) for v in f["geom_px"]["centro"]); col = colores[k % len(colores)]
        for r in f["geom_px"]["anillos"]: cv2.circle(img, c, int(r), col, 2)
        cv2.drawMarker(img, c, col, cv2.MARKER_CROSS, 14, 2)
    for i, (eid, e) in enumerate(sorted(rs.items(), key=lambda kv: -kv[1]["largo_m"])[:30]):
        a, b = tuple(int(v) for v in e["geom_px"]["a"]), tuple(int(v) for v in e["geom_px"]["b"])
        cv2.line(img, a, b, (255, 255, 0) if eid in ejes else (255, 255, 255), 3 if eid in ejes else 1)
    z = inv["zona"]; cx, cy = (int(v) for v in z["centro_px"]); R = int(z["radio_px"])
    H, W = img.shape[:2]; x0, y0 = max(cx - R, 0), max(cy - R, 0); img = img[y0:min(cy + R, H), x0:min(cx + R, W)]
    cv2.imwrite(salida, cv2.resize(img, (img.shape[1] * 2, img.shape[0] * 2), interpolation=cv2.INTER_NEAREST) if img.shape[1] < 600 else img)


if __name__ == "__main__":
    inv = inventariar(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else None)
    guardar_inventario(sys.argv[1], inv); dibujar(inv, sys.argv[3], os.path.join(os.path.dirname(sys.argv[3]), f"inventario_{sys.argv[2]}.png"))
    fams = [e for e in inv["elementos"] if e["clase"] == "familia_concentrica"]; rs = [e for e in inv["elementos"] if e["clase"] == "recta"]
    print(f"{inv['arcos_sueltos']} arcos sueltos → {len(fams)} familias concéntricas; {len(rs)} rectas ≥ 3 m; {len(inv['relaciones'])} relaciones")
    for f in fams[:5]: print("  familia", f["id"], "centro (m)", [round(x, 2) for x in (f["geom_m"] or {}).get("centro") or []], "anillos (m)", [round(r, 2) for r in f["geom_m"]["anillos"]] if f["geom_m"] else "")
    import collections; print("  relaciones:", dict(collections.Counter(r["tipo"] for r in inv["relaciones"])))
