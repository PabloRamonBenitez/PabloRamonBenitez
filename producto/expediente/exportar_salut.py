"""Crea el expediente del Hotel Salut (casos/salut/) a partir de maqueta_salut/, sin escribir nada en ella.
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


def ejecutar_revision():
    """Ejecuta revision_20.py en una copia de maqueta_salut y devuelve sus variables globales."""
    tmp = tempfile.mkdtemp(prefix="salut_")
    copia = os.path.join(tmp, "maqueta_salut")
    shutil.copytree(MAQUETA, copia, ignore=shutil.ignore_patterns("*.stl", "*.pdf", "*.png", "*.jpg", "*.webp", "*.zip", "HISTORICO", "__pycache__"))
    cwd = os.getcwd(); sys.path.insert(0, copia); os.chdir(copia)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            g = runpy.run_path(os.path.join(copia, "revision_20.py"), run_name="revision_20")
    finally:
        os.chdir(cwd); sys.path.remove(copia)
        for m in [m for m, mod in sys.modules.items() if getattr(mod, "__file__", "") and str(getattr(mod, "__file__")).startswith(copia)]:
            del sys.modules[m]
        shutil.rmtree(tmp, ignore_errors=True)
    return g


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


def ordenes():
    out, grupo = [], None
    for linea in open(os.path.join(MAQUETA, "ORDENES.md"), encoding="utf-8"):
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


def camaras():
    out = []
    for ev, archivo, usable, nota in CAMARAS:
        d = json.load(open(os.path.join(MAQUETA, archivo), encoding="utf-8")); az, el, dist, tx, ty, tz, fov, roll = d["cam"][:8]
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


def exportar(salida):
    g = ejecutar_revision()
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
    evidencias = [dict(id=e, tipo=tipo_de(e), fuente=None, fecha=None, en_bruto=_num(brutos.get(e))) for e in usadas]
    ex = Expediente(carpeta=salida,
                    edificio=dict(id="hotel_salut", nombre="Hotel Salut (Салют)", ciudad="Kyiv",
                                  version="el construido en 1984, no el proyecto original de 18 plantas", unidad_longitud="m",
                                  origen="Generado por producto/expediente/exportar_salut.py desde maqueta_salut/ (revision_20.py y ORDENES.md)"),
                    evidencias=evidencias, cotas=cotas, lecturas=lecturas, ordenes=ordenes(), camaras=camaras())
    err = validar(ex)
    if err: raise SystemExit("El expediente exportado no es válido:\n" + "\n".join(err))
    guardar(ex, salida)
    for f in ("zonas.json", "matriz.json", "matriz.md"):        # la matriz depende de este expediente: se rehace con importar_matriz_salut
        if os.path.exists(os.path.join(salida, f)): os.remove(os.path.join(salida, f))
    return ex


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "producto", "casos", "salut")
    ex = exportar(destino)
    print(f"{destino}: {len(ex.evidencias)} evidencias, {len(ex.cotas)} cotas, {len(ex.lecturas)} lecturas, {len(ex.ordenes)} órdenes")
