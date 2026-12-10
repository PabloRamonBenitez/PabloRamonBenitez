"""proceso/algoritmo.py, la parte que no necesita el modelo: de los huecos a las filas, las plantas y el paso, y cuándo dice que no.
(Las pruebas con el modelo están en specs/pruebas/test_A3_algoritmo.py.)"""
import math
from proceso.algoritmo import contar


def _rejilla(plantas, columnas, paso=90.0, ancho=40, alto=48, x0=100, y0=150, inclinacion=0.0, puerta=True):
    H = []
    for f in range(plantas):
        for c in range(columnas):
            cx = x0 + c * 100.0; cy = y0 + f * paso + cx * math.tan(math.radians(inclinacion))
            H.append(dict(clase="ventana", confianza=0.9, caja_px=[cx - ancho / 2, cy - alto / 2, cx + ancho / 2, cy + alto / 2]))
    if puerta:                                                                    # una puerta sola en la planta baja: no es una planta
        cy = y0 + plantas * paso; H.append(dict(clase="ventana", confianza=0.6, caja_px=[400, cy - 30, 460, cy + 30]))
    return H


def test_cuenta_las_plantas_y_el_paso_de_una_rejilla():
    R = contar(_rejilla(6, 8, paso=92.5), m_por_px=0.03)
    assert R["aplica"] and R["plantas"]["n"] == 6 and abs(R["paso"]["px"] - 92.5) < 0.5 and abs(R["paso"]["m"] - 2.775) < 0.02
    assert len(R["forjados_px"]) == 7 and [f["huecos_vistos"] for f in R["filas"]] == [8] * 6


def test_una_planta_sin_huecos_entre_dos_que_si_cuenta_pero_no_como_vista():
    H = [h for h in _rejilla(5, 6, puerta=False) if not (300 < h["caja_px"][1] < 350)]   # la tercera fila, tapada
    R = contar(H, m_por_px=0.03)
    assert R["plantas"]["n"] == 5 and R["plantas"]["min"] == 4


def test_dice_que_no_sin_huecos_con_una_fila_o_con_la_cara_sin_enderezar():
    assert not contar([], 0.03)["aplica"]
    assert "una fila" in contar(_rejilla(1, 8, puerta=False), 0.03)["por_que_no"]
    R = contar(_rejilla(5, 8, inclinacion=8.0, puerta=False), 0.03)
    assert not R["aplica"] and "enderezada" in R["por_que_no"] and R["plantas"] is None


def test_dice_que_no_con_ventanas_diminutas():
    R = contar(_rejilla(6, 10, paso=12, ancho=4, alto=4, puerta=False), 0.25)
    assert not R["aplica"] and "px" in R["por_que_no"]
