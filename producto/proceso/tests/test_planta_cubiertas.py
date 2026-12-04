"""Planta de cubiertas con una vista inventada: una cubierta muy clara, su sombra muy oscura y un contorno trazado."""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import Expediente, guardar
from proceso.planta_cubiertas import construir, _area

MPX = 0.2


def test_saca_sola_la_cubierta_clara_y_su_sombra_y_respeta_lo_trazado(tmp_path):
    im = np.full((600, 600, 3), 120, np.uint8)
    cv2.rectangle(im, (250, 250), (350, 330), (245, 245, 245), -1)          # cubierta clara de 20 × 16 m
    cv2.rectangle(im, (200, 200), (250, 330), (8, 8, 8), -1)                # su sombra, 10 × 26 m
    im = np.clip(im.astype(float) + np.random.default_rng(0).normal(0, 4, im.shape), 0, 255).astype(np.uint8)
    ruta = str(tmp_path / "vista.png"); cv2.imwrite(ruta, im); caso = str(tmp_path / "caso")
    guardar(Expediente(carpeta=caso, edificio=dict(id="x", nombre="Inventado"),
                       evidencias=[dict(id="vista", tipo="satelite", fuente="inventada", fecha=None, en_bruto=dict(m_px=MPX, origen_modelo_px=[300, 300]))]), caso)
    T = [dict(id="patio", nombre="Patio", tipo="cubierta", cerrado=True, px=[[400, 400], [450, 400], [450, 450], [400, 450]])]
    P = construir(caso, "vista", ruta, T, zona_m=[-40, -40, 40, 40]); E = {e["id"]: e for e in P["elementos"]}
    clara = next(e for e in P["elementos"] if e["tipo"] == "cubierta" and e["origen"] == "automatico")
    assert abs(clara["area_m2"] - 320) < 25                                  # 20 × 16 m
    sombra = next(e for e in P["elementos"] if e["tipo"] == "sombra"); assert abs(sombra["area_m2"] - 260) < 25
    assert E["patio"]["origen"] == "trazado" and abs(E["patio"]["area_m2"] - 100) < 0.5 and E["patio"]["m"][0] == [20.0, -20.0]
