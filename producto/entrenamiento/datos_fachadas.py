"""Los conjuntos públicos de fachadas etiquetadas, pasados a las 12 clases de comun.py (CMP), y para qué se usa cada uno.

Las imágenes NO están en el repositorio (es público y son de terceros): se bajan a una carpeta de fuera (FACHADAS, por defecto la del
equipo) con `python entrenamiento/datos_fachadas.py bajar`, y `preparar` las deja todas con el mismo formato:
    FACHADAS/<conjunto>/unificado/<id>.jpg   la foto (RGB, tal cual llega, salvo las del parquet, que se escriben a JPG)
    FACHADAS/<conjunto>/unificado/<id>.png   la etiqueta, un byte por píxel (ver CÓDIGOS)
    FACHADAS/<conjunto>/unificado/indice.json  [{id, foto, etiqueta, ancho, alto, reparto, sha256_foto}]

CÓDIGOS de la etiqueta unificada:
    0..11  una clase de comun.CLASES (fondo, fachada, ventana, puerta, comisa, antepecho, balcón, persiana, deco, moldura, pilar, local)
    100    EDIFICIO: «fachada o cualquier elemento suyo que este conjunto no distingue» (comisa, antepecho, balcón, persiana, deco,
           moldura, pilar, local; y en TMBuD también el tejado). Para entrenar con él: pérdida de etiqueta parcial (−log de la suma de
           las probabilidades de las clases de EDIFICIO_CLASES), nunca como «fachada» a secas.
    101    NO_VENTANA: cualquier clase menos ventana (conjuntos que solo marcan ventanas).
    255    IGNORAR: sin etiqueta o ruido.

Qué clases NO casan con CMP (y se pierden en ese conjunto):
    - LabelMeFacade: no distingue comisa, antepecho, balcón, persiana, deco, moldura, pilar ni local (todo es «building» → 100);
      «various» (cosas sin clase) → 255; coche, acera, calzada, cielo y vegetación → fondo.
    - TMBuD: igual que LabelMeFacade, y su «building» incluye el tejado, que en CMP es fondo; «noise» → 255.
    - ECP (copia de Hugging Face): solo ventanas, máscara binaria a 512 × 512 (deformada desde la foto original) y guardada en JPG
      (se umbraliza a 128) → ventana o 101.
Uso (desde producto/): python entrenamiento/datos_fachadas.py [bajar|preparar|estado] [--carpeta FACHADAS]"""
import argparse, hashlib, io, json, os, subprocess, sys, urllib.request
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from comun import CLASES  # noqa: E402

FACHADAS = os.environ.get("FACHADAS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_fachadas"))   # fuera de git; o donde diga FACHADAS_DIR
EDIFICIO, NO_VENTANA, IGNORAR = 100, 101, 255
EDIFICIO_CLASES = [CLASES.index(c) for c in ("fachada", "comisa", "antepecho", "balcón", "persiana", "deco", "moldura", "pilar", "local")]
F, V, P = CLASES.index("fondo"), CLASES.index("ventana"), CLASES.index("puerta")

# Para qué sirve cada conjunto. «examen»: no se entrena NUNCA con él (ni con una parte); lo usa evaluaciones/examen_algoritmo.py.
CONJUNTOS = {
    "cmp": dict(
        fuente="https://cmp.felk.cvut.cz/~tylecr1/facade/ (base + extended, 606 fotos enderezadas)",
        licencia="CMP Facade Database: uso de investigación, citando Tyleček y Šára (GCPR 2013)",
        uso="entrenar (salvo las 60 de prueba de comun.split(), que son del examen)", clases="las 12"),
    "labelmefacade": dict(
        fuente="https://github.com/cvjena/labelmefacade (945 fotos de calle, de LabelMe; reparto propio 100 + 845)",
        licencia="solo uso no comercial y de investigación (README del conjunto; derechos de LabelMe)",
        uso="entrenar", clases="fondo, ventana, puerta, EDIFICIO (100), IGNORAR"),
    "tmbud": dict(
        fuente="https://github.com/CipiOrhei/TMBuD (1363 fotos de calle de una ciudad; 300 con etiqueta)",
        licencia="sin licencia explícita en el repositorio; uso de investigación citando Orhei et al. (ICIST 2021)",
        uso="examen", clases="fondo, ventana, puerta, EDIFICIO (100, con tejado), IGNORAR"),
    "ecp_hf": dict(
        fuente="https://huggingface.co/datasets/manuCeron96/FacadeDataset (104 fotos enderezadas de una ciudad, las del ECP; solo ventanas)",
        licencia="sin licencia declarada en la copia; el ECP original (Teboul 2010) es de uso de investigación",
        uso="examen", clases="ventana, NO_VENTANA (101)"),
}
NO_CONSEGUIDOS = {
    "etrims": "ipb.uni-bonn.de no es accesible desde aquí (el proxy no deja ese servidor)",
    "ecp_original / artdeco / graz50 / ruemonge": "servidores de las universidades (ecp.fr, ethz.ch) no accesibles desde aquí; ECP sí, por la copia de Hugging Face",
    "cfp (RTFP)": "está en Google Drive, que el proxy no deja",
    "irregular facades": "sin enlace de descarga encontrado",
}

