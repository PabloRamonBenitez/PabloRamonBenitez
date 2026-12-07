"""Un cuerpo redondo como referencia (cilindros, tambores, plazas circulares): lo que una caja no cubre.

De un cuerpo de eje vertical del que se sabe el radio y dos cotas (su base y su coronación) sale la cámara de una foto, igual que de una
caja, pero señalando otra cosa: no tiene esquinas, tiene CONTORNO. Lo que se señala son los cuatro puntos donde su contorno aparente toca
sus dos bordes (izquierda y derecha, abajo y arriba) y, si se ven, el punto más cercano de cada borde. Esos puntos no son fijos en el
edificio: dependen de dónde esté la cámara (son puntos de tangencia). Por eso la cámara no se despeja: se AJUSTA, buscando la posición,
la inclinación y la focal con las que el cuerpo, visto así, cae donde se señaló.

Lo que un cuerpo redondo NO puede dar: desde qué lado se le mira. Es igual por todos lados. Con él solo salen bien las alturas y los
radios de todo lo que comparte su eje, y la distancia al eje de cualquier punto; no en qué dirección está. Para eso hace falta una segunda
referencia que no esté en el eje, o declarar el lado.

Con la cámara ajustada, de cualquier otro anillo del mismo eje (el borde de un tambor, de una visera, de una plaza) bastan sus dos puntos
de contorno para sacar a la vez su radio y su cota. Nada depende del edificio.
Convenio: el eje del cuerpo se toma como origen (0, 0); la cámara se coloca en el semiplano y < 0, mirando hacia +y."""
import math
import numpy as np
from scipy.optimize import least_squares


def _K(f, tam): return np.array([[f, 0, tam[0] / 2.0], [0, f, tam[1] / 2.0], [0, 0, 1.0]])


def _R(cabeceo, balanceo, guinada):
    """Cámara que mira hacia +y, con x de la imagen a la derecha e y de la imagen hacia abajo; después se cabecea, se gira y se ladea."""
    base = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
    cx, sx, cy, sy, cz, sz = math.cos(cabeceo), math.sin(cabeceo), math.cos(guinada), math.sin(guinada), math.cos(balanceo), math.sin(balanceo)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ base


def punto_de_contorno(C, r, z, cual):
    """El punto del anillo de radio r y cota z que una cámara en C ve como contorno: «izq» y «der» son los de tangencia; «cerca», el más
    próximo a la cámara. Mirando desde la cámara hacia el eje, «der» queda a la derecha."""
    d = math.hypot(C[0], C[1]); fi = math.atan2(C[1], C[0])       # dirección del eje a la cámara
    if cual == "cerca": a = fi
    elif cual == "lejos": a = fi + math.pi                          # el punto de atrás: solo se ve en un anillo plano mirado desde arriba
    else:
        al = math.acos(min(1.0, r / max(d, r + 1e-9))); a = fi + al if cual == "der" else fi - al
    return np.array([r * math.cos(a), r * math.sin(a), z])


def _proyecta(p, tam, X):
    C = np.array([0.0, -abs(p[0]), p[1]]); R = _R(p[2], p[3], p[4]); x = _K(abs(p[5]), tam) @ (R @ (np.asarray(X, float) - C)); return x[:2] / x[2], C


