"""Leer una foto como un alzado (método de Pablo, 05/12/2026): «con un alzado lateral, un alzado frontal y una planta de cubiertas, yo
no necesito más como arquitecto para sacar un volumen». Las vistas comparten medidas: el ancho del frente sale en la planta y en el alzado
frontal; el largo del costado, en la planta y en el alzado lateral; el alto, en los dos alzados. Así, una foto casi de frente no necesita
saber dónde estaba la cámara: se señalan los dos extremos de una medida que la planta ya da (esa es la escala) y cualquier otro punto de
ese mismo plano se mide desde la línea de base, en proporción.

Cuándo vale, y se comprueba en la propia foto:
  - el plano leído tiene que estar casi de frente. Si se señalan verticales (marcos, juntas, aristas) y convergen, se corrige la
    convergencia (se llevan al infinito) y lo que queda de inclinación entra en el margen; si convergen mucho, no se lee;
  - lo simétrico tiene que salir simétrico: si la cima de un arco no cae en medio de sus pies, la foto está girada; si lo está mucho, no
    se lee, y si poco, entra en el margen. De lejos, una foto girada sigue saliendo casi simétrica: por eso se piden también dos
    horizontales del plano (la línea del suelo, un dintel, una junta): si convergen, la foto está girada y se mide cuánto;
  - todo lo que se mide tiene que estar en el plano de la escala (una medida de otro plano saldría a otra escala): eso lo garantiza quien
    señala, y se dice en el encargo.
El margen junta el error de quien señala (repitiendo con las marcas movidas), el de la medida que hace de escala y el de no ser un alzado
exacto. Nada depende del edificio.

alzados.json: {"lecturas": [{"foto", "pieza" (o «a|b» si no se sabe cuál de dos piezas iguales es), "vista": "frente" | "costado" | "detras",
  "escala": {"variable": "semiancho" | "W" | "D" | "largo" | "radio", "factor": 2 (el ancho entero es dos veces la mitad)},
  "base": [[x, y], [x, y]] (los dos extremos de esa medida, sobre la línea del suelo de la pieza),
  "puntos": [{"variable": "H", "punto": [x, y]}, {"variable": "H_trasera", "punto": [x, y]}], "simetrica": true | false,
  "verticales": [[x0, y0, x1, y1], ...], "horizontales": [[x0, y0, x1, y1], ...], "error_al_senalar_px": 2, "epoca": "…"}]}
De «H» sale el alto de la pieza; de «H_trasera» con «H», su razón trasera (cuánto baja hacia atrás). Escribe alzados_lecturas.json.
Uso (desde producto/): python -m legado.proceso_antiguo.alzado casos/<proyecto>"""
import json, math, os, sys
import numpy as np

GIRO_MAX = 0.12            # cima apartada del centro de los pies (en fracción del ancho) a partir de la cual la foto no es un alzado
GIRO_GRADOS_MAX = 12.0     # giro de la foto respecto al plano (por la convergencia de sus horizontales) a partir del que no se lee
INCLINACION_MAX = 20.0     # grados de inclinación de la cámara (por la convergencia de las verticales) a partir de los que no se lee
OBLICUIDAD_MIN = 0.02      # lo que nunca se descarta por no ser un alzado exacto, aunque todo parezca de frente


def _fuga(verticales):
    S = np.asarray(verticales, float); L = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    L /= np.linalg.norm(L[:, :2], axis=1, keepdims=True); _, _, Vt = np.linalg.svd(L); return Vt[-1]


