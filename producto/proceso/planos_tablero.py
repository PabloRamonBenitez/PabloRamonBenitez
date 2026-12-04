"""Planta, alzado, sección y volumen sacados del tablero (docs/DOCUMENTACION_PRODUCTO.md, paso 3). Sirve para cualquier tablero.

Reglas:
  - Los planos y el volumen salen de los MISMOS números (el centro del rango de cada variable): no pueden contradecirse (R3).
  - Cada línea de un plano la sitúa una coordenada (la coronación, su cota; un lado, su posición). Su trazo es el del peor estado entre
    las variables que la sitúan (R8):
        cerrada → continua · acotada → discontinua · supuesta → punteada.
    Aparte: lo que es solo el origen de medidas (un convenio) se dibuja en gris de puntos y rayas, y lo que solo se conoce por fuentes de
    otra época, en naranja: ninguna de las dos cosas es un dato confirmado de la época del proyecto.
  - Una pieza solo se dibuja en una vista si se conocen las variables de los dos ejes de esa vista. Si falta alguna, no se inventa: se
    apunta en «no se puede dibujar» con lo que falta.
  - Las formas están en un registro (FORMAS). Cada una dice, a partir de las variables de la pieza, qué contorno tiene en cada vista y
    de qué variables depende cada tramo. Una forma que no está en el registro se dibuja como su caja y se avisa.

Vistas: planta (X, Y) · alzado (X, Z) · seccion (Y, Z).
Convenio de posición: en una caja, x e y son su esquina de menor valor; en un cuerpo redondo, su centro. z es siempre la base.
Uso (desde producto/): python -m proceso.planos_tablero casos/<proyecto> <lámina.png> [volumen.stl]"""
import json, math, os, sys
import numpy as np

EJES = {"planta": ("X", "Y"), "alzado": ("X", "Z"), "seccion": ("Y", "Z")}
PEOR = {"cerrada": 0, "acotada": 1, "supuesta": 2}
TRAZO = {0: "continua", 1: "discontinua", 2: "punteada"}
NOMBRE = {"x": "posición a lo ancho", "y": "posición en fondo", "z": "cota de la base", "W": "ancho", "D": "fondo", "H": "alto", "zt": "cota superior",
          "radio": "radio", "semiancho": "ancho", "largo": "largo"}


def _arco(cx, cy, rx, ry, a0=0.0, a1=2 * math.pi, n=48):
    t = np.linspace(a0, a1, n); return np.c_[cx + rx * np.cos(t), cy + ry * np.sin(t)].tolist()


# ---------- registro de formas: valores de la pieza → {vista: [(polilínea, variables de las que depende)]} ----------
def _caja(v):
    """Prisma recto. Necesita x, W (eje X), y, D (eje Y), z, zt (eje Z)."""
    out = {}
    def rect(a0, a1, b0, b1, va, vb):          # cada lado lo sitúa UNA coordenada: el de abajo, la primera de vb; el de la derecha, posición + tamaño
        return [([[a0, b0], [a1, b0]], [vb[0]]), ([[a0, b1], [a1, b1]], [vb[1]] if vb[1] == "zt" else vb), ([[a0, b0], [a0, b1]], [va[0]]), ([[a1, b0], [a1, b1]], va)]
    X = ("x", "W") if all(k in v for k in ("x", "W")) else None; Y = ("y", "D") if all(k in v for k in ("y", "D")) else None
    Z = ("z", "zt") if all(k in v for k in ("z", "zt")) else None
    if X and Y: out["planta"] = rect(v["x"], v["x"] + v["W"], v["y"], v["y"] + v["D"], ["x", "W"], ["y", "D"])
    if X and Z: out["alzado"] = rect(v["x"], v["x"] + v["W"], v["z"], v["zt"], ["x", "W"], ["z", "zt"])
    if Y and Z: out["seccion"] = rect(v["y"], v["y"] + v["D"], v["z"], v["zt"], ["y", "D"], ["z", "zt"])
    return out, {"planta": ["x", "W", "y", "D"], "alzado": ["x", "W", "z", "zt"], "seccion": ["y", "D", "z", "zt"]}