def ajustar_camara(marcas, tam, radio, z0, z1, desde=None):
    """marcas: {"abajo_izq": [x, y], "abajo_der": …, "arriba_izq": …, "arriba_der": …, y opcionalmente "abajo_cerca", "arriba_cerca"} del
    cuerpo de referencia (radio y cotas conocidos). Devuelve dict(p, error_px, distancia, altura_de_camara, focal) o lanza ValueError."""
    claves = [k for k in ("abajo_izq", "abajo_der", "arriba_izq", "arriba_der", "abajo_cerca", "arriba_cerca") if k in marcas]
    if len(claves) < 5: raise ValueError("hacen falta los cuatro puntos del contorno y al menos uno de los dos puntos más cercanos de sus bordes")
    def res(p):
        C = np.array([0.0, -abs(p[0]), p[1]]); out = []
        for k in claves:
            nivel, cual = k.split("_"); q, _ = _proyecta(p, tam, punto_de_contorno(C, radio, z0 if nivel == "abajo" else z1, cual)); out += list(q - np.asarray(marcas[k], float))
        return out
    if desde is not None:                                            # ya hay una cámara cercana (al repetir para el margen): se parte de ella
        s = least_squares(res, desde, x_scale=[abs(desde[0]), 10.0, 0.2, 0.05, 0.2, abs(desde[5])]); return dict(p=s.x.tolist(), error_px=round(float(np.sqrt(np.mean(np.square(s.fun)) * 2)), 2), distancia=abs(s.x[0]), altura_de_camara=s.x[1], focal=abs(s.x[5]))
    mejor = None; ancho_px = abs(marcas["abajo_der"][0] - marcas["abajo_izq"][0]); alto_px = abs(marcas["abajo_izq"][1] - marcas["arriba_izq"][1])
    for f0 in (0.7 * max(tam), 1.2 * max(tam), 2.5 * max(tam)):     # varios arranques: la focal y la distancia se confunden si se empieza lejos
        d0 = f0 * 2 * radio / max(ancho_px, 1.0)
        for h0 in (z0 + 1.6, (z0 + z1) / 2, z1 + 10):
            s = least_squares(res, [d0, h0, 0.0, 0.0, 0.0, f0], x_scale=[d0, 10.0, 0.2, 0.05, 0.2, f0])
            e = float(np.sqrt(np.mean(np.square(s.fun)) * 2))
            if mejor is None or e < mejor[0]: mejor = (e, s.x)
    e, p = mejor
    return dict(p=p.tolist(), error_px=round(e, 2), distancia=abs(p[0]), altura_de_camara=p[1], focal=abs(p[5]))


def anillo(cam, tam, izq_px, der_px, radio=None, cota=None):
    """Radio y cota de otro anillo del mismo eje a partir de sus dos puntos de contorno. Si uno de los dos ya se sabe, se fija y sale el otro
    con más finura. Devuelve (radio, cota, error_px)."""
    p = cam["p"]
    def res(u):
        r = radio if radio is not None else abs(u[0]); z = cota if cota is not None else u[-1]; C = np.array([0.0, -abs(p[0]), p[1]]); out = []
        for cual, m in (("izq", izq_px), ("der", der_px)): out += list(_proyecta(p, tam, punto_de_contorno(C, r, z, cual))[0] - np.asarray(m, float))
        return out
    u0 = [v for v in ((10.0 if radio is None else None), ((cam["altura_de_camara"]) if cota is None else None)) if v is not None]
    if not u0: return radio, cota, float(np.sqrt(np.mean(np.square(res([])))))
    s = least_squares(res, u0); r = radio if radio is not None else abs(s.x[0]); z = cota if cota is not None else s.x[-1]
    return float(r), float(z), float(np.sqrt(np.mean(np.square(s.fun)) * 2))


