"""Geometría descriptiva con puntos conocidos: abatir una cara y medir sobre ella. Sirve para cualquier edificio y cualquier foto.

La idea, en el orden en que lo haría un delineante:
  1. Cada pieza del tablero es una CAJA. Cada cara de la caja es un plano con dos ejes del edificio (la de frente: ancho y altura).
  2. Si de una cara se conocen puntos (sus esquinas, por las medidas que el tablero ya tiene) y se señalan esos mismos puntos en una
     foto, se puede ABATIR: llevar la cara a verdadera magnitud, vista de frente, sin saber nada de la cámara.
     (Cuatro puntos de un plano en dos vistas fijan la correspondencia entre ellas: es la homografía del plano.)
  3. Sobre la cara abatida, cualquier otro punto DE ESE PLANO se mide en metros: un hueco, una junta, dónde arranca otra pieza.
  4. Lo medido vuelve al tablero como medidas nuevas, con su margen. Su mecanismo es «abatimiento sobre esta foto con estas referencias»:
     hereda el error de los puntos de referencia, y el tablero lo sabe.

No hace falta situar la cámara ni conocer su lente (si la lente no deforma: un gran angular hay que corregirlo antes).
Solo vale para puntos que estén en el plano abatido. Lo que sobresale o se retira del plano se mide con otra cara o con otra foto.
"""
import numpy as np, cv2

# caras de una caja: nombre → (eje horizontal del plano, eje vertical, variables que dan sus cuatro esquinas)
CARAS = {"frente": ("X", "Z", ("x", "W", "z", "zt")), "lado": ("Y", "Z", ("y", "D", "z", "zt")), "cubierta": ("X", "Y", ("x", "W", "y", "D"))}
VAR_POS = {"X": ("x", "W"), "Y": ("y", "D"), "Z": ("z", "zt")}


def esquinas_de_cara(variables, pieza, cara):
    """Las cuatro esquinas de una cara, en metros sobre su plano, con el margen de cada coordenada. `variables`: las del informe del tablero.
    Devuelve None si falta alguna variable (esa cara aún no sirve de referencia). Orden: abajo-izq, abajo-der, arriba-der, arriba-izq."""
    V = {v["variable"]: v for v in variables if v["pieza"] == pieza}; eh, ev, nec = CARAS[cara]
    if any(k not in V or V[k]["min"] is None for k in nec): return None
    c = lambda k: (V[k]["min"] + V[k]["max"]) / 2; g = lambda k: (V[k]["max"] - V[k]["min"]) / 2
    (p, t), (q, s) = VAR_POS[eh], VAR_POS[ev]
    h0, h1 = c(p), c(p) + c(t); gh0, gh1 = g(p), g(p) + g(t)
    if ev == "Z": v0, v1, gv0, gv1 = c("z"), c("zt"), g("z"), g("zt")
    else: v0, v1, gv0, gv1 = c(q), c(q) + c(s), g(q), g(q) + g(s)
    return dict(puntos=[[h0, v0], [h1, v0], [h1, v1], [h0, v1]], margenes=[[gh0, gv0], [gh1, gv0], [gh1, gv1], [gh0, gv1]], ejes=(eh, ev),
                estados=[V[k]["estado"] for k in nec])


PLANO_DE = {"frente": "y", "lado": "x", "cubierta": "zt"}        # la coordenada que sitúa el plano de cada cara


def mismo_plano(variables, pieza_ref, cara, pieza, formas=None):
    """¿La cara `cara` de `pieza` está en el mismo plano que la de `pieza_ref`? Devuelve ("si" | "no" | "no_se_sabe", distancia en metros o None).
    Un cuerpo sin caras planas (redondo) nunca está «en el plano»: su contorno aparente no pertenece a él."""
    if formas and formas.get(pieza) not in (None, "prisma", "caja"): return "no", None
    k = PLANO_DE[cara]; V = {(v["pieza"], v["variable"]): v for v in variables}; a, b = V.get((pieza_ref, k)), V.get((pieza, k))
    if not a or not b or a["min"] is None or b["min"] is None or b["estado"] == "supuesta": return "no_se_sabe", None
    if b["min"] > a["max"] + 0.3 or b["max"] < a["min"] - 0.3: return "no", round(((b["min"] + b["max"]) - (a["min"] + a["max"])) / 2, 2)
    if (a["max"] - a["min"]) <= 1.0 and (b["max"] - b["min"]) <= 1.0: return "si", 0.0
    return "no_se_sabe", None


