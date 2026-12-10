"""Inventario en planta con una imagen sintética (no es ningún edificio): anillos concéntricos y dos ejes perpendiculares por su centro."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.inventario_planta import arcos, familias, anillos, rectas, relaciones

MPX = 0.2


def _imagen():
    im = np.full((800, 800), 120, np.uint8)
    for r_m, gris in ((8, 200), (12, 60), (16, 200), (20, 60)):                     # gradas: anillos claros y oscuros alternos
        cv2.circle(im, (400, 400), int(r_m / MPX), gris, 3)
    cv2.line(im, (400, 480), (400, 760), 30, 3); cv2.line(im, (100, 400), (330, 400), 30, 3)    # ejes N–S y E–O, sin tocar el centro
    rng = np.random.default_rng(0); im = np.clip(im + rng.normal(0, 6, im.shape), 0, 255).astype(np.uint8)
    return im


def test_encuentra_la_familia_concentrica_y_sus_anillos():
    im = _imagen(); zona = np.full_like(im, 255)
    F = familias(arcos(im, zona, MPX), MPX)
    f = F[0]; assert np.linalg.norm(np.array(f["centro"]) - 400) * MPX < 1.0
    radios = [a["radio"] * MPX for a in anillos(im, zona, f["centro"], MPX)]
    for r in (8, 12, 16, 20): assert any(abs(x - r) < 0.8 for x in radios), (r, radios)


def test_ejes_perpendiculares_por_el_centro():
    im = _imagen(); zona = np.full_like(im, 255)
    F = familias(arcos(im, zona, MPX), MPX); R = rectas(im, zona, MPX); REL = relaciones(R, F, MPX)
    ejes = {r["recta"] for r in REL if r["tipo"] == "eje_por_centro" and r["familia"] == 0}
    largos = [i for i in ejes if R[i]["largo"] * MPX > 20]
    dirs = sorted(round(R[i]["direccion"]) % 180 for i in largos)
    assert any(abs(d - 90) <= 2 for d in dirs) and any(d <= 2 or d >= 178 for d in dirs), dirs
    assert any(r["tipo"] == "perpendiculares" for r in REL)