def medir_anillos(marcas_ref, tam, radio, z0, z1, anillos, error_px=1.5, n=120, semilla=0, encaje_max=3.0):
    """Todo junto y con margen: ajusta la cámara con la referencia y mide cada anillo ({"nombre", "izq", "der", "radio"?, "cota"?}),
    repitiendo con las marcas y las medidas de la referencia movidas dentro de su error. radio, z0, z1: (mín, máx) de la referencia."""
    rng = np.random.default_rng(semilla); medio = lambda v: (v[0] + v[1]) / 2; cam0 = ajustar_camara(marcas_ref, tam, medio(radio), medio(z0), medio(z1))
    if cam0["error_px"] > encaje_max: return dict(aceptado=False, encaje_px=cam0["error_px"], motivo=f"el contorno señalado no encaja con el radio y las cotas que se tienen de la referencia (se aparta {cam0['error_px']:.0f} px)")
    out = []
    for a in anillos:
        r0, z_0, _ = anillo(cam0, tam, a["izq"], a["der"], a.get("radio"), a.get("cota")); S = []
        for _ in range(n):
            mr = {k: (np.asarray(v, float) + rng.normal(0, error_px / 2, 2)).tolist() for k, v in marcas_ref.items()}
            try: cam = ajustar_camara(mr, tam, rng.uniform(*radio), rng.uniform(*z0), rng.uniform(*z1), desde=cam0["p"])
            except ValueError: continue
            r, z, _ = anillo(cam, tam, np.asarray(a["izq"], float) + rng.normal(0, error_px / 2, 2), np.asarray(a["der"], float) + rng.normal(0, error_px / 2, 2), a.get("radio"), a.get("cota")); S.append((r, z))
        S = np.array(S); q = lambda k, c: float(np.percentile(S[:, k], c))
        out.append(dict(nombre=a.get("nombre"), radio=dict(valor=r0, min=q(0, 2.5), max=q(0, 97.5)), cota=dict(valor=z_0, min=q(1, 2.5), max=q(1, 97.5))))
    return dict(aceptado=True, encaje_px=cam0["error_px"], camara=dict(distancia=round(cam0["distancia"], 1), altura=round(cam0["altura_de_camara"], 1), focal_px=round(cam0["focal"])), anillos=out)


# ---------- varios anillos a la vez: también círculos planos (una plaza, una plataforma) ----------
def _de_lado(C, c, r, z, cual):
    """punto_de_contorno de un anillo cuyo centro está en c = (x, y), no en el eje."""
    return punto_de_contorno(np.asarray(C, float) - [c[0], c[1], 0.0], r, z, cual) + [c[0], c[1], 0.0]


