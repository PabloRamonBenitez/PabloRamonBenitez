"""Más detalle sobre un alzado ya puesto (proceso/detalles.py): enderezar la vista a metros y leer sus huecos, dentro de la pieza."""
import json, os, sys
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from proceso import detalles as Dt, tres_vistas as tv, cadena


def alzado_dibujado(ruta):
    """Un alzado de líneas inventado: fachada de 20 × 10 m a 20 px/m, con 2 filas de 4 ventanas de 2 × 1,5 m."""
    import cv2
    I = np.full((300, 500, 3), 255, np.uint8); x0, y0 = 50, 250                       # el pie izquierdo de la fachada, en píxeles
    cv2.rectangle(I, (x0, y0 - 200), (x0 + 400, y0), (0, 0, 0), 2)
    for fila in (2.0, 6.0):
        for k in range(4):
            u = 2.0 + k * 4.5; cv2.rectangle(I, (int(x0 + u * 20), int(y0 - (fila + 1.5) * 20)), (int(x0 + (u + 2) * 20), int(y0 - fila * 20)), (0, 0, 0), 2)
    cv2.imwrite(ruta, I)
    return dict(tipo="frontal", fuente="plano_prueba", escala=dict(de=[50, 250], a=[450, 250], metros=20.0), eje=dict(de=[50, 250], a=[450, 250]), ancla=dict(punto=[50, 250], vale=[0, 0]))


def documento(v):
    return dict(vistas={"frontal": v, "planta": dict(tipo="planta", en_metros=True)},
                trazos={"fachada": dict(vista="frontal", puntos=[[50, 250], [450, 250], [450, 50], [50, 50]]), "p": dict(vista="planta", puntos=[[0, 0], [20, 0], [20, 8], [0, 8]])},
                piezas=[dict(id="nave", tablero="nave", modo="interseccion", recortes=["fachada", "p"])])


def test_lee_las_ventanas_de_un_dibujo_en_metros(tmp_path):
    v = alzado_dibujado(str(tmp_path / "alzado.png")); doc = documento(v)
    R = Dt.detallar(doc, "frontal", str(tmp_path / "alzado.png"), pieza="nave")
    assert R["metodo"] == "lineas" and len(R["huecos"]) == 8 and R["plantas"] == 2
    a = sorted(R["huecos"], key=lambda h: (h["desde"][1], h["desde"][0]))[0]
    assert a["desde"] == pytest.approx([2.0, 2.0], abs=0.15) and a["hasta"] == pytest.approx([4.0, 3.5], abs=0.15)


def test_los_escribe_en_las_tres_vistas_y_sube_el_nivel_de_detalle(tmp_path):
    v = alzado_dibujado(str(tmp_path / "alzado.png")); doc = documento(v)
    R = Dt.detallar(doc, "frontal", str(tmp_path / "alzado.png"), pieza="nave")
    assert cadena.nivel_de_detalle(doc, "nave") == 1
    n = Dt.escribir(doc, "frontal", R, restar=True, profundidad=0.2); doc["detalles"]["frontal"]["piezas"] = ["nave"]
    assert n == 8 and sum(1 for p in doc["piezas"] if p.get("modo") == "hueco") == 8 and cadena.nivel_de_detalle(doc, "nave") == 4
    S = tv.construir(doc); assert S["total"].volume() == pytest.approx(20 * 8 * 10 - 8 * 2 * 1.5 * 0.2, rel=0.02)   # cada ventana resta 2 × 1,5 × 0,2
    n2 = Dt.escribir(doc, "frontal", R); assert n2 == 8 and not any(p.get("modo") == "hueco" for p in doc["piezas"])    # se puede rehacer sin restar
