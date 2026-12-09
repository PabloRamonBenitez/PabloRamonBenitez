"""El tablero del buscaminas, capa 1: piezas × ejes (docs/DOCUMENTACION_PRODUCTO.md, apartados 9.2 y 10). Sirve para cualquier edificio.

CONTRATO DE DATOS (`<proyecto>/tablero.json`), el que comparten todos los lectores:

    {"formato": 1,
     "piezas":  [{"id": "a", "nombre": "…", "forma": "prisma", "variables": {"radio": {"eje": "XY"}}},      # variables propias, opcional
                 {"id": "t1", "nombre": "Tramo 1", "solo": ["W"]}],                                          # auxiliar: un tramo de una cadena de cotas
     "medidas": [{"id": "m1", "pieza": "a", "variable": "W", "valor": 20.0, "margen": 0.3,                   # o "min"/"max"
                  "fuente": "plano_1", "metodo": "cota_escrita", "lector": "leer_plano", "mecanismo": null, "supuesto": false}],
     "reglas":  [{"tipo": "apoya_sobre", "pieza": "b", "sobre": "a"}, …]}

  - Toda pieza tiene las variables x, y, z (posición de su origen), W, D, H (tamaño en X, Y, Z) y zt (cota superior), más las propias
    de su forma. Cada variable pertenece a un eje: X, Y, Z, o XY si vale para los dos de la planta (un radio).
  - Una MEDIDA es un rango de una variable, con su fuente, su método y quién la leyó.
  - APOYADA_EN (opcional): mecanismos de los que depende una medida sacada con ayuda de otra (una altura por sombra a partir de la altura
    de otra pieza; un ancho abatido sobre una cara de medidas conocidas). Junto a ellos, esa medida no cuenta como apoyo independiente.
  - MECANISMO: lo que hace que dos medidas compartan error. Por defecto, método + fuente. Dos medidas del mismo mecanismo cuentan
    como una sola para cerrar (regla R5: en metros, independencia de método, no de autor). Si empieza por «proyecto:», viene de un
    plano o maqueta de proyecto: cuenta, pero no cierra sin al menos un mecanismo de lo construido (regla R7).

REGLAS (ecuaciones lineales entre variables; propagan en cascada, como destapar un cero en el buscaminas):
    identidad      zt = z + H                         (automática, una por pieza)
    apoya_sobre    z de la pieza = zt de la de abajo
    cadena         suma de variables = total          {"tipo": "cadena", "partes": [["a","W"],["b","W"]], "total": ["c","W"]}
    igual          dos variables valen lo mismo       {"tipo": "igual", "a": ["a","H"], "b": ["b","H"]}
    mismo_centro   x e y comunes                      {"tipo": "mismo_centro", "piezas": ["a","b"]}
    proporcion     a = razón × b                      {"tipo": "proporcion", "a": ["a","H"], "b": ["b","H"], "razon": 0.8, "margen": 0.05}
    lineal         forma general                      {"tipo": "lineal", "terminos": [[["a","x"], 1], [["b","x"], -1]], "igual_a": 0, "margen": 0}
                   o desigualdad («detrás de», «más alto que»): en vez de "igual_a", "min" y/o "max" de la suma
  Una regla puede llevar "grupo" (el hecho visto en las fuentes del que sale, en palabras), "respaldo" y "que" (qué parte del hecho es).

Una regla lleva "comprobada": true si es segura (se ha leído tal cual en una fuente o se ha probado). Si no, es una relación declarada: lo
que se deduce a través de ella queda, como mucho, acotado. La identidad y la cadena de cotas son siempre seguras.
Cuando todas las variables de una relación declarada tienen medida propia, el tablero la comprueba solo: COMPROBADA (ya puede cerrar),
DESMENTIDA (deja de propagar y se dice) o COMPATIBLE (cabe, pero con márgenes demasiado anchos para darla por buena).
Una medida con "convenio": true fija el origen de coordenadas (una pieza de referencia): es una definición y cuenta como cerrada.

ÉPOCAS: el tablero puede llevar "epoca" (la del proyecto) y cada medida la suya. Una medida de otra época no se cruza a ciegas: se
adopta si no había nada (y entonces no cierra), apoya si coincide, o se anota como CAMBIO si no coincide. Sin época, todo vale igual.

ESTADOS de una variable: niebla (sin rango), supuesta (solo supuestos), acotada (rango ancho o un solo mecanismo), cerrada (rango
dentro de tolerancia y al menos dos mecanismos independientes). MINA: dos rangos fiables que no se tocan; se anota, no se corrige.
"""
import json, math, os
from collections import defaultdict
from itertools import combinations

# Cada pieza, a lo largo de cada eje: dónde empieza, cuánto mide y dónde acaba o dónde está su centro. Siempre igual, sea cual sea su forma:
#   a lo ancho: x (borde izquierdo), W (ancho), xc (centro) · en fondo: y (borde de delante), D (fondo), yc (centro) · en alto: z (base), H (alto), zt (cota superior)
BASE = {"x": "X", "y": "Y", "z": "Z", "W": "X", "D": "Y", "H": "Z", "zt": "Z", "xc": "X", "yc": "Y"}
# variables propias de una forma que, por definición, fijan una medida general: el ancho de un cuerpo redondo es dos veces su radio
DEFINE = {"radio": {"W": 2.0, "D": 2.0}, "semiancho": {"W": 2.0}, "largo": {"D": 1.0}}
INF = math.inf
POSICION = {"x": "W", "xc": "W", "y": "D", "yc": "D", "z": "H", "zt": "H"}
# De lo grande a lo pequeño, como se dibuja un edificio. Cada nivel es el marco del siguiente: no se busca una ventana antes de tener el
# muro en el que está. Cada pieza declara su nivel, o dentro de qué pieza está ("dentro_de") y en cuál de sus caras ("cara").
NIVELES = {1: "volumen fundamental", 2: "volúmenes secundarios", 3: "huecos y salientes", 4: "ventanas", 5: "carpinterías"}
TOL_NIVEL = {3: 0.10, 4: 0.05, 5: 0.02}      # cuánto hay que afinar para dar un dato por cerrado: metros en el volumen, centímetros en la carpintería
CARAS_DE = {"frente": ("x", "W", "z", "zt"), "lado": ("y", "D", "z", "zt"), "cubierta": ("x", "W", "y", "D")}
VE = {"X": "una vista desde arriba o un alzado de frente", "Y": "una vista desde arriba o una vista de lado", "Z": "un alzado, una sección o una foto desde el suelo",
      "XY": "una vista desde arriba"}


