"""Tres vistas → volumen (proceso/tres_vistas.py), con formas inventadas de las que se sabe el volumen."""
import json, math, os, sys
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from proceso import tres_vistas as tv

M = {"en_metros": True}


def circulo(r, n=96): t = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.c_[r * np.cos(t), r * np.sin(t)].tolist()


def doc(trazos, piezas, **mas):
    return dict(nombre="prueba", vistas={"planta": dict(M), "frontal": dict(M), "lateral": dict(M)}, trazos=trazos, piezas=piezas, **mas)


RECT = {"p": dict(vista="planta", puntos=[[0, 0], [4, 0], [4, 3], [0, 3]]), "f": dict(vista="frontal", puntos=[[0, 0], [4, 0], [4, 2], [0, 2]]), "l": dict(vista="lateral", puntos=[[0, 0], [3, 0], [3, 2], [0, 2]])}


def test_de_la_imagen_a_metros_con_escala_eje_y_ancla():
    # una planta girada: el frente va de (100, 200) a (100, 100) en la imagen (hacia arriba) y mide 20 m; dentro queda a la izquierda de la imagen
    v = dict(tipo="planta", escala=dict(de=[100, 200], a=[100, 100], metros=20.0), eje=dict(de=[100, 200], a=[100, 100]), ancla=dict(punto=[100, 150], vale=[0, 0]))
    U = tv.a_metros(v, [[100, 200], [100, 100], [50, 150]], "planta")
    assert np.allclose(U, [[-10, 0], [10, 0], [0, 10]]); assert np.allclose(tv.a_pixeles(v, U, "planta"), [[100, 200], [100, 100], [50, 150]])
    # un alzado visto desde el otro lado (el eje va hacia la izquierda de la imagen): la altura sigue siendo hacia arriba
    a = dict(tipo="lateral", escala=dict(de=[300, 400], a=[100, 400], metros=10.0), eje=dict(de=[300, 400], a=[100, 400]))
    assert np.allclose(tv.a_metros(a, [[100, 400], [300, 300]], "lateral"), [[10, 0], [0, 5]])


def test_interseccion_de_una_caja_y_de_un_cilindro():
    S = tv.construir(doc(RECT, [dict(id="caja", modo="interseccion", recortes=["p", "f", "l"])])); assert S["total"].volume() == pytest.approx(24, rel=1e-6)
    T = {"c": dict(vista="planta", puntos=circulo(2)), "f": dict(vista="frontal", puntos=[[-2, 0], [2, 0], [2, 5], [-2, 5]]), "l": dict(vista="lateral", puntos=[[-2, 0], [2, 0], [2, 5], [-2, 5]])}
    S = tv.construir(doc(T, [dict(id="cil", modo="interseccion", recortes=["c", "f", "l"])])); assert S["total"].volume() == pytest.approx(math.pi * 4 * 5, rel=2e-3)
    m = tv.medidas(doc(T, [dict(id="cil", modo="interseccion", recortes=["c", "f", "l"])]), S)["total"]; assert (m["ancho"], m["fondo"], m["alto"]) == (4.0, 4.0, 5.0)