def _redondo(v):
    """Cuerpo redondo de eje vertical (cilindro): círculo en planta, rectángulo en alzado y sección. x, y = centro."""
    out = {}; r = v.get("radio")
    if r is not None and "x" in v and "y" in v: out["planta"] = [(_arco(v["x"], v["y"], r, r), ["x", "y", "radio"])]
    for vista, c in (("alzado", "x"), ("seccion", "y")):
        if r is not None and c in v and "z" in v and "zt" in v:
            a0, a1 = v[c] - r, v[c] + r
            out[vista] = [([[a0, v["z"]], [a1, v["z"]]], ["z"]), ([[a0, v["zt"]], [a1, v["zt"]]], ["zt"]),
                          ([[a0, v["z"]], [a0, v["zt"]]], [c, "radio"]), ([[a1, v["z"]], [a1, v["zt"]]], [c, "radio"])]
    return out, {"planta": ["x", "y", "radio"], "alzado": ["x", "radio", "z", "zt"], "seccion": ["y", "radio", "z", "zt"]}


def _revolucion(v):
    """Cuerpo de revolución de eje vertical con perfil de lente: círculo en planta, elipse en alzado y sección.
    Admite el diámetro como W (lo que da un alzado) o como radio; x = borde izquierdo si viene con W, centro si viene con radio."""
    v = dict(v)
    if "radio" not in v and "W" in v: v["radio"] = v["W"] / 2; cx_de = ["x", "W"]; cx = v["x"] + v["radio"] if "x" in v else None
    else: cx_de = ["x", "radio"]; cx = v.get("x")
    out = {}; r = v.get("radio")
    if r is not None and cx is not None and "y" in v: out["planta"] = [(_arco(cx, v["y"], r, r), cx_de + ["y"])]
    if r is not None and "z" in v and "zt" in v:
        zm, rz = (v["z"] + v["zt"]) / 2, (v["zt"] - v["z"]) / 2
        if cx is not None: out["alzado"] = [(_arco(cx, zm, r, rz), cx_de + ["z", "zt"])]
        if "y" in v: out["seccion"] = [(_arco(v["y"], zm, r, rz), ["y", cx_de[1], "z", "zt"])]
    return out, {"planta": cx_de + ["y"], "alzado": cx_de + ["z", "zt"], "seccion": ["y", cx_de[1], "z", "zt"]}


FORMAS = {"prisma": _caja, "caja": _caja, "cilindro": _redondo, "revolucion": _revolucion}


def _a_caja(v):
    """Forma sin registrar: se reduce a su caja con lo que tenga (ancho = 2 × semiancho, fondo = largo, centrada en x, y)."""
    v = dict(v); dep = {}
    if "W" not in v and "semiancho" in v: v["W"] = 2 * v["semiancho"]; dep["W"] = "semiancho"
    if "D" not in v and "largo" in v: v["D"] = v["largo"]; dep["D"] = "largo"
    if "W" in dep and "x" in v: v["x"] -= v["W"] / 2
    if "D" in dep and "y" in v: v["y"] -= v["D"] / 2
    out, nec = _caja(v); cambia = lambda ks: [dep.get(k, k) for k in ks]
    return {vista: [(p, cambia(ks)) for p, ks in segs] for vista, segs in out.items()}, {k: cambia(ks) for k, ks in nec.items()}


