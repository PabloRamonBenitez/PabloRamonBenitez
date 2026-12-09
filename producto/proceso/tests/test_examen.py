"""El examen: un volumen girado y movido respecto de la respuesta se alinea solo; si es igual, aprueba; si le falta un cuerpo, suspende
y dice a qué altura y dónde."""
import numpy as np
import manifold3d as m3
from proceso import examen as ex


def _edificio(radio=8.0, alto_torre=40.0, con_cuerpo_bajo=True):
    torre = m3.Manifold.cylinder(alto_torre, radio, radio, 96)
    if con_cuerpo_bajo: torre = torre + m3.Manifold.cube([16.0, 40.0, 6.0]).translate([-8.0, 4.0, 0.0])
    return ex._malla(torre)


def test_igual_pero_girado_aprueba_y_si_falta_un_cuerpo_dice_donde():
    VB, FB = _edificio()
    VA, FA = _edificio(); VA = ex.mover(VA, 33.0, np.array([12.0, -7.0, 0.0]))            # el método no sabe dónde está el norte
    R, _ = ex.examinar(VA, FA, VB, FB)
    assert R["aprobado"] and R["solape"] > 0.95, R["solape"]
    VA, FA = _edificio(con_cuerpo_bajo=False); VA = ex.mover(VA, -50.0, np.array([3.0, 9.0, 0.0]))
    R, _ = ex.examinar(VA, FA, VB, FB)
    assert not R["aprobado"]
    assert any(f["a"] <= 7.0 and f["que"].startswith("al método le falta") for f in R["tramos_que_fallan"]), R["tramos_que_fallan"]
    assert R["falta"] and R["falta"][0]["a_z"] <= 6.5 and R["falta"][0]["volumen"] > 1000


def test_el_historial_dice_parar_si_en_tres_intentos_no_mejora(tmp_path):
    R = dict(solape=0.70, distancia_media=1.0, alto_metodo=50.0, aprobado=False)
    for s, esperado in ((0.70, False), (0.78, False), (0.76, False), (0.77, False), (0.75, True)):
        R["solape"] = s; _, parar = ex.apuntar(str(tmp_path), R)
        assert parar == esperado, (s, parar)
