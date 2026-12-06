"""Aplicar la simetría a la planta con un edificio inventado: dos alas en espejo respecto a la recta y = 0; del ala norte solo se ve un
trozo (lo demás está en sombra). El eje no se le da: tiene que encontrarlo."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.planta_hechos import aplicar


def _el(i, tipo, m, origen="trazado"):
    return dict(id=i, nombre=i, tipo=tipo, cerrado=True, origen=origen, m=m, area_m2=abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(m, m[1:] + m[:1]))) / 2)


def _caso():
    sur = [[-8, -4], [8, -4], [8, -20], [-2, -20], [-8, -14]]                    # forma sin simetría propia: el espejo es único
    trozo_norte = [[-6, 6], [6, 6], [6, 12], [-6, 12]]
    sombra = [[-12, 3], [14, 3], [14, 26], [-12, 26]]
    centro = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
    planta = dict(evidencia="vista", elementos=[_el("s", "cubierta", sur), _el("n", "cubierta", trozo_norte), _el("sombra", "sombra", sombra, "automatico"),
                                                  _el("c", "cubierta", centro), _el("nn", "sin_ver", [[-9, 4], [9, 4], [9, 22], [-9, 22]])])
    sel = dict(hechos=[dict(clave=["relacion", "simetria", ["ala_n", "ala_s"]], estado="cerrado", fuentes=3, fotos=["f1", "f2", "f3"], hecho={})],
               tabla=[dict(parte="ala_s", uso="planta", fotos=["f1", "vista"])])
    return planta, sel, {"s": "ala_s", "n": "ala_n", "nn": "ala_n", "c": "centro"}


def test_encuentra_el_eje_y_dibuja_el_ala_mal_vista():
    planta, sel, partes = _caso(); P = aplicar(planta, sel, partes)
    nuevo = next(e for e in P["elementos"] if e["origen"] == "simetria" and e["tipo"] == "cubierta")
    ys = [y for _, y in nuevo["m"]]; xs = [x for x, _ in nuevo["m"]]
    assert abs(min(ys) - 4) < 1.2 and abs(max(ys) - 20) < 1.2 and abs(min(xs) + 8) < 1.2 and abs(max(xs) - 8) < 1.2
    assert nuevo["ajuste"]["testigos_dentro"] > 0.95 and nuevo["ajuste"]["choque"] < 0.05 and nuevo["fuentes"] == ["f1", "f2", "f3"]
    assert next(e for e in P["elementos"] if e["id"] == "nn")["sustituido_por"] == nuevo["id"]
    assert any(d["estado"] == "coherente" and "centro" in d["texto"] for d in P["deducciones"])
    assert next(e for e in P["elementos"] if e["id"] == "s")["fuentes"] == ["f1", "vista"]


def test_sin_simetria_cerrada_no_inventa_nada():
    planta, sel, partes = _caso(); sel["hechos"][0]["estado"] = "abierto"
    P = aplicar(planta, sel, partes)
    assert not [e for e in P["elementos"] if e["origen"] == "simetria"] and not P["deducciones"]
