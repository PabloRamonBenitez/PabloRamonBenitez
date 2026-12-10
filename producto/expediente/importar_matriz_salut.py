"""Importa la matriz zonas × fotos del Hotel Salut (maqueta_salut/MATRIZ_ZONAS_FOTOS_v2.xlsx, solo lectura) al expediente examen/salut/.
La matriz es del 27/11; el modelo cambió el 28/11. Para saber qué celdas ya no valen se recuperan los valores que tenían las 40 medidas
el día de la matriz: se ejecuta revision_20.py actual sobre el modelo de esa fecha, en un worktree temporal de git.
Antes: python -m expediente.exportar_salut.   Uso (desde producto/): python -m expediente.importar_matriz_salut"""
import collections, contextlib, io, json, os, re, runpy, subprocess, sys, tempfile
import openpyxl
from .formato import cargar, guardar, validar

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
XLSX = os.path.join(RAIZ, "maqueta_salut", "MATRIZ_ZONAS_FOTOS_v2.xlsx")
CARPETA = os.path.join(RAIZ, "producto", "examen", "salut")
COMMIT_MATRIZ = "d355f20"          # último commit que tocó la hoja: 27/11/2026 05:03
FECHA_BASE = "2026-11-27"

# Qué medidas de la revisión de 40 puntos tocan a cada zona. ES UN JUICIO MÍO (paso 2) y hay que revisarlo con Pablo.
# Las zonas que no aparecen no tienen ninguna de las 40 medidas: sus celdas no pueden caducar solas.
VINCULOS = {
    "Z01": [2, 22, 39, 40], "Z02": [3, 5, 6, 10, 23, 24], "Z03": [4, 7, 11], "Z04": [1, 9], "Z05": [9],
    "Z06": [8, 33], "Z07": [8, 31], "Z08": [31, 33], "Z09": [16, 17], "Z10": [12], "Z11": [13, 15, 26], "Z13": [13, 15, 25],
    "Z16": [35], "Z17": [35], "Z18": [14, 27], "Z21": [34], "Z24": [19, 20, 21, 28, 32], "Z25": [37, 38],
    "Z26": [15, 28], "Z27": [20, 21, 29, 36, 38], "Z29": [18, 30], "Z33": [18],
}
# Qué foto o fuente es cada columna. Nombres de la hoja → ids que ya usa el expediente.
RENOMBRE = {"ALAMY": "Alamy", "DRON": "dron", "ESC-FRENTE": "foto de frente"}
TIPO_COLUMNA = {"F22": "maqueta", "F76": "maqueta", "F35": "mapa", "F38": "mapa"}


def cotas_base_desde_git(commit=COMMIT_MATRIZ):
    """Valores de las 40 medidas con el modelo de `commit` (revision_20.py de hoy ejecutada sobre aquel modelo)."""
    tmp = tempfile.mkdtemp(prefix="base_"); wt = os.path.join(tmp, "wt")
    subprocess.run(["git", "-C", RAIZ, "worktree", "add", "-q", wt, commit], check=True)
    cwd = os.getcwd()
    try:
        carpeta = os.path.join(wt, "maqueta_salut")
        with open(os.path.join(RAIZ, "maqueta_salut", "revision_20.py"), encoding="utf-8") as f, open(os.path.join(carpeta, "_rev.py"), "w", encoding="utf-8") as g:
            g.write(f.read())
        sys.path.insert(0, carpeta); os.chdir(carpeta)
        with contextlib.redirect_stdout(io.StringIO()):
            r = runpy.run_path(os.path.join(carpeta, "_rev.py"), run_name="rev")
        out = {f"C{n:02d}": float(mod) for n, parte, nombre, mod, refs, tol, nota in r["P"]}
    finally:
        os.chdir(cwd)
        if carpeta in sys.path: sys.path.remove(carpeta)
        for m in [m for m, mod in sys.modules.items() if str(getattr(mod, "__file__", "") or "").startswith(wt)]: del sys.modules[m]
        subprocess.run(["git", "-C", RAIZ, "worktree", "remove", "--force", wt], check=True)
    return out


