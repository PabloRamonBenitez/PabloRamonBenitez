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
import math
import numpy as np, cv2

# caras de una caja: nombre → (eje horizontal del plano, eje vertical, variables que dan sus cuatro esquinas)
CARAS = {"frente": ("X", "Z", ("x", "W", "z", "zt")), "lado": ("Y", "Z", ("y", "D", "z", "zt")), "cubierta": ("X", "Y", ("x", "W", "y", "D"))}
VAR_POS = {"X": ("x", "W"), "Y": ("y", "D"), "Z": ("z", "zt")}


def esquinas_de_cara(variables, pieza, cara):
    """Las cuatro esquinas de una cara, en metros sobre su plano, con el margen de cada coordenada. `variables`: las del informe del tablero.
    Devuelve None si falta alguna variable o si alguna es solo un supuesto: esa cara aún no sirve de referencia, porque lo que se abatiera
    sobre ella saldría como medida firme sin serlo (lo mismo que pide Tablero.caras_atadas). Orden: abajo-izq, abajo-der, arriba-der,
    arriba-izq."""
    V = {v["variable"]: v for v in variables if v["pieza"] == pieza}; eh, ev, nec = CARAS[cara]
    if any(k not in V or V[k]["min"] is None or V[k].get("estado") not in ("acotada", "cerrada") for k in nec): return None
    c = lambda k: (V[k]["min"] + V[k]["max"]) / 2; g = lambda k: (V[k]["max"] - V[k]["min"]) / 2
    (p, t), (q, s) = VAR_POS[eh], VAR_POS[ev]
    h0, h1 = c(p), c(p) + c(t); gh0, gh1 = g(p), g(p) + g(t)
    if ev == "Z": v0, v1, gv0, gv1 = c("z"), c("zt"), g("z"), g("zt")
    else: v0, v1, gv0, gv1 = c(q), c(q) + c(s), g(q), g(q) + g(s)
    return dict(puntos=[[h0, v0], [h1, v0], [h1, v1], [h0, v1]], margenes=[[gh0, gv0], [gh1, gv0], [gh1, gv1], [gh0, gv1]], ejes=(eh, ev),
                estados=[V[k]["estado"] for k in nec])


PLANO_DE = {"frente": "y", "lado": "x", "cubierta": "zt"}        # la coordenada que sitúa el plano de cada cara


def mismo_plano(variables, pieza_ref, cara, pieza, formas=None, en_cara=None):
    """¿La cara `cara` de `pieza` está en el mismo plano que la de `pieza_ref`? Devuelve ("si" | "no" | "no_se_sabe", distancia en metros o None).
    Contesta lo mismo se tome la referencia que se tome. Un cuerpo sin caras planas (redondo) nunca está «en el plano»: su contorno
    aparente no pertenece a él. Una pieza declarada EN esa cara (en_cara: {pieza: (dentro de qué pieza, en qué cara)}; un hueco, una
    ventana, una banda de una fachada) está en el plano por definición, y también dos piezas declaradas en la misma cara."""
    planas = lambda q: not formas or formas.get(q) in (None, "prisma", "caja")
    if not planas(pieza) or not planas(pieza_ref): return "no", None
    if en_cara:
        dp, dr = tuple(en_cara.get(pieza) or ()), tuple(en_cara.get(pieza_ref) or ())
        if dp == (pieza_ref, cara) or dr == (pieza, cara) or (dp and dp == dr and dp[1] == cara): return "si", 0.0
    k = PLANO_DE[cara]; V = {(v["pieza"], v["variable"]): v for v in variables}; a, b = V.get((pieza_ref, k)), V.get((pieza, k))
    def lejos(c, d):                                                 # de c se sabe el rango; de d solo un límite, que puede bastar para saber que NO están en el mismo plano
        return bool(c and d and c["min"] is not None and d["min"] is None and ((d.get("al_menos") is not None and d["al_menos"] > c["max"] + 0.3) or (d.get("como_mucho") is not None and d["como_mucho"] < c["min"] - 0.3)))
    if lejos(a, b) or lejos(b, a): return "no", None
    if not a or not b or a["min"] is None or b["min"] is None or "supuesta" in (a["estado"], b["estado"]): return "no_se_sabe", None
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


