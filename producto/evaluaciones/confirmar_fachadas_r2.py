"""CONFIRMACIÓN NUEVA de contar (D34), fijada antes de entrenar la ronda: la de ADE20K validación (D31, D33) ya está gastada.
En ADE20K entrenamiento las escenas urbanas solo están en las partes 6 a 9, y todas se usaron ya en algo (la 7 es el desarrollo). Así que
la confirmación es una cuarta parte de las FOTOS de las partes 6, 8 y 9, elegidas por su nombre (APARTADA: el primer carácter de la
huella sha256 del nombre de la foto es 0, 1, 2 o 3). Ningún entrenamiento de esta ronda puede usarlas (entrenamiento/contar_imagen.py
las salta con apartada()). Ojo: el modelo registrado antes de esta ronda (versión 4) sí vio estas fotos al entrenar su cabeza de plantas;
la confirmación solo vale para modelos entrenados en esta ronda o después.
Mismo protocolo que evaluaciones/confirmar_fachadas.py (cada edificio con 6 ventanas o más y 15 % de la foto, recortado por su polígono,
lo demás en gris, enderezado; verdad de las ventanas del edificio; 3 m entre filas; leer_fachada tal como está; no leer cuenta como fallo).
Se mide una vez, al final de la ronda; se guarda en evaluaciones/algoritmo.json («contar_confirmacion_r2») y la lista en
evaluaciones/contar_confirmacion_r2_lista.json. Las fotos no entran en el repositorio.
Uso (desde producto/): python evaluaciones/confirmar_fachadas_r2.py PARTE6.parquet PARTE8.parquet PARTE9.parquet [--guardar]"""
import datetime, hashlib, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..")); sys.path.insert(0, AQUI)
LISTA = os.path.join(AQUI, "contar_confirmacion_r2_lista.json"); SALIDA = os.path.join(AQUI, "algoritmo.json")


def apartada(nombre):
    """True si la foto (por su nombre en ADE20K) es de la confirmación de la ronda 2: no se entrena con ella."""
    return hashlib.sha256(nombre.encode()).hexdigest()[0] in "0123"


def medir(parquets):
    import confirmar_fachadas as CF
    from proceso.algoritmo import leer_fachada, modelo
    _, sha = modelo(); lista, F = [], []
    for pq in parquets:
        for m, img in CF.fachadas(pq, filtro=apartada):
            lista.append(m)
            if m["m_por_px"] is None: continue
            R = leer_fachada(np.ascontiguousarray(img), m["m_por_px"])
            F.append(dict(m, aplica=R["aplica"], por_que_no=R["por_que_no"], plantas_leidas=R["plantas"]["n"] if R["aplica"] else None,
                          ventanas_leidas=sum(1 for h in R["huecos"] if h["clase"] == "ventana")))
    a = [f for f in F if f["aplica"]]; n = len(F); dp = [f["plantas_leidas"] - f["plantas"] for f in a]
    res = dict(modelo_sha256=sha, fecha=datetime.date.today().isoformat(), fuente="ADE20K entrenamiento partes 6, 8 y 9, fotos apartadas por la huella de su nombre",
               edificios=len(lista), fachadas=n, aplica=len(a),
               plantas_exactas=round(sum(d == 0 for d in dp) / n, 3), plantas_mas_menos_1=round(sum(abs(d) <= 1 for d in dp) / n, 3),
               plantas_exactas_de_las_que_lee=round(sum(d == 0 for d in dp) / max(len(a), 1), 3),
               error_plantas={str(int(k)): int(v) for k, v in zip(*np.unique(dp, return_counts=True))} if dp else {},
               ventanas_exactas=round(sum(f["ventanas_leidas"] == f["ventanas"] for f in F) / n, 3),
               ventanas_mas_menos_1=round(sum(abs(f["ventanas_leidas"] - f["ventanas"]) <= 1 for f in F) / n, 3),
               ventanas_error_medio=round(float(np.mean([abs(f["ventanas_leidas"] / max(f["ventanas"], 1) - 1) for f in F])), 3),
               programa="evaluaciones/confirmar_fachadas_r2.py", lista="evaluaciones/contar_confirmacion_r2_lista.json")
    return res, lista, F


if __name__ == "__main__":
    import torch
    torch.set_num_threads(int(os.environ.get("HILOS", "4")))
    pq = [a for a in sys.argv[1:] if not a.startswith("--")]; res, lista, F = medir(pq); print(json.dumps(res, ensure_ascii=False))
    if os.environ.get("DETALLE"): json.dump(F, open(os.environ["DETALLE"], "w"), ensure_ascii=False)
    if "--guardar" in sys.argv:
        json.dump(dict(que="Fachadas de la confirmación de la ronda 2 (evaluaciones/confirmar_fachadas_r2.py)", fachadas=lista), open(LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        S = json.load(open(SALIDA, encoding="utf-8")); S["contar_confirmacion_r2"] = res
        json.dump(S, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
