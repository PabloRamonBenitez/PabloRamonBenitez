"""Crea el expediente del Hotel Salut (examen/salut/) a partir de maqueta_salut/, sin escribir nada en ella.
Ejecuta revision_20.py en una COPIA temporal (porque al ejecutarse escribe REVISION_20.md) y traduce sus 40 puntos,
sus lecturas en bruto y las órdenes de ORDENES.md al formato del expediente.
Uso (desde producto/): python -m expediente.exportar_salut [carpeta_salida]   y después  python -m expediente.importar_matriz_salut"""
import contextlib, io, json, os, re, runpy, shutil, sys, tempfile
import numpy as np
from .formato import Expediente, guardar, validar

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAQUETA = os.path.join(RAIZ, "maqueta_salut")
FOTOS_EXTRA = {"Alamy", "dron", "foto lateral", "foto de frente"}


def _num(x):
    if isinstance(x, (np.floating, np.integer)): return x.item()
    if isinstance(x, (list, tuple)): return [_num(v) for v in x]
    if isinstance(x, dict): return {k: _num(v) for k, v in x.items()}
    return x


def ejecutar_revision(maqueta=MAQUETA, parches=None):
    """Ejecuta revision_20.py en una copia de maqueta_salut y devuelve (variables globales, magnitudes del modelo).
    parches: {clave de cotas.py: valor} que se cambian SOLO en la copia (sirve para reintroducir errores históricos)."""
    tmp = tempfile.mkdtemp(prefix="salut_")
    copia = os.path.join(tmp, "maqueta_salut")
    shutil.copytree(maqueta, copia, ignore=shutil.ignore_patterns("*.stl", "*.pdf", "*.png", "*.jpg", "*.webp", "*.zip", "HISTORICO", "__pycache__"))
    if parches:
        ruta = os.path.join(copia, "cotas.py"); src = open(ruta, encoding="utf-8").read()
        for k, v in parches.items():
            src, n = re.subn(r'("%s":\s*\()([^,]+)(,)' % re.escape(k), lambda m: m.group(1) + repr(v) + m.group(3), src)
            if n != 1: raise ValueError(f"parche {k}: encontrado {n} veces en cotas.py")
        open(ruta, "w", encoding="utf-8").write(src)
    cwd = os.getcwd(); sys.path.insert(0, copia); os.chdir(copia)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            g = runpy.run_path(os.path.join(copia, "revision_20.py"), run_name="revision_20")
        mags = magnitudes(g)
    finally:
        os.chdir(cwd); sys.path.remove(copia)
        for m in [m for m, mod in sys.modules.items() if getattr(mod, "__file__", "") and str(getattr(mod, "__file__")).startswith(copia)]:
            del sys.modules[m]
        shutil.rmtree(tmp, ignore_errors=True)
    return g, mags


def tramos_tacon(P, L_L, fondo=10.0, corto=1.5):
    """Tramos de menos de «corto» m del contorno P en los últimos «fondo» m del ala larga (y > L_L − fondo): un tacón en planta."""
    P = [np.asarray(p, float) for p in P]; n = len(P)
    return sum(1 for i in range(n) if max(P[i][1], P[(i + 1) % n][1]) > L_L - fondo and np.linalg.norm(P[(i + 1) % n] - P[i]) < corto)


