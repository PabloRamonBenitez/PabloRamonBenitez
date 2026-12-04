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


def medidas_para_el_tablero(estado, foto, pieza_ref, cara, ref_px, marcas, ruido_px=1.0):
    """Abate la cara `cara` de `pieza_ref` (esquinas conocidas por el tablero, señaladas en la foto en `ref_px`) y devuelve medidas nuevas
    para el tablero. `marcas`: [{pieza, que: "izquierda"|"derecha"|"abajo"|"arriba", px: [x, y]}] — bordes de otras piezas que están en ese
    mismo plano. Con izquierda y derecha de una pieza salen su posición y su ancho; con abajo y arriba, su base y su coronación."""
    E = esquinas_de_cara(estado["variables"], pieza_ref, cara)
    if E is None: return [], f"la cara «{cara}» de «{pieza_ref}» aún no tiene sus cuatro esquinas en el tablero"
    R = medir_en_cara(ref_px, E["puntos"], [m["px"] for m in marcas], E["margenes"], ruido_px); eh, ev = E["ejes"]; por = {}
    for m, lo, hi in zip(marcas, R["min"], R["max"]):
        k = 0 if m["que"] in ("izquierda", "derecha") else 1; por.setdefault(m["pieza"], {})[m["que"]] = (lo[k], hi[k])
    mec = f"abatimiento@{foto}:{pieza_ref}.{cara}"; base = dict(fuente=foto, metodo="abatimiento_con_puntos_conocidos", lector="abatir", mecanismo=mec); M = []
    def med(pieza, var, lo, hi): M.append(dict(base, id=f"{foto}:{pieza}.{var}", pieza=pieza, variable=var, min=float(lo), max=float(hi), valor=float((lo + hi) / 2)))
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
    return M, f"cara abatida con un error de ajuste de {R['error_de_ajuste_m']:.2f} m"