def ajustar_conjunto(anillos, tam, arranques=None, giro=None):
    """La cámara y lo que falte de cada anillo, todo a la vez. Cada anillo: {"radio": valor o None, "cota": valor o None, "marcas": {"izq",
    "der", y si se ven "cerca" y "lejos"}}. Sirve para un cilindro (dos anillos del mismo radio) y para círculos planos que no tienen dos
    bordes: una plaza de radio conocido en el suelo y, sobre ella, una plataforma de la que se quiere la altura. Hace falta al menos un
    radio conocido (da la escala) y una cota conocida (da el cero), y más puntos señalados que incógnitas.
    Un anillo que NO está en el eje (una visera corrida) lleva "centro": [dx, dy], cuánto está corrido su centro respecto del eje en los
    ejes del lugar (del satélite, de la planta): entonces importa desde qué lado mira la cámara y ese giro (`giro`, en grados: lo que hay
    que girar los ejes del lugar para que la cámara quede en −y) sale del ajuste si no se da. Con "centro": "libre", lo corrido lo mide la
    foto. Devuelve dict(camara, anillos con su radio, cota y centro, giro, error_px, q)."""
    if not any(a.get("radio") is not None for a in anillos) or not any(a.get("cota") is not None for a in anillos): raise ValueError("hace falta al menos un radio conocido y una cota conocida")
    inc = [(i, k) for i, a in enumerate(anillos) for k in ("radio", "cota") if a.get(k) is None]; npts = sum(len(a["marcas"]) for a in anillos)
    dados = [i for i, a in enumerate(anillos) if isinstance(a.get("centro"), (list, tuple)) and any(abs(float(x)) > 1e-9 for x in a["centro"])]
    libres = [i for i, a in enumerate(anillos) if a.get("centro") == "libre"]; con_giro = bool(dados) and giro is None
    n_inc = len(inc) + (1 if con_giro else 0) + 2 * len(libres)
    if 2 * npts < 6 + n_inc + 1: raise ValueError("hay menos puntos señalados que incógnitas")
    def valores(u):
        V = [dict(radio=a.get("radio"), cota=a.get("cota"), centro=[0.0, 0.0]) for a in anillos]
        for (i, k), x in zip(inc, u): V[i][k] = abs(x) if k == "radio" else x
        u = u[len(inc):]; g = math.radians(giro) if giro is not None else (u[0] if con_giro else 0.0); u = u[1:] if con_giro else u
        c, s = math.cos(g), math.sin(g)
        for i in dados: dx, dy = map(float, anillos[i]["centro"]); V[i]["centro"] = [c * dx - s * dy, s * dx + c * dy]   # en los ejes del ajuste
        for j, i in enumerate(libres): V[i]["centro"] = [u[2 * j], u[2 * j + 1]]
        return V, g
    def res(q):
        p = q[:6]; V, _ = valores(q[6:]); C = np.array([0.0, -abs(p[0]), p[1]]); out = []
        for a, v in zip(anillos, V):
            for cual, m in a["marcas"].items(): out += list(_proyecta(p, tam, _de_lado(C, v["centro"], v["radio"], v["cota"], cual))[0] - np.asarray(m, float))
        return out
    rc = next(a for a in anillos if a.get("radio") is not None); zc = next(a["cota"] for a in anillos if a.get("cota") is not None)
    ancho = abs(rc["marcas"]["der"][0] - rc["marcas"]["izq"][0]); u0 = [(rc["radio"] if k == "radio" else zc) for _, k in inc]; mejor = None
    giros = [k * math.pi / 4 for k in range(8)] if con_giro else [None]; todas = []
    for f0 in (0.7 * max(tam), 1.3 * max(tam), 2.5 * max(tam)):
        d0 = f0 * 2 * rc["radio"] / max(ancho, 1.0)
        for h0, cab in ((zc + 1.6, 0.1), (zc + 0.5 * d0, -0.45), (zc + d0, -0.8)):
            for g0 in giros:
                q0 = list(arranques) if arranques is not None else [d0, h0, cab, 0.0, 0.0, f0] + u0 + ([g0] if con_giro else []) + [0.0] * (2 * len(libres))
                try: r = least_squares(res, q0, x_scale=[max(abs(q0[0]), 1), 10.0, 0.2, 0.05, 0.2, abs(q0[5])] + [5.0] * len(inc) + ([0.5] if con_giro else []) + [2.0] * (2 * len(libres)))
                except ValueError: continue
                e = float(np.sqrt(np.mean(np.square(r.fun)) * 2)); todas.append((e, r.x))
                if mejor is None or e < mejor[0]: mejor = (e, r.x)
                if arranques is not None: break
            if arranques is not None: break
        if arranques is not None: break
    if mejor is None: raise ValueError("no se ha podido ajustar la cámara")
    def una(e, q):
        V, g = valores(q[6:]); return dict(q=q.tolist(), error_px=round(e, 2), camara=dict(distancia=abs(q[0]), altura=q[1], focal=abs(q[5])), anillos=V, giro=math.degrees(g) % 360)
    out = una(*mejor); sol = []
    if con_giro:          # con un anillo corrido puede haber dos cámaras que lo ven igual (el corrimiento hacia la cámara o hacia atrás)
        for e, q in sorted(todas, key=lambda t: t[0]):
            if e > max(1.0, 1.5 * mejor[0] + 0.3): break
            u = una(e, q)
            if all(abs((u["giro"] - x["giro"] + 180) % 360 - 180) > 10 for x in sol): sol.append(u)
    out["soluciones"] = sol or [dict(out)]; return out


