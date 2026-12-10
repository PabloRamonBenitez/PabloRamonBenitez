"""El examen del algoritmo no se puede tocar desde el entrenamiento (sin imágenes: solo la lista y los conjuntos)."""
import json, os, sys
import numpy as np

PRODUCTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(PRODUCTO, "entrenamiento")); sys.path.insert(0, os.path.join(PRODUCTO, "evaluaciones"))
import datos_fachadas as D  # noqa: E402
import examen_algoritmo as X  # noqa: E402


def test_los_conjuntos_del_examen_no_se_entrenan():
    L = json.load(open(X.LISTA, encoding="utf-8"))
    for c in {i["conjunto"] for i in L["imagenes"]} - {"cmp_prueba"}:
        assert D.CONJUNTOS[c]["uso"] == "examen", c
    assert all(not D.CONJUNTOS[c]["uso"].startswith("entrenar") for c in ("ecp_hf", "tmbud"))


def test_la_lista_tiene_huella_de_cada_foto_y_etiqueta():
    L = json.load(open(X.LISTA, encoding="utf-8"))
    assert L["n"] == len(L["imagenes"]) >= 400
    assert all(len(i["sha256_foto"]) == 64 and len(i["sha256_etiqueta"]) == 64 for i in L["imagenes"])
    assert len(X.huellas_del_examen()) == L["n"]                     # ninguna foto repetida


def test_filas_y_ventanas_de_la_verdad():
    lb = np.zeros((300, 200), np.uint8)
    for r in range(4):
        for c in range(3): lb[20 + 70 * r: 50 + 70 * r, 20 + 60 * c: 50 + 60 * c] = 2
    V = X.ventanas_verdad(lb)
    assert len(V) == 12 and len(X.filas_verdad(V)) == 4
    assert X.cuadrado_sin_huecos(lb) is None                          # no queda un trozo sin ventanas tan grande