ORIGEN = {
    "labelmefacade": ("git", "https://github.com/cvjena/labelmefacade"),
    "tmbud": ("git", "https://github.com/CipiOrhei/TMBuD"),
    "ecp_hf": ("hf", "manuCeron96/FacadeDataset", ["data/train-00000-of-00001-4381a80281ef2bcb.parquet",
                                                   "data/validation-00000-of-00001-9474af7f99ec27ae.parquet",
                                                   "data/test-00000-of-00001-6c26dfd4400a5716.parquet"]),
}


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------------------------------------------
# De las etiquetas de cada conjunto a los códigos unificados
# ---------------------------------------------------------------------------------------------------------------------------------
def _por_colores(rgb, tabla, resto=IGNORAR):
    out = np.full(rgb.shape[:2], resto, np.uint8)
    for color, codigo in tabla.items():
        out[np.all(rgb == np.array(color, np.uint8), axis=-1)] = codigo
    return out


LABELME = {(0, 0, 0): IGNORAR, (128, 0, 0): EDIFICIO, (128, 0, 128): F, (128, 128, 0): P, (128, 128, 128): F, (128, 64, 0): F,
           (0, 128, 128): F, (0, 128, 0): F, (0, 0, 128): V}
# TMBuD: el README da los colores en orden BGR; en el PNG leído como RGB van al revés (comprobado a ojo con una foto y su etiqueta)
TMBUD = {(0, 0, 0): F, (0, 125, 125): EDIFICIO, (125, 125, 0): P, (255, 255, 0): V, (0, 0, 255): F, (0, 255, 0): F,
         (125, 125, 125): F, (255, 0, 0): IGNORAR}


def etiqueta_labelme(png): return _por_colores(np.array(Image.open(png).convert("RGB")), LABELME)
def etiqueta_tmbud(png): return _por_colores(np.array(Image.open(png).convert("RGB")), TMBUD)
def etiqueta_ecp_hf(lb):
    g = np.asarray(lb.convert("L"))
    return np.where(g >= 128, V, NO_VENTANA).astype(np.uint8)


def etiqueta_cmp(png):
    return np.clip(np.array(Image.open(png)).astype(np.int64) - 1, 0, len(CLASES) - 1).astype(np.uint8)


# ---------------------------------------------------------------------------------------------------------------------------------
# Bajar y preparar
# ---------------------------------------------------------------------------------------------------------------------------------
def bajar(carpeta=FACHADAS):
    for nombre, o in ORIGEN.items():
        dest = os.path.join(carpeta, nombre if nombre != "ecp_hf" else "hf_facadedataset")
        if o[0] == "git":
            if not os.path.isdir(dest): subprocess.run(["git", "clone", "--depth", "1", o[1], dest], check=True)
        else:
            os.makedirs(dest, exist_ok=True)
            for f in o[2]:
                out = os.path.join(dest, f.replace("/", "__"))
                if not os.path.exists(out):
                    b = urllib.request.urlopen(f"https://huggingface.co/datasets/{o[1]}/resolve/main/{f}", timeout=300).read()
                    open(out, "wb").write(b)
        print(nombre, "en", dest)


def _escribe(dest, ident, im, lb, reparto, indice):
    foto, eti = os.path.join(dest, ident + ".jpg"), os.path.join(dest, ident + ".png")
    if not os.path.exists(foto): im.convert("RGB").save(foto, quality=95)
    Image.fromarray(lb).save(eti)
    indice.append(dict(id=ident, foto=os.path.basename(foto), etiqueta=os.path.basename(eti), ancho=im.size[0], alto=im.size[1],
                       reparto=reparto, sha256_foto=sha256(foto)))