def medir_conjunto(anillos, tam, error_px=1.5, n=80, semilla=0, encaje_max=None, margenes=None, giro=None, arranques=None):
    """Lo mismo con margen: se repite moviendo las marcas (y lo conocido, dentro de `margenes`: lista paralela de {"radio": ±, "cota": ±}).
    `arranques`: la cámara de la que partir (la solución elegida cuando hay dos)."""
    rng = np.random.default_rng(semilla); R0 = ajustar_conjunto(anillos, tam, arranques=arranques, giro=giro)
    if encaje_max is None: encaje_max = max(3.0, 3.0 * error_px)    # lo que se tolera de desajuste va con lo fino que señala quien señala
    if R0["error_px"] > encaje_max: return dict(aceptado=False, encaje_px=R0["error_px"], motivo=f"los contornos señalados no encajan con lo que se sabe de esas piezas (se apartan {R0['error_px']:.0f} px)")
    S = []
    for _ in range(n):
        A = []
        for i, a in enumerate(anillos):
            g = (margenes or [{}] * len(anillos))[i]; b = dict(a, marcas={k: (np.asarray(v, float) + rng.normal(0, error_px / 2, 2)).tolist() for k, v in a["marcas"].items()})
            for k in ("radio", "cota"):
                if a.get(k) is not None and g.get(k): b[k] = a[k] + rng.uniform(-g[k], g[k])
            A.append(b)
        try: S.append([[v["radio"], v["cota"]] for v in ajustar_conjunto(A, tam, arranques=R0["q"], giro=giro)["anillos"]])
        except ValueError: continue
    S = np.array(S); out = []
    for i, v in enumerate(R0["anillos"]): out.append({k: dict(valor=float(v[k]), min=float(np.percentile(S[:, i, j], 2.5)), max=float(np.percentile(S[:, i, j], 97.5))) for j, k in enumerate(("radio", "cota"))})
    return dict(aceptado=True, encaje_px=R0["error_px"], camara={k: round(float(x), 1) for k, x in R0["camara"].items()}, anillos=out)


