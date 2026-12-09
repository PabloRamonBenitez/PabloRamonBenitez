"""Leer una foto como un alzado (proceso/alzado.py), con fotos fabricadas desde cámaras conocidas: el arco del frente de una sala, sobre
un plano vertical, visto casi de frente; la escala la da su ancho en planta. Sale su alto dentro del margen; si la foto está muy girada,
no se lee. Y de un alzado lateral sale cuánto baja la pieza hacia atrás."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.alzado import medir_alzado, leer_proyecto

W, H = 1024, 682


# una cámara de verdad para fabricar fotos (la que tenía la cámara por círculos del suelo, ya retirada)
def camara(par, W, H):
    """Cámara a partir de (f, x, y, z, guiñada, cabeceo, alabeo): posición en metros y ángulos en grados. Devuelve P = K [R | −R c]."""
    f, x, y, z, gui, cab, ala = par; g, c_, a = (math.radians(t) for t in (gui, cab, ala))
    # mirando a lo largo de la guiñada (0 = hacia +y, el norte), inclinada «cabeceo» hacia abajo, girada «alabeo» sobre su eje
    adelante = np.array([math.sin(g) * math.cos(c_), math.cos(g) * math.cos(c_), -math.sin(c_)])
    derecha = np.array([math.cos(g), -math.sin(g), 0.0]); arriba = np.cross(derecha, adelante)
    derecha, arriba = derecha * math.cos(a) + arriba * math.sin(a), -derecha * math.sin(a) + arriba * math.cos(a)
    R = np.vstack([derecha, -arriba, adelante]); K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    return K @ np.c_[R, -R @ np.array([x, y, z])]


def proyectar(P, X):
    X = np.c_[np.asarray(X, float), np.ones(len(X))]; u = (P @ X.T).T; return u[:, :2] / u[:, 2:3], u[:, 2]



def _foto(par, X):
    u, prof = proyectar(camara(par, W, H), np.asarray(X, float)); assert (prof > 0).all(); return u


def _arco(a=10.55, b=18.5, y=0.0):
    """El arco del frente, en el plano vertical y = y (mirando hacia +y): sus dos pies, su cima y dos verticales de la fachada."""
    return [[-a, y, 0], [a, y, 0]], [0, y, b], [[[-4, y, 0], [-4, y, 8]], [[4, y, 0], [4, y, 8]]]


def test_un_arco_casi_de_frente_da_su_alto_con_la_escala_de_su_ancho():
    rng = np.random.default_rng(0)
    for par in ((1000.0, 0.5, -45.0, 1.6, 1.0, -6.0, 0.5), (1400.0, -1.0, -60.0, 1.7, -2.0, -8.0, -1.0)):      # dos cámaras casi de frente, mirando un poco hacia arriba
        pies, cima, vert = _arco(); b = _foto(par, pies) + rng.normal(0, 1, (2, 2)); c = _foto(par, [cima])[0] + rng.normal(0, 1, 2)
        V = [np.r_[_foto(par, [v[0]])[0], _foto(par, [v[1]])[0]] for v in vert]
        R = medir_alzado(b, {"H": c}, (20.6, 21.6), (W, H), verticales=V, simetrico="H")
        assert R["aceptado"], R
        lo, hi, v = R["puntos"]["H"]["alto"]; assert lo <= 18.5 <= hi and hi - lo < 2.5, R["puntos"]


def test_si_la_foto_esta_muy_girada_no_se_lee_como_alzado():
    par = (1000.0, 18.0, -30.0, 1.6, -31.0, -5.0, 0.0)                  # desde un lado: de lejos el arco sigue casi simétrico, pero sus horizontales convergen
    pies, cima, _ = _arco(); hz = [np.r_[_foto(par, [[-8, 0, z]])[0], _foto(par, [[8, 0, z]])[0]] for z in (0.0, 8.0)]
    R = medir_alzado(_foto(par, pies), {"H": _foto(par, [cima])[0]}, (20.6, 21.6), (W, H), simetrico="H", horizontales=hz)
    assert not R["aceptado"] and "girada" in R["motivo"] and "horizontales" in R["motivo"]
    par = (1000.0, 2.0, -45.0, 1.6, -3.0, -5.0, 0.0)                    # casi de frente: se lee, y el giro pequeño entra en el margen
    hz = [np.r_[_foto(par, [[-8, 0, z]])[0], _foto(par, [[8, 0, z]])[0]] for z in (0.0, 8.0)]
    R = medir_alzado(_foto(par, pies), {"H": _foto(par, [cima])[0]}, (20.6, 21.6), (W, H), simetrico="H", horizontales=hz)
    assert R["aceptado"] and R["giro_grados"] < 12 and R["puntos"]["H"]["alto"][0] <= 18.5 <= R["puntos"]["H"]["alto"][1]


def test_el_alzado_lateral_da_cuanto_baja_hacia_atras_y_entra_al_tablero(tmp_path):
    """Una sala de 21,2 m de largo vista de lado (el plano vertical que pasa por su eje): alto del frente 18,5 m, del fondo 14,8 m
    (razón 0,8). La escala es su largo, que ya sabe el tablero."""
    par = (1100.0, -60.0, 10.0, 1.6, 90.0, -7.0, 0.3)                  # a la izquierda, mirando hacia +x
    P = lambda X: _foto(par, X)
    base = P([[0, 0, 0], [0, 21.2, 0]]); delante, detras = P([[0, 0, 18.5]])[0], P([[0, 21.2, 14.8]])[0]
    E = dict(variables=[dict(pieza="sala", variable="largo", estado="acotada", min=20.7, max=21.7, mecanismos=["google_earth"])])
    json.dump(E, open(tmp_path / "tablero_estado.json", "w"))
    json.dump(dict(lecturas=[dict(foto="lado.jpg", pieza="otra|sala", vista="costado", tamano=[W, H], escala=dict(variable="largo"), base=base.tolist(),
                                  puntos=[dict(variable="H", punto=delante.tolist()), dict(variable="H_trasera", punto=detras.tolist())], error_al_senalar_px=1.5)]),
              open(tmp_path / "alzados.json", "w"))
    L, M = leer_proyecto(str(tmp_path))
    assert L[0]["aceptado"] and L[0]["pieza"] == "sala"                  # de las dos posibles, la que tiene la escala en el tablero
    k = next(m for m in M if m["variable"] == "razon_trasera"); h = next(m for m in M if m["variable"] == "H")
    assert k["min"] <= 0.8 <= k["max"] and k["max"] - k["min"] < 0.08 and h["min"] <= 18.5 <= h["max"]
    assert k["mecanismo"] == "alzado@lado" and k["apoyada_en"] == ["google_earth"]
    assert os.path.exists(tmp_path / "alzados_lecturas.json")