def _enderezar(tam, verticales):
    """Homografía que vuelve paralelas las verticales que convergen (lleva su punto de fuga al infinito) y la inclinación estimada, en
    grados, de la cámara respecto al plano (con una focal típica, igual al ancho de la foto). Sin verticales: identidad y 0."""
    if verticales is None or len(verticales) < 2: return np.eye(3), 0.0
    c = np.array([tam[0] / 2, tam[1] / 2]); v = _fuga(verticales)
    if abs(v[2]) < 1e-12: return np.eye(3), 0.0
    vx, vy = v[0] / v[2] - c[0], v[1] / v[2] - c[1]
    if math.hypot(vx, vy) > 1e6: return np.eye(3), 0.0
    T = np.array([[1, 0, -c[0]], [0, 1, -c[1]], [0, 0, 1.0]]); n = np.array([vx, vy]) / math.hypot(vx, vy)
    Hv = np.array([[1, 0, 0], [0, 1, 0], [-n[0] / math.hypot(vx, vy), -n[1] / math.hypot(vx, vy), 1.0]])      # la recta por la fuga, perpendicular a su dirección, al infinito
    return np.linalg.inv(T) @ Hv @ T, math.degrees(math.atan(tam[0] / math.hypot(vx, vy)))


def _llevar(H, p):
    p = np.asarray(p, float); q = np.c_[p.reshape(-1, 2), np.ones(len(p.reshape(-1, 2)))] @ H.T; return q[:, :2] / q[:, 2:3]


def _una(base, puntos, verticales, tam):
    """Una lectura sin margen: para cada punto, (alto sobre la línea de base, posición a lo largo de ella), en unidades del ancho de la base."""
    H, _ = _enderezar(tam, verticales); b = _llevar(H, base); P = {k: _llevar(H, [p])[0] for k, p in puntos.items()}
    d = b[1] - b[0]; L = float(np.hypot(*d)); u = d / L
    if verticales is not None and len(verticales) >= 2:                  # la vertical, la de las verticales señaladas ya enderezadas
        S = np.asarray(verticales, float); A, B = _llevar(H, S[:, :2]), _llevar(H, S[:, 2:]); w = B - A
        w = w * np.sign(w[:, 1:2] + 1e-12) * -1; w = w.sum(0); w /= np.linalg.norm(w)                    # hacia arriba de la foto
    else: w = np.array([u[1], -u[0]]) * (1 if u[0] >= 0 else -1); w = w if w[1] < 0 else -w                # sin verticales: perpendicular a la base
    out = {}
    for k, p in P.items():
        r = p - b[0]; cr = u[0] * w[1] - u[1] * w[0]
        alto = (u[0] * r[1] - u[1] * r[0]) / cr; largo = (r[0] * w[1] - r[1] * w[0]) / cr                  # r = largo·u + alto·w
        out[k] = (alto / L, largo / L)
    return out


def _giro_por_horizontales(tam, horizontales):
    """Cuánto está girada la foto respecto al plano (grados), por dónde convergen sus horizontales (con una focal típica). 0 si son paralelas."""
    if horizontales is None or len(horizontales) < 2: return 0.0
    v = _fuga(horizontales)
    if abs(v[2]) < 1e-12: return 0.0
    d = math.hypot(v[0] / v[2] - tam[0] / 2, v[1] / v[2] - tam[1] / 2)
    return 0.0 if d > 1e6 else math.degrees(math.atan(tam[0] / d))