def magnitudes(g):
    """Valores del modelo que comprueban las decisiones cerradas de Pablo (ORDENES.md, grupo «Edificio»). Las definiciones son las de
    auditoria_planos.py, salvo D (esquina del testero), que se toma como en la revisión del 28/11: con el saliente de 0,60."""
    import math
    E, V = g["E"], g["V"]; K = E._K; pl = K.planta(); P1 = [np.array(p) for p in pl["P1"]]
    n90 = 0
    for i in range(len(P1)):
        a, b, c = P1[i - 1], P1[i], P1[(i + 1) % len(P1)]; v1, v2 = a - b, c - b
        if min(np.linalg.norm(v1), np.linalg.norm(v2)) < 1.0: continue
        ang = math.degrees(math.acos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))
        if abs(ang - 90) < 3 and b[0] < 0.5 and 5 < b[1] < 50: n90 += 1
    IC = np.array(pl["IC"]); F1 = np.array(E.SWP(-V["L_C"], V["W_C"])); d = (IC - F1) / np.linalg.norm(IC - F1)
    P = [np.array(p) for p in E.bloque_alto_poligono()]; A, B, C = P[0], P[1], P[2]; D = np.array([E.W_P, E.L_L + V["ESQ_D"]])
    # tacón: un quiebro corto del contorno P1 en los últimos 10 m del ala larga. El saliente de 0,60 del muro del testero (cota 36)
    # no está en P1 (el contorno termina en dos vértices a 90°), así que no cuenta: decisión de Pablo 01/12, «ala sin tacón en planta».
    tacon = tramos_tacon(P1, E.L_L)
    M = [("esquinas_90_atras", "Esquinas a 90° en la parte de atrás de la L", n90, "n"),
         ("posterior_vs_chaflan", "Ángulo entre la línea posterior y el chaflán", math.degrees(math.acos(min(1.0, abs(float(d @ np.array(E.U)))))), "°"),
         ("tri_AB", "Triangulación A–B", float(np.linalg.norm(B - A)), "m"), ("tri_AC", "Triangulación A–C", float(np.linalg.norm(C - A)), "m"),
         ("tri_AD", "Triangulación A–D (D con el saliente)", float(np.linalg.norm(D - A)), "m"),
         ("tri_DC_error", "Error de D–C frente al satélite (95,17 m)", float(abs(np.linalg.norm(D - C) / 95.17 - 1) * 100), "%"),
         ("fondo_barril", "Desnivel del fondo del barril (Z_CU1 − Z_BI)", float(V["Z_CU1"] - V["Z_BI"]), "m"),
         ("tramos_tacon", "Tramos de menos de 1,5 m del contorno P1 en los últimos 10 m del ala larga", tacon, "n"),
         ("radio_visera", "Radio de la visera", float(V["R_V"]), "m"),
         ("n_aletas", "Aletas del barril", int(V["N_AL"]), "n"),
         ("letrero_palabras", "Palabras del letrero", len({V["SIG_A0"], V["SIG_A1"]}), "n"),
         ("letrero_arco", "Arco que ocupa cada palabra del letrero", float(V["SIG_AW"]), "°")]
    return [dict(id=i, nombre=n, valor=_num(v), unidad=u, origen="maqueta_salut (modelo)") for i, n, v, u in M]


# Decisiones cerradas de ORDENES.md («Edificio: decisiones cerradas, no se pueden perder») que se pueden comprobar con un número del modelo.
# Las demás quedan registradas como órdenes de control manual. «vigente: False» = otra decisión posterior la contradice: hay que preguntar a Pablo.
DECISIONES = [
    ("D-E1", "E1", "19 módulos (aletas)", "n_aletas", "==", 19, 0),
    ("D-E2a", "E2", "Sin ángulo de 90° en la parte de atrás de la L", "esquinas_90_atras", "==", 0, 0),
    ("D-E2b", "E2", "Línea posterior paralela al chaflán", "posterior_vs_chaflan", "<=", 3.6, 0),
    ("D-E3a", "E3", "Triangulación A–B 7,3", "tri_AB", "==", 7.3, 0.05),
    ("D-E3b", "E3", "Triangulación A–C 16,66", "tri_AC", "==", 16.66, 0.05),
    ("D-E3c", "E3", "Triangulación A–D 106,69", "tri_AD", "==", 106.69, 0.1),
    ("D-E3d", "E3", "D–C con error ≤ 1,5 %", "tri_DC_error", "<=", 1.5, 0),
    ("D-E4", "E4", "Ala larga sin tacón en planta (el muro del testero sale 0,60, cota 36: eso no es tacón)", "tramos_tacon", "==", 0, 0),
    ("D-E8", "E8", "Visera medida, no de memoria: 12,23 (planta y alzado, 01/12)", "radio_visera", "==", 12.23, 0.01),
    ("D-E5", "E5", "Base de la torre en ángulo recto: fondo del barril plano", "fondo_barril", "==", 0.0, 0.01),
    ("D-E7a", "E7", "Letrero САЛЮТ ×2", "letrero_palabras", "==", 2, 0),
    ("D-E7b", "E7", "Letrero en arco (no plano)", "letrero_arco", ">", 0.0, 0),
]
NO_VIGENTES = [
    ("D-E8-antigua", "E8", "Visera R 12,9 (ORDENES.md)",
     "Sustituida: Pablo (01/12) no la recuerda y pide medirla. Medida en planta y alzado: 12,23 (decisión D-E8)."),
]