def dibujables(tablero, estado):
    """Para cada vista: los tramos que se pueden dibujar (con su trazo) y las piezas que no, con lo que les falta."""
    V = {}
    for x in estado["variables"]: V.setdefault(x["pieza"], {})[x["variable"]] = x
    vistas = {k: dict(tramos=[], no_se_puede=[]) for k in EJES}; avisos = []
    for p in tablero["piezas"]:
        if p.get("solo"): continue
        vs = V.get(p["id"], {}); val = {k: (x["min"] + x["max"]) / 2 for k, x in vs.items() if x["min"] is not None and x["max"] is not None}
        f = FORMAS.get(p.get("forma"))
        if f is None: avisos.append(f"{p.get('nombre', p['id'])}: su forma no está entre las que el programa sabe dibujar todavía; se dibuja como la caja que la envuelve"); f = _a_caja
        segs, necesita = f(val)
        for vista in EJES:
            if vista in segs:
                for poli, deps in segs[vista]:
                    peor = max(PEOR.get(vs[k]["estado"], 2) for k in deps); trazo = TRAZO[peor]
                    if all(vs[k].get("mecanismos") == ["convenio"] for k in deps): trazo = "convenio"           # el origen: una definición, no un dato confirmado
                    elif trazo == "discontinua" and any(vs[k].get("de_otra_epoca") for k in deps): trazo = "otra_epoca"
                    vistas[vista]["tramos"].append(dict(pieza=p["id"], nombre=p.get("nombre", p["id"]), puntos=[[round(a, 3), round(b, 3)] for a, b in poli], trazo=trazo, depende_de=deps,
                                                        margen=round(max((vs[k]["max"] - vs[k]["min"]) / 2 for k in deps), 2)))
            else:
                faltan = [NOMBRE.get(k, k) for k in necesita[vista] if k not in val]
                vistas[vista]["no_se_puede"].append(dict(pieza=p["id"], nombre=p.get("nombre", p["id"]), falta=faltan))
    return dict(formato=1, vistas=vistas, avisos=avisos)


def volumen(tablero, estado):
    """La malla con los mismos números que los planos. Solo entran las piezas con los tres ejes conocidos. Devuelve (malla o None, piezas fuera)."""
    import trimesh
    V = {}
    for x in estado["variables"]: V.setdefault(x["pieza"], {})[x["variable"]] = x
    mallas, fuera = [], []
    for p in tablero["piezas"]:
        if p.get("solo"): continue
        v = {k: (x["min"] + x["max"]) / 2 for k, x in V.get(p["id"], {}).items() if x["min"] is not None}; forma = p.get("forma"); m = None
        if forma in ("cilindro", "revolucion") or (forma not in FORMAS and "radio" in v):
            r = v.get("radio", v["W"] / 2 if "W" in v else None); cx = v.get("x") if "radio" in v else (v["x"] + r if "x" in v and r else None)
            if None not in (r, cx) and all(k in v for k in ("y", "z", "zt")) and v["zt"] > v["z"]:
                if forma == "revolucion":
                    m = trimesh.creation.icosphere(subdivisions=3, radius=1.0); m.apply_scale([r, r, (v["zt"] - v["z"]) / 2]); m.apply_translation([cx, v["y"], (v["z"] + v["zt"]) / 2])
                else:
                    m = trimesh.creation.cylinder(radius=r, height=v["zt"] - v["z"], sections=64); m.apply_translation([cx, v["y"], (v["z"] + v["zt"]) / 2])
        else:
            if forma not in FORMAS:
                if "W" not in v and "semiancho" in v: v["W"] = 2 * v["semiancho"]; v["x"] = v["x"] - v["W"] / 2 if "x" in v else None
                if "D" not in v and "largo" in v: v["D"] = v["largo"]; v["y"] = v["y"] - v["D"] / 2 if "y" in v else None
            if all(v.get(k) is not None for k in ("x", "W", "y", "D", "z", "zt")) and v["zt"] > v["z"] and v["W"] > 0 and v["D"] > 0:
                m = trimesh.creation.box(extents=[v["W"], v["D"], v["zt"] - v["z"]]); m.apply_translation([v["x"] + v["W"] / 2, v["y"] + v["D"] / 2, (v["z"] + v["zt"]) / 2])
        (mallas.append(m) if m is not None else fuera.append(p.get("nombre", p["id"])))
    return (trimesh.util.concatenate(mallas) if mallas else None), fuera