def medir_alzado(base, puntos, escala, tam, verticales=None, simetrico=None, error_px=2.0, n=400, semilla=0, horizontales=None):
    """base: los dos extremos, en la foto, de una medida conocida (escala = (mín, máx) en metros). puntos: {nombre: [x, y]} del mismo plano.
    simetrico: el nombre del punto que tiene que caer en medio de los pies (la cima de un arco), o None. Devuelve dict(aceptado, puntos:
    {nombre: {"alto": (mín, máx, valor), "a_lo_largo": (…)}}, muestras: {nombre: alturas repetidas}, giro, inclinacion, oblicuidad) o el motivo."""
    base = np.asarray(base, float); verticales = None if verticales is None or len(verticales) == 0 else np.asarray(verticales, float)
    R0 = _una(base, puntos, verticales, tam); _, incl = _enderezar(tam, verticales)
    giro = abs(R0[simetrico][1] - 0.5) if simetrico in R0 else 0.0
    if giro > GIRO_MAX: return dict(aceptado=False, giro=round(giro, 3), motivo=f"la foto está demasiado girada para leerla como alzado: la cima cae a un {giro * 100:.0f} % del centro de los pies")
    if incl > INCLINACION_MAX: return dict(aceptado=False, inclinacion=round(incl, 1), motivo=f"la foto está demasiado inclinada para leerla como alzado (unos {incl:.0f}°, por cómo convergen las verticales)")
    gh = _giro_por_horizontales(tam, None if horizontales is None or len(horizontales) == 0 else np.asarray(horizontales, float))
    if gh > GIRO_GRADOS_MAX: return dict(aceptado=False, giro=round(giro, 3), giro_grados=round(gh, 1), motivo=f"la foto está demasiado girada para leerla como alzado: sus horizontales convergen (unos {gh:.0f}° de giro)")
    obl = max(OBLICUIDAD_MIN, 1 - math.cos(math.radians(incl)), 1 / math.cos(math.asin(min(0.9, 2.5 * giro))) - 1, 1 / math.cos(math.radians(gh)) - 1)       # no ser un alzado exacto
    rng = np.random.default_rng(semilla); S = {k: [] for k in puntos}; A = {k: [] for k in puntos}
    for _ in range(n):
        mv = lambda x: np.asarray(x, float) + rng.normal(0, error_px / 2, np.shape(x))
        vv = None if verticales is None else np.c_[mv(verticales[:, :2]), mv(verticales[:, 2:])]
        Ri = _una(mv(base), {k: mv(p) for k, p in puntos.items()}, vv, tam); e = rng.uniform(*escala); f = 1 + rng.uniform(-obl, obl)
        for k, (al, la) in Ri.items(): S[k].append(al * e * f); A[k].append(la * e)
    em = sum(escala) / 2; pc = lambda x: (float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))
    return dict(aceptado=True, giro=round(giro, 3), giro_grados=round(gh, 1), inclinacion=round(incl, 1), oblicuidad=round(obl, 3),
                puntos={k: dict(alto=(*pc(S[k]), R0[k][0] * em), a_lo_largo=(*pc(A[k]), R0[k][1] * em)) for k in puntos},
                muestras={k: np.asarray(v) for k, v in S.items()})


def escala_independiente(T, V, pieza, var, medidas_de):
    """La medida que hace de escala, tomada solo de las fuentes que NO dan ya lo que se va a medir: así lo leído en el alzado es una
    fuente independiente de verdad (si la escala saliera de la misma foto que ya da el alto, su error se repetiría). Devuelve
    ((mín, máx), mecanismos en los que se apoya). Si no queda ninguna fuente así, la del tablero entera, y se apoya en todo."""
    mec = lambda m: m.get("mecanismo") or f"{m.get('metodo', '?')}@{m.get('fuente', '?')}"
    ya = set().union(*[set((V.get((pieza, k)) or {}).get("mecanismos", [])) for k in medidas_de]) if medidas_de else set()
    propias = [m for m in T.get("medidas", []) if m.get("pieza") == pieza and m.get("variable") == var and not m.get("supuesto") and mec(m) not in ya and mec(m) != "convenio"]
    rangos = [(m["min"], m["max"]) if m.get("min") is not None and m.get("max") is not None else (m["valor"] - m.get("margen", 0), m["valor"] + m.get("margen", 0))
              for m in propias if m.get("valor") is not None or m.get("min") is not None]
    if rangos:
        lo, hi = max(r[0] for r in rangos), min(r[1] for r in rangos)
        if lo <= hi: return (lo, hi), sorted({mec(m) for m in propias})
    v = V[(pieza, var)]; return (v["min"], v["max"]), sorted(set(v["mecanismos"]) - {"convenio"})