def test_barrido_por_los_tres_ejes():
    # un cono: la planta da la forma (círculo) y los dos alzados (triángulos) dicen cuánto mide a cada altura
    T = {"c": dict(vista="planta", puntos=circulo(2)), "tf": dict(vista="frontal", puntos=[[-2, 0], [2, 0], [0, 6]]), "tl": dict(vista="lateral", puntos=[[-2, 0], [2, 0], [0, 6]])}
    S = tv.construir(doc(T, [dict(id="cono", modo="barrido", eje="alto", seccion="c", guias=["tf", "tl"])])); assert S["total"].volume() == pytest.approx(math.pi * 4 * 6 / 3, rel=3e-3)
    # una bóveda que se ensancha hacia el fondo: el frontal da la forma (medio círculo), la planta el ancho (de 4 a 8) y el lateral la altura (3)
    arco = [[1, 0]] + [[math.cos(a), math.sin(a)] for a in np.linspace(0, math.pi, 49)[1:-1]] + [[-1, 0]]
    T = {"a": dict(vista="frontal", puntos=arco), "p": dict(vista="planta", puntos=[[-2, 0], [2, 0], [4, 10], [-4, 10]]), "l": dict(vista="lateral", puntos=[[0, 0], [10, 0], [10, 3], [0, 3]]),
         "corte": dict(vista="lateral", puntos=[[0, 0], [10, 0], [0, 3]])}
    pz = dict(id="boveda", modo="barrido", eje="fondo", seccion="a", guias=["p", "l"]); S = tv.construir(doc(T, [pz]))
    assert S["total"].volume() == pytest.approx(math.pi / 4 * 3 * 60, rel=3e-3)             # (área de la forma en su caja) × ∫ ancho × alto
    a, b = tv.extension(S["total"], "X", {"Y": 5.0, "Z": 0.02}); assert b - a == pytest.approx(6.0, abs=0.05)
    cortada = tv.construir(doc(T, [dict(pz, recortes=["corte"])]))["total"]; assert 0.3 < cortada.volume() / S["total"].volume() < 0.6
    assert tv.extension(cortada, "Z", {"X": 0.0, "Y": 5.0})[1] == pytest.approx(1.5, abs=0.03)                 # el corte inclinado deja 1,5 m a mitad de fondo
    # a lo ancho: el lateral da la forma (triángulo), la planta el fondo y el frontal la altura; con guías rectas es un prisma
    T = {"t": dict(vista="lateral", puntos=[[0, 0], [4, 0], [2, 3]]), "p": dict(vista="planta", puntos=[[0, 0], [5, 0], [5, 4], [0, 4]]), "f": dict(vista="frontal", puntos=[[0, 0], [5, 0], [5, 3], [0, 3]])}
    S = tv.construir(doc(T, [dict(id="prisma", modo="barrido", eje="ancho", seccion="t", guias=["p", "f"])])); assert S["total"].volume() == pytest.approx(0.5 * 4 * 3 * 5, rel=1e-3)


def test_la_seccion_puede_cambiar_de_forma_por_el_camino():
    T = {"c": dict(vista="planta", puntos=circulo(1)), "q": dict(vista="planta", puntos=[[-1, -1], [1, -1], [1, 1], [-1, 1]]), "f": dict(vista="frontal", puntos=[[-1, 0], [1, 0], [1, 4], [-1, 4]]), "l": dict(vista="lateral", puntos=[[-1, 0], [1, 0], [1, 4], [-1, 4]])}
    S = tv.construir(doc(T, [dict(id="torre", modo="barrido", eje="alto", seccion=[{"en": 0.0, "trazo": "c"}, {"en": 4.0, "trazo": "q"}], guias=["f", "l"])]))["total"]
    assert math.pi * 4 < S.volume() < 16                                                   # más que el cilindro, menos que la caja
    abajo = tv.extension(S, "X", {"Y": 0.69, "Z": 0.1}); arriba = tv.extension(S, "X", {"Y": 0.69, "Z": 3.9})
    assert abajo[1] - abajo[0] < 1.6 and arriba[1] - arriba[0] > 1.9                       # abajo es redonda; arriba, cuadrada


def test_trazo_simetrico_y_escala_compartida():
    # medio arco señalado en una foto de 0,05 m por píxel, con el eje en x = 500 y el suelo en y = 800
    v = dict(tipo="frontal", escala=dict(de=[400, 800], a=[600, 800], metros=10.0), eje=dict(de=[500, 800], a=[600, 800]), ancla=dict(punto=[500, 800], vale=[0, 0]))
    d = dict(vistas={"frontal": v}, trazos={"medio": dict(vista="frontal", simetrico=True, puntos=[[600, 800], [600, 700], [500, 600]])})
    U, tipo = tv.trazo(d, "medio"); assert tipo == "frontal"
    assert np.allclose(U, [[5, 0], [5, 5], [0, 10], [0, 10], [-5, 5], [-5, 0]])
    d["vistas"]["lateral"] = dict(M); d["trazos"]["mal"] = dict(vista="lateral", simetrico=True, puntos=[[0, 0], [1, 1]])
    with pytest.raises(ValueError, match="simétrico"): tv.trazo(d, "mal")