def abatir(px, m):
    """Correspondencia foto → plano a partir de puntos conocidos (≥ 4, no alineados). Devuelve la matriz y el error de ajuste en metros."""
    px, m = np.asarray(px, np.float64), np.asarray(m, np.float64)
    if len(px) < 4: raise ValueError("hacen falta al menos cuatro puntos conocidos del plano")
    H, _ = cv2.findHomography(px, m, 0)
    if H is None: raise ValueError("los puntos conocidos no definen el plano (¿están alineados?)")
    return H, float(np.abs(a_plano(H, px) - m).max())


def a_plano(H, px):
    q = np.c_[np.asarray(px, np.float64).reshape(-1, 2), np.ones(len(np.asarray(px).reshape(-1, 2)))] @ H.T
    return q[:, :2] / q[:, 2:3]


def medir_en_cara(ref_px, ref_m, puntos_px, ref_margen_m=None, ruido_px=1.0, n=300, semilla=0):
    """Posición en metros, sobre el plano abatido, de otros puntos de la foto, con su margen.
    El margen sale de repetir el abatimiento moviendo las referencias dentro de su incertidumbre (píxeles al señalar y metros de las
    esquinas conocidas): es lo que de verdad puede variar el resultado."""
    H, err = abatir(ref_px, ref_m); centro = a_plano(H, puntos_px)
    rng = np.random.default_rng(semilla); ref_px, ref_m = np.asarray(ref_px, float), np.asarray(ref_m, float); pts = np.asarray(puntos_px, float)
    gm = np.zeros_like(ref_m) if ref_margen_m is None else np.asarray(ref_margen_m, float); S = []
    for _ in range(n):
        try: Hk, _ = abatir(ref_px + rng.normal(0, ruido_px, ref_px.shape), ref_m + rng.uniform(-1, 1, ref_m.shape) * gm)
        except ValueError: continue
        S.append(a_plano(Hk, pts + rng.normal(0, ruido_px, pts.shape)))
    S = np.array(S); lo, hi = np.percentile(S, 2.5, axis=0), np.percentile(S, 97.5, axis=0)
    return dict(puntos=centro.tolist(), min=lo.tolist(), max=hi.tolist(), error_de_ajuste_m=err)


