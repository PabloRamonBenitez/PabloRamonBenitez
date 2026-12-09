"""Guarda cómo proyecta HOY cada cámara fija de los edificios (las vistas con «distancia»), para que unir las cámaras en una sola
(specs/A4) no cambie nada. Se ejecuta antes de tocar las cámaras, desde producto/:  python specs/pruebas/datos/hacer_doradas.py
Si un edificio cambia a propósito su tres_vistas.json, se vuelve a ejecutar (la prueba lo pide al ver otra huella)."""
import hashlib, json, os, sys
import numpy as np

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, PRODUCTO)
VISTAS = [("salut", "frontal"), ("salut", "frontal_f02"), ("crematorio", "frontal")]
PUNTOS = [[x, y, z] for x in (-20.0, 0.0, 20.0) for y in (-10.0, 0.0, 10.0) for z in (0.0, 15.0, 40.0)]


def proyectar(doc, vista):
    from proceso import tres_vistas as tv
    P = np.asarray(tv.camara_de_vista(doc, vista), float); X = np.c_[np.array(PUNTOS), np.ones(len(PUNTOS))]
    x = (P @ X.T).T; return (x[:, :2] / x[:, 2:]).round(4).tolist()


if __name__ == "__main__":
    out = []
    for caso, vista in VISTAS:
        ruta = os.path.join(PRODUCTO, "casos", caso, "tres_vistas.json"); doc = json.load(open(ruta, encoding="utf-8"))
        out.append(dict(caso=caso, vista=vista, huella=hashlib.sha1(open(ruta, "rb").read()).hexdigest()[:12], pixeles=proyectar(doc, vista)))
    json.dump(dict(puntos=PUNTOS, vistas=out), open(os.path.join(os.path.dirname(__file__), "camaras_doradas.json"), "w"), indent=1)
    print("guardadas", len(out), "cámaras")
