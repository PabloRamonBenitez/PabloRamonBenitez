"""Representador: convierte el expediente de un edificio en un volumen 3D (STL), sin código propio del edificio.

Lee `representacion.json` de la carpeta del expediente: una lista de piezas genéricas (prisma = planta × alturas, cilindro = centro ×
radio × alturas) cuyas dimensiones se escriben como referencias al expediente, nunca como números sueltos sin fuente:

  - número                      → constante del método (solo 0, para «desde el suelo»)
  - {"cota": "C17"}             → medida del expediente (la que el comprobador contrasta con dos referencias)
  - {"expr": "C31 + N_P * C08"} → cuenta con medidas, parámetros y lecturas en bruto de las fotos (funciones `semi`, `n`, `media`)
  - {"valor": 6, "tipo": "supuesto", "fuente": "…"} → lo que el expediente no dice; se declara y se cuenta aparte

Cada parámetro sale con su procedencia (cota, derivado, supuesto), para que el informe diga cuánto del volumen es medido y cuánto supuesto.
Uso (desde producto/): python -m representador.construir casos/<edificio> SALIDA.stl"""
import ast, json, math, os, sys
import numpy as np
from manifold3d import Manifold, CrossSection, Mesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from expediente.formato import cargar

_OPS = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.Constant, ast.Name, ast.Load,
        ast.Call, ast.List, ast.Tuple)


_FUNCIONES = ("semi", "n", "media", "sqrt")


class Contexto:
    """Resuelve valores contra el expediente y anota de dónde sale cada uno."""

    def __init__(self, ex, rep):
        self.ex, self.rep = ex, rep
        self.cotas = {c["id"]: c for c in ex.cotas}
        self.bruto = {e["id"]: e.get("en_bruto") or {} for e in ex.evidencias}
        self.param, self.origen, self.dep = {}, {}, {}          # dep: nombre → (cotas de las que depende, supuestos de los que depende)          # nombre → valor, nombre → (tipo, de dónde)
        for k, v in rep.get("parametros", {}).items():
            self.param[k] = self.valor(v, k)

    # funciones disponibles en las expresiones
    def _semi(self, ev, clave):
        a, b = self.bruto[ev][clave]; return (b - a) / 2.0

    def _n(self, ev, clave):
        return float(len(self.bruto[ev][clave]))

    def _nombres(self, expr):
        arbol = ast.parse(expr, mode="eval")
        for nodo in ast.walk(arbol):
            if not isinstance(nodo, _OPS): raise ValueError(f"expresión no permitida: {expr!r} ({type(nodo).__name__})")
            if isinstance(nodo, ast.Name) and nodo.id not in self.cotas and nodo.id not in self.param and nodo.id not in _FUNCIONES:
                raise ValueError(f"expresión no permitida: {expr!r} (nombre desconocido {nodo.id!r})")
        return arbol

    def valor(self, v, nombre=None):
        if isinstance(v, (int, float)):
            if v != 0: raise ValueError(f"{nombre}: número {v} sin fuente (solo se admite 0)")
            return 0.0
        if "cota" in v:
            c = self.cotas[v["cota"]]
            if nombre: self.origen[nombre] = ("cota", f"{c['id']} {c['nombre']}"); self.dep[nombre] = ({c["id"]}, set())
            return float(c["valor"])
        if "expr" in v:
            arbol = self._nombres(v["expr"]); usadas, evs = set(), set()
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Name) and nodo.id in self.cotas: usadas.add(nodo.id)
                if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str): evs.add(nodo.value)
            env = {"semi": self._semi, "n": self._n, "media": lambda *xs: sum(xs) / len(xs), "sqrt": math.sqrt}
            env.update({k: float(c["valor"]) for k, c in self.cotas.items()}); env.update(self.param)
            r = eval(compile(arbol, "<expr>", "eval"), {"__builtins__": {}}, env); r = [float(x) for x in r] if isinstance(r, (list, tuple)) else float(r)
            if nombre:
                params = {nodo.id for nodo in ast.walk(arbol) if isinstance(nodo, ast.Name) and nodo.id in self.param}
                tipos = {self.origen.get(q, ("derivado",))[0] for q in params}
                tipo = "supuesto" if "supuesto" in tipos else ("derivado" if evs or "derivado" in tipos else "cota")
                self.origen[nombre] = (tipo, v.get("fuente") or v["expr"])
                cs, ss = set(usadas), set()
                for q in params:
                    c2, s2 = self.dep.get(q, (set(), set())); cs |= c2; ss |= s2
                self.dep[nombre] = (cs, ss)
            return r
        if "valor" in v:
            if v.get("tipo") not in ("supuesto", "derivado") or not v.get("fuente"):
                raise ValueError(f"{nombre}: un valor escrito a mano tiene que decir tipo (supuesto/derivado) y fuente")
            if nombre:
                self.origen[nombre] = (v["tipo"], v["fuente"])
                self.dep[nombre] = (set(), {nombre} if v["tipo"] == "supuesto" else set())
            return v["valor"]
        raise ValueError(f"{nombre}: valor no reconocido {v!r}")