def medidas_para_el_tablero(estado, foto, pieza_ref, cara, ref_px, marcas, ruido_px=1.0, formas=None):
    """Abate la cara `cara` de `pieza_ref` (esquinas conocidas por el tablero, señaladas en la foto en `ref_px`) y devuelve medidas nuevas
    para el tablero. `marcas`: [{pieza, que: "izquierda"|"derecha"|"abajo"|"arriba", px: [x, y]}] — bordes de otras piezas que están en ese
    mismo plano. Con izquierda y derecha de una pieza salen su posición y su ancho; con abajo y arriba, su base y su coronación.
    Antes de medir se comprueba con el tablero si cada pieza marcada está en ese plano: si se sabe que NO, sus marcas se descartan; si no
    se sabe, sus medidas salen como supuesto («vale si está en el mismo plano»), que no cierra y se descarta solo si choca con otra medida."""
    E = esquinas_de_cara(estado["variables"], pieza_ref, cara)
    if E is None: return [], f"la cara «{cara}» de «{pieza_ref}» aún no tiene sus cuatro esquinas en el tablero"
    plano = {p: mismo_plano(estado["variables"], pieza_ref, cara, p, formas) for p in {m["pieza"] for m in marcas}}
    fuera = sorted(p for p, (r, _) in plano.items() if r == "no"); marcas = [m for m in marcas if plano[m["pieza"]][0] != "no"]
    aviso = (f"; no se miden {', '.join(fuera)}: no están en ese plano" if fuera else "")
    if not marcas: return [], "ninguna de las piezas marcadas está en el plano de esa cara" + aviso
    R = medir_en_cara(ref_px, E["puntos"], [m["px"] for m in marcas], E["margenes"], ruido_px); eh, ev = E["ejes"]; por = {}
    for m, lo, hi in zip(marcas, R["min"], R["max"]):
        k = 0 if m["que"] in ("izquierda", "derecha") else 1; por.setdefault(m["pieza"], {})[m["que"]] = (lo[k], hi[k])
    # lo que sale de abatir una cara se apoya en las medidas que dieron las esquinas de esa cara: junto a ellas no cuenta como fuente aparte
    apoyo = sorted({x for v in estado["variables"] if v["pieza"] == pieza_ref and v["variable"] in CARAS[cara][2] for x in v.get("mecanismos", [])} - {"convenio"})
    mec = f"abatimiento@{foto}:{pieza_ref}.{cara}"; base = dict(fuente=foto, metodo="abatimiento_con_puntos_conocidos", lector="abatir", mecanismo=mec, apoyada_en=apoyo); M = []
    def med(pieza, var, lo, hi):
        m = dict(base, id=f"{foto}:{pieza}.{var}", pieza=pieza, variable=var, min=float(lo), max=float(hi), valor=float((lo + hi) / 2))
        if plano[pieza][0] == "no_se_sabe": m.update(supuesto=True, condicion="vale si la pieza está en el mismo plano que la cara abatida; no se sabe")
        M.append(m)
    for pieza, b in por.items():
        (pos, tam) = VAR_POS[eh]
        if "izquierda" in b: med(pieza, pos, *b["izquierda"])
        if "izquierda" in b and "derecha" in b: med(pieza, tam, b["derecha"][0] - b["izquierda"][1], b["derecha"][1] - b["izquierda"][0])
        if ev == "Z":
            if "abajo" in b: med(pieza, "z", *b["abajo"])
            if "arriba" in b: med(pieza, "zt", *b["arriba"])
        else:
            (pos, tam) = VAR_POS[ev]
            if "abajo" in b: med(pieza, pos, *b["abajo"])
            if "abajo" in b and "arriba" in b: med(pieza, tam, b["arriba"][0] - b["abajo"][1], b["arriba"][1] - b["abajo"][0])
    return M, f"cara abatida con un error de ajuste de {R['error_de_ajuste_m']:.2f} m" + aviso


# ---------- curvas planas: se abaten punto a punto y se reconocen en verdadera magnitud ----------
def _recta(P):
    c = P.mean(0); _, _, vt = np.linalg.svd(P - c); n = vt[1]; return dict(tipo="recta", parametros=dict(punto=c.tolist(), direccion=vt[0].tolist())), np.abs((P - c) @ n)


def _circunferencia(P):
    A = np.c_[2 * P, np.ones(len(P))]; s, *_ = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None); c = s[:2]; r = float(np.sqrt(max(s[2] + c @ c, 0)))
    return dict(tipo="circunferencia", parametros=dict(centro=c.tolist(), radio=r)), np.abs(np.linalg.norm(P - c, axis=1) - r)


def _parabola(P):
    """Parábola de eje cualquiera: se prueba cada dirección del eje y se queda la que mejor ajusta."""
    mejor = None
    for g in np.arange(0, 180, 1.0):
        t = np.radians(g); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); Q = P @ R.T
        if np.ptp(Q[:, 0]) < 1e-6: continue
        k = np.polyfit(Q[:, 0], Q[:, 1], 2); res = np.abs(np.polyval(k, Q[:, 0]) - Q[:, 1]) / np.sqrt(1 + np.polyval(np.polyder(k), Q[:, 0]) ** 2)
        if mejor is None or res.mean() < mejor[1].mean(): mejor = (dict(tipo="parabola", parametros=dict(giro_del_eje_grados=float(g), coeficientes=k.tolist())), res)
    return mejor


def _elipse(P):
    if len(P) < 6: return None
    try: (cx, cy), (d1, d2), ang = cv2.fitEllipse(P.astype(np.float32).reshape(-1, 1, 2))
    except cv2.error: return None
    a, b = d1 / 2, d2 / 2
    if not (np.isfinite([a, b, cx, cy]).all() and a > 1e-6 and b > 1e-6): return None
    t = np.radians(ang); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); Q = (P - [cx, cy]) @ R.T
    r = np.sqrt((Q[:, 0] / a) ** 2 + (Q[:, 1] / b) ** 2); res = np.abs(1 - 1 / np.maximum(r, 1e-9)) * np.linalg.norm(Q, axis=1)
    return dict(tipo="elipse", parametros=dict(centro=[float(cx), float(cy)], semiejes=[float(max(a, b)), float(min(a, b))], giro_grados=float(ang))), res


