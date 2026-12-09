"""ADE20K urbano para entrenar el segmentador con fotos reales de muchas ciudades (D28).

Fuente: ADE20K completo, parte de ENTRENAMIENTO (copia en Hugging Face 1aurent/ADE20K, parquet, con las partes de cada objeto). La parte de
validación NO se usa aquí: es el juego de confirmar contar (evaluaciones/confirmar_contar.py, D27).
Licencia: las anotaciones son de MIT CSAIL con licencia BSD-3; las fotos no son de MIT y solo se pueden usar para investigación y
enseñanza no comercial (términos en https://groups.csail.mit.edu/vision/datasets/ADE20K/). Las fotos NO entran en el repositorio: se
escriben en FACHADAS_DIR/ade_urbano/unificado, en el formato de entrenamiento/datos_fachadas.py.

Qué se toma: las escenas outdoor/urban/* con al menos MIN_VENTANAS ventanas que son partes de un edificio. Etiqueta (códigos de
datos_fachadas): edificio sin distinguir = 100; sus partes ventana = 2, puerta = 3, balcón = 6; el resto de objetos = fondo (0); lo que no
tiene polígono = 255. Las fotos se guardan con el lado mayor a 1024 px como mucho.
Uso (desde producto/): python entrenamiento/datos_ade.py [--partes 0-9]"""
import argparse, hashlib, io, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import datos_fachadas as D

REPO = "1aurent/ADE20K"; MIN_VENTANAS = 3; LADO_MAX = 1024
PARTES = {"window": 2, "door": 3, "balcony": 6}


def etiqueta(r, w, h):
    objs = r["objects"]; edif = {o["id"] for o in objs if o["name"].startswith("building")}
    lb = Image.new("L", (w, h), 255); d = ImageDraw.Draw(lb); n_vent = 0
    enteros = sorted([o for o in objs if o["parts"]["part_level"] == 0 and len(o["polygon"]["x"]) >= 3], key=lambda o: -(o["depth_ordering_rank"] or 0))
    for o in enteros: d.polygon(list(zip(o["polygon"]["x"], o["polygon"]["y"])), fill=D.EDIFICIO if o["id"] in edif else 0)
    for o in objs:
        if o["parts"]["part_level"] == 1 and o["parts"]["is_part_of"] in edif and o["name"] in PARTES and len(o["polygon"]["x"]) >= 3:
            d.polygon(list(zip(o["polygon"]["x"], o["polygon"]["y"])), fill=PARTES[o["name"]]); n_vent += o["name"] == "window"
    return lb, n_vent


def preparar(partes, carpeta=D.FACHADAS):
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    dest = os.path.join(carpeta, "ade_urbano", "unificado"); os.makedirs(dest, exist_ok=True)
    ind_ruta = os.path.join(dest, "indice.json"); ind = json.load(open(ind_ruta)) if os.path.exists(ind_ruta) else []; hechos = {x["id"] for x in ind}
    for k in partes:
        nombre = f"data/train-{k:05d}-of-00010.parquet"; ruta = hf_hub_download(REPO, nombre, repo_type="dataset", local_dir=os.path.join(carpeta, "ade_bajada"))
        f = pq.ParquetFile(ruta)
        for g in range(f.num_row_groups):
            for r in f.read_row_group(g, columns=["image", "filename", "scene", "objects"]).to_pylist():
                sc = list(r["scene"]); ident = "ade_" + os.path.splitext(r["filename"])[0]
                if len(sc) < 2 or sc[0] != "outdoor" or sc[1] != "urban" or ident in hechos: continue
                im = Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB"); w, h = im.size
                lb, nv = etiqueta(r, w, h)
                if nv < MIN_VENTANAS: continue
                s = min(1.0, LADO_MAX / max(w, h))
                if s < 1: im = im.resize((round(w * s), round(h * s)), Image.BILINEAR); lb = lb.resize(im.size, Image.NEAREST)
                D._escribe(dest, ident, im, np.asarray(lb), "entrenar", ind); hechos.add(ident)
        json.dump(ind, open(ind_ruta, "w"), indent=0); os.remove(ruta)                 # la parte bajada se borra: solo queda lo urbano
        print(nombre, "->", len(ind), "fotos urbanas", flush=True)
    return len(ind)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--partes", default="0-9"); a = ap.parse_args()
    i, j = map(int, a.partes.split("-")); preparar(range(i, j + 1))
