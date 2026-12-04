"""Llevar al tablero lo que dicen las fuentes de un proyecto (docs/DOCUMENTACION_PRODUCTO.md, paso 2). El mismo código para cualquier
edificio: lee lo que haya en la carpeta del proyecto y escribe `tablero.json` con el contrato de `proceso/tablero.py`.

Qué sabe leer hoy de la carpeta:
  - `representacion.json` + `cotas.json` + `lecturas.json`  → piezas, y una medida por cada lectura de una cota que alimenta directamente
    una variable de una pieza. Dos piezas que usan la misma cota quedan unidas por una regla (apoyo o igualdad).
  - `planos.json` (qué planos hay, su lectura con `proceso/leer_plano.py` y dónde cae cada pieza en el dibujo) → medidas escritas (cotas,
    niveles) y medidas tomadas a escala sobre el dibujo. Todas las de un mismo plano comparten mecanismo: es un solo dibujo.
  - `textos.json` (lo que dicen los documentos: número de plantas…) → rangos de partida, marcados como supuesto.
  - `vistas_arriba.json` y `vistas_arriba_lecturas.json` (círculos medidos en vistas de satélite y lecturas sobre la huella del mapa).
  - `tablero_base.json` (piezas y reglas declaradas, cuando no hay representación).
  - `abatimientos.json` (caras abatidas en fotos, con los bordes de otras piezas señalados) → medidas por geometría descriptiva, tomando
    las esquinas conocidas del propio tablero (proceso/abatir.py).

Lo que NO hace todavía: decidir solo qué pieza es cada cosa. Dónde cae cada pieza en un plano se declara en `planos.json`.
Uso (desde producto/): python -m proceso.al_tablero casos/<proyecto>"""
import json, os, re, sys
from itertools import combinations

# variables propias de cada tipo de pieza del constructor de volúmenes: parámetro → (variable del tablero, eje)
PARAMETROS = {"z0": ("z", "Z"), "z1": ("zt", "Z"), "r": ("radio", "XY"), "a": ("semiancho", "XY"), "b": ("H", "Z"), "L": ("largo", "XY"), "k": ("razon_trasera", "Z")}
REDONDAS = ("cilindro", "revolucion")
ALTURA_DE_PLANTA = (2.6, 4.2)        # oficio: de vivienda a oficina o equipamiento, entre ejes de forjado. Rango de partida, declarado


def _lee(carpeta, nombre):
    p = os.path.join(carpeta, nombre); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