def leer_proyecto(carpeta):
    """De alzados.json (lo señalado por el agente) a medidas para el tablero, en alzados_lecturas.json. No necesita la imagen: solo los puntos."""
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    A = (lee("alzados.json") or {}).get("lecturas", []); E = lee("tablero_estado.json"); T = lee("tablero.json") or {}; L, M = [], []
    if not A or not E: return L, M
    V = {(v["pieza"], v["variable"]): v for v in E["variables"]}
    for a in A:
        fu = os.path.splitext(a["foto"])[0]; esc = a.get("escala") or {}; var, fac = esc.get("variable"), float(esc.get("factor", 1.0))
        candidatas = str(a["pieza"]).split("|")
        pieza = next((p for p in candidatas if (V.get((p, var)) or {}).get("estado") in ("acotada", "cerrada")), None)
        if pieza is None: L.append(dict(foto=a["foto"], pieza=a["pieza"], aceptado=False, motivo=f"el tablero no sabe todavía la medida que hace de escala ({var})")); continue
        v = V[(pieza, var)]; pts = {x["variable"]: x["punto"] for x in a.get("puntos", [])}
        rango, apoyo = escala_independiente(T, V, pieza, var, ["H", "razon_trasera"] if "H_trasera" in pts else ["H"])
        escala = (rango[0] * fac, rango[1] * fac)
        R = medir_alzado(a["base"], pts, escala, tuple(a.get("tamano") or (1000, 1000)), a.get("verticales"), "H" if a.get("simetrica") else None, a.get("error_al_senalar_px", 2.0),
                         horizontales=a.get("horizontales"))
        lect = dict(foto=a["foto"], pieza=pieza, vista=a.get("vista"), escala=dict(variable=var, factor=fac, metros=[round(escala[0], 2), round(escala[1], 2)]),
                    **{k: R[k] for k in ("aceptado", "motivo", "giro", "giro_grados", "inclinacion", "oblicuidad") if k in R})
        if not R["aceptado"]: L.append(lect); continue
        lect["puntos"] = {k: {kk: [round(x, 2) for x in vv] for kk, vv in d.items()} for k, d in R["puntos"].items()}; L.append(lect)
        base = dict(fuente=fu, metodo="alzado", lector="alzado", mecanismo=f"alzado@{fu}", apoyada_en=apoyo, epoca=a.get("epoca"))
        if "H" in R["puntos"]:
            lo, hi, val = R["puntos"]["H"]["alto"]
            M.append(dict(base, id=f"{fu}:{pieza}.H:alzado", pieza=pieza, variable="H", min=round(lo, 2), max=round(hi, 2), valor=round(val, 2)))
        if "H" in R["muestras"] and "H_trasera" in R["muestras"]:          # cuánto baja hacia atrás: la razón entre los dos altos, de las mismas repeticiones
            k = R["muestras"]["H_trasera"] / R["muestras"]["H"]; val = R["puntos"]["H_trasera"]["alto"][2] / R["puntos"]["H"]["alto"][2]
            M.append(dict(base, id=f"{fu}:{pieza}.razon_trasera:alzado", pieza=pieza, variable="razon_trasera", min=round(float(np.percentile(k, 2.5)), 3), max=round(float(np.percentile(k, 97.5)), 3), valor=round(val, 3)))
    json.dump(dict(formato=1, lecturas=L, medidas=M), open(os.path.join(carpeta, "alzados_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return L, M


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    L, M = leer_proyecto(sys.argv[1])
    for l in L:
        if not l["aceptado"]: print(f"  {l['foto']}: NO — {l['motivo']}"); continue
        print(f"  {l['foto']} ({l['pieza']}, escala {l['escala']['variable']} × {l['escala']['factor']:g} = {l['escala']['metros'][0]}–{l['escala']['metros'][1]} m; giro {l['giro']}, inclinación {l['inclinacion']}°, margen por no ser alzado exacto {l['oblicuidad'] * 100:.0f} %)")
        for k, d in l["puntos"].items(): print(f"     {k}: {d['alto'][2]:.2f} m ({d['alto'][0]:.2f} a {d['alto'][1]:.2f})")
    for m in M: print(f"  AL TABLERO: {m['pieza']}.{m['variable']} = {m['min']}–{m['max']}")