def construir(carpeta):
    """Devuelve (Manifold, piezas resueltas, contexto)."""
    ex = cargar(carpeta)
    rep = json.load(open(os.path.join(carpeta, "representacion.json"), encoding="utf-8"))
    cx = Contexto(ex, rep); piezas, total = [], None
    for p in rep["piezas"]:
        pid = p["id"]; z0 = cx.valor(p["z0"], f"{pid}.z0"); z1 = cx.valor(p["z1"], f"{pid}.z1")
        if z1 <= z0: raise ValueError(f"{pid}: z1 ({z1:.2f}) no está por encima de z0 ({z0:.2f})")
        if p["tipo"] == "prisma":
            pl = cx.valor(p["planta"], f"{pid}.planta") if isinstance(p["planta"], dict) else p["planta"]
            q = np.asarray(pl, float); x, y = q[:, 0], q[:, 1]
            if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0: q = q[::-1]       # sentido antihorario, o el prisma sale vacío
            m = Manifold.extrude(CrossSection([q]), z1 - z0).translate((0, 0, z0)); dim = dict(vertices=len(pl))
            if m.volume() <= 0: raise ValueError(f"{pid}: la planta no encierra área")
        elif p["tipo"] == "cilindro":
            c = cx.valor(p["centro"], f"{pid}.centro"); r = cx.valor(p["r"], f"{pid}.r")
            m = Manifold.cylinder(z1 - z0, r, r, 96).translate((c[0], c[1], z0)); dim = dict(r=r, centro=list(c))
        elif p["tipo"] == "tronco_arcos":                 # sólido entre dos arcos de elipse paralelos (cono elíptico truncado): una concha maciza
            from representador.formas import arco
            import trimesh
            c = np.asarray(cx.valor(p["centro"], f"{pid}.centro"), float); az = math.radians(cx.valor(p["azimut"], f"{pid}.azimut"))
            a1, b1 = cx.valor(p["a"], f"{pid}.a"), cx.valor(p["b"], f"{pid}.b"); k = cx.valor(p["k"], f"{pid}.k"); L = cx.valor(p["L"], f"{pid}.L")
            f = np.array([math.sin(az), math.cos(az), 0.0]); u = np.array([math.cos(az), -math.sin(az), 0.0])     # f: hacia donde mira el arco
            frente = np.array([c[0], c[1], z0]) + f * L / 2; atras = frente - f * L
            P = np.vstack([arco(frente, u, [0, 0, 1], a1, b1), arco(atras, u, [0, 0, 1], a1 * k, b1 * k)])
            h = trimesh.convex.convex_hull(P)
            m = Manifold(Mesh(vert_properties=np.asarray(h.vertices, np.float32), tri_verts=np.asarray(h.faces, np.uint32)))
            dim = dict(a=a1, b=b1, k=k, L=L, azimut=math.degrees(az), centro=list(c))
        elif p["tipo"] == "lamina":                     # una forma del catálogo (representador/formas.py) con espesor: cubiertas, conchas
            from representador.formas import superficie, solido_lamina, CATALOGO
            if p["forma"] not in CATALOGO: raise ValueError(f"{pid}: forma desconocida {p['forma']!r}")
            par = {k: cx.valor(v, f"{pid}.{k}") for k, v in p["parametros"].items()}
            faltan = set(CATALOGO[p["forma"]]["params"]) - set(par)
            if faltan: raise ValueError(f"{pid}: a la forma {p['forma']} le faltan {sorted(faltan)}")
            t = solido_lamina(superficie(p["forma"], par, n=48, extension=cx.valor(p["extension"], f"{pid}.extension")), cx.valor(p["espesor"], f"{pid}.espesor"))
            t.apply_translation((0, 0, z0))
            m = Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
            if m.status().name != "NoError" or m.volume() <= 0: raise ValueError(f"{pid}: la lámina no es un sólido cerrado ({m.status().name})")
            dim = dict(forma=p["forma"], parametros={k: round(float(v), 3) for k, v in par.items()})
        else:
            raise ValueError(f"{pid}: tipo de pieza desconocido {p['tipo']!r}")
        cs, ss = set(), set()
        for k, (c2, s2) in cx.dep.items():
            if k.startswith(pid + "."): cs |= c2; ss |= s2
        piezas.append(dict(id=pid, tipo=p["tipo"], z0=z0, z1=z1, nombre=p.get("nombre", pid), cotas=sorted(cs), supuestos=sorted(ss), malla=m, **dim))
        total = m if total is None else total + m
    return total, piezas, cx


def a_trimesh(m):
    import trimesh
    me = m.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)


if __name__ == "__main__":
    m, piezas, cx = construir(sys.argv[1])
    a_trimesh(m).export(sys.argv[2])
    for p in piezas: print({k: v for k, v in p.items() if k != "malla"})
    for k, (t, f) in cx.origen.items(): print(f"{k:16s} {t:9s} {f}")