SIMPLEZA = ["recta", "circunferencia", "parabola", "elipse"]          # de menos a más números libres: 2, 3, 4, 5


def reconocer_curva(puntos_m, suelo_m=0.02, holgura=1.25):
    """Qué curva es, ya en verdadera magnitud. Gana la más simple cuyo ajuste no sea claramente peor que el mejor (misma regla que en las
    formas). Devuelve también la luz (cuerda entre extremos) y la flecha (lo que se separa de esa cuerda), que valen para cualquier curva."""
    P = np.asarray(puntos_m, float); C = [c for c in (_recta(P), _circunferencia(P), _parabola(P), _elipse(P)) if c]
    rms = {c[0]["tipo"]: float(np.sqrt((c[1] ** 2).mean())) for c in C}; mejor = min(rms.values()); tope = max(holgura * mejor, suelo_m)
    elegido = next(c for t in SIMPLEZA for c in C if c[0]["tipo"] == t and rms[t] <= tope)
    a, b = P[0], P[-1]; cuerda = b - a; L = float(np.linalg.norm(cuerda)); n = np.array([-cuerda[1], cuerda[0]]) / max(L, 1e-9)
    return dict(elegido[0], ajuste_m=round(rms[elegido[0]["tipo"]], 4), candidatos={k: round(v, 4) for k, v in rms.items()}, luz_m=round(L, 3), flecha_m=round(float(np.abs((P - a) @ n).max()), 3))


def abatir_curva(ref_px, ref_m, curva_px, ref_margen_m=None, ruido_px=1.0, n=120, semilla=0):
    """Una curva contenida en el plano de referencia: se abaten sus puntos uno a uno, se unen y se reconoce qué curva es.
    El margen de sus medidas (radio, luz, flecha) sale de repetirlo moviendo las referencias y los puntos dentro de su incertidumbre."""
    H, err = abatir(ref_px, ref_m); P = a_plano(H, curva_px); R = reconocer_curva(P)
    rng = np.random.default_rng(semilla); rp, rm, cp = np.asarray(ref_px, float), np.asarray(ref_m, float), np.asarray(curva_px, float)
    gm = np.zeros_like(rm) if ref_margen_m is None else np.asarray(ref_margen_m, float); S = {"luz_m": [], "flecha_m": [], "radio": []}
    for _ in range(n):
        try: Hk, _ = abatir(rp + rng.normal(0, ruido_px, rp.shape), rm + rng.uniform(-1, 1, rm.shape) * gm)
        except ValueError: continue
        Pk = a_plano(Hk, cp + rng.normal(0, ruido_px, cp.shape)); rk = reconocer_curva(Pk); S["luz_m"].append(rk["luz_m"]); S["flecha_m"].append(rk["flecha_m"])
        S["radio"].append(_circunferencia(Pk)[0]["parametros"]["radio"])
    R["margenes"] = {k: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)] for k, v in S.items() if v and (k != "radio" or R["tipo"] == "circunferencia")}
    R["puntos_m"] = np.round(P, 3).tolist(); R["error_de_ajuste_de_la_referencia_m"] = err
    return R


