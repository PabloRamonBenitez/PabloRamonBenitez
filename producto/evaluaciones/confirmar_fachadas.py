"""CONFIRMAR CONTAR con fachadas de UN edificio y ENDEREZADAS (D31), de un juego que nadie ha tocado: la validación de ADE20K completo
(copia 1aurent/ADE20K; no está en el entrenamiento del segmentador ni en el examen de D22; la parte de entrenamiento sí se usó, D29/D30).
El protocolo se fija aquí, en un commit, antes de mirar ningún resultado; se mide una vez:
  - escenas: outdoor/urban/* de la validación;
  - de cada foto, cada objeto «building» con al menos MIN_VENTANAS ventanas suyas (partes «window» con is_part_of = él) que ocupe al
    menos AREA_MIN de la foto: se recorta su caja, lo que no es su polígono se pinta de gris (así solo se ve ese edificio), y se endereza
    con proceso/enderezar.py; sus ventanas se llevan con la misma homografía;
  - verdad: con la misma definición que el examen (proceso/contador.py: manchas de ventana; filas de dos o más); entran las fachadas con
    dos filas o más; escala: 3 m entre filas de la verdad;
  - se lee con proceso/algoritmo.py leer_fachada tal como está (el modelo registrado) y se cuenta como el examen: plantas exactas y ±1,
    ventanas exactas, ±1 y error medio, sobre todas (no leer cuenta como fallo); también el signo del error de plantas.
Se guarda en evaluaciones/algoritmo.json («contar_confirmacion_fachadas») y la lista (foto, edificio, huella) en
evaluaciones/contar_confirmacion_fachadas_lista.json. Las fotos no entran en el repositorio.
Uso (desde producto/): python evaluaciones/confirmar_fachadas.py PARQUET_DE_VALIDACION [--guardar]"""
import datetime, hashlib, io, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, ".."))
LISTA = os.path.join(AQUI, "contar_confirmacion_fachadas_lista.json"); SALIDA = os.path.join(AQUI, "algoritmo.json")
MIN_VENTANAS, AREA_MIN, PASO_M, GRIS = 6, 0.15, 3.0, (124, 116, 104)


def fachadas(parquet, filtro=None):
    """filtro(nombre de la foto) -> bool: solo las fotos que lo cumplen (None: todas)."""
    import cv2, pyarrow.parquet as pq
    from PIL import Image, ImageDraw
    from proceso.contador import ventanas_verdad, filas_verdad
    from proceso.enderezar import enderezar
    f = pq.ParquetFile(parquet)
    for g in range(f.num_row_groups):
        for r in f.read_row_group(g, columns=["image", "filename", "scene", "objects"]).to_pylist():
            sc = list(r["scene"])
            if filtro is not None and not filtro(r["filename"]): continue
            if len(sc) < 2 or sc[:2] != ["outdoor", "urban"]: continue
            img = np.asarray(Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")); H, W = img.shape[:2]
            for e in r["objects"]:
                if not e["name"].startswith("building") or e["parts"]["part_level"] != 0 or len(e["polygon"]["x"]) < 3: continue
                vent = [o for o in r["objects"] if o["name"] == "window" and o["parts"]["is_part_of"] == e["id"] and len(o["polygon"]["x"]) >= 3]
                if len(vent) < MIN_VENTANAS: continue
                pe = Image.new("L", (W, H), 0); ImageDraw.Draw(pe).polygon(list(zip(e["polygon"]["x"], e["polygon"]["y"])), fill=1); pe = np.asarray(pe).astype(bool)
                if pe.mean() < AREA_MIN: continue
                ys, xs = np.nonzero(pe); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                rec = img[y0:y1, x0:x1].copy(); rec[~pe[y0:y1, x0:x1]] = GRIS
                lv = Image.new("L", (x1 - x0, y1 - y0), 0); d = ImageDraw.Draw(lv)
                for o in vent: d.polygon([(x - x0, y - y0) for x, y in zip(o["polygon"]["x"], o["polygon"]["y"])], fill=2)
                lv = np.asarray(lv)
                end, Hm, info = enderezar(rec)
                if info["enderezada"]:
                    lv = cv2.warpPerspective(lv, Hm, (end.shape[1], end.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
                V = ventanas_verdad(lv); F = filas_verdad(V)
                yield dict(foto=r["filename"], edificio=int(e["id"]), sha256=hashlib.sha256(r["image"]["bytes"]).hexdigest(), enderezada=bool(info["enderezada"]),
                           ventanas=len(V), plantas=len(F), m_por_px=round(PASO_M / float(np.median(np.diff([y for y, _ in F]))), 5) if len(F) >= 2 else None), end


def medir(parquet):
    from proceso.algoritmo import leer_fachada, modelo
    _, sha = modelo(); lista, filas = [], []
    for m, img in fachadas(parquet):
        lista.append(m)
        if m["m_por_px"] is None: continue
        R = leer_fachada(np.ascontiguousarray(img), m["m_por_px"])
        filas.append(dict(m, aplica=R["aplica"], por_que_no=R["por_que_no"], plantas_leidas=R["plantas"]["n"] if R["aplica"] else None,
                          ventanas_leidas=sum(1 for h in R["huecos"] if h["clase"] == "ventana")))
    F = filas; a = [f for f in F if f["aplica"]]; n = len(F); dp = [f["plantas_leidas"] - f["plantas"] for f in a]
    res = dict(modelo_sha256=sha, fecha=datetime.date.today().isoformat(),
               fuente="ADE20K validación, escenas urbanas: cada edificio con 6 ventanas o más y 15 % de la foto, recortado por su polígono y enderezado",
               edificios=len(lista), fachadas=n, aplica=len(a),
               plantas_exactas=round(sum(d == 0 for d in dp) / n, 3) if n else None, plantas_mas_menos_1=round(sum(abs(d) <= 1 for d in dp) / n, 3) if n else None,
               plantas_exactas_de_las_que_lee=round(sum(d == 0 for d in dp) / len(a), 3) if a else None,
               error_plantas={str(int(k)): int(v) for k, v in zip(*np.unique(dp, return_counts=True))} if dp else {},
               ventanas_exactas=round(sum(f["ventanas_leidas"] == f["ventanas"] for f in F) / n, 3) if n else None,
               ventanas_mas_menos_1=round(sum(abs(f["ventanas_leidas"] - f["ventanas"]) <= 1 for f in F) / n, 3) if n else None,
               ventanas_error_medio=round(float(np.mean([abs(f["ventanas_leidas"] / max(f["ventanas"], 1) - 1) for f in F])), 3) if n else None,
               programa="evaluaciones/confirmar_fachadas.py", lista="evaluaciones/contar_confirmacion_fachadas_lista.json")
    return res, lista, filas


if __name__ == "__main__":
    import torch
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    res, lista, filas = medir(sys.argv[1]); print(json.dumps(res, ensure_ascii=False))
    if os.environ.get("DETALLE"): json.dump(filas, open(os.environ["DETALLE"], "w"), ensure_ascii=False)
    if "--guardar" in sys.argv:
        json.dump(dict(que="Fachadas del juego de confirmar contar con un edificio enderezado (evaluaciones/confirmar_fachadas.py)", fachadas=lista),
                  open(LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        S = json.load(open(SALIDA, encoding="utf-8")); S["contar_confirmacion_fachadas"] = res
        json.dump(S, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