def medidas_para_el_tablero(estado, foto, pieza_ref, cara, ref_px, marcas, ruido_px=1.0, formas=None, en_cara=None, margen_extra_m=None):
    """Abate la cara `cara` de `pieza_ref` (esquinas conocidas por el tablero, señaladas en la foto en `ref_px` en este orden: abajo
    izquierda, abajo derecha, arriba derecha, arriba izquierda) y devuelve medidas nuevas para el tablero. `marcas`: [{pieza, que, px}]
    con `que` = "izquierda" | "derecha" | "abajo" | "arriba" | "centro": bordes (o el centro, a lo ancho) de otras piezas que están en ese
    mismo plano. Con izquierda y derecha salen su posición y su ancho; con el centro, solo dónde está su centro; con abajo y arriba, su base
    y su coronación. margen_extra_m: por esquina, [a lo ancho, en alto] que se suma al margen que da el tablero, cuando quien señaló sabe
    que esa esquina no se ve bien (p. ej. el pie de una fachada en una calle en cuesta).
    Antes de medir se comprueba con el tablero si cada pieza marcada está en ese plano: si se sabe que NO, sus marcas se descartan; si no
    se sabe, sus medidas salen como supuesto («vale si está en el mismo plano»), que no cierra y se descarta solo si choca con otra medida.
    Una pieza declarada en esa cara (en_cara) está en el plano."""
    E = esquinas_de_cara(estado["variables"], pieza_ref, cara)
    if E is None: return [], f"la cara «{cara}» de «{pieza_ref}» aún no tiene sus cuatro esquinas medidas en el tablero (un supuesto no sirve de referencia)"
    if margen_extra_m: E = dict(E, margenes=(np.asarray(E["margenes"], float) + np.asarray(margen_extra_m, float)).tolist())
    plano = {p: mismo_plano(estado["variables"], pieza_ref, cara, p, formas, en_cara) for p in {m["pieza"] for m in marcas}}
    fuera = sorted(p for p, (r, _) in plano.items() if r == "no"); marcas = [m for m in marcas if plano[m["pieza"]][0] != "no"]
    aviso = (f"; no se miden {', '.join(fuera)}: no están en ese plano" if fuera else "")
    if not marcas: return [], "ninguna de las piezas marcadas está en el plano de esa cara" + aviso
    R = medir_en_cara(ref_px, E["puntos"], [m["px"] for m in marcas], E["margenes"], ruido_px); eh, ev = E["ejes"]; por = {}
    for m, lo, hi in zip(marcas, R["min"], R["max"]):
        k = 0 if m["que"] in ("izquierda", "derecha", "centro") else 1; por.setdefault(m["pieza"], {})[m["que"]] = (lo[k], hi[k])
    # lo que sale de abatir una cara se apoya en las medidas que dieron las esquinas de esa cara: junto a ellas no cuenta como fuente aparte
    apoyo = sorted({x for v in estado["variables"] if v["pieza"] == pieza_ref and v["variable"] in CARAS[cara][2] for x in v.get("mecanismos", [])} - {"convenio"})
    mec = f"abatimiento@{foto}:{pieza_ref}.{cara}"; base = dict(fuente=foto, metodo="abatimiento_con_puntos_conocidos", lector="abatir", mecanismo=mec, apoyada_en=apoyo); M = []
    def med(pieza, var, lo, hi):
        m = dict(base, id=f"{foto}:{pieza}.{var}", pieza=pieza, variable=var, min=float(lo), max=float(hi), valor=float((lo + hi) / 2))
        if plano[pieza][0] == "no_se_sabe": m.update(supuesto=True, condicion="vale si la pieza está en el mismo plano que la cara abatida; no se sabe")
        M.append(m)
    for pieza, b in por.items():
        (pos, tam) = VAR_POS[eh]
        if "centro" in b: med(pieza, {"x": "xc", "y": "yc"}[pos], *b["centro"])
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
# La primera versión (esquinas de la cara escritas a mano y un informe aparte, `abatimientos_resultado.json`) se retiró el 05/12/2026:
# lo abatido entra ahora en el tablero por al_tablero.construir, con las esquinas que el propio tablero conoce, y allí se contrasta
# con todo lo demás (si choca con otra fuente, sale como contradicción).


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