# ---------- del expediente que ya existe ----------
def desde_expediente(carpeta):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from expediente.formato import cargar
    from representador.construir import construir
    ex = cargar(carpeta); _, piezas, cx = construir(carpeta); cotas = {c["id"]: c for c in ex.cotas}; por = {}
    for l in ex.lecturas: por.setdefault(l["cota"], []).append(l)
    P, M, usa, sin, centros = [], [], {}, [], {}
    for p in piezas:
        propias, tols = {}, {}
        for par, (var, eje) in PARAMETROS.items():
            o = cx.origen.get(f"{p['id']}.{par}")
            if not o: continue
            if var not in ("z", "zt", "H"): propias[var] = dict(eje=eje)
            m = re.fullmatch(r"(C\d+)(?: / (\d+(?:\.\d+)?))?(?! [+\-*×/])(?: .*)?", o[1]) if o[0] == "cota" else None      # «C06 + C13» es una cuenta, no una medida directa
            if not m:
                sin.append(f"{p['id']}.{par}: {o[0]} ({o[1][:60]})"); continue
            cid, div = m.group(1), float(m.group(2) or 1)
            if cid not in cotas: continue
            c = cotas[cid]; tols[var] = c["tolerancia"] / div; usa.setdefault((cid, div), []).append((p["id"], var, par)); ls = [l for l in por.get(cid, []) if l.get("base") != "interna"]
            for l in ls:
                f = "+".join(sorted(l["evidencias"])) or "sin_fuente"
                M.append(dict(id=f"{l['id']}>{p['id']}.{var}", pieza=p["id"], variable=var, valor=l["valor"] / div, margen=l.get("margen", c["tolerancia"]) / div,
                              fuente=f, metodo=l.get("base") or "lectura", lector=l.get("origen", "expediente"), mecanismo=f"evidencia@{f}"))
            if not ls:
                M.append(dict(id=f"{cid}>{p['id']}.{var}", pieza=p["id"], variable=var, valor=c["valor"] / div, margen=3 * c["tolerancia"] / div, fuente=None,
                              metodo="supuesto", lector="expediente", supuesto=True))
        # lo que el modelo usa sin una medida trazable (posiciones, cotas calculadas) entra como SUPUESTO: se ve, pero no puede cerrar nada
        con = {m["variable"] for m in M if m["pieza"] == p["id"]}; sueltos = {}
        if p.get("centro") is not None: sueltos.update(x=p["centro"][0], y=p["centro"][1])
        elif p.get("malla") is not None:                           # sin centro declarado: la caja que ocupa la pieza en planta
            from representador.construir import a_trimesh
            (x0, y0, _), (x1, y1, _) = a_trimesh(p["malla"]).bounds; sueltos.update(x=x0, y=y0, W=x1 - x0, D=y1 - y0)
        for par, (var, _) in PARAMETROS.items():                   # cualquier número de la pieza que no venga de una medida directa
            if isinstance(p.get(par), (int, float)) and var != "razon_trasera": sueltos[var] = p[par]
        if not P and "x" in sueltos and "y" in sueltos:            # la primera pieza fija el origen de coordenadas: es un convenio, no una incógnita
            for var in ("x", "y"):
                M.append(dict(id=f"origen>{p['id']}.{var}", pieza=p["id"], variable=var, valor=float(sueltos.pop(var)), margen=0.0, fuente=None, metodo="origen_de_coordenadas", lector="expediente", convenio=True))
        centros.setdefault(str(cx.origen.get(f"{p['id']}.centro")), []).append(p["id"])
        for var, val in sueltos.items():
            if var not in con:
                M.append(dict(id=f"modelo>{p['id']}.{var}", pieza=p["id"], variable=var, valor=float(val), margen=max(0.5, 0.03 * abs(float(val))), fuente=None,
                              metodo="valor_del_modelo_sin_fuente", lector="expediente", supuesto=True))
        P.append(dict(id=p["id"], nombre=p.get("nombre") or p["id"].replace("_", " ").capitalize(), forma=p["tipo"], variables=propias, tolerancias=tols))
    R = []
    for (cid, div), usos in usa.items():                           # la misma cota en dos piezas: apoyo (base de una = coronación de otra) o igualdad
        for (pa, va, _), (pb, vb, _) in combinations(usos, 2):
            if {va, vb} == {"z", "zt"}:
                arriba, abajo = (pa, pb) if va == "z" else (pb, pa); R.append(dict(tipo="apoya_sobre", pieza=arriba, sobre=abajo))
            elif va == vb: R.append(dict(tipo="igual", a=[pa, va], b=[pb, vb]))
    for o, ps in centros.items():                                  # piezas cuyo centro el modelo saca del mismo sitio: mismo centro (relación declarada)
        if o != "None" and len(ps) > 1: R.append(dict(tipo="mismo_centro", piezas=ps))
    return dict(piezas=P, medidas=M, reglas=R, sin_trasladar=sin)


# ---------- de un plano leído ----------
def _vertical(plano):
    """Niveles que cuadran → función y ↦ (min, max) en metros, con el margen que da la dispersión de la escala entre niveles."""
    N = [n for n in plano.get("niveles", []) if n.get("estado") == "cuadra"]
    if len(N) < 2: return None, N
    s = [abs(a["valor_m"] - b["valor_m"]) / abs(a["y"] - b["y"]) for a, b in combinations(N, 2) if a["y"] != b["y"]]
    s += [plano["escala"]["m_px"]] if plano.get("misma_escala_en_los_dos_ejes") else []
    smin, smax = min(s), max(s)
    def f(y):
        r = min(N, key=lambda n: abs(n["y"] - y)); d = r["y"] - y
        a, b = sorted((r["valor_m"] + d * smin, r["valor_m"] + d * smax)); return a - smax, b + smax          # ± 1 píxel
    return f, N


