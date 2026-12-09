"""Mapas para enseñar al CONTADOR (proceso/contador.py): para cada foto, las probabilidades del segmentador a la escala de entrada, tal como
las calcula proceso/algoritmo.py (mapa), y la máscara de ventanas de su etiqueta a esa misma escala. Así el contador aprende con lo que
verá de verdad.

Conjuntos (nunca nada del examen de fotos reales: ECP, TMBuD ni la prueba de CMP):
  cmp_mitad0 / cmp_mitad1   fotos de entrenamiento de CMP, leídas por un segmentador entrenado con la OTRA mitad (entrenar_v3.py MITAD)
  cmp_val                   las 40 de validación de CMP (para elegir)
  lmf / lmf_dev             LabelMeFacade: las 845 «test» (entrenar) y las 100 «train» (elegir); FACHADAS_DIR, formato unificado
La escala (m_por_px) sale de la etiqueta, como en el examen: 3 m entre filas de ventanas; sin dos filas, la foto no entra.
Uso (desde producto/): python entrenamiento/mapas_contador.py CONJUNTO MODELO SALIDA"""
import json, os, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..")); sys.path.insert(0, AQUI)
import comun
from proceso import algoritmo as A
from proceso.contador import ventanas_verdad, filas_verdad

PASO_M = 3.0


def fotos(conjunto):
    if conjunto.startswith("cmp"):
        sp = comun.split()
        L = sp["val"] if conjunto == "cmp_val" else sp["train"][1::2] if conjunto == "cmp_mitad0" else sp["train"][0::2]
        return [(f, np.clip(np.array(Image.open(f[:-3] + "png")).astype(np.int64) - 1, 0, 11)) for f in L]
    D = os.path.join(os.environ.get("FACHADAS_DIR", "/tmp/claude-0/s/969827010732/scratchpad/fachadas"), "labelmefacade", "unificado")
    rep = "train" if conjunto == "lmf_dev" else "test"
    return [(os.path.join(D, x["foto"]), os.path.join(D, x["etiqueta"])) for x in json.load(open(os.path.join(D, "indice.json"))) if x["reparto"] == rep]


if __name__ == "__main__":
    conjunto, carpeta_modelo, salida = sys.argv[1:4]
    import torch
    from transformers import SegformerForSemanticSegmentation
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    A._CACHE["modelo"] = (SegformerForSemanticSegmentation.from_pretrained(carpeta_modelo).float().eval(), "candidato")
    os.makedirs(salida, exist_ok=True); n = 0
    for foto, lb in fotos(conjunto)[:int(os.environ.get("LIMITE", "100000"))]:
        if isinstance(lb, str): lb = np.asarray(Image.open(lb))
        V = ventanas_verdad(lb); F = filas_verdad(V)
        if len(F) < 2: continue
        mpp = PASO_M / float(np.median(np.diff([y for y, _ in F])))
        img = np.asarray(Image.open(foto).convert("RGB"))
        if 1 / mpp < A.PX_POR_M_MIN: continue
        P, escala, _ = A.mapa(img, mpp)
        h, w = P.shape[1:]
        M = np.asarray(Image.fromarray((lb == 2).astype(np.uint8)).resize((w, h), Image.NEAREST))
        np.savez_compressed(os.path.join(salida, os.path.splitext(os.path.basename(foto))[0] + ".npz"), P=P.astype(np.float16), V=M,
                            mpp=mpp / escala[1], ventanas=len(V), plantas=len(F))
        n += 1
    print(conjunto, n, "mapas en", salida)