def test_errores_que_se_entienden():
    with pytest.raises(ValueError, match="no existe el trazo"): tv.construir(doc(RECT, [dict(id="x", modo="interseccion", recortes=["p", "nada"])]))
    with pytest.raises(ValueError, match="dos vistas distintas"): tv.construir(doc(RECT, [dict(id="x", modo="interseccion", recortes=["p"])]))
    with pytest.raises(ValueError, match="la sección tiene que ser un trazo de frontal"): tv.construir(doc(RECT, [dict(id="x", modo="barrido", eje="fondo", seccion="p", guias=["p", "l"])]))
    lejos = dict(RECT, l=dict(vista="lateral", puntos=[[10, 0], [13, 0], [13, 2], [10, 2]]))
    with pytest.raises(ValueError, match="ningún volumen en común"): tv.construir(doc(lejos, [dict(id="x", modo="interseccion", recortes=["p", "f", "l"])]))


def test_silueta_como_alzado_y_en_perspectiva():
    S = tv.construir(doc(RECT, [dict(id="caja", modo="interseccion", recortes=["p", "f", "l"])]))["total"]
    area = lambda P: 0.5 * abs(float((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum()))
    assert sum(area(c) for c in tv.silueta(S, "frontal")) == pytest.approx(8.0, rel=1e-6); assert sum(area(c) for c in tv.silueta(S, "lateral")) == pytest.approx(6.0, rel=1e-6)
    # foto hecha desde 10 m, apuntando al centro de la cara de delante: lo de detrás queda tapado por esa cara
    assert sum(area(c) for c in tv.silueta(S, "frontal", dict(distancia=10.0, ojo=[2.0, 1.0]))) == pytest.approx(8.0, rel=1e-3)
    # desde un lado se ve además el costado, encogido: la silueta crece, pero menos que si fuera un alzado
    de_lado = sum(area(c) for c in tv.silueta(S, "frontal", dict(distancia=10.0, ojo=[-6.0, 1.0]))); assert 8.0 < de_lado < 8.0 + 3 * 2


def test_lamina_medidas_comprobaciones_y_lectura_para_el_tablero(tmp_path):
    arco = [[1, 0]] + [[math.cos(a), math.sin(a)] for a in np.linspace(0, math.pi, 25)[1:-1]] + [[-1, 0]]
    T = {"a": dict(vista="frontal", puntos=arco), "p": dict(vista="planta", puntos=[[-2, 0], [2, 0], [4, 10], [-4, 10]]), "l": dict(vista="lateral", puntos=[[0, 0], [10, 0], [10, 3], [0, 3]])}
    d = doc(T, [dict(id="boveda", nombre="Bóveda", modo="barrido", eje="fondo", seccion="a", guias=["p", "l"])], lineas=["a"], cotas=[dict(trazo="a", que="ancho"), dict(vista="planta", de=[0, 0], a=[0, 10])],
            comprobaciones=[dict(nombre="ancho al fondo", eje="X", en={"Y": 9.9, "Z": 0.02}, otra=8.0, de="otra fuente")],
            al_tablero=[dict(pieza="nave", variable="H", eje="Z", en={"X": 0.0, "Y": 5.0}, margen=0.2, apoyada_en=["google_earth"])])
    d["vistas"]["frontal"]["fuente"] = "foto_frente"; d["vistas"]["lateral"]["fuente"] = "foto_lado"; d["vistas"]["planta"]["tipo"] = "planta"
    json.dump(d, open(tmp_path / "tres_vistas.json", "w"))
    doc2, S, Md = tv.hacer(str(tmp_path / "tres_vistas.json"), str(tmp_path / "salida"))
    for f in ("lamina.png", "boveda.stl", "total.stl", "medidas.json"): assert os.path.getsize(tmp_path / "salida" / f) > 500
    c = Md["comprobaciones"][0]; assert c["aqui"] == pytest.approx(7.96, abs=0.1) and abs(c["diferencia"]) < 0.15
    L = tv.leer_proyecto(str(tmp_path)); assert len(L) == 1
    m = L[0]; assert (m["pieza"], m["variable"]) == ("nave", "H") and m["valor"] == pytest.approx(3.0, abs=0.02) and (m["min"], m["max"]) == (pytest.approx(2.8, abs=0.02), pytest.approx(3.2, abs=0.02))
    assert m["mecanismo"] == "tres_vistas@foto_frente+foto_lado" and m["apoyada_en"] == ["google_earth"]
    assert json.load(open(tmp_path / "tres_vistas_lecturas.json"))["medidas"][0]["id"] == "tres_vistas:nave.H"
    assert tv.leer_proyecto(str(tmp_path / "salida")) == []                                # una carpeta sin tres vistas no escribe nada
    assert not os.path.exists(tmp_path / "salida" / "tres_vistas_lecturas.json")