def punto_principal_por_fugas(v1, v2, v3):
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
    centro de la imagen). Si la foto es un recorte, el resultado no vale salvo que se dé el `centro` verdadero (ver punto_principal_por_fugas).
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
        v1 = punto_de_fuga([[Q[0], Q[1]], [Q[3], Q[2]]]); v2 = punto_de_fuga([[Q[1], Q[2]], [Q[0], Q[3]]]); return punto_principal_por_fugas(v1, v2, punto_de_fuga(Vs))[0]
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


# ---------- afinar lo señalado contra los bordes de la imagen ----------
def ajustar_a_bordes(gris, esquinas_px, radio=6.0, muestras=40):
    """Quien señala una cara lo hace con unos píxeles de error. Aquí cada lado se lleva al borde más marcado que haya cerca de él (a menos
    de `radio` píxeles) y las esquinas salen de cruzar los cuatro lados. Devuelve las esquinas afinadas y, por lado, cuánto se ha movido,
    lo recto que es el borde encontrado (dispersión en píxeles) y si es de fiar. Un lado sin borde claro se deja donde se señaló."""
    import cv2
    g = cv2.GaussianBlur(np.asarray(gris, np.float32), (0, 0), 1.0); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1)
    P = np.asarray(esquinas_px, float); n = len(P); rectas, info = [], []; h, w = g.shape
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; d = (b - a) / np.linalg.norm(b - a); nor = np.array([-d[1], d[0]]); pts = []
        for t in np.linspace(0.12, 0.88, muestras):
            c = a + t * (b - a); ss = np.arange(-radio, radio + 0.5, 0.5); q = c[None, :] + ss[:, None] * nor[None, :]
            xi = np.clip(np.round(q[:, 0]).astype(int), 0, w - 1); yi = np.clip(np.round(q[:, 1]).astype(int), 0, h - 1)
            fuerza = np.abs(gx[yi, xi] * nor[0] + gy[yi, xi] * nor[1]) * np.exp(-0.5 * (ss / (0.6 * radio)) ** 2)     # el cambio a través del lado, mejor cuanto más cerca de lo señalado
            k = int(np.argmax(fuerza))
            if fuerza[k] > 4.0: pts.append(q[k])
        if len(pts) < muestras // 3:
            rectas.append((a, d)); info.append(dict(lado=i, fiable=False, movido_px=0.0, motivo="no hay un borde claro cerca")); continue
        pts = np.array(pts, np.float32); vx, vy, x0, y0 = cv2.fitLine(pts, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel(); p0, dd = np.array([x0, y0], float), np.array([vx, vy], float)
        res = np.abs((pts - p0) @ np.array([-dd[1], dd[0]])); disp = float(np.median(res)); mov = float(abs((p0 - a) @ nor))
        rectas.append((p0, dd)); info.append(dict(lado=i, fiable=disp <= 1.5, movido_px=round(mov, 1), dispersion_px=round(disp, 2), puntos=len(pts)))
    out = []
    for i in range(n):                                             # la esquina i es el cruce del lado anterior con el lado i
        (p1, d1), (p2, d2) = rectas[i - 1], rectas[i]; A = np.array([d1, -d2]).T
        out.append((p1 + np.linalg.solve(A, p2 - p1)[0] * d1).tolist() if abs(np.linalg.det(A)) > 1e-9 else P[i].tolist())
    return out, info


# ---------- una caja vista en esquina: perspectiva de dos o de tres puntos de fuga ----------
def _proporcion_con_camara(esquinas_px, centro, f):
    """lado1 / lado2 de un rectángulo (A, B, C, D; lado1 = AB, lado2 = BC) cuando ya se sabe el eje de la cámara y su focal."""
    A, B, C, D = [np.array([p[0] - centro[0], p[1] - centro[1], 1.0]) for p in esquinas_px]; m1, m2, m3, m4 = A, B, D, C
    k2 = np.dot(np.cross(m1, m4), m3) / np.dot(np.cross(m2, m4), m3); k3 = np.dot(np.cross(m1, m4), m2) / np.dot(np.cross(m3, m4), m2); n2, n3 = k2 * m2 - m1, k3 * m3 - m1
    return float(np.sqrt((n2[0] ** 2 + n2[1] ** 2 + f * f * n2[2] ** 2) / (n3[0] ** 2 + n3[1] ** 2 + f * f * n3[2] ** 2)))


def _arista_comun(F, L):
    """Las dos caras comparten una arista vertical: a la izquierda de la de frente (y derecha de la otra) o al revés. Devuelve la cara
    del costado recorrida empezando por esa arista (pie, cabeza, cabeza lejana, pie lejano) y las tres verticales de la caja."""
    F, L = np.asarray(F, float), np.asarray(L, float)
    if np.linalg.norm(F[0] - L[1]) + np.linalg.norm(F[3] - L[2]) <= np.linalg.norm(F[1] - L[0]) + np.linalg.norm(F[2] - L[3]):
        return np.array([L[1], L[2], L[3], L[0]]), [[L[0], L[3]], [F[0], F[3]], [F[1], F[2]]]
    return np.array([L[0], L[3], L[2], L[1]]), [[F[0], F[3]], [F[1], F[2]], [L[1], L[2]]]


def caras_por_fugas(gris, frente_px, lado_px, radio=5.0):
    """Cuando el pie de la caja no se ve (lo tapa otra cosa), basta un punto cualquiera de la arista común: desde él, el borde de abajo de
    cada cara se traza hacia su punto de fuga, como se haría a mano. Los lados que sí se ven se afinan contra los bordes de la imagen.
    Devuelve las dos caras completas: una banda de la caja de la misma altura en las dos."""
    F, _ = ajustar_a_bordes(gris, frente_px, radio); L, _ = ajustar_a_bordes(gris, lado_px, radio); F, L = np.array(F), np.array(L)
    v1, _ = fuga_de_cara(gris, frente_px); v2, _ = fuga_de_cara(gris, lado_px); F0, L0 = np.asarray(frente_px, float), np.asarray(lado_px, float)
    corte = lambda p, q, r, t: p + np.linalg.solve(np.array([q - p, -(t - r)]).T, r - p)[0] * (q - p)       # cruce de la recta pq con la recta rt
    izq = np.linalg.norm(F0[0] - L0[1]) + np.linalg.norm(F0[3] - L0[2]) <= np.linalg.norm(F0[1] - L0[0]) + np.linalg.norm(F0[2] - L0[3])
    if izq:                                                         # arista común: izquierda de la de frente, derecha de la del costado
        B = corte(F[0], F[3], F0[0], F0[0] + np.array([1.0, 0.0])); F[0] = L[1] = B; F[1] = corte(B, v1, F[1], F[2]); L[0] = corte(B, v2, L[0], L[3])
    else:
        B = corte(F[1], F[2], F0[1], F0[1] + np.array([1.0, 0.0])); F[1] = L[0] = B; F[0] = corte(B, v1, F[0], F[3]); L[1] = corte(B, v2, L[1], L[2])
    return F.tolist(), L.tolist()


def camara_de_caja(frente_px, lado_px, tamano_imagen, paralelas_grados=0.6):
    """Eje y focal de la cámara a partir de una caja vista en esquina (dos caras verticales contiguas; cada una: abajo-izq, abajo-der,
    arriba-der, arriba-izq). Dos casos, los dos de la geometría descriptiva:
      - tres puntos de fuga (las verticales también convergen): el eje pasa por el ortocentro del triángulo de fugas;
      - dos puntos de fuga (verticales paralelas en la foto: tomada a nivel o con las verticales corregidas, como casi toda la fotografía
        de arquitectura): el eje está sobre la línea del horizonte; se supone que la foto no está recortada a lo ancho.
    Devuelve dict(centro, focal, tipo, horizonte_y)."""
    F, L = np.asarray(frente_px, float), np.asarray(lado_px, float)
    v1 = punto_de_fuga([[F[0], F[1]], [F[3], F[2]]]); v2 = punto_de_fuga([[L[0], L[1]], [L[3], L[2]]]); _, V = _arista_comun(F, L)
    ang = [math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) for a, b in V]
    if max(ang) - min(ang) < paralelas_grados:
        d = (v2 - v1) / np.linalg.norm(v2 - v1); c = np.array([tamano_imagen[0] / 2.0, tamano_imagen[1] / 2.0]); p = v1 + ((c - v1) @ d) * d; f2 = -((v1 - p) @ (v2 - p))
        if f2 <= 0: raise ValueError("los dos puntos de fuga caen al mismo lado del centro: esas dos caras no pueden ser perpendiculares en una foto sin recortar")
        return dict(centro=p, focal=float(np.sqrt(f2)), tipo="dos puntos de fuga (verticales paralelas)", horizonte_y=float(p[1]))
    p, f = punto_principal_por_fugas(v1, v2, punto_de_fuga(V)); return dict(centro=p, focal=f, tipo="tres puntos de fuga", horizonte_y=None)