# ---------- en un proyecto: de lo señalado a medidas para el tablero ----------
def leer_proyecto(carpeta):
    """`anillos.json`: {"lecturas": [{"foto", "tamano": [ancho, alto], "epoca"?, "referencia": id, "marcas": {…seis puntos…}, "error_al_senalar_px"?,
    "anillos": [{"pieza": id, "borde": "arriba" | "abajo", "izq": [x, y], "der": [x, y]}]}]}. La referencia tiene que tener en el tablero radio,
    base y cota superior medidos. De cada anillo sale el radio de su pieza y la cota de ese borde; lo que el tablero ya sepa de él se fija.
    Escribe `anillos_lecturas.json`. No necesita la imagen: solo los puntos."""
    import json, os
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    A = (lee("anillos.json") or {}).get("lecturas", []); E = lee("tablero_estado.json"); L, M = [], []
    if not A or not E: return L, M
    V = {(v["pieza"], v["variable"]): v for v in E["variables"]}
    def sabido(p, k):
        v = V.get((p, k)); return v if v and v["min"] is not None and v["estado"] in ("acotada", "cerrada") else None
    ajeno_ = lambda v: v if v and not all(str(k).startswith("anillos@") for k in v["mecanismos"]) else None
    for a in [x for x in A if x.get("conjunto")]:                  # varios anillos a la vez (también círculos planos): {"conjunto": [{"pieza", "borde", "marcas", "cota_convenio"?}]}
        esp, mar, apoyo = [], [], set()
        for x in a["conjunto"]:
            var = "zt" if x["borde"] == "arriba" else "z"; r = ajeno_(sabido(x["pieza"], "radio")); c = ajeno_(sabido(x["pieza"], var)); medio = lambda v: (v["min"] + v["max"]) / 2
            cota = medio(c) if c else x.get("cota_convenio")          # «este borde está en el suelo»: el cero de alturas es un convenio que declara quien señala
            esp.append(dict(radio=medio(r) if r else None, cota=cota, marcas=x["marcas"])); mar.append(dict(radio=(r["max"] - r["min"]) / 2 if r else 0, cota=(c["max"] - c["min"]) / 2 if c else 0))
            for v in (r, c): apoyo |= set(v["mecanismos"]) if v else set()
        try: R = medir_conjunto(esp, tuple(a["tamano"]), a.get("error_al_senalar_px", 1.5), margenes=mar)
        except ValueError as e: R = dict(aceptado=False, motivo=str(e))
        L.append(dict(R, foto=a["foto"]))
        if not R.get("aceptado"): continue
        fu = os.path.splitext(a["foto"])[0]
        for x, e0, res in zip(a["conjunto"], esp, R["anillos"]):
            for var, clave in (("radio", "radio"), ("zt" if x["borde"] == "arriba" else "z", "cota")):
                if e0[clave] is not None: continue
                d = res[clave]; M.append(dict(id=f"{fu}:{x['pieza']}.{var}", pieza=x["pieza"], variable=var, min=round(d["min"], 2), max=round(d["max"], 2), valor=round(d["valor"], 2), fuente=fu,
                                              metodo="contorno_de_varios_anillos", lector="revolucion", mecanismo=f"anillos@{fu}", apoyada_en=sorted(apoyo - {"convenio"}), epoca=a.get("epoca")))
    for a in [x for x in A if not x.get("conjunto")]:
        ref = {k: sabido(a["referencia"], k) for k in ("radio", "z", "zt")}; faltan = [k for k, v in ref.items() if v is None]
        if faltan: L.append(dict(foto=a["foto"], aceptado=False, motivo="el tablero no sabe todavía de la referencia: " + ", ".join(faltan))); continue
        rango = lambda v: (v["min"], v["max"]); lista = []
        for x in a["anillos"]:
            ajeno = lambda v: v if v and not all(str(k).startswith("anillos@") for k in v["mecanismos"]) else None      # lo que solo se sabe por esta misma lectura no cuenta como sabido: si no, se pisa a sí misma
            r = ajeno(sabido(x["pieza"], "radio")); c = ajeno(sabido(x["pieza"], "zt" if x["borde"] == "arriba" else "z"))
            lista.append(dict(nombre=x["pieza"], izq=x["izq"], der=x["der"], radio=(r["min"] + r["max"]) / 2 if r else None, cota=(c["min"] + c["max"]) / 2 if c and r is None else None))
        try: R = medir_anillos(a["marcas"], tuple(a["tamano"]), rango(ref["radio"]), rango(ref["z"]), rango(ref["zt"]), lista, a.get("error_al_senalar_px", 1.5))
        except ValueError as e: R = dict(aceptado=False, motivo=str(e))
        L.append(dict(R, foto=a["foto"], referencia=a["referencia"]))
        if not R.get("aceptado"): continue
        apoyo = sorted({m for v in ref.values() for m in v["mecanismos"]} - {"convenio"}); fu = os.path.splitext(a["foto"])[0]
        for x, pedido, res in zip(a["anillos"], lista, R["anillos"]):
            for var, clave, fijo in (("radio", "radio", pedido["radio"]), ("zt" if x["borde"] == "arriba" else "z", "cota", pedido["cota"])):
                if fijo is not None: continue                       # lo que ya se sabía se usó para afinar lo otro: no se devuelve como medida nueva
                d = res[clave]; M.append(dict(id=f"{fu}:{x['pieza']}.{var}", pieza=x["pieza"], variable=var, min=round(d["min"], 2), max=round(d["max"], 2), valor=round(d["valor"], 2), fuente=fu,
                                              metodo="contorno_de_un_cuerpo_redondo", lector="revolucion", mecanismo=f"anillos@{fu}:{a['referencia']}", apoyada_en=apoyo, epoca=a.get("epoca")))
    json.dump(dict(formato=1, lecturas=L, medidas=M), open(os.path.join(carpeta, "anillos_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    return L, M
