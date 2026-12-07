"""La calidad del algoritmo entrenado, medida con el modelo registrado y guardada en evaluaciones/algoritmo.json (specs/A3, punto 6).

Mide tres cosas, por separado:
  1. CMP prueba: las 60 fotos de prueba del reparto fijo (entrenamiento/comun.py), con el mismo protocolo con el que se entrenó
     (entrada a 384 × 384): coincidencia media (mIoU) y la de ventana. Hace falta la base CMP en disco (--cmp CARPETA, con base/ y
     extended/; se baja gratis de https://cmp.felk.cvut.cz/~tylecr1/facade/). Sin ella, se deja la última medida y se dice de cuándo es.
  2. Rejillas dibujadas: las cinco de las pruebas del spec (specs/pruebas/escena_fachada.py) y otras al azar dentro del mismo rango,
     que nadie ha mirado al escribir el programa: plantas exactas, error máximo del paso y huecos vistos; y los dos casos fuera de
     rango (muro sin huecos, ventanas diminutas), que tienen que dar «no aplica».
  3. La prueba ciega de las fotos de un edificio real: acierto (de las que lee, cuántas aciertan) y cobertura (cuántas lee) por
     separado. Necesita las fotos y su verdad (--ciega ARCHIVO.json: [{"foto", "m_por_px", "plantas"}], fotos al lado). Las fotos no
     están en el repositorio; sin ellas se guarda la última medida, que es del programa anterior.
Uso (desde producto/): python evaluaciones/evaluar_algoritmo.py [--cmp CARPETA] [--ciega ARCHIVO.json] [--azar N]"""
import argparse, datetime, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); PRODUCTO = os.path.join(AQUI, "..")
sys.path.insert(0, PRODUCTO); sys.path.insert(0, os.path.join(PRODUCTO, "specs", "pruebas"))
SALIDA = os.path.join(AQUI, "algoritmo.json")


def cmp_prueba(carpeta):
    import torch
    os.environ["CMP_DIR"] = carpeta; sys.path.insert(0, os.path.join(PRODUCTO, "entrenamiento"))
    import comun
    from PIL import Image
    from proceso.algoritmo import modelo
    m, _ = modelo(); cm = np.zeros((comun.NC, comun.NC), np.int64); prueba = comun.split()["test"]
    if len(prueba) != 60: raise RuntimeError(f"en {carpeta} no está la base CMP completa ({len(comun.lista())} fotos)")
    for f in prueba:
        im, lb = comun.carga(f, comun.S)
        with torch.no_grad(): lg = m(pixel_values=torch.from_numpy(comun.norm(im))[None]).logits
        p = torch.nn.functional.interpolate(lg, size=(comun.S, comun.S), mode="bilinear", align_corners=False).argmax(1)[0].numpy()
        cm += comun.confusion(p, lb)
    mi, iou, acc = comun.miou(cm)
    return dict(cmp_miou=round(mi, 4), cmp_ventana=round(float(iou[comun.CLASES.index("ventana")]), 4), cmp_exactitud=round(acc, 4),
                cmp_por_clase={c: round(float(v), 4) for c, v in zip(comun.CLASES, iou)}, cmp_fotos=len(prueba))