def _mec(m): return m.get("mecanismo") or f"{m.get('metodo', '?')}@{m.get('fuente', '?')}"


def _juntar(g):
    """Rango de un grupo de medidas compatibles y lo fino que da cada mecanismo por sí solo (ver la nota de _cruzar)."""
    por = defaultdict(list)
    for m in g: por[_mec(m) if not m.get("supuesto") else ("supuesto", id(m))].append(m)
    lo, hi, anchos = -INF, INF, {}
    for mec, ms in por.items():
        l = max(_rango(m)[0] for m in ms); h = min(_rango(m)[1] for m in ms); estrecho = min(_rango(m)[1] - _rango(m)[0] for m in ms)
        juntas = len(ms) > 1 and h - l < 0.5 * estrecho - 1e-9
        if juntas: l = min(_rango(m)[0] for m in ms); h = max(_rango(m)[1] for m in ms)                                         # apenas se rozan: se juntan
        lo, hi = max(lo, l), min(hi, h)
        if not isinstance(mec, tuple): anchos[mec] = h - l if juntas else estrecho
    return (lo, hi), anchos


def _rango(m):
    if "min" in m and "max" in m: return float(m["min"]), float(m["max"])
    g = float(m.get("margen", max(0.05, 0.01 * abs(m["valor"])))); return m["valor"] - g, m["valor"] + g