def desde_plano(pl, plano, tol_px=5):
    """pl: la entrada de planos.json ({id, ejes:{h, v}, proyecto, piezas:{pieza: [x0, y0, x1, y1]}}); plano: lo que devolvió leer_plano."""
    M, P, R = [], [], []; E = plano["escala"]; mpx = E["m_px"]; disp = E.get("dispersion") or 0.02
    eh = pl.get("ejes", {}).get("h", "X"); ancho = {"X": "W", "Y": "D"}[eh]; pos = {"X": "x", "Y": "y"}[eh]
    mec = ("proyecto:" if pl.get("proyecto") else "") + f"plano@{pl['id']}"; base = dict(fuente=pl["id"], lector="leer_plano", mecanismo=mec)
    H = [c for c in plano["cotas"] if c["eje"] == "horizontal" and c["estado"] == "cuadra"]; fv, N = _vertical(plano)
    x_ref = min(b[0] for b in pl["piezas"].values())
    for pid, (x0, y0, x1, y1) in pl["piezas"].items():
        c = next((c for c in H if abs(min(c["p0"][0], c["p1"][0]) - x0) <= tol_px and abs(max(c["p0"][0], c["p1"][0]) - x1) <= tol_px), None)
        if c: M.append(dict(base, id=f"{pl['id']}:{pid}.{ancho}", pieza=pid, variable=ancho, valor=c["valor_m"], margen=0.02, metodo="cota_escrita"))
        else: M.append(dict(base, id=f"{pl['id']}:{pid}.{ancho}", pieza=pid, variable=ancho, valor=(x1 - x0) * mpx, margen=(x1 - x0) * mpx * disp + 2 * mpx, metodo="medido_a_escala"))
        M.append(dict(base, id=f"{pl['id']}:{pid}.{pos}", pieza=pid, variable=pos, valor=(x0 - x_ref) * mpx, margen=(x0 - x_ref) * mpx * disp + 2 * mpx, metodo="medido_a_escala"))
        if pl.get("ejes", {}).get("v", "Z") != "Z": continue
        for var, y in (("zt", y0), ("z", y1)):
            if y is None: continue                                 # ese borde no se ve en el plano (lo tapa otra pieza)
            n = next((n for n in N if abs(n["y"] - y) <= tol_px), None)
            if n: M.append(dict(base, id=f"{pl['id']}:{pid}.{var}", pieza=pid, variable=var, valor=n["valor_m"], margen=0.05, metodo="nivel_escrito"))
            elif fv:
                a, b = fv(y); M.append(dict(base, id=f"{pl['id']}:{pid}.{var}", pieza=pid, variable=var, min=a, max=b, valor=(a + b) / 2, metodo="medido_a_escala"))
        if not fv and y0 is not None and y1 is not None: M.append(dict(base, id=f"{pl['id']}:{pid}.H", pieza=pid, variable="H", valor=(y1 - y0) * mpx, margen=(y1 - y0) * mpx * 0.08 + 2 * mpx, metodo="medido_a_escala"))
    for pid, (x0, y0, x1, y1) in pl["piezas"].items():           # cadena: tramos acotados que cubren el ancho de una pieza
        tr = sorted([c for c in H if min(c["p0"][0], c["p1"][0]) >= x0 - tol_px and max(c["p0"][0], c["p1"][0]) <= x1 + tol_px and c["largo_px"] < (x1 - x0) - tol_px], key=lambda c: min(c["p0"][0], c["p1"][0]))
        filas = {}
        for c in tr: filas.setdefault(c["p0"][1], []).append(c)
        for y, cs in filas.items():
            if len(cs) >= 2 and abs(sum(c["largo_px"] for c in cs) - (x1 - x0)) <= tol_px * len(cs):
                partes = []
                for k, c in enumerate(cs):
                    tid = f"{pl['id']}_{pid}_tramo{k + 1}"; P.append(dict(id=tid, nombre=f"Tramo {k + 1} de {pid.replace('_', ' ')}", solo=[ancho]))
                    M.append(dict(base, id=f"{tid}.{ancho}", pieza=tid, variable=ancho, valor=c["valor_m"], margen=0.02, metodo="cota_escrita")); partes.append([tid, ancho])
                R.append(dict(tipo="cadena", partes=partes, total=[pid, ancho], margen=0.05))
    return dict(piezas=P, medidas=M, reglas=R)


# ---------- de los textos ----------
def desde_textos(textos):
    M = []
    for t in textos:
        for h in t.get("hechos", []):
            if h.get("tipo") == "plantas":
                n = h["valor"]; M.append(dict(id=f"{t['id']}:{h['pieza']}.H", pieza=h["pieza"], variable="H", min=n * ALTURA_DE_PLANTA[0], max=n * ALTURA_DE_PLANTA[1],
                                              valor=n * sum(ALTURA_DE_PLANTA) / 2, fuente=t["id"], metodo="plantas_por_altura_de_planta", lector="lectura", supuesto=True))
    return M