def medir_caja(frente_px, lado_px, tamano_imagen, ancho_m, margen_ancho_m=0.0, ruido_px=1.5, n=400, semilla=0, holgura_centro=0.05):
    """Alto y fondo de una caja vista en esquina, conocido el ancho de su cara de frente. Con margen: se repite moviendo las esquinas dentro
    del error de señalar, el ancho dentro de su margen y, en perspectiva de dos puntos de fuga, el eje de la cámara a lo largo del horizonte
    (por si la foto está recortada a lo ancho hasta `holgura_centro` × ancho de la imagen)."""
    rng = np.random.default_rng(semilla); F0, L0 = np.asarray(frente_px, float), np.asarray(lado_px, float); S = []; cam0 = camara_de_caja(F0, L0, tamano_imagen)
    def una(F, L, W, corr):
        cam = camara_de_caja(F, L, tamano_imagen); p = np.array(cam["centro"], float)
        if cam["horizonte_y"] is not None and corr:
            p = p + np.array([corr, 0.0]); v1 = punto_de_fuga([[F[0], F[1]], [F[3], F[2]]]); v2 = punto_de_fuga([[L[0], L[1]], [L[3], L[2]]]); f2 = -((v1 - p) @ (v2 - p))
            if f2 <= 0: raise ValueError
            cam = dict(cam, centro=p, focal=float(np.sqrt(f2)))
        H = W / _proporcion_con_camara(F, cam["centro"], cam["focal"]); D = H / _proporcion_con_camara(_arista_comun(F, L)[0], cam["centro"], cam["focal"]); return H, D
    H0, D0 = una(F0, L0, ancho_m, 0.0)
    for _ in range(n):
        try: S.append(una(F0 + rng.normal(0, ruido_px, F0.shape), L0 + rng.normal(0, ruido_px, L0.shape), ancho_m + rng.uniform(-1, 1) * margen_ancho_m, rng.uniform(-1, 1) * holgura_centro * tamano_imagen[0]))
        except (ValueError, np.linalg.LinAlgError): continue
    if len(S) < n / 2: raise ValueError("con ese error al señalar, la mitad de las veces las dos caras no dan una caja: la foto no sirve para esto")
    S = np.array(S); q = lambda k, a: float(np.percentile(S[:, k], a))
    return dict(alto=dict(valor=H0, min=q(0, 2.5), max=q(0, 97.5)), fondo=dict(valor=D0, min=q(1, 2.5), max=q(1, 97.5)), focal_px=cam0["focal"], tipo=cam0["tipo"],
                eje_de_camara_px=[round(float(cam0["centro"][0]), 1), round(float(cam0["centro"][1]), 1)], validas=len(S))


