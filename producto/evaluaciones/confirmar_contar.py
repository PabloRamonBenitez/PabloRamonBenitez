"""CONFIRMAR CONTAR con un juego que nadie ha tocado (D27): las escenas urbanas («building_facade» y «street») de la validación de
ADE20K completo (copia en Hugging Face 1aurent/ADE20K, con las partes de cada objeto). No están en el entrenamiento (el segmentador parte
de pesos entrenados con la parte de entrenamiento de ADE20K, no con esta) ni en el examen de D22. (La copia de 150 clases no sirve: allí
las ventanas de una fachada son parte del edificio y no salen.) El protocolo se fija aquí antes de mirar ningún resultado:
  - fotos: todas las de validación cuya escena es outdoor/urban/building_facade u outdoor/urban/street, tal cual (sin enderezar ni recortar);
  - verdad: las ventanas que son partes de un edificio (objeto «window» con is_part_of = un «building»), dibujadas desde sus polígonos,
    contadas con la misma definición que el examen (proceso/contador.py:
    ventanas_verdad y filas_verdad: manchas de ventana, filas de dos o más); solo entran las fotos con dos filas o más;
  - escala: 3 m entre filas de la verdad, como en el examen;
  - se lee con proceso/algoritmo.py leer_fachada tal como está (el modelo registrado) y se cuenta como el examen: plantas exactas y ±1,
    ventanas exactas, ±1 y error medio, sobre todas las fotos (no leer cuenta como fallo).
Se mide una vez y se guarda en evaluaciones/algoritmo.json, clave «contar_confirmacion». La lista de fotos, con la huella de cada una, va
en evaluaciones/contar_confirmacion_lista.json. Las fotos no entran en el repositorio (son de terceros; ADE20K: uso de investigación).
Uso (desde producto/): python evaluaciones/confirmar_contar.py PARQUET_DE_VALIDACION [--guardar]"""
import datetime, hashlib, io, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, ".."))
LISTA = os.path.join(AQUI, "contar_confirmacion_lista.json"); SALIDA = os.path.join(AQUI, "algoritmo.json")
ESCENAS, PASO_M = [["outdoor", "urban", "building_facade"], ["outdoor", "urban", "street"]], 3.0


def muestras(parquet):
    import pyarrow.parquet as pq
    from PIL import Image, ImageDraw
    from proceso.contador import ventanas_verdad, filas_verdad
    T = pq.read_table(parquet, columns=["image", "filename", "scene", "objects"]).to_pylist()
    for i, r in enumerate(T):
        if list(r["scene"]) not in ESCENAS: continue
        b = r["image"]["bytes"]; w, h = Image.open(io.BytesIO(b)).size
        edificios = {o["id"] for o in r["objects"] if o["name"].startswith("building")}
        lb = Image.new("L", (w, h), 0); d = ImageDraw.Draw(lb)
        for o in r["objects"]:
            if o["name"] == "window" and o["parts"]["is_part_of"] in edificios and len(o["polygon"]["x"]) >= 3:
                d.polygon(list(zip(o["polygon"]["x"], o["polygon"]["y"])), fill=2)
        V = ventanas_verdad(np.asarray(lb)); F = filas_verdad(V)
        yield dict(fila=i, ruta=r["filename"], escena=r["scene"][-1], sha256=hashlib.sha256(b).hexdigest(), ventanas=len(V), plantas=len(F),
                   m_por_px=round(PASO_M / float(np.median(np.diff([y for y, _ in F]))), 5) if len(F) >= 2 else None), b


def medir(parquet):
    from PIL import Image
    from proceso.algoritmo import leer_fachada, modelo
    _, sha = modelo(); lista, filas = [], []
    for m, b in muestras(parquet):
        lista.append(m)
        if m["m_por_px"] is None: continue
        R = leer_fachada(np.asarray(Image.open(io.BytesIO(b)).convert("RGB")), m["m_por_px"])
        filas.append(dict(m, aplica=R["aplica"], plantas_leidas=R["plantas"]["n"] if R["aplica"] else None,
                          ventanas_leidas=sum(1 for h in R["huecos"] if h["clase"] == "ventana")))
    F = filas; a = [f for f in F if f["aplica"]]; n = len(F)
    dp = [f["plantas_leidas"] - f["plantas"] for f in a]
    res = dict(modelo_sha256=sha, fecha=datetime.date.today().isoformat(), fuente="ADE20K validación, escenas urbanas building_facade y street (1aurent/ADE20K); ventanas = partes de un edificio",
               escenas=len(lista), fachadas=n, aplica=len(a),
               plantas_exactas=round(sum(d == 0 for d in dp) / n, 3), plantas_mas_menos_1=round(sum(abs(d) <= 1 for d in dp) / n, 3),
               error_plantas={str(k): int(v) for k, v in zip(*np.unique(dp, return_counts=True))} if dp else {},
               ventanas_exactas=round(sum(f["ventanas_leidas"] == f["ventanas"] for f in F) / n, 3),
               ventanas_mas_menos_1=round(sum(abs(f["ventanas_leidas"] - f["ventanas"]) <= 1 for f in F) / n, 3),
               ventanas_error_medio=round(float(np.mean([abs(f["ventanas_leidas"] / max(f["ventanas"], 1) - 1) for f in F])), 3),
               programa="evaluaciones/confirmar_contar.py", lista="evaluaciones/contar_confirmacion_lista.json")
    return res, lista, filas


if __name__ == "__main__":
    import torch
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    res, lista, filas = medir(sys.argv[1]); print(json.dumps(res, ensure_ascii=False))
    if "--guardar" in sys.argv:
        json.dump(dict(que="Fotos del juego de confirmar contar (evaluaciones/confirmar_contar.py): fila del parquet, ruta, huella y verdad", fotos=lista),
                  open(LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        S = json.load(open(SALIDA, encoding="utf-8")); S["contar_confirmacion"] = res
        json.dump(S, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