# ---------- abatimientos guardados de un proyecto ----------
def ejecutar(carpeta):
    """Lee `<proyecto>/abatimientos.json` (qué cara se abate en qué foto, con qué puntos señalados) y devuelve lo medido, con su margen y,
    si se da un valor de otra fuente con el que comparar, si cuadran. Las fotos no hacen falta: bastan los píxeles señalados."""
    import json, os
    A = json.load(open(os.path.join(carpeta, "abatimientos.json"), encoding="utf-8")); out = []
    for a in A["abatimientos"]:
        ref_m = [r[:2] for r in a["referencia_m"]]; gm = [r[2:4] if len(r) >= 4 else [0, 0] for r in a["referencia_m"]]
        R = medir_en_cara(a["referencia_px"], ref_m, [p["px"] for p in a["puntos"]], gm, ruido_px=a.get("error_al_senalar_px", 2.0)); filas = []
        for p, c, lo, hi in zip(a["puntos"], R["puntos"], R["min"], R["max"]):
            k = 0 if p["mide"] == "a_lo_ancho" else 1; f = dict(nombre=p["nombre"], mide=p["mide"], valor_m=round(c[k], 2), min=round(lo[k], 2), max=round(hi[k], 2))
            if "comparar" in p:
                q = p["comparar"]; f.update(otra_fuente=q["de"], otra_min=q["min"], otra_max=q["max"], cuadra=bool(lo[k] <= q["max"] and hi[k] >= q["min"]))
            filas.append(f)
        out.append(dict(foto=a["foto"], cara=a["cara"], medidas=filas))
    return out