def preparar(carpeta=FACHADAS):
    hechos = {}
    # LabelMeFacade
    src = os.path.join(carpeta, "labelmefacade")
    if os.path.isdir(src):
        dest = os.path.join(src, "unificado"); os.makedirs(dest, exist_ok=True); ind = []
        rep = {}
        for r in ("train", "test"):
            for l in open(os.path.join(src, f"{r}.txt")).read().split():
                rep[os.path.splitext(os.path.basename(l))[0]] = r
        for f in sorted(os.listdir(os.path.join(src, "images"))):
            k = os.path.splitext(f)[0]; png = os.path.join(src, "labels", k + ".png")
            if not os.path.exists(png): continue
            im = Image.open(os.path.join(src, "images", f)); lb = etiqueta_labelme(png)
            if lb.shape != (im.size[1], im.size[0]): continue
            _escribe(dest, "lmf_" + k, im, lb, rep.get(k, "sin_reparto"), ind)
        json.dump(ind, open(os.path.join(dest, "indice.json"), "w"), indent=0); hechos["labelmefacade"] = len(ind)
    # TMBuD (solo las que tienen etiqueta)
    src = os.path.join(carpeta, "tmbud")
    if os.path.isdir(src):
        dest = os.path.join(src, "unificado"); os.makedirs(dest, exist_ok=True); ind = []
        for f in sorted(os.listdir(os.path.join(src, "gt_label"))):
            foto = os.path.join(src, "images", f)
            if not os.path.exists(foto): continue
            im = Image.open(foto); lb = etiqueta_tmbud(os.path.join(src, "gt_label", f))
            if lb.shape != (im.size[1], im.size[0]): continue
            _escribe(dest, "tmb_" + os.path.splitext(f)[0], im, lb, "examen", ind)
        json.dump(ind, open(os.path.join(dest, "indice.json"), "w"), indent=0); hechos["tmbud"] = len(ind)
    # ECP (copia de Hugging Face, parquet)
    src = os.path.join(carpeta, "hf_facadedataset")
    if os.path.isdir(src):
        import pandas as pd
        dest = os.path.join(carpeta, "ecp_hf", "unificado"); os.makedirs(dest, exist_ok=True); ind = []
        for pq in sorted(os.listdir(src)):
            if not pq.endswith(".parquet"): continue
            parte = pq.split("__")[1].split("-")[0]; d = pd.read_parquet(os.path.join(src, pq))
            for i in range(len(d)):
                im = Image.open(io.BytesIO(d.image[i]["bytes"])); lb = etiqueta_ecp_hf(Image.open(io.BytesIO(d.label[i]["bytes"])))
                _escribe(dest, f"ecp_{parte}_{i:03d}", im, lb, "examen", ind)
        json.dump(ind, open(os.path.join(dest, "indice.json"), "w"), indent=0); hechos["ecp_hf"] = len(ind)
    return hechos


def indice(nombre, carpeta=FACHADAS):
    """Las muestras unificadas de un conjunto: [{id, foto (ruta), etiqueta (ruta), reparto, sha256_foto, ...}]."""
    d = os.path.join(carpeta, nombre, "unificado"); L = json.load(open(os.path.join(d, "indice.json")))
    return [dict(x, foto=os.path.join(d, x["foto"]), etiqueta=os.path.join(d, x["etiqueta"])) for x in L]


def carga(m):
    """(imagen RGB uint8, etiqueta unificada uint8) de una muestra de indice()."""
    return np.asarray(Image.open(m["foto"]).convert("RGB")), np.asarray(Image.open(m["etiqueta"]))


def para_entrenar(carpeta=FACHADAS):
    """Las muestras que el entrenamiento PUEDE usar (además del reparto de CMP de comun.split()): las de los conjuntos con uso
    «entrenar». Nunca devuelve nada de un conjunto del examen."""
    out = []
    for n, c in CONJUNTOS.items():
        if n == "cmp" or not c["uso"].startswith("entrenar"): continue
        if os.path.exists(os.path.join(carpeta, n, "unificado", "indice.json")): out += indice(n, carpeta)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("orden", choices=["bajar", "preparar", "estado"]); ap.add_argument("--carpeta", default=FACHADAS)
    a = ap.parse_args()
    if a.orden == "bajar": bajar(a.carpeta)
    elif a.orden == "preparar": print(preparar(a.carpeta))
    else:
        for n, c in CONJUNTOS.items():
            p = os.path.join(a.carpeta, n, "unificado", "indice.json")
            print(f"{n:14s} {c['uso']:12.12s} {len(json.load(open(p))) if os.path.exists(p) else '—':>5}  {c['licencia']}")
        for n, por in NO_CONSEGUIDOS.items(): print(f"{n}: no conseguido ({por})")