# Lecturas añadidas en el producto (no están en revision_20.py). {nº de medida: [(etiqueta, valor, evidencias, base)]}
LECTURAS_PROPIAS = {3: [("F01 (cámara calibrada)", (12.49 + 12.75) / 2, ["F01"], "escala_modelo")]}
# F01: visera 317 px de ancho (x 218–535); con cam_F01_verif.json eso es R 12,75; reescalado con el tambor (335 px en la foto, 329 en la
# cámara) 12,49. Se guarda la media. Depende de la cámara y de R_T: por eso «escala_modelo».


def decisiones():
    out = [dict(id=i, orden=o, texto=t, magnitud=m, op=op, valor=v, tolerancia=tol, vigente=True) for i, o, t, m, op, v, tol in DECISIONES]
    out += [dict(id=i, orden=o, texto=t, magnitud=None, op=None, valor=None, tolerancia=None, vigente=False, nota=n) for i, o, t, n in NO_VIGENTES]
    return out


def ids_de(etiqueta):
    """'F09 (escala: columna)' → ['F09'];  'F01 / F47 (...)' → ['F01', 'F47'];  'satélite ÷ F09' → ['satélite', 'F09']."""
    base = etiqueta.split(" (")[0].strip()
    partes = re.split(r" / | ÷ ", base)
    return [p.strip() for p in partes if p.strip()]


def tipo_de(ev):
    if re.fullmatch(r"F\d+", ev) or ev in FOTOS_EXTRA: return "foto"
    if ev.startswith("satélite"): return "satelite"
    if ev in ("Bing", "Google"): return "mapa"
    if "usuario" in ev or ev.startswith("sección"): return "usuario"
    raise ValueError(f"evidencia sin tipo conocido: {ev!r}")


def unidad_de(nombre):
    if "(número)" in nombre: return "n"
    if nombre.startswith("Proporción"): return "cociente"
    return "m"


def ordenes(maqueta=MAQUETA):
    out, grupo = [], None
    for linea in open(os.path.join(maqueta, "ORDENES.md"), encoding="utf-8"):
        if linea.startswith("## "):
            grupo = linea[3:].strip(); continue
        m = re.match(r"^\| ([A-Z]\d+) \| (.+) \| ([^|]*) \| ([^|]*) \|\s*$", linea)
        if not m: continue
        oid, texto, fechas, control = (s.strip() for s in m.groups())
        herr = sorted(set(re.findall(r"[\w./]+\.py", control)))
        letras = "".join(sorted(set(re.findall(r"\b[AFM]\b", control))))
        # sin letra: si nombra un script es automática (M9 → revision_20.py); si no, manual (M6 → «esta lista»)
        out.append(dict(id=oid if not any(o["id"] == oid for o in out) else f"{oid}b",   # ORDENES.md repite M9: la 2.ª es M9b
                        grupo=grupo, texto=texto, fechas=fechas, control=letras or ("A" if herr else "M"),
                        control_texto=control, herramienta=herr))
    return out


# Cámaras ajustadas de maqueta_salut. Son APROXIMADAS: la orden M5 dice que una cámara ajustada no verifica nada. Sirven solo para ver el modelo
# más o menos desde donde se hizo la foto. «usable» dice si es siquiera orientativa; no es un umbral automático sino lo que dice la documentación.
CAMARAS = [("F01", "cam_F01_verif.json", True, "orientativa: error de ajuste de unos 12 px"),
           ("F73", "cam_F73_verif.json", False, "no usar: error de 27 px; METODO_VERIFICACION.md dice que sus resultados no valen")]


def camaras(maqueta=MAQUETA):
    out = []
    for ev, archivo, usable, nota in CAMARAS:
        d = json.load(open(os.path.join(maqueta, archivo), encoding="utf-8")); az, el, dist, tx, ty, tz, fov, roll = d["cam"][:8]
        out.append(dict(id=f"CAM-{ev}", evidencia=ev, az=az, el=el, dist=dist, tx=tx, ty=ty, tz=tz, fov=fov, roll=roll,
                        error_px=d["rms"], usable=usable, origen=f"maqueta_salut/{archivo}", nota=nota))
    return out


