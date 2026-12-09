"""Datos de la página «Estado del proyecto», sacados de lo que dicen los propios programas del repositorio (vive en producto/memoria/ desde el 07/12).
Uso: python producto/memoria/estado_datos.py REPO SCRATCH  → SCRATCH/estado_datos/{puerta,camino,costuras,specs,estado}.json, cada uno {rows, meta}."""
import collections, datetime, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

REPO, S = sys.argv[1], sys.argv[2]
OUT = os.path.join(S, "estado_datos"); os.makedirs(OUT, exist_ok=True)
AHORA = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CODIGO = open(__file__, encoding="utf-8").read()


def guarda(nombre, rows, de):
    meta = [{"label": "De dónde", "value": de}, {"label": "Hecho", "value": AHORA},
            {"label": "estado_datos.py", "value": CODIGO, "type": "code", "lang": "python"}]
    json.dump({"rows": rows, "meta": meta}, open(os.path.join(OUT, nombre + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(nombre, len(rows), "filas")


# 1. La puerta de cada edificio (python -m proceso.puerta, pasada sobre una copia de los casos para no tocar el repositorio)
P = {}
for c in ("salut", "crematorio", "instituto"):
    base = os.path.join(REPO, "producto", "casos", c); pu = json.load(open(os.path.join(base, "puerta.json"), encoding="utf-8"))
    co = json.load(open(os.path.join(base, "comprobaciones.json"), encoding="utf-8")); ex = os.path.join(REPO, "producto", "examen", c, "examen_resultado.json")
    P[c] = dict(pu, fallan=co["resumen"]["fallan"], avisos=co["resumen"]["avisos"], examen=json.load(open(ex, encoding="utf-8")) if os.path.exists(ex) else None)
NOMBRE = {"salut": "Hotel Salut", "crematorio": "Crematorio", "instituto": "Instituto"}
filas = []
for c in ("salut", "crematorio", "instituto"):
    v = P[c]; e = v.get("examen") or {}
    motivos = [m for m in v["por_que"] if not m.startswith("examen:")]
    filas.append({"edificio": NOMBRE[c], "ensenar": "sí" if v["se_puede_ensenar"] else "no", "fallan": v["fallan"], "avisos": v["avisos"],
                  "solape": e.get("solape"), "solape_pct": round(100 * e["solape"], 1) if e.get("solape") is not None else None, "umbral": 0.85 if e else None, "examen_aprobado": ("sí" if e.get("aprobado") else "no") if e else None,
                  "motivo": (motivos[0] if motivos else "") + (f" (y {len(motivos) - 1} más)" if len(motivos) > 1 else "")})
guarda("puerta", filas, "python -m proceso.puerta (casos/<edificio>/puerta.json y comprobaciones.json; examen/<edificio>/examen_resultado.json)")

# 2. El camino de hoy, etapa por etapa (docs/ARQUITECTURA.md, apartado 2)
camino = [
    ("1", "Buscar", "curador/ (el agente)", "sin conexión", "Su salida no la lee nadie todavía (A2); las fuentes se escriben a mano"),
    ("2", "Clasificar", "nadie: Claude a mano", "a mano", "Si es el edificio, desde qué lado, qué piezas se ven (A2)"),
    ("3", "Leer", "un lector (agente Claude) + proceso/algoritmo.py", "a mano", "El algoritmo ya propone forjados y filas (A3); el lector marca los píxeles"),
    ("4", "Medir", "proceso/medir.py (sin guion) / el guion de cada edificio", "programa en el inventado; a mano en los reales", "medir.py saca el volumen solo desde las marcas (E8); los tres edificios reales aún no tienen marcas.json"),
    ("5", "Construir", "proceso/tres_vistas.py", "programa", "De tres_vistas.json al volumen"),
    ("6", "Comprobar", "proceso/puerta.py + comprobaciones.py", "programa", "Dice cuánto mira; mirar nada o romperse es fallar (E1); cada trazo contra su pieza (E5)"),
    ("7", "Examinar", "proceso/examen.py", "programa", "Solo el Salut, contra la maqueta; un intento cuenta si cambia el volumen (E7)"),
    ("8", "Entregar", "pantalla/empaquetar_stl.py + visor", "programa", "Se niega sin la puerta en verde para ese volumen (E1)")]
guarda("camino", [dict(zip(("n", "etapa", "pieza", "como", "nota"), r)) for r in camino], "docs/ARQUITECTURA.md, apartado 2")

# 3. Las costuras (docs/ARQUITECTURA.md, apartado 5)
costuras = [("Pablo", "encargo", "a mano"), ("Agente", "fuentes", "a mano"), ("Fuentes", "clasificación", "a mano"),
            ("Algoritmo", "lector", "programa"), ("Fotos", "marcas", "a mano"), ("Google", "guion", "a mano"),
            ("Marcas", "tres_vistas.json", "programa (medir.py; los reales aún por el guion)"), ("tres_vistas.json", "volumen", "programa"),
            ("Volumen", "comprobaciones y examen", "programa"), ("Comprobaciones", "Pablo", "programa"),
            ("Puerta", "visor", "programa"), ("Examen", "regla de los tres intentos", "programa")]
guarda("costuras", [dict(zip(("de", "a", "como"), r)) for r in costuras], "docs/ARQUITECTURA.md, apartado 5")

# 4. Los specs: pruebas que pasan y fallan hoy (python -m pytest specs, resultado en JUnit)
nombres = {}
for l in open(os.path.join(REPO, "producto", "specs", "README.md"), encoding="utf-8"):
    m = re.match(r"\|\s*(A\d|M|E\d)\s*\|\s*\[([^\]]+)\]", l)
    if m: nombres[m.group(1)] = m.group(2)
cuenta = collections.defaultdict(lambda: [0, 0])
for tc in ET.parse(os.path.join(S, "specs.xml")).getroot().iter("testcase"):
    m = re.search(r"test_(A\d|M|E\d)_", tc.get("classname", "") + "." + tc.get("file", ""))
    if not m: continue
    falla = any(ch.tag in ("failure", "error") for ch in tc); salta = any(ch.tag == "skipped" for ch in tc)
    if salta: continue
    cuenta[m.group(1)][0] += 1; cuenta[m.group(1)][1] += falla
GRUPO = lambda k: "Arquitectura" if k.startswith("A") else ("Memoria" if k == "M" else "Método")
orden = sorted(cuenta, key=lambda k: ("AME".index(k[0]), k))
guarda("specs", [{"spec": k, "nombre": nombres.get(k, k), "grupo": GRUPO(k), "pruebas": cuenta[k][0], "fallan": cuenta[k][1],
                  "pasan": cuenta[k][0] - cuenta[k][1]} for k in orden], "python -m pytest specs; los nombres, de specs/README.md")

# 5. Lo demás: pruebas del producto, memoria y la petición de cambios
huellas = sum(1 for l in open(os.path.join(REPO, "producto", "memoria", "aportes", "huellas.txt"), encoding="utf-8") if re.match(r"[0-9a-f]{64}\s", l))
pr = json.loads(subprocess.run(["gh", "api", "repos/PabloRamonBenitez/PabloRamonBenitez/pulls/1"], capture_output=True, text=True).stdout)
rev = json.loads(subprocess.run(["gh", "api", "repos/PabloRamonBenitez/PabloRamonBenitez/pulls/1/reviews"], capture_output=True, text=True).stdout)
prod = open(os.path.join(S, "prod.txt"), encoding="utf-8").read(); m = re.search(r"(\d+) passed(?:, (\d+) skipped)?", prod)
pasan, saltan = int(m.group(1)), int(m.group(2) or 0)
L = json.load(open(os.path.join(REPO, "producto", "proceso", "correcciones.json"), encoding="utf-8"))
M = json.load(open(os.path.join(REPO, "producto", "memoria", "memoria.json"), encoding="utf-8"))
estado = [
    ("producto_pasan", pasan, f"pruebas del producto que pasan (y {saltan} se saltan), python -m pytest --ignore=specs; las del legado van aparte"),
    ("producto_total", pasan + saltan, "pruebas del producto"),
    ("correcciones", len(L), "correcciones de Pablo (proceso/correcciones.json)"),
    ("vigiladas", sum(1 for c in L if c.get("comprobacion_hecha")), "correcciones con comprobación o prueba que las vigila"),
    ("huellas", huellas, "archivos guardados fuera del repositorio, en el Drive de Pablo, con su huella (memoria/aportes/huellas.txt)"),
    ("preguntas", sum(1 for p in M["preguntas"] if p["estado"] == "pendiente"), "preguntas abiertas a Pablo (memoria/memoria.json)"),
    ("pr_abierta", 1 if pr.get("state") == "open" else 0, "la petición de cambios a la rama principal sigue abierta"),
    ("pr_conflictos", 0 if pr.get("mergeable_state") == "clean" else 1, "conflictos con la rama principal"),
    ("pr_comentarios", pr.get("comments", 0) + pr.get("review_comments", 0), "comentarios en la petición de cambios"),
    ("pr_revisiones", len(rev), "revisiones en la petición de cambios")]
guarda("estado", [{"clave": k, "valor": v, "que": t} for k, v, t in estado], "Pruebas del producto, proceso/correcciones.json, memoria/memoria.json, memoria/aportes/huellas.txt y GitHub (petición de cambios #1)")