class Tablero:
    def __init__(self, datos):
        self.objetivo = datos.get("epoca"); self._ajenas_dentro, self._ajenas_adoptadas, self.cambios = set(), set(), []
        self.datos = datos; self.vars = {}; self.minas = []; self.cascada = []; self.ecuaciones = []; self.descartes = []; self.discordancias = []; self._sin_supuesto = set()
        for p in datos["piezas"]:
            ejes = dict(BASE, **{k: v.get("eje", "XY") for k, v in (p.get("variables") or {}).items()})
            if p.get("solo"): ejes = {k: e for k, e in ejes.items() if k in p["solo"]}            # tramo o medida auxiliar: no es un cuerpo del edificio
            for k, eje in ejes.items():
                self.vars[(p["id"], k)] = dict(pieza=p["id"], variable=k, eje=eje, lo=-INF, hi=INF, mecanismos=set(), fuentes=set(), supuesto=True, raices=set(), sin_comprobar=False,
                                               medidas=[], discordantes=[], deducida_de=[], tolerancia=(p.get("tolerancias") or {}).get(k))
            i, nom = p["id"], p.get("nombre", p["id"])
            if all((i, k) in self.vars for k in ("zt", "z", "H")):
                self._ec("identidad", f"cota superior = base + alto ({nom})", [((i, "zt"), 1), ((i, "z"), -1), ((i, "H"), -1)])
            for c, a, t, donde in (("xc", "x", "W", "a lo ancho"), ("yc", "y", "D", "en fondo")):
                if all((i, k) in self.vars for k in (c, a, t)): self._ec("identidad", f"centro {donde} = borde + mitad del tamaño ({nom})", [((i, c), 1), ((i, a), -1), ((i, t), -0.5)])
            for k, spec in (p.get("variables") or {}).items():
                for gen, veces in (spec.get("define") or DEFINE.get(k, {})).items():
                    if (i, gen) in self.vars and (i, k) in self.vars: self._ec("identidad", f"{NOMBRE.get(gen, gen)} = {veces:g} × {NOMBRE.get(k, k)} ({nom})", [((i, gen), 1), ((i, k), -veces)])
        self.auxiliar = {p["id"] for p in datos["piezas"] if p.get("solo")}
        self.marco = {p["id"]: p.get("dentro_de") for p in datos["piezas"]}; self.cara = {p["id"]: p.get("cara") for p in datos["piezas"]}; dicho = {p["id"]: p.get("nivel") for p in datos["piezas"]}
        def nivel(i, visto=()):
            if dicho.get(i): return int(dicho[i])
            m = self.marco.get(i); return 1 if not m or m in visto or m not in dicho else min(5, nivel(m, visto + (i,)) + 1)
        self.nivel = {i: nivel(i) for i in dicho}
        for (i, k), v in self.vars.items(): v["nivel"] = self.nivel[i]
        for p in datos["piezas"]:                                              # lo que está en una cara de otra pieza cabe dentro de esa cara: es su definición
            m, c = p.get("dentro_de"), p.get("cara")
            if not m or c not in CARAS_DE or p.get("solo"): continue
            i = p["id"]; txt = f"{p.get('nombre', i)} está dentro de {self.nombre_de(datos, m)}"
            for pos, tam in {"frente": (("x", "W"),), "lado": (("y", "D"),), "cubierta": (("x", "W"), ("y", "D"))}[c]:
                if all(k in self.vars for k in ((i, pos), (m, pos), (i, tam), (m, tam))):
                    self._ec("contencion", txt, [((i, pos), 1), ((m, pos), -1)], rango=(0, None), firme=True)
                    self._ec("contencion", txt, [((m, pos), 1), ((m, tam), 1), ((i, pos), -1), ((i, tam), -1)], rango=(0, None), firme=True)
                    self._ec("contencion", txt, [((m, pos), 1), ((m, tam), 1), ((i, pos), -1)], rango=(0, None), firme=True)      # ni empieza más allá de donde acaba su marco
            if c != "cubierta" and all(k in self.vars for k in ((i, "z"), (m, "z"), (i, "zt"), (m, "zt"))):
                self._ec("contencion", txt, [((i, "z"), 1), ((m, "z"), -1)], rango=(0, None), firme=True)
                self._ec("contencion", txt, [((m, "zt"), 1), ((i, "zt"), -1)], rango=(0, None), firme=True)
        self.nombre = {p["id"]: p.get("nombre", p["id"]) for p in datos["piezas"]}
        for r in datos.get("reglas", []): self._regla(r)

    @staticmethod
    def nombre_de(datos, i): return next((p.get("nombre", i) for p in datos["piezas"] if p["id"] == i), i)

    # ---------- niveles: qué está atado y qué espera ----------
    def caras_atadas(self, i):
        """Caras de la pieza de las que ya se conocen las cuatro esquinas por medidas (no por supuestos)."""
        ok = lambda k: self.vars.get((i, k), {}).get("estado") in ("acotada", "cerrada")
        return [c for c, ks in CARAS_DE.items() if all(ok(k) for k in ks)]

    def espera_a(self, i):
        """La pieza que hay que atar antes de buscar esta, o None si ya se puede. Lo que está en una cara espera a esa cara; un volumen
        secundario, a que su marco tenga atada al menos una."""
        m = self.marco.get(i)
        if not m or m not in self.nivel: return None
        atadas = self.caras_atadas(m); c = self.cara.get(i)
        return None if (c in atadas if c else bool(atadas)) else m

    def niveles(self):
        out = []
        for n in sorted(set(self.nivel[i] for i in self.nivel if i not in self.auxiliar)):
            P = [dict(id=i, nombre=self.nombre[i], caras_atadas=self.caras_atadas(i), espera_a=self.espera_a(i), dentro_de=self.marco.get(i), cara=self.cara.get(i))
                 for i in self.nivel if self.nivel[i] == n and i not in self.auxiliar]
            out.append(dict(nivel=n, nombre=NIVELES.get(n, f"nivel {n}"), piezas=P, atadas=sum(bool(p["caras_atadas"]) for p in P), abierto=any(not p["espera_a"] for p in P)))
        return out

    # ---------- reglas → ecuaciones lineales: Σ coef·var = c ± margen ----------
    def _ec(self, tipo, texto, terminos, c=0.0, margen=0.0, firme=None, rango=None):
        """firme: la relación es segura (una definición, o algo leído tal cual en una fuente). Si no, es una relación declarada sin comprobar
        y lo que se deduzca a través de ella no puede darse por cerrado. rango=(mín, máx): la suma no vale un número sino que cae en un
        intervalo, que puede estar abierto por un lado («está detrás de», «es más alto que»)."""
        firme = tipo in ("identidad", "cadena") if firme is None else firme
        ec = dict(tipo=tipo, texto=texto, terminos=[(tuple(v), float(k)) for v, k in terminos], c=float(c), margen=float(margen), firme=bool(firme))
        if rango is not None: ec["rango"] = (-INF if rango[0] is None else float(rango[0]), INF if rango[1] is None else float(rango[1]))
        self.ecuaciones.append(ec)

    def _regla(self, r):
        t = r["tipo"]; n = self.nombre; antes = len(self.ecuaciones)
        self._regla_(r)
        for ec in self.ecuaciones[antes:]:
            if "comprobada" in r: ec["firme"] = bool(r["comprobada"])
            if r.get("grupo"): ec.update(grupo=r["grupo"], respaldo=r.get("respaldo"), que=r.get("que"))     # varias ecuaciones de un mismo hecho visto en las fuentes

    def _regla_(self, r):
        t = r["tipo"]; n = self.nombre
        if t == "apoya_sobre": self._ec(t, f"{n[r['pieza']]} apoya sobre {n[r['sobre']]}", [((r["pieza"], "z"), 1), ((r["sobre"], "zt"), -1)])
        elif t == "cadena": self._ec(t, f"{len(r['partes'])} tramos suman el total", [(tuple(v), 1) for v in r["partes"]] + [(tuple(r["total"]), -1)], margen=r.get("margen", 0))
        elif t == "igual": self._ec(t, f"{n[r['a'][0]]} y {n[r['b'][0]]} tienen igual {NOMBRE.get(r['a'][1], r['a'][1])}", [(tuple(r["a"]), 1), (tuple(r["b"]), -1)], margen=r.get("margen", 0))
        elif t == "mismo_centro":
            a = r["piezas"][0]
            for b in r["piezas"][1:]:
                for k in ("xc", "yc"): self._ec(t, f"{n[a]} y {n[b]} comparten centro", [((a, k), 1), ((b, k), -1)], margen=r.get("margen", 0))
        elif t == "proporcion":
            g = r.get("margen", 0.0)                                          # el margen de la razón se reparte al propagar (ver _despejar)
            self.ecuaciones.append(dict(tipo=t, texto=f"{n[r['a'][0]]} es {r['razon']:g} veces {n[r['b'][0]]} en {r['a'][1]}",
                                        terminos=[(tuple(r["a"]), 1.0), (tuple(r["b"]), -float(r["razon"]))], c=0.0, margen=0.0, firme=False, razon=(float(r["razon"]), float(g))))
        elif t == "lineal":
            rango = (r.get("min"), r.get("max")) if ("min" in r or "max" in r) else None
            self._ec(t, r.get("texto", "relación lineal"), [(tuple(v), k) for v, k in r["terminos"]], r.get("igual_a", 0), r.get("margen", 0), rango=rango)
        else: raise ValueError(f"regla desconocida: {t}")

    def _propia(self, m):
        """¿La medida es de la época del proyecto? Sin época declarada en el proyecto, todas valen. Una medida sin fecha se toma por propia."""
        return self.objetivo is None or m.get("epoca") is None or str(m["epoca"]) == str(self.objetivo)

    # ---------- medidas → rango de cada variable ----------
    # Lecturas de una MISMA fuente (mismo mecanismo) que apenas se rozan no afinan el dato: sus errores van juntos, y si casi no coinciden
    # es que su margen era corto. Se juntan (de la más baja a la más alta) en vez de cruzarse; solo se cruzan si se solapan de verdad
    # (al menos la mitad de la más estrecha). Entre fuentes distintas, sí se cruzan siempre.
    def _cruzar(self):
        por = defaultdict(list)
        for m in self.datos.get("medidas", []):
            k = (m["pieza"], m["variable"])
            if k not in self.vars: raise ValueError(f"medida {m.get('id')}: no existe la variable {k}")
            if m.get("supuesto") and k in self._sin_supuesto: continue        # supuesto ya descartado porque chocaba con medidas
            if not self._propia(m) and id(m) not in self._ajenas_dentro: continue   # de otra época: solo entra si se ha decidido que vale (ver resolver)
            por[k].append(m)
        for k, todas in por.items():
            v = self.vars[k]; firmes_k = [m for m in todas if not m.get("supuesto")]
            ms = firmes_k or todas                                             # lo débil no corrige a lo fuerte: un supuesto solo cuenta si no hay ninguna medida
            for m in (todas if firmes_k else []):
                if m.get("supuesto") and k not in self._sin_supuesto and not any(_rango(m)[0] <= _rango(f)[1] + 1e-9 and _rango(m)[1] >= _rango(f)[0] - 1e-9 for f in firmes_k):
                    self.descartes.append(dict(pieza=k[0], variable=k[1], texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: el supuesto de {_rango(m)[0]:.2f}–{_rango(m)[1]:.2f} m no cuadra con las medidas y se descarta"))
            grupos = []                                                        # grupos compatibles: los que contienen el arranque de cada medida (no hace falta probar todas las combinaciones)
            for a in ms:
                g = tuple(m for m in ms if _rango(m)[0] <= _rango(a)[0] + 1e-9 <= _rango(m)[1] + 2e-9)
                grupos.append((len({_mec(m) for m in g if not m.get("supuesto")}), len(g), g))
            grupos.sort(key=lambda t: (-t[0], -t[1])); _, _, g = grupos[0]
            (lo, hi), anchos = _juntar(g); glo, ghi = lo, hi                    # lo que dice el bando elegido, antes de abrirlo por un empate
            empate = any(t[0] == grupos[0][0] and not set(map(id, t[2])) & set(map(id, g)) for t in grupos[1:])
            if empate:                                                         # dos bandos con el mismo respaldo: no se elige; el dato queda entre los dos y no puede cerrarse
                lo = min(_rango(m)[0] for m in ms); hi = max(_rango(m)[1] for m in ms)
            v["en_mina"] = empate
            v["apoyos"] = {}                                                   # una medida sacada con ayuda de otra (una altura por sombra, a partir de la altura de otra pieza) se apoya en ella
            for m in g:
                if m.get("apoyada_en") and not m.get("supuesto"): v["apoyos"].setdefault(_mec(m), set()).update(m["apoyada_en"])
            v.update(lo=lo, hi=hi, medidas=[m.get("id") for m in g], discordantes=[m.get("id") for m in ms if m not in g])
            v["anchos"] = anchos                                               # lo fino que es lo que da cada mecanismo por sí solo: dos lecturas gruesas que se rozan no dan un dato fino
            v["mecanismos"] = {_mec(m) for m in g if not m.get("supuesto")}; v["fuentes"] = {m.get("fuente") for m in g}; v["supuesto"] = not v["mecanismos"]
            if any(m.get("convenio") for m in g): v["mecanismos"] = {"convenio"}; v["supuesto"] = False        # el origen de coordenadas: una definición, no una incógnita
            v["raices"] = {k}; v["directo"] = (lo, hi)
            firmes_g = [m for m in g if not m.get("supuesto")]
            v["otra_epoca"] = bool(firmes_g) and all(id(m) in self._ajenas_adoptadas for m in firmes_g)       # solo se conoce por fuentes de otra época
            fuera = [m for m in ms if m not in g and not m.get("supuesto")]
            if fuera and len(self._independientes(v)) >= 2:                            # la mayoría tiene dos apoyos independientes: la que discrepa es una lectura discordante, no una mina
                self.discordancias.append(dict(pieza=k[0], variable=k[1], medidas=[m.get("id") for m in fuera],
                                               texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: {len(v['mecanismos'])} fuentes coinciden en {glo:.2f}–{ghi:.2f} m; se aparta la lectura de {', '.join(str(m.get('fuente')) for m in fuera)}"))
            elif fuera:
                de_proyecto = lambda ms: all(str(m.get("mecanismo") or "").startswith("proyecto:") for m in ms)    # un dibujo del proyecto frente a una fuente de lo construido
                obra = de_proyecto(g) != de_proyecto(fuera)
                self.minas.append(dict(pieza=k[0], variable=k[1], tipo="medidas", dentro=[m.get("id") for m in g], fuera=[m.get("id") for m in fuera], proyecto_frente_a_obra=obra,
                                       texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: {', '.join(sorted({str(m.get('fuente')) for m in g}))} dice{'n' if len({m.get('fuente') for m in g}) > 1 else ''} {glo:.2f}–{ghi:.2f} m; "
                                            + "; ".join(f"{m.get('fuente')} dice {_rango(m)[0]:.2f}–{_rango(m)[1]:.2f} m" for m in fuera)
                                            + (". Una es un dibujo del proyecto y la otra enseña lo construido: puede que se construyera distinto de como se dibujó, o que falle una de las dos lecturas" if obra else "")))

    # ---------- propagación en cascada ----------
    def _despejar(self, ec, objetivo):
        """Rango del término `objetivo` de la ecuación a partir de los demás (aritmética de intervalos). None si falta alguno."""
        lo, hi = ec.get("rango") or (ec["c"] - ec["margen"], ec["c"] + ec["margen"]); mec, fu, sup, rai = set(), set(), False, set(); self._flojo = not ec.get("firme", False); self._ajeno = False; self._apoyos = {}
        for v, k in ec["terminos"]:
            if v == objetivo[0]: continue
            x = self.vars[v]
            if not math.isfinite(x["lo"]) or not math.isfinite(x["hi"]): return None
            a, b = sorted((k * x["lo"], k * x["hi"]))
            if "razon" in ec and k != 1.0:                                    # la razón también tiene margen
                r, g = ec["razon"]; ext = [-(r + s) * q for s in (-g, g) for q in (x["lo"], x["hi"])]; a, b = min(ext), max(ext)
            lo, hi = lo - b, hi - a; mec |= x["mecanismos"]; fu |= x["fuentes"]; [self._apoyos.setdefault(q, set()).update(d) for q, d in (x.get("apoyos") or {}).items()]; sup = sup or x["supuesto"]; rai |= x["raices"]; self._flojo = self._flojo or x["sin_comprobar"]; self._ajeno = self._ajeno or x.get("otra_epoca", False)
        k = objetivo[1]
        if "razon" in ec and k != 1.0:
            r, g = ec["razon"]; ext = [q / (r + s) for s in (-g, g) for q in (-hi, -lo) if abs(r + s) > 1e-9]; return min(ext), max(ext), mec, fu, sup, rai
        a, b = sorted((lo / k, hi / k)); return a, b, mec, fu, sup, rai

    def _propagar(self, pasadas=60):
        for _ in range(pasadas):
            cambio = False
            for ec in self.ecuaciones:
                if not ec.get("activa", True): continue                        # relación desmentida por las medidas: no propaga
                for obj in ec["terminos"]:
                    r = self._despejar(ec, obj)
                    if r is None: continue
                    lo, hi, mec, fu, sup, rai = r; flojo = self._flojo; ajeno = self._ajeno; apo = self._apoyos; v = self.vars[obj[0]]
                    if lo > v["hi"] + 1e-6 or hi < v["lo"] - 1e-6:
                        self._mina_de_regla(v["raices"] | rai, ec); continue
                    finito = math.isfinite(lo) and math.isfinite(hi); vfin = math.isfinite(v["lo"]) and math.isfinite(v["hi"])
                    # lo más débil nunca corrige a lo más fuerte: un supuesto no estrecha un dato medido, y una relación sin comprobar no toca un dato ya cerrado
                    if vfin and not v["supuesto"] and not v.get("solo_limites") and (sup or (flojo and self._estado(v) == "cerrada")): continue
                    if vfin and v["supuesto"] and finito and not sup:          # y al revés: lo que sale de medidas SUSTITUYE al supuesto, no se cruza con él
                        if (v["lo"], v["hi"]) != (lo, hi):
                            antes = (v["lo"], v["hi"]); v.update(lo=lo, hi=hi, mecanismos=set(mec), fuentes=set(fu), raices=set(rai), supuesto=False, sin_comprobar=flojo, deducida_de=[ec["texto"]], apoyos={q: set(d) for q, d in apo.items()})
                            if ajeno and not v["medidas"]: v["otra_epoca"] = True
                            self.cascada.append(dict(pieza=obj[0][0], variable=obj[0][1], regla=ec["texto"], antes=antes, despues=(lo, hi),
                                                     texto=f"{self.nombre[obj[0][0]]}, {NOMBRE.get(obj[0][1], obj[0][1])}: {lo:.2f}–{hi:.2f} m por «{ec['texto']}», en lugar del supuesto de {antes[0]:.2f}–{antes[1]:.2f} m"))
                            cambio = True
                        continue
                    nlo, nhi = max(v["lo"], lo), min(v["hi"], hi)
                    estrecha = nlo > v["lo"] + 1e-6 or nhi < v["hi"] - 1e-6
                    nuevos = "rango" not in ec and not (mec <= v["mecanismos"]) and lo >= v["lo"] - 1e-6 and hi <= v["hi"] + 1e-6 and (hi - lo) <= (v["hi"] - v["lo"]) + 1e-6
                    if estrecha or nuevos:
                        antes = (v["lo"], v["hi"]); era_niebla = not math.isfinite(v["lo"]) or not math.isfinite(v["hi"])
                        if era_niebla and "rango" not in ec: v["padres"] = [q for q, _ in ec["terminos"] if q != obj[0]]
                        v.update(lo=nlo, hi=nhi); v["raices"] |= rai
                        if "rango" in ec: v["solo_limites"] = era_niebla or v.get("solo_limites", False)     # un límite no es una medida ni una confirmación: no suma fuentes
                        else:
                            v["solo_limites"] = False; v["mecanismos"] |= mec; v["fuentes"] |= fu
                            for q, d in apo.items(): v.setdefault("apoyos", {}).setdefault(q, set()).update(d)
                        if estrecha: v["sin_comprobar"] = v["sin_comprobar"] or flojo
                        if estrecha and ajeno and not v["medidas"]: v["otra_epoca"] = True
                        if era_niebla: v["supuesto"] = sup
                        elif finito: v["supuesto"] = v["supuesto"] and sup            # una cota por un solo lado no convierte un supuesto en dato
                        if ec["texto"] not in v["deducida_de"]: v["deducida_de"].append(ec["texto"])
                        if estrecha:
                            self.cascada.append(dict(pieza=obj[0][0], variable=obj[0][1], regla=ec["texto"], antes=antes, despues=(nlo, nhi),
                                                     texto=f"{self.nombre[obj[0][0]]}, {NOMBRE.get(obj[0][1], obj[0][1])}: " + (f"{'sale' if era_niebla else 'se estrecha a'} {nlo:.2f}–{nhi:.2f} m" if math.isfinite(nlo) and math.isfinite(nhi)
                                                           else f"no baja de {nlo:.2f} m" if math.isfinite(nlo) else f"no pasa de {nhi:.2f} m") + f" por «{ec['texto']}»"))
                        cambio = True
            if not cambio: break

    def _mina_de_regla(self, raices, ec):
        """Una contradicción entre medidas a través de reglas: se dice qué medidas originales no pueden ser ciertas a la vez, una sola vez."""
        clave = frozenset(raices)
        flojos = [k for k in clave if self.vars[k]["supuesto"]]
        if flojos:                                                             # un supuesto que choca con medidas no es una mina: se descarta y se dice
            for k in flojos:
                if k not in self._sin_supuesto:
                    x = self.vars[k]; lo, hi = x.get("directo", (x["lo"], x["hi"])); self._sin_supuesto.add(k)
                    self.descartes.append(dict(pieza=k[0], variable=k[1], texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: el supuesto de {lo:.2f}–{hi:.2f} m no cuadra con las medidas y se descarta"))
            self._repetir = True; return
        if any(m.get("clave") == clave for m in self.minas): return
        partes = []
        for k in sorted(clave):
            x = self.vars[k]; lo, hi = x.get("directo", (x["lo"], x["hi"]))
            partes.append(f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: {lo:.2f}–{hi:.2f} m ({', '.join(sorted(f for f in x['fuentes'] if f)) or 'supuesto'})")
        self.minas.append(dict(tipo="regla", clave=clave, variables=[list(k) for k in sorted(clave)], regla=ec["texto"],
                               texto="no pueden ser ciertas a la vez: " + "; ".join(partes)))

    # ---------- estados, lo que queda libre y la siguiente jugada ----------
    def _estado(self, v):
        if not math.isfinite(v["lo"]) or not math.isfinite(v["hi"]) or v.get("solo_limites"): return "niebla"      # saber entre qué límites cae no es saber cuánto mide
        if v["supuesto"] or not v["mecanismos"]: return "supuesta"
        mid = (v["lo"] + v["hi"]) / 2; escala = abs(mid)
        if v["variable"] in POSICION:                                          # para una posición, lo que cuenta es el tamaño de la pieza, no lo lejos que esté del origen
            t = self.vars.get((v["pieza"], POSICION[v["variable"]])); escala = abs(t["lo"] + t["hi"]) / 2 if t and math.isfinite(t["lo"]) and math.isfinite(t["hi"]) else 0.0
        tol = v["tolerancia"] or TOL_NIVEL.get(v.get("nivel"), max(0.10, 0.02 * escala))
        if v["mecanismos"] == {"convenio"}: return "cerrada"
        if v.get("otra_epoca"): return "acotada"                                             # solo se conoce por fuentes de otra época: no cierra
        if v["sin_comprobar"]: return "acotada"                                              # deducida a través de una relación declarada y no comprobada
        if v.get("en_mina"): return "acotada"                                               # dos bandos que se contradicen: no se cierra
        ap = v.get("apoyos") or {}; ind = self._independientes(v)
        construido = any(not m.startswith("proyecto:") and not any(a.startswith("proyecto:") for a in ap.get(m, ())) for m in v["mecanismos"])      # R7: ni un plano de proyecto, ni algo cuya escala sale de uno
        finos = list(ind); estrecho = min([v["anchos"][m] for m in ind if m in v.get("anchos", {})] or [0.0])
        d = v.get("directo"); solo_directo = d is not None and abs((v["hi"] - v["lo"]) - (d[1] - d[0])) < 1e-9      # el rango sale solo de cruzar sus medidas (ninguna regla lo ha afinado)
        if v.get("medidas") and solo_directo and v["hi"] - v["lo"] < 0.5 * estrecho - 1e-9: finos = []       # dos lecturas que apenas se rozan no dan un dato fino: tienen que solaparse de verdad
        padres = v.get("padres")                                                            # un dato deducido (no medido) solo cierra si aquello de lo que sale está cerrado
        if padres and not v.get("medidas") and not all(self._estado_de(q) == "cerrada" for q in padres): return "acotada"
        return "cerrada" if len(finos) >= 2 and construido and v["hi"] - v["lo"] <= 2 * tol + 1e-9 else "acotada"

    def _estado_de(self, k, _pila=()):
        if k in _pila: return "acotada"
        v = self.vars[k]; padres = v.get("padres")
        if padres and not v.get("medidas"): return "cerrada" if all(self._estado_de(q, _pila + (k,)) == "cerrada" for q in padres) and self._estado(dict(v, padres=None)) == "cerrada" else self._estado(dict(v, padres=None)) if self._estado(dict(v, padres=None)) != "cerrada" else "acotada"
        return self._estado(v)

    def _independientes(self, v):
        """De los mecanismos de una variable, los que cuentan como apoyos independientes: el que se apoya en otro de los suyos no suma."""
        M = set(v["mecanismos"]) - {"convenio"}; ap = v.get("apoyos") or {}
        libres = {m for m in M if not (ap.get(m, set()) & (M - {m}))}; out, vistos = set(), []
        for m in sorted(libres):                                               # dos que se apoyan en lo mismo (la misma escala de un plano) cuentan como uno
            if ap.get(m) and any(ap[m] & a for a in vistos): continue
            if ap.get(m): vistos.append(set(ap[m]))
            out.add(m)
        return out

    def _comprobar_relaciones(self):
        """Una relación declarada o vista («apoya sobre», «son iguales», «está detrás de») se comprueba cuando todas sus variables se conocen
        por medidas, directamente o a través de definiciones (el centro sale del borde y el tamaño; el ancho, del radio): si la cumplen
        dentro de tolerancia queda COMPROBADA y ya puede cerrar datos; si la incumplen queda DESMENTIDA y deja de propagar (no es una
        mina entre fuentes: es una relación que no era cierta); si aún no hay datos a todos los lados, SIN COMPROBAR."""
        for ec in self.ecuaciones:
            ec["firme"] = ec["firme0"]; ec["activa"] = True
            if ec["firme0"]: ec["estado"] = "segura"; continue
            ec["estado"] = "sin_comprobar"
            if "razon" in ec: continue
            T = [(self.vars[v], k) for v, k in ec["terminos"]]
            if any(not math.isfinite(x["lo"]) or not math.isfinite(x["hi"]) or x["supuesto"] for x, _ in T): continue
            lo = sum(min(k * x["lo"], k * x["hi"]) for x, k in T); hi = sum(max(k * x["lo"], k * x["hi"]) for x, k in T)
            mag = max(abs(x["lo"] + x["hi"]) / 2 for x, _ in T); tol = max(0.15, 0.02 * mag)
            if "rango" in ec:                                                   # desigualdad: se cumple si todo lo medido cae dentro; se desmiente si todo cae fuera
                a, b = ec["rango"]
                if lo > b + 1e-9 or hi < a - 1e-9:
                    ec["estado"] = "desmentida"; ec["activa"] = False; ec["detalle"] = f"las medidas dan {lo:.2f} a {hi:.2f} m, fuera de lo que la relación permite"
                elif lo >= a - 1e-9 and hi <= b + 1e-9: ec["estado"] = "comprobada"; ec["firme"] = True
                else: ec["estado"] = "compatible"
                continue
            if lo > ec["c"] + ec["margen"] + 1e-9 or hi < ec["c"] - ec["margen"] - 1e-9:
                ec["estado"] = "desmentida"; ec["activa"] = False; ec["detalle"] = f"las medidas dan una diferencia de {lo - ec['c']:.2f} a {hi - ec['c']:.2f} m"
            elif hi - lo <= 2 * tol + 1e-9: ec["estado"] = "comprobada"; ec["firme"] = True
            else: ec["estado"] = "compatible"

    def _una_pasada(self):
        self.descartes, self._sin_supuesto = [], set()
        for _ in range(8):                                                     # se repite si hubo que descartar algún supuesto
            self.minas, self.cascada, self.discordancias, self._repetir = [], [], [], False
            for v in self.vars.values():
                v.update(lo=-INF, hi=INF, mecanismos=set(), fuentes=set(), supuesto=True, raices=set(), sin_comprobar=False, otra_epoca=False, medidas=[], discordantes=[], deducida_de=[], apoyos={}, solo_limites=False, padres=None, en_mina=False, anchos={}); v.pop("directo", None)
            self._cruzar()
            for ec in self.ecuaciones: ec.setdefault("firme0", ec.get("firme", False)); ec["firme"] = ec["firme0"]; ec["activa"] = ec["firme0"]
            self._propagar()                                                   # primero, solo lo seguro: medidas y definiciones
            self._comprobar_relaciones()                                       # con eso se mira qué relaciones se cumplen
            self._propagar()                                                   # y después propagan también las que no están desmentidas
            if not self._repetir: break

    def resolver(self):
        """Primero, solo con las medidas de la época del proyecto. Después se mira cada medida de otra época contra lo que ha salido:
          - si de esa variable no se sabía nada (o solo un supuesto), se ADOPTA: vale como dato, pero no puede cerrar;
          - si cabe en el rango, APOYA: lo que se ve hoy coincide con lo de entonces, y cuenta como una fuente más;
          - si no cabe, no es una mina: es un CAMBIO entre épocas (o una de las dos fuentes falla), y se anota."""
        self._ajenas_dentro, self._ajenas_adoptadas, self.cambios = set(), set(), []
        self._una_pasada()
        ajenas = [m for m in self.datos.get("medidas", []) if not self._propia(m)]
        if ajenas:
            adoptada = {}
            for m in ajenas:
                k = (m["pieza"], m["variable"]); v = self.vars[k]; lo, hi = _rango(m)
                if not math.isfinite(v["lo"]) or not math.isfinite(v["hi"]) or v["supuesto"]:
                    otra = adoptada.get(k)
                    if otra and (lo > _rango(otra)[1] + 1e-9 or hi < _rango(otra)[0] - 1e-9):   # ya se adoptó otra de otra época y no coinciden: es un cambio entre épocas, no una mina
                        self.cambios.append(dict(pieza=k[0], variable=k[1], epoca=m.get("epoca"), fuente=m.get("fuente"), antes=[round(x, 2) for x in _rango(otra)], despues=[round(lo, 2), round(hi, 2)],
                                                 texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: en «{otra.get('epoca')}» ({otra.get('fuente')}), {_rango(otra)[0]:.2f}–{_rango(otra)[1]:.2f} m; en «{m.get('epoca')}» ({m.get('fuente')}), {lo:.2f}–{hi:.2f} m. Ha cambiado, o una de las dos fuentes falla"))
                        continue
                    adoptada.setdefault(k, m); self._ajenas_dentro.add(id(m)); self._ajenas_adoptadas.add(id(m))
                elif lo <= v["hi"] + 1e-9 and hi >= v["lo"] - 1e-9: self._ajenas_dentro.add(id(m))
                else:
                    self.cambios.append(dict(pieza=k[0], variable=k[1], epoca=m.get("epoca"), fuente=m.get("fuente"), antes=[round(v["lo"], 2), round(v["hi"], 2)], despues=[round(lo, 2), round(hi, 2)],
                                             texto=f"{self.nombre[k[0]]}, {NOMBRE.get(k[1], k[1])}: en la época del proyecto, {v['lo']:.2f}–{v['hi']:.2f} m; "
                                                   f"en «{m.get('epoca')}» ({m.get('fuente')}), {lo:.2f}–{hi:.2f} m. Ha cambiado, o una de las dos fuentes falla"))
            if self._ajenas_dentro: self._una_pasada()
        for v in self.vars.values(): v["estado"] = self._estado(v)
        return self

    def libres(self):
        """Cuántas variables quedan en niebla por eje, y cuántas de ellas quedarían atadas por alguna regla si se supiera otra."""
        n = defaultdict(int); atables = defaultdict(int)
        en_regla = {v for ec in self.ecuaciones if ec["tipo"] != "identidad" for v, _ in ec["terminos"]}
        for k, v in self.vars.items():
            if v["estado"] == "niebla" and k[1] not in ("xc", "yc"):               # el centro no es una incógnita más: sale del borde y el tamaño
                n[v["eje"]] += 1
                if k in en_regla: atables[v["eje"]] += 1
        return dict(niebla=dict(n), atadas_por_regla=dict(atables))

    def jugadas(self):
        """Qué conviene conseguir, de más a menos urgente, en palabras corrientes: primero las contradicciones; después, por pieza y eje,
        lo que no se sabe, lo que solo es un supuesto y lo que depende de una sola fuente. Las piezas de las que ya se sabe algo van antes."""
        J = [dict(prioridad=0, tipo="mina", texto="Se contradicen: " + m["texto"]) for m in self.minas]
        J += [dict(prioridad=0.5, tipo="relacion", texto=f"No cuadra: «{r['texto']}»" + (f" (lo dicen {r['respaldo']['fuentes']} fuentes)" if r.get("respaldo") else "") + f", pero {r['detalle'] or 'las medidas no lo cumplen'}")
              for r in self.vistas() if r["estado"] == "desmentida"]
        orden = {"niebla": 1, "supuesta": 2, "otra_epoca": 2.5, "acotada": 3}; G = defaultdict(list); sabe = defaultdict(int)
        for (p, k), v in self.vars.items():
            if p in self.auxiliar or k in ("xc", "yc"): continue
            if v["estado"] in ("acotada", "cerrada"): sabe[p] += 1
            est = "otra_epoca" if v["estado"] == "acotada" and v.get("otra_epoca") else v["estado"]
            if est in orden and not (k == "zt" and self.vars.get((p, "H"), {}).get("estado") == v["estado"]): G[(p, v["eje"], est)].append(k)
        fin = {"supuesta": "solo se apoya en un supuesto", "acotada": "depende de una sola fuente o tiene un margen ancho",
               "otra_epoca": "solo se conoce por fuentes de otra época; hace falta una de la época del proyecto"}
        for (p, eje, est), ks in sorted(G.items(), key=lambda g: (orden[g[0][2]], -sabe[g[0][0]], g[0][0], g[0][1])):
            cosas = " ni ".join(NOMBRE.get(k, k) for k in ks) if est == "niebla" else " y ".join(NOMBRE.get(k, k) for k in ks)
            frase = f"no se sabe {cosas}" if est == "niebla" else f"{cosas}: {fin[est]}"
            if est == "niebla":                                                 # lo que se sabe por un solo lado se dice: orienta la búsqueda
                lados = [f"{NOMBRE.get(k, k)} no baja de {self.vars[(p, k)]['lo']:.1f} m" for k in ks if math.isfinite(self.vars[(p, k)]["lo"])] + \
                        [f"{NOMBRE.get(k, k)} no pasa de {self.vars[(p, k)]['hi']:.1f} m" for k in ks if math.isfinite(self.vars[(p, k)]["hi"])]
                if lados: frase += " (solo que " + " y ".join(lados) + ")"
            esp = self.espera_a(p)
            J.append(dict(prioridad=orden[est], tipo=est, pieza=p, eje=eje, variables=ks, nivel=self.nivel[p], espera_a=esp,
                          texto=f"{self.nombre[p]}: {frase}. " + (f"Antes hay que atar {self.nombre[esp]}." if esp else f"Hace falta {VE[eje]}.")))
        # de lo grande a lo pequeño: primero lo que no cuadra; después, nivel a nivel; lo que espera a su marco, al final
        return sorted(J, key=lambda j: (0 if j["tipo"] in ("mina", "relacion") else 1, bool(j.get("espera_a")), j.get("nivel", 0)))

    def vistas(self):
        """Las relaciones que vienen de un hecho visto en las fuentes, una por hecho: en qué se ha comprobado, en qué se ha desmentido y en qué
        falta. Y las declaradas a mano, solo si las medidas las desmienten."""
        G = {}
        for e in self.ecuaciones:
            if e.get("grupo"): G.setdefault(e["grupo"], []).append(e)
            elif e["tipo"] != "identidad" and e.get("estado") == "desmentida": G.setdefault(e["texto"][0].upper() + e["texto"][1:], []).append(e)   # una relación declarada que no cuadra también se enseña
        out = []
        for g, es in G.items():
            por = defaultdict(list)
            for e in es: por[e.get("estado", "sin_comprobar")].append(e.get("que") or e["texto"])
            if por["desmentida"]: estado = "desmentida"
            elif por["sin_comprobar"] or por["compatible"]: estado = "comprobada_en_parte" if por["comprobada"] or por["segura"] else "sin_comprobar"
            else: estado = "comprobada"
            f = lambda k: sorted(set(por[k]))
            out.append(dict(texto=g, respaldo=es[0].get("respaldo"), estado=estado, comprobada_en=f("comprobada") + f("segura"), desmentida_en=f("desmentida"), sin_comprobar_en=f("sin_comprobar") + f("compatible"),
                            detalle="; ".join(f"{e.get('que') or e['texto']}: {e['detalle']}" for e in es if e.get("estado") == "desmentida" and e.get("detalle")) or None))
        return out

    def informe(self):
        M = [{k: v for k, v in m.items() if k != "clave"} for m in self.minas]
        fin = lambda v: math.isfinite(v["lo"]) and math.isfinite(v["hi"]) and not v.get("solo_limites")     # min y max van siempre juntos: lo acotado por un solo lado sigue siendo niebla y se dice aparte
        V = [dict(pieza=p, variable=k, eje=v["eje"], estado=v["estado"], min=round(v["lo"], 3) if fin(v) else None, max=round(v["hi"], 3) if fin(v) else None,
                  al_menos=round(v["lo"], 3) if not fin(v) and math.isfinite(v["lo"]) else None, como_mucho=round(v["hi"], 3) if not fin(v) and math.isfinite(v["hi"]) else None, mecanismos=sorted(v["mecanismos"]), fuentes=sorted(x for x in v["fuentes"] if x),
                  medidas=v["medidas"], discordantes=v["discordantes"], deducida_de=v["deducida_de"], por_relacion_sin_comprobar=v["sin_comprobar"], de_otra_epoca=bool(v.get("otra_epoca"))) for (p, k), v in self.vars.items()]
        cuenta = defaultdict(int)
        for v in V: cuenta[v["estado"]] += 1
        return dict(formato=1, resumen=dict(cuenta), libres=self.libres(), variables=V, minas=M, relaciones=[dict(texto=e["texto"], tipo=e["tipo"], estado=e.get("estado", "sin_comprobar"), detalle=e.get("detalle"), grupo=e.get("grupo")) for e in self.ecuaciones if e["tipo"] not in ("identidad", "contencion")],
                    relaciones_vistas=self.vistas(), niveles=self.niveles(),
                    epoca_del_proyecto=self.objetivo, cambios_entre_epocas=self.cambios, lecturas_discordantes=self.discordancias, supuestos_descartados=sorted(self.descartes, key=lambda d: (d["pieza"], d["variable"], d["texto"])), cascada=self.cascada, jugadas=self.jugadas())


NOMBRE = {"xc": "centro a lo ancho", "yc": "centro en fondo", "x": "posición a lo ancho", "y": "posición en fondo", "z": "cota de la base", "W": "ancho", "D": "fondo", "H": "alto", "zt": "cota superior",
          "radio": "radio", "semiancho": "mitad del ancho", "largo": "largo", "razon_trasera": "cuánto baja hacia atrás"}


def resolver(datos): return Tablero(datos).resolver()


if __name__ == "__main__":
    import sys
    carpeta = sys.argv[1]; T = resolver(json.load(open(os.path.join(carpeta, "tablero.json"), encoding="utf-8"))); I = T.informe()
    json.dump(I, open(os.path.join(carpeta, "tablero_estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(I["resumen"], I["libres"])
    for c in I["cascada"]: print("  cascada:", c["texto"])
    for m in I["minas"]: print("  MINA:", m["texto"])
    for j in I["jugadas"][:8]: print("  jugada:", j["texto"])