# De qué depende el valor de cada lectura, leído a mano en revision_20.py (01/12/2026). {nº de medida: {nº de lectura: base}}
#  «interna»: se calcula SOLO con otras medidas del modelo (no es una lectura de foto): no debería contar como referencia.
#  «escala_modelo»: lectura de foto pasada a metros con otra medida del modelo (radio del tambor, de la visera…): si esa cambia, esta cambia.
#  Las demás son «literal»: un número leído y escrito tal cual.
BASE = {1: {1: "e", 2: "e", 3: "e"}, 2: {1: "e", 2: "e"}, 3: {2: "e"}, 4: {1: "e", 2: "e", 3: "e"}, 5: {1: "e", 2: "e"}, 6: {1: "e", 2: "e"},
        7: {1: "e", 2: "e"}, 8: {1: "e", 2: "e"}, 12: {1: "e", 2: "e"}, 13: {2: "e"}, 14: {2: "e"}, 20: {1: "e", 2: "e"}, 23: {2: "e"},
        24: {1: "e", 2: "e"}, 34: {2: "i"}, 35: {1: "i"}, 37: {2: "i"}, 38: {2: "i"}}
_BASE = {"e": "escala_modelo", "i": "interna"}


def exportar(salida, maqueta=MAQUETA, parches=None, borrar_matriz=True):
    g, mags = ejecutar_revision(maqueta, parches)
    brutos = {"F09": g["F09"], "F01": g["F01"], "F02": g["F02"], "Alamy": g["ALAMY"], "F15": g["F15"],
              "dron": {"visera_der_m": g["DRON_visera_der"]}}
    cotas, lecturas, usadas = [], [], []
    for n, parte, nombre, modelo, refs, tol, nota in g["P"]:
        cid = f"C{n:02d}"
        cotas.append(dict(id=cid, n=n, parte=parte, nombre=nombre, valor=float(modelo), unidad=unidad_de(nombre), tolerancia=float(tol), nota=nota))
        for i, (etiqueta, valor) in enumerate(refs, 1):
            evs = ids_de(etiqueta); usadas += [e for e in evs if e not in usadas]
            metodo = etiqueta[len(etiqueta.split(" (")[0]):].strip(" ()") or None
            lecturas.append(dict(id=f"{cid}-L{i}", cota=cid, valor=float(valor), evidencias=evs, etiqueta=etiqueta, metodo=metodo,
                                 base=_BASE.get(BASE.get(n, {}).get(i), "literal")))
        for j, (etiqueta, valor, evs, base) in enumerate(LECTURAS_PROPIAS.get(n, []), len(refs) + 1):
            usadas += [e for e in evs if e not in usadas]
            lecturas.append(dict(id=f"{cid}-L{j}", cota=cid, valor=float(valor), evidencias=evs, etiqueta=etiqueta,
                                 metodo=etiqueta[len(etiqueta.split(" (")[0]):].strip(" ()") or None, base=base, propia=True))
    evidencias = [dict(id=e, tipo=tipo_de(e), fuente=None, fecha=None, en_bruto=_num(brutos.get(e))) for e in usadas]
    ex = Expediente(carpeta=salida,
                    edificio=dict(id="hotel_salut", nombre="Hotel Salut (Салют)", ciudad="Kyiv",
                                  version="el construido en 1984, no el proyecto original de 18 plantas", unidad_longitud="m",
                                  origen="Generado por producto/expediente/exportar_salut.py desde maqueta_salut/ (revision_20.py y ORDENES.md)"),
                    evidencias=evidencias, cotas=cotas, lecturas=lecturas, ordenes=ordenes(maqueta), camaras=camaras(maqueta),
                    magnitudes=mags, decisiones=decisiones())
    err = validar(ex)
    if err: raise SystemExit("El expediente exportado no es válido:\n" + "\n".join(err))
    guardar(ex, salida)
    for f in ("zonas.json", "matriz.json", "matriz.md") if borrar_matriz else ():        # la matriz depende de este expediente: se rehace con importar_matriz_salut
        if os.path.exists(os.path.join(salida, f)): os.remove(os.path.join(salida, f))
    return ex


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "producto", "examen", "salut")
    ex = exportar(destino)
    print(f"{destino}: {len(ex.evidencias)} evidencias, {len(ex.cotas)} cotas, {len(ex.lecturas)} lecturas, {len(ex.ordenes)} órdenes")