if __name__ == "__main__":
    import json, os, sys
    R = ejecutar(sys.argv[1]); json.dump(dict(formato=1, resultados=R), open(os.path.join(sys.argv[1], "abatimientos_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in R:
        print(f"Foto «{r['foto']}», cara abatida: {r['cara']}")
        for f in r["medidas"]:
            t = f"  {f['nombre']}: {f['valor_m']:.1f} m (entre {f['min']:.1f} y {f['max']:.1f})"
            if "cuadra" in f: t += f" — {f['otra_fuente']} dice {f['otra_min']:.1f}–{f['otra_max']:.1f}: " + ("cuadra" if f["cuadra"] else "NO cuadra")
            print(t)


# ---------- de una cara a la contigua por la arista común (la charnela) ----------
def punto_de_fuga(segmentos):
    """Punto donde se cortan varias rectas de la foto que en el edificio son paralelas. `segmentos`: [[[x0, y0], [x1, y1]], …], al menos dos.
    Devuelve el punto (puede estar muy lejos si las rectas son casi paralelas también en la foto)."""
    L = []
    for a, b in segmentos:
        l = np.cross([a[0], a[1], 1.0], [b[0], b[1], 1.0]); L.append(l / np.hypot(l[0], l[1]))
    _, _, vt = np.linalg.svd(np.array(L)); v = vt[-1]
    if abs(v[2]) < 1e-12: return np.array([v[0] * 1e12, v[1] * 1e12])
    return v[:2] / v[2]


def centro_optico(v1, v2, v3):
    """El punto de la foto por donde pasaba el eje de la cámara: el ortocentro del triángulo de tres puntos de fuga de direcciones
    perpendiculares entre sí (ancho, fondo y vertical de una caja). Devuelve (punto, focal en px)."""
    v1, v2, v3 = (np.asarray(v, float) for v in (v1, v2, v3))
    A = np.array([v2 - v3, v1 - v3]); b = np.array([(v2 - v3) @ v1, (v1 - v3) @ v2]); p = np.linalg.solve(A, b)        # alturas del triángulo
    f2 = -((v1 - p) @ (v2 - p))
    if f2 <= 0: raise ValueError("esas tres direcciones no pueden ser perpendiculares entre sí en una foto normal")
    return p, float(np.sqrt(f2))


def foto_recortada(centro, tamano_imagen, tolerancia=0.08):
    """¿El eje de la cámara cae lejos del centro de la imagen? Si se aparta más de `tolerancia` × diagonal, la foto es un recorte
    descentrado (o una toma con desplazamiento de óptica). Devuelve (sí/no, cuánto se aparta como fracción de la diagonal)."""
    W, H = tamano_imagen; d = float(np.hypot(centro[0] - W / 2, centro[1] - H / 2) / np.hypot(W, H)); return d > tolerancia, round(d, 3)


def proporcion_de_rectangulo(esquinas_px, tamano_imagen, centro=None):
    """Proporción lado1 / lado2 de un rectángulo visto en perspectiva, a partir de sus cuatro esquinas en la foto.
    Orden de las esquinas: A, B, C, D recorriendo el contorno; lado1 = AB (la arista conocida), lado2 = BC.
    Se apoya en que el rectángulo tiene ángulos rectos y en que la foto no está recortada ni deformada (el eje de la cámara pasa por el
    centro de la imagen). Si la foto es un recorte, el resultado no vale salvo que se dé el `centro` verdadero (ver centro_optico).
    Devuelve (proporción, focal en px)."""
    W, H = tamano_imagen; cx, cy = (W / 2, H / 2) if centro is None else centro      # `centro`: el eje de la cámara, si se ha podido calcular
    A, B, C, D = [np.array([p[0] - cx, p[1] - cy, 1.0]) for p in esquinas_px]
    m1, m2, m3, m4 = A, B, D, C                                   # m1 —lado1→ m2 ; m1 —lado2→ m3 ; m4 opuesta a m1
    k2 = np.dot(np.cross(m1, m4), m3) / np.dot(np.cross(m2, m4), m3); k3 = np.dot(np.cross(m1, m4), m2) / np.dot(np.cross(m3, m4), m2)
    n2, n3 = k2 * m2 - m1, k3 * m3 - m1
    if abs(n2[2]) < 1e-9 or abs(n3[2]) < 1e-9:                    # sin perspectiva apreciable en algún lado
        return float(np.hypot(n2[0], n2[1]) / np.hypot(n3[0], n3[1])), None
    f2 = -(n2[0] * n3[0] + n2[1] * n3[1]) / (n2[2] * n3[2])
    if f2 <= 0: raise ValueError("las esquinas señaladas no corresponden a un rectángulo visto por una cámara sin recortar")
    r2 = (n2[0] ** 2 + n2[1] ** 2 + f2 * n2[2] ** 2) / (n3[0] ** 2 + n3[1] ** 2 + f2 * n3[2] ** 2)
    return float(np.sqrt(r2)), float(np.sqrt(f2))


def lado_por_charnela(esquinas_px, tamano_imagen, largo_conocido_m, margen_largo_m=0.0, ruido_px=1.0, n=300, semilla=0, verticales=None):
    """El otro lado de una cara rectangular, conocido el largo de la arista que comparte con una cara ya medida. Con su margen.
    `verticales`: dos o más aristas verticales de la caja señaladas en la foto ([[pie, cabeza], …]). Con ellas se calcula por dónde pasaba
    el eje de la cámara: se sabe si la foto está recortada y, si lo está, se corrige. Sin ellas se supone que no lo está, y se dice."""
    P = np.asarray(esquinas_px, float); rng = np.random.default_rng(semilla); info = dict(recorte="sin comprobar: faltan aristas verticales señaladas"); c0 = None
    def centro_de(Q, Vs):
        v1 = punto_de_fuga([[Q[0], Q[1]], [Q[3], Q[2]]]); v2 = punto_de_fuga([[Q[1], Q[2]], [Q[0], Q[3]]]); return centro_optico(v1, v2, punto_de_fuga(Vs))[0]
    if verticales is not None and len(verticales) >= 2:
        V = np.asarray(verticales, float)
        try:
            c0 = centro_de(P, V); rec, d = foto_recortada(c0, tamano_imagen)
            info = dict(recorte="la foto está recortada o descentrada; se ha corregido" if rec else "la foto no está recortada", eje_de_camara_px=[round(float(c0[0]), 1), round(float(c0[1]), 1)], apartado_del_centro=d)
        except (ValueError, np.linalg.LinAlgError): info = dict(recorte="no se ha podido comprobar: las aristas señaladas no dan tres direcciones perpendiculares"); c0 = None
    r, f = proporcion_de_rectangulo(P, tamano_imagen, c0); S = []
    for _ in range(n):
        Q = P + rng.normal(0, ruido_px, P.shape)
        try:
            ck = centro_de(Q, V + rng.normal(0, ruido_px, V.shape)) if c0 is not None else None
            rk, _ = proporcion_de_rectangulo(Q, tamano_imagen, ck)
        except (ValueError, np.linalg.LinAlgError): continue
        S.append((largo_conocido_m + rng.uniform(-1, 1) * margen_largo_m) / rk)
    if len(S) < n / 2: raise ValueError("con ese error al señalar, la mitad de las veces las esquinas no dan un rectángulo: la foto no sirve para esto")
    return dict(valor_m=float(largo_conocido_m / r), min=float(np.percentile(S, 2.5)), max=float(np.percentile(S, 97.5)), focal_px=f, **info)