def fuga_de_cara(gris, esquinas_px, largo_min=12, tol_grados=4.0, verticales=False):
    """Punto de fuga de las horizontales de una cara usando TODAS las líneas que hay dentro de ella (forjados, dinteles, antepechos), no
    solo su borde de arriba y el de abajo. esquinas: abajo-izq, abajo-der, arriba-der, arriba-izq. Devuelve (punto, segmentos usados)."""
    Q = np.asarray(esquinas_px, float); mask = np.zeros(gris.shape[:2], np.uint8); cv2.fillPoly(mask, [np.round(Q).astype(np.int32)], 255)
    segs = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(cv2.bitwise_and(gris, gris, mask=mask))[0]
    if segs is None: raise ValueError("no se ven líneas dentro de la cara")
    v0 = punto_de_fuga([[Q[0], Q[3]], [Q[1], Q[2]]] if verticales else [[Q[0], Q[1]], [Q[3], Q[2]]]); usados = []      # verticales: montantes y aristas, en vez de forjados
    for x0, y0, x1, y1 in segs.reshape(-1, 4):
        a, b = np.array([x0, y0]), np.array([x1, y1]); m = (a + b) / 2
        if np.linalg.norm(b - a) < largo_min or cv2.pointPolygonTest(Q.astype(np.float32), (float(m[0]), float(m[1])), True) < 3: continue
        d, e = b - a, v0 - m; cosang = abs(d @ e) / (np.linalg.norm(d) * np.linalg.norm(e))          # ¿apunta hacia donde fugan los bordes de la cara?
        if math.degrees(math.acos(min(1.0, cosang))) <= tol_grados: usados.append([a.tolist(), b.tolist()])
    if len(usados) < 6: raise ValueError("hay pocas líneas dentro de la cara para fijar su fuga")
    return punto_de_fuga(usados), usados