def desde_vistas_arriba(decl, lect):
    """Vistas desde arriba: círculos medidos por `proceso/vista_arriba.py` (solo los fiables) y lecturas declaradas sobre la huella del mapa.
    Cada proveedor de imagen es un mecanismo. La huella del mapa suele estar trazada sobre una de esas imágenes: si se declara de cuál
    depende, comparte su mecanismo y no cuenta como fuente aparte."""
    M = []; ep = (decl or {}).get("epoca")
    for l in (lect or {}).get("lecturas", []):
        if not l.get("fiable"): continue
        f = l["factor"]; M.append(dict(id=f"satelite_{l['proveedor']}:{l['pieza']}.{l['variable']}", pieza=l["pieza"], variable=l["variable"], valor=f * l["radio_m"],
                                       margen=f * (l["ajuste_m"] + 2 * l["m_px"]), fuente=f"satelite_{l['proveedor']}", metodo="circulo_en_vista_de_satelite", lector="vista_arriba",
                                       mecanismo=f"satelite@{l['proveedor']}", epoca=ep))
    for l in (decl or {}).get("lecturas_declaradas", []):
        M.append(dict(id=f"{l['fuente']}:{l['pieza']}.{l['variable']}", pieza=l["pieza"], variable=l["variable"], valor=l["valor"], margen=l["margen"], fuente=l["fuente"],
                      metodo=l.get("metodo", "huella_del_mapa"), lector=l.get("lector", "lectura"), mecanismo=(f"satelite@{l['depende_de']}" if l.get("depende_de") else f"huella@{l['fuente']}"), epoca=ep))
    return M


def construir(carpeta):
    piezas, medidas, reglas, notas = {}, [], [], []
    base = _lee(carpeta, "tablero_base.json") or {}
    for p in base.get("piezas", []): piezas[p["id"]] = p
    reglas += base.get("reglas", []); medidas += base.get("medidas_declaradas", [])
    if os.path.exists(os.path.join(carpeta, "representacion.json")):
        d = desde_expediente(carpeta); medidas += d["medidas"]; reglas += d["reglas"]; notas += d["sin_trasladar"]
        for p in d["piezas"]: piezas.setdefault(p["id"], p)
    for pl in (_lee(carpeta, "planos.json") or {}).get("planos", []):
        d = desde_plano(pl, _lee(carpeta, pl["lectura"])); medidas += d["medidas"]; reglas += d["reglas"]
        for p in d["piezas"]: piezas[p["id"]] = p
    medidas += desde_textos((_lee(carpeta, "textos.json") or {}).get("textos", []))
    medidas += desde_vistas_arriba(_lee(carpeta, "vistas_arriba.json"), _lee(carpeta, "vistas_arriba_lecturas.json"))
    medidas = [m for m in medidas if m["pieza"] in piezas]
    for p in piezas.values():                                      # un cuerpo redondo mide lo mismo de ancho que de fondo: es su definición
        if p.get("forma") in REDONDAS and not p.get("solo"): reglas.append(dict(tipo="igual", a=[p["id"], "W"], b=[p["id"], "D"], comprobada=True))
    T = dict(formato=1, piezas=list(piezas.values()), medidas=medidas, reglas=reglas, sin_trasladar=notas)
    if base.get("epoca"): T["epoca"] = base["epoca"]                # la época del proyecto: las medidas de otra época no se cruzan a ciegas
    # abatimientos con marcas de otras piezas: necesitan el tablero ya resuelto (las esquinas conocidas salen de él), así que van en una segunda pasada
    ab = [a for a in (_lee(carpeta, "abatimientos.json") or {}).get("abatimientos", []) if a.get("marcas") and a.get("cara_del_tablero")]
    if ab:
        from proceso.tablero import resolver
        from proceso.abatir import medidas_para_el_tablero
        E = resolver(T).informe()
        for a in ab:
            nuevas, nota = medidas_para_el_tablero(E, a["foto"], a["pieza"], a["cara_del_tablero"], a["referencia_px"], a["marcas"], a.get("error_al_senalar_px", 2.0), formas={p["id"]: p.get("forma") for p in piezas.values()})
            T["medidas"] += [m for m in nuevas if m["pieza"] in piezas]; T.setdefault("notas_de_abatimiento", []).append(f"{a['foto']}: {nota}")
    return T


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from proceso.tablero import resolver
    carpeta = sys.argv[1]; T = construir(carpeta)
    json.dump(T, open(os.path.join(carpeta, "tablero.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    I = resolver(T).informe(); json.dump(I, open(os.path.join(carpeta, "tablero_estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(T['piezas'])} piezas, {len(T['medidas'])} medidas, {len(T['reglas'])} reglas →", I["resumen"], "| niebla por eje:", I["libres"]["niebla"])
    if T["sin_trasladar"]: print(f"  {len(T['sin_trasladar'])} variables del modelo no vienen de una medida directa (derivadas o supuestas) y no se han trasladado")
    for c in I["cascada"][:6]: print("  cascada:", c["texto"])
    for m in I["minas"]: print("  MINA:", m["texto"])
    for j in [j for j in I["jugadas"] if j["tipo"] != "mina"][:6]: print("  jugada:", j["texto"])