def leer_hoja():
    wb = openpyxl.load_workbook(XLSX, data_only=True); ws = wb["Matriz v2"]
    cab = [str(c.value) for c in ws[1]]
    cols = [(i, h) for i, h in enumerate(cab) if re.match(r"^C\d\d\n", h)]
    desc = {r[0]: r[2] for r in wb["Columnas (fotos)"].iter_rows(min_row=2, values_only=True)}      # Col., Foto, Para qué sirve
    columnas = []
    for i, h in cols:
        cid, fotos = h.split("\n", 1)
        columnas.append(dict(id=cid, evidencias=[RENOMBRE.get(f, f) for f in fotos.split("/")], para_que=desc.get(cid, ""), _i=i))
    zonas, celdas = [], []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]: continue
        zonas.append(dict(id=r[0], nombre=r[1], grupo=r[2], cotas=[f"C{n:02d}" for n in VINCULOS.get(r[0], [])]))
        for c in columnas:
            celdas.append(dict(zona=r[0], columna=c["id"], estado=r[c["_i"]], nota=""))
    # notas: hoja Evidencias (zona, foto, estado, nota); una columna puede reunir varias fotos
    col_de = {}                                   # la hoja Evidencias nombra la foto como en la cabecera: «F09» o «F02/F14»
    for i, h in cols:
        cid, fotos = h.split("\n", 1); col_de[fotos] = cid
        for f in fotos.split("/"): col_de.setdefault(f, cid)
    notas = collections.defaultdict(list)
    for z, foto, est, nota in wb["Evidencias"].iter_rows(min_row=2, values_only=True):
        if foto in col_de and nota: notas[(z, col_de[foto])].append(nota if str(nota).lstrip().startswith(str(foto)) else f"{foto}: {nota}")
    for ce in celdas: ce["nota"] = " · ".join(notas.get((ce["zona"], ce["columna"]), []))
    juntas = [dict(id=f"J{i:02d}", zonas=[a, b], limite=l) for i, (a, b, l) in enumerate(wb["Juntas"].iter_rows(min_row=2, values_only=True), 1) if a]
    conflictos = [dict(zona=z, que=q, datos=d, estado=e) for z, q, d, e in wb["Conflictos abiertos"].iter_rows(min_row=2, values_only=True) if z]
    for c in columnas: c.pop("_i")
    return zonas, columnas, celdas, juntas, conflictos


def importar(carpeta=CARPETA, base=None):
    ex = cargar(carpeta)
    if not ex.cotas: raise SystemExit("Falta el expediente base: ejecuta antes  python -m expediente.exportar_salut")
    zonas, columnas, celdas, juntas, conflictos = leer_hoja()
    base = base or cotas_base_desde_git()
    ids_ev = {e["id"] for e in ex.evidencias}
    for c in columnas:
        for e in c["evidencias"]:
            tipo = TIPO_COLUMNA.get(e, "foto")
            if e not in ids_ev:
                ex.evidencias.append(dict(id=e, tipo=tipo, fuente=None, fecha=None, en_bruto=None)); ids_ev.add(e)
            elif e in TIPO_COLUMNA:
                next(x for x in ex.evidencias if x["id"] == e)["tipo"] = tipo
    vinc = {z["id"]: z["cotas"] for z in zonas}
    for ce in celdas:
        ce["con"] = {} if ce["estado"] == "–" else {cid: base[cid] for cid in vinc[ce["zona"]]}
    ex.zonas = dict(zonas=zonas, juntas=juntas, columnas=columnas,
                    origen_vinculos="Asignados por Claude en el paso 2 (juicio mío, no medido). Solo cuentan las 40 medidas de la revisión. A revisar con Pablo.")
    ex.matriz = dict(fecha_base=FECHA_BASE, origen=f"maqueta_salut/MATRIZ_ZONAS_FOTOS_v2.xlsx (commit {COMMIT_MATRIZ})",
                     cotas_base=base, celdas=celdas, conflictos=conflictos)
    err = validar(ex)
    if err: raise SystemExit("Expediente no válido:\n" + "\n".join(err))
    guardar(ex, carpeta)
    return ex


if __name__ == "__main__":
    ex = importar()
    from .matriz import resumen, caducadas, generar_md
    generar_md(ex, os.path.join(ex.carpeta, "matriz.md"))
    base = collections.Counter(c["estado"] for c in ex.matriz["celdas"])
    print(f"{len(ex.zonas['zonas'])} zonas × {len(ex.zonas['columnas'])} fotos = {len(ex.matriz['celdas'])} celdas; {len(ex.zonas['juntas'])} juntas; {len(ex.matriz['conflictos'])} conflictos")
    print("estado guardado (27/11):", dict(base)); print("estado vivo hoy:", resumen(ex), "| caducadas:", len(caducadas(ex)))