def medir_caja_con_lineas(gris, frente_px, lado_px, ancho_m, margen_ancho_m=0.0, ruido_px=0.7, n=400, semilla=0, holgura_centro=0.05):
    """Como medir_caja, pero los puntos de fuga salen de todas las líneas de cada cara (se repite quitando y repitiendo líneas al azar para
    ver cuánto bailan). Las esquinas solo sitúan las aristas. Si las verticales son paralelas en la foto, las dos fugas se obligan a estar
    a la misma altura: la del horizonte."""
    rng = np.random.default_rng(semilla); F0, L0 = np.asarray(frente_px, float), np.asarray(lado_px, float); tam = (gris.shape[1], gris.shape[0])
    _, s1 = fuga_de_cara(gris, F0); _, s2 = fuga_de_cara(gris, L0); V = [[np.asarray(a, float), np.asarray(b, float)] for a, b in _arista_comun(F0, L0)[1]]
    for Q in (F0, L0):                                             # las verticales también se sacan de todas las líneas que haya (montantes), no solo de tres aristas
        try: V += [[np.asarray(a, float), np.asarray(b, float)] for a, b in fuga_de_cara(gris, Q, verticales=True)[1]]
        except ValueError: pass
    v3 = punto_de_fuga(V); dos = float(np.linalg.norm(v3 - np.array(tam) / 2)) > 12 * max(tam)      # fuga de las verticales tan lejos que en la foto son paralelas
    def una(F, L, W, S1, S2, corr):
        v1, v2 = punto_de_fuga(S1), punto_de_fuga(S2)
        if dos:
            yh = (v1[1] + v2[1]) / 2; v1, v2 = np.array([v1[0], yh]), np.array([v2[0], yh]); p = np.array([tam[0] / 2 + corr, yh]); f2 = -((v1 - p) @ (v2 - p))
            if f2 <= 0: raise ValueError
            f = math.sqrt(f2)
        else: p, f = punto_principal_por_fugas(v1, v2, punto_de_fuga([V[i] for i in rng.integers(0, len(V), len(V))]) if corr else v3)
        H = W / _proporcion_con_camara(F, p, f); D = H / _proporcion_con_camara(_arista_comun(F, L)[0], p, f); return H, D, f, p, v1, v2
    H0, D0, f0, p0, a1, a2 = una(F0, L0, ancho_m, s1, s2, 0.0); S = []
    for _ in range(n):
        try:
            b1 = [s1[i] for i in rng.integers(0, len(s1), len(s1))]; b2 = [s2[i] for i in rng.integers(0, len(s2), len(s2))]
            S.append(una(F0 + rng.normal(0, ruido_px, F0.shape), L0 + rng.normal(0, ruido_px, L0.shape), ancho_m + rng.uniform(-1, 1) * margen_ancho_m, b1, b2, rng.uniform(-1, 1) * holgura_centro * tam[0])[:2])
        except (ValueError, np.linalg.LinAlgError): continue
    if len(S) < n / 2: raise ValueError("la mitad de las veces las dos caras no dan una caja: la foto no sirve para esto")
    S = np.array(S); q = lambda k, a: float(np.percentile(S[:, k], a))
    R = S[:, 1] / S[:, 0]                                         # fondo / alto: no depende del ancho conocido, solo de la cara del costado y de la cámara
    return dict(alto=dict(valor=H0, min=q(0, 2.5), max=q(0, 97.5)), fondo=dict(valor=D0, min=q(1, 2.5), max=q(1, 97.5)), fondo_por_alto=dict(valor=D0 / H0, min=float(np.percentile(R, 2.5)), max=float(np.percentile(R, 97.5))),
                focal_px=f0, tipo="dos puntos de fuga (verticales paralelas)" if dos else "tres puntos de fuga",
                eje_de_camara_px=[round(float(p0[0]), 1), round(float(p0[1]), 1)], fugas_px=[np.round(a1, 1).tolist(), np.round(a2, 1).tolist()], lineas=[len(s1), len(s2)], validas=len(S))