def dibujar(planos, salida, titulo=""):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ls = {"continua": "-", "discontinua": "--", "punteada": ":", "convenio": "-.", "otra_epoca": "--"}
    color = {"convenio": "#8a8a8a", "otra_epoca": "#b06a00"}; nombres = {"planta": "Planta", "alzado": "Alzado", "seccion": "Sección transversal"}
    fig, axs = plt.subplots(1, 3, figsize=(19, 7.2))
    for ax, vista in zip(axs, ("planta", "alzado", "seccion")):
        D = planos["vistas"][vista]; hechas = set()
        for t in D["tramos"]:
            P = np.array(t["puntos"]); ax.plot(P[:, 0], P[:, 1], ls[t["trazo"]], color=color.get(t["trazo"], "#16211f"), lw=2.0 if t["trazo"] == "continua" else (1.0 if t["trazo"] == "convenio" else 1.4))
            if t["pieza"] not in hechas:
                hechas.add(t["pieza"]); todos = np.vstack([np.array(q["puntos"]) for q in D["tramos"] if q["pieza"] == t["pieza"]]); c = (todos.min(0) + todos.max(0)) / 2
                ax.text(c[0], c[1], t["nombre"], ha="center", va="center", fontsize=8.5, color="#1d5fa8", bbox=dict(boxstyle="round,pad=.15", fc="white", ec="none", alpha=.8))
        ax.set_aspect("equal", adjustable="datalim"); ax.grid(color="#e3e3e3", lw=.5); ax.tick_params(labelsize=8)
        ejes = EJES[vista]; ax.set_xlabel({"X": "a lo ancho (m)", "Y": "en fondo (m)"}[ejes[0]], fontsize=9); ax.set_ylabel({"Y": "en fondo (m)", "Z": "altura (m)"}[ejes[1]], fontsize=9)
        n = len({t["pieza"] for t in D["tramos"]}); ax.set_title(f"{nombres[vista]} — {n} pieza{'s' if n != 1 else ''} dibujada{'s' if n != 1 else ''}", fontsize=11)
        if not D["tramos"]: ax.text(0.5, 0.62, "No se puede dibujar todavía", ha="center", transform=ax.transAxes, fontsize=12, color="#b3372f"); ax.set_xticks([]); ax.set_yticks([])
        if D["no_se_puede"]:
            txt = "Falta para dibujar aquí:\n" + "\n".join(f"· {x['nombre']}: {', '.join(x['falta']) if x['falta'] else 'datos de la forma'}" for x in D["no_se_puede"][:9])
            ax.text(0.02, 0.02 if D["tramos"] else 0.5, txt, transform=ax.transAxes, fontsize=8, va="bottom" if D["tramos"] else "top", color="#b3372f",
                    bbox=dict(boxstyle="round,pad=.3", fc="white", ec="#b3372f", lw=.6, alpha=.9))
    fig.suptitle(titulo, fontsize=12)
    fig.text(0.5, 0.038, "Continua: confirmado por dos fuentes independientes.   Discontinua: una sola fuente o margen ancho.   Punteada: supuesto.", ha="center", fontsize=9.5)
    fig.text(0.5, 0.012, "Gris de puntos y rayas: origen de medidas (convenio).   Naranja: solo se conoce por fuentes de otra época." + ("   Hay avisos sobre formas simplificadas." if planos["avisos"] else ""), ha="center", fontsize=9.5)
    plt.tight_layout(rect=(0, .06, 1, .95)); plt.savefig(salida, dpi=100); plt.close(fig)


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from proceso.tablero import resolver
    carpeta = sys.argv[1]; T = json.load(open(os.path.join(carpeta, "tablero.json"), encoding="utf-8")); E = resolver(T).informe()
    P = dibujables(T, E); json.dump(P, open(os.path.join(carpeta, "planos_tablero.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if len(sys.argv) > 2: dibujar(P, sys.argv[2], "Planos sacados del tablero")
    for vista, D in P["vistas"].items():
        c = {k: sum(t["trazo"] == k for t in D["tramos"]) for k in ("continua", "discontinua", "punteada", "convenio", "otra_epoca") if any(t["trazo"] == k for t in D["tramos"])}
        print(f"{vista}: {len({t['pieza'] for t in D['tramos']})} piezas dibujadas {c}; no se puede: {[x['nombre'] for x in D['no_se_puede']]}")
    m, fuera = volumen(T, E)
    if m is not None and len(sys.argv) > 3: m.export(sys.argv[3])
    print("volumen:", "sin piezas completas" if m is None else f"{len(m.faces)} triángulos", "| fuera:", fuera)