def rejillas(n_azar=10, semilla=1):
    from escena_fachada import REJILLAS, fachada
    from proceso.algoritmo import leer_fachada
    rng = np.random.default_rng(semilla); casos = [("spec", r) for r in REJILLAS]
    for _ in range(n_azar):                                                       # otras dentro del mismo rango: ventana de 10 a 24 px a la entrada
        paso = int(rng.integers(70, 141)); alto = int(paso * rng.uniform(0.42, 0.6)); ancho = int(alto * rng.uniform(0.7, 1.25))
        plantas = int(rng.integers(3, 10)); columnas = int(rng.integers(4, 12)); H = plantas * paso + 60 + paso // 2 + 60 + 120
        W = max(600, int(columnas * ancho * rng.uniform(1.8, 2.6)) + 160)
        casos.append(("azar", dict(plantas=plantas, columnas=columnas, paso=paso, ancho=ancho, alto=alto, W=W, H=H, semilla=int(rng.integers(1000)))))
    filas = []
    for de, r in casos:
        img, V = fachada(**r); R = leer_fachada(img, 3.0 / V["paso_px"])
        filas.append(dict(de=de, rejilla=r, aplica=R["aplica"], plantas=R["plantas"]["n"] if R["aplica"] else None, verdad=V["plantas"],
                          paso_px=R["paso"]["px"] if R["aplica"] else None, paso_verdad=V["paso_px"],
                          error_paso=abs(R["paso"]["px"] / V["paso_px"] - 1) if R["aplica"] else None, huecos=len(R["huecos"]), huecos_verdad=V["huecos"]))
    fuera = []
    for nombre, (img, V), m in (("sin_huecos", fachada(sin_huecos=True), 3.0 / 90),
                                ("ventanas_diminutas", fachada(plantas=6, columnas=30, paso=12, ancho=4, alto=5, W=1000, H=400), 3.0 / 12)):
        R = leer_fachada(img, m); fuera.append(dict(caso=nombre, aplica=R["aplica"], por_que_no=R["por_que_no"], plantas=R["plantas"]))
    ok = [f for f in filas if f["aplica"]]
    resumen = lambda F: dict(n=len(F), plantas_exactas=round(sum(f["plantas"] == f["verdad"] for f in F) / len(F), 3) if F else 0.0,
                             paso_error_max=round(max((f["error_paso"] if f["error_paso"] is not None else 1.0) for f in F), 4) if F else 1.0,
                             huecos=round(min(min(f["huecos"], f["huecos_verdad"]) / f["huecos_verdad"] for f in F), 3) if F else 0.0)
    spec = [f for f in filas if f["de"] == "spec"]; azar = [f for f in filas if f["de"] == "azar"]
    return dict(resumen(spec), aplica=round(len([f for f in spec if f["aplica"]]) / len(spec), 3), al_azar=resumen(azar),
                fuera_de_rango_dice_no=all(not f["aplica"] and f["por_que_no"] and f["plantas"] is None for f in fuera), fuera_de_rango=fuera, detalle=filas), ok


def ciega(ruta):
    from proceso.algoritmo import leer_fachada
    L = json.load(open(ruta, encoding="utf-8")); base = os.path.dirname(os.path.abspath(ruta)); leidas = aciertos = 0; detalle = []
    for x in L:
        R = leer_fachada(os.path.join(base, x["foto"]), x["m_por_px"])
        if R["aplica"]: leidas += 1; aciertos += int(R["plantas"]["n"] == x["plantas"])
        detalle.append(dict(foto=x["foto"], aplica=R["aplica"], plantas=R["plantas"]["n"] if R["aplica"] else None, verdad=x["plantas"]))
    return dict(fotos=len(L), leidas=leidas, aciertos=aciertos, acierto=round(aciertos / leidas, 3) if leidas else None,
                cobertura=round(leidas / len(L), 3) if L else None, medido_con="proceso/algoritmo.py", detalle=detalle)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cmp"); ap.add_argument("--ciega"); ap.add_argument("--azar", type=int, default=10); a = ap.parse_args()
    from proceso.algoritmo import modelo, registro
    _, sha = modelo(); antes = json.load(open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
    E = dict(modelo=registro()["nombre"], modelo_sha256=sha, fecha=datetime.date.today().isoformat())
    if a.cmp: E.update(cmp_prueba(a.cmp), cmp_medido=E["fecha"])
    elif antes.get("modelo_sha256") == sha and "cmp_miou" in antes:
        E.update({k: v for k, v in antes.items() if k.startswith("cmp_")})
    E["rejillas"], _ = rejillas(a.azar)
    if a.ciega: E["salut_ciega"] = dict(ciega(a.ciega), medido=E["fecha"])
    elif antes.get("salut_ciega"): E["salut_ciega"] = antes["salut_ciega"]
    else: E["salut_ciega"] = dict(acierto=None, cobertura=None, medido=None, nota="sin medir con este programa: hacen falta las fotos (Drive) y su verdad (--ciega)")
    json.dump(E, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = E["rejillas"]
    print(f"CMP: {E.get('cmp_miou')} (ventana {E.get('cmp_ventana')}); rejillas del spec: plantas exactas {r['plantas_exactas']}, paso ±{r['paso_error_max']:.2%}, "
          f"huecos {r['huecos']:.0%}; al azar ({r['al_azar']['n']}): {r['al_azar']['plantas_exactas']}, ±{r['al_azar']['paso_error_max']:.2%}, {r['al_azar']['huecos']:.0%}; "
          f"fuera de rango dice no: {r['fuera_de_rango_dice_no']}")