# ---------- el suelo por sus circunferencias: un círculo de radio conocido da los metros en cualquier foto ----------
def conica(puntos_px):
    """La cónica (matriz 3×3 simétrica) que pasa por cinco o más puntos de una elipse de la foto, por mínimos cuadrados."""
    P = np.asarray(puntos_px, float)
    if len(P) < 5: raise ValueError("hacen falta al menos cinco puntos del borde para fijar la elipse")
    s = np.abs(P).max(); x, y = P[:, 0] / s, P[:, 1] / s
    A = np.c_[x * x, x * y, y * y, x, y, np.ones_like(x)]; _, _, vt = np.linalg.svd(A); a, b, c, d, e, f = vt[-1]
    C = np.array([[a, b / 2, d / 2], [b / 2, c, e / 2], [d / 2, e / 2, f]]); N = np.diag([1 / s, 1 / s, 1.0])
    return N.T @ C @ N


def plano_por_circulos(bordes_px, radios_m, eje_px=None):
    """La correspondencia foto → suelo en metros a partir de dos circunferencias CONCÉNTRICAS del suelo (los anillos de una plataforma,
    los bordes de una plaza), de radios conocidos, vistas como elipses. No hace falta saber nada de la cámara.
    El centro común de las dos circunferencias es el punto de la foto que tiene la misma polar respecto de las dos elipses; esa polar es
    la recta del horizonte del suelo. Con ella se quita la perspectiva; lo que queda es una elipse, que se vuelve círculo; el radio
    conocido da la escala. eje_px: dos puntos de la foto, en el suelo, que dan la dirección del primer eje (si no, una cualquiera).
    Devuelve (matriz foto → metros con el origen en el centro común, error en metros del ajuste del segundo radio)."""
    C1, C2 = conica(bordes_px[0]), conica(bordes_px[1]); r1, r2 = float(radios_m[0]), float(radios_m[1])
    w, V = np.linalg.eig(np.linalg.solve(C2, C1)); w, V = np.real(w), np.real(V)
    k = int(np.argmax([min(abs(w[i] - w[j]) for j in range(3) if j != i) for i in range(3)]))      # el autovalor distinto: el centro común
    c = V[:, k]; l = C1 @ c; l = l / np.linalg.norm(l[:2])                                          # su polar: el horizonte del suelo
    Ha = np.array([[1, 0, 0], [0, 1, 0], l / l[2] if abs(l[2]) > 1e-12 else l])                    # lleva el horizonte al infinito
    def lleva(H, C): Hi = np.linalg.inv(H); return Hi.T @ C @ Hi
    A1 = lleva(Ha, C1); A1 = A1 / A1[2, 2]
    cc = np.linalg.solve(A1[:2, :2], -A1[:2, 2])                                                    # centro de la elipse ya sin perspectiva
    T = np.array([[1, 0, -cc[0]], [0, 1, -cc[1]], [0, 0, 1]]); A1 = lleva(T @ Ha, C1); A1 = A1 / A1[2, 2]
    M = -A1[:2, :2]                                                                                 # x' M x = 1 en el borde
    if np.linalg.eigvalsh(M).min() <= 0: M = -M
    ev, R = np.linalg.eigh(M); S = R @ np.diag(np.sqrt(np.abs(ev))) @ R.T * r1                     # la elipse pasa a círculo de radio r1
    H = np.eye(3); H[:2, :2] = S; H = H @ T @ Ha
    if eje_px is not None:
        a, b = a_plano(H, eje_px); g = math.atan2(b[1] - a[1], b[0] - a[0]); G = np.array([[math.cos(-g), -math.sin(-g), 0], [math.sin(-g), math.cos(-g), 0], [0, 0, 1]]); H = G @ H
    r2_visto = float(np.median(np.linalg.norm(a_plano(H, bordes_px[1]), axis=1)))
    return H, abs(r2_visto - r2)
