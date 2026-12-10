"""Tres vistas → volumen (proceso/tres_vistas.py), con formas inventadas de las que se sabe el volumen."""
import json, math, os, sys
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from proceso import tres_vistas as tv

M = {"en_metros": True}


def circulo(r, n=96): t = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.c_[r * np.cos(t), r * np.sin(t)].tolist()


def foto_de(X, ojo, mira, f, tam):
    """Dónde cae cada punto (x, y, z; z hacia arriba) en una foto hecha desde `ojo` apuntando a `mira`, con focal f en píxeles."""
    z = np.subtract(mira, ojo); z = z / np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x)
    C = (np.asarray(X, float) - ojo) @ np.c_[x, y, z]; return np.c_[f * C[:, 0] / C[:, 2] + tam[0] / 2, f * C[:, 1] / C[:, 2] + tam[1] / 2]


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


def test_abatimiento_de_una_fachada_en_perspectiva():
    # una fachada de 10 × 6 m fotografiada en perspectiva (cámara centrada, sin recortar); con su ancho se saca el alto y cualquier punto
    px = lambda P: foto_de(np.array(P, float), [-6.0, -18.0, 1.6], [5.0, 0.0, 3.0], 900.0, (1200, 800))
    E = px([[0, 0, 0], [10, 0, 0], [10, 0, 6], [0, 0, 6]]).tolist(); hueco = px([[4, 0, 0], [6, 0, 0], [6, 0, 2.5], [4, 0, 2.5]]).tolist()
    v = dict(tipo="frontal", tamano=[1200, 800], plano=dict(esquinas=E, ancho=10.0))
    M, H, de = tv.abatimiento(v); assert H == pytest.approx(6.0, abs=0.05) and de == "sacado de la perspectiva"
    assert np.allclose(tv.a_metros(v, hueco), [[4, 0], [6, 0], [6, 2.5], [4, 2.5]], atol=0.05)
    assert np.allclose(tv.a_pixeles(v, [[4, 0], [6, 2.5]]), [hueco[0], hueco[2]], atol=0.5)


def test_extrusion_hueco_y_copia_en_otro_marco():
    # una planta de 4 × 3 extruida 5 m, con un hueco de puerta en la fachada; y otra igual, girada un cuarto de vuelta, al lado
    planta = dict(tipo="planta", escala=dict(de=[0, 0], a=[10, 0], metros=1.0), eje=dict(de=[0, 0], a=[10, 0]), ancla=dict(punto=[0, 0], vale=[0, 0]))
    otra = dict(tipo="planta", escala=dict(de=[0, 0], a=[10, 0], metros=1.0), eje=dict(de=[200, 0], a=[200, 10]), ancla=dict(punto=[200, 0], vale=[0, 0]))
    d = dict(vistas={"planta": planta, "otra": otra, "frontal": dict(M)},
             trazos={"p": dict(vista="planta", puntos=[[0, 0], [40, 0], [40, -30], [0, -30]]), "puerta": dict(vista="frontal", puntos=[[1.5, 0], [2.5, 0], [2.5, 2.2], [1.5, 2.2]])},
             piezas=[dict(id="a", modo="extrusion", trazo="p", desde=0, hasta=5), dict(id="puerta", modo="hueco", trazo="puerta", desde=-0.1, hasta=0.4, marco="planta"),
                     dict(id="b", copia_de="a", marco="otra")])
    S = tv.construir(d); assert set(S["piezas"]) == {"a", "b"} and set(S["huecos"]) == {"puerta"}
    assert S["piezas"]["a"].volume() == pytest.approx(60 - 1 * 2.2 * 0.4, rel=1e-6)
    # en la imagen de arriba, hacia dentro es hacia arriba (y de la imagen hacia abajo es hacia fuera); la otra va 20 m más allá y girada
    lo, hi = tv._caja(S["piezas"]["b"]); assert np.allclose(lo, [20, -4, 0], atol=1e-6) and np.allclose(hi, [23, 0, 5], atol=1e-6)
    assert S["total"].volume() == pytest.approx(60 - 2.2 * 0.4 + 60, rel=1e-6)


def test_ordenes_simples(tmp_path):
    # foto → alzado: una vista sola dibujada en metros; alzado + medida → volumen; contorno propuesto sobre una foto inventada
    import cv2
    d = doc(RECT, [dict(id="caja", modo="interseccion", recortes=["p", "f", "l"])])
    assert os.path.getsize(tv.dibujo_de_vista(d, "frontal", str(tmp_path / "frontal.png"))) > 1000
    S = tv.construir(tv.extruir(d, "f", 0.0, 7.0)); assert S["total"].volume() == pytest.approx(4 * 2 * 7, rel=1e-6)
    I = np.full((300, 400, 3), 200, np.uint8); cv2.rectangle(I, (120, 80), (280, 260), (40, 40, 40), -1); cv2.imwrite(str(tmp_path / "f.png"), I)
    C = np.array(tv.proponer_contorno(str(tmp_path / "f.png"), (100, 60, 300, 280)))
    assert abs(C[:, 0].min() - 120) <= 3 and abs(C[:, 0].max() - 280) <= 3 and abs(C[:, 1].min() - 80) <= 3 and abs(C[:, 1].max() - 260) <= 3


def test_el_suelo_de_una_foto_por_dos_circunferencias():
    # una foto aérea inventada de una plataforma con dos anillos (23,46 y 21 m): sin saber la cámara, salen los metros del suelo
    from proceso.abatir import plano_por_circulos, a_plano
    t = np.linspace(0, 2 * math.pi, 36, endpoint=False); ojo, mira = [-50.0, -40.0, 35.0], [0.0, 0.0, 0.0]
    anillo = lambda r: foto_de(np.c_[r * np.cos(t), r * np.sin(t), np.zeros_like(t)], ojo, mira, 900.0, (1200, 800))
    ruido = np.random.default_rng(1).normal(0, 0.5, (36, 2))
    H, err = plano_por_circulos([anillo(23.46) + ruido, anillo(21.0)], [23.46, 21.0]); assert err < 0.15
    P = foto_de(np.array([[5.0, 3.0, 0], [-8.0, 10.0, 0]]), ojo, mira, 900.0, (1200, 800)); Q = a_plano(H, P)
    assert np.linalg.norm(Q[0] - Q[1]) == pytest.approx(math.dist([5, 3], [-8, 10]), abs=0.25)          # una distancia en el suelo, en metros
    v = dict(tipo="planta", suelo=dict(circulos=[dict(puntos=anillo(23.46).tolist(), radio=23.46), dict(puntos=anillo(21.0).tolist(), radio=21.0)], vale=[100.0, 50.0]))
    assert np.linalg.norm(tv.a_metros(v, P) - [100, 50], axis=1) == pytest.approx([math.hypot(5, 3), math.hypot(8, 10)], abs=0.15)
    assert np.allclose(tv.a_pixeles(v, tv.a_metros(v, P)), P, atol=0.05)


def test_cono_da_aristas_rectas_y_su_base_sale_de_dos_vistas():
    """Una concha: base = un arco en un plano inclinado (frontal + lateral de canto), vértice detrás. Lo que va del vértice al arco son
    rectas: cualquier punto de la recta del vértice a un punto del arco está EN la superficie (un cubito centrado ahí queda medio dentro)."""
    import math
    from proceso import tres_vistas as tv
    t = [i / 24 * math.pi for i in range(25)]
    arco = [[6 * math.cos(a), 9 * math.sin(a)] for a in t]                                  # medio arco de 12 × 9 m, frontal
    doc = {"vistas": {"frontal": {"tipo": "frontal", "en_metros": True}, "lateral": {"tipo": "lateral", "en_metros": True}},
           "trazos": {"arco": {"vista": "frontal", "puntos": arco}, "plano": {"vista": "lateral", "puntos": [[2.0, 0.0], [4.0, 9.0]]}},
           "piezas": [{"id": "vela", "modo": "cono", "vertice": [0.0, 14.0, 3.0], "base": {"frontal": "arco", "lateral": "plano"}}]}
    B = tv.arista(doc, {"frontal": "arco", "lateral": "plano"})
    assert abs(B[0, 1] - 2.0) < 1e-6 and abs(B[12, 1] - 4.0) < 1e-6                          # el arco está en el plano inclinado
    m = tv.construir(doc)["piezas"]["vela"]; A = np.array([0.0, 14.0, 3.0])
    import manifold3d as m3
    for k in (3, 12, 20):                                                                   # puntos a lo largo de rectas vértice → arco
        for r in (0.25, 0.5, 0.75):
            p = A + r * (B[k] - A); cubo = m3.Manifold.cube([0.05, 0.05, 0.05], True).translate(p)
            assert 0.3 * cubo.volume() < (cubo ^ m).volume() < 0.7 * cubo.volume()


def test_rotulos_que_se_pisan_o_se_salen():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from proceso.tres_vistas import rotulos_que_se_pisan
    fig = plt.figure(figsize=(4, 3)); fig.text(0.3, 0.5, "alto 12,40"); fig.text(0.32, 0.5, "ancho 8,10"); fig.text(0.1, 0.1, "solo")
    fig.text(0.98, 0.9, "esto se sale de la hoja por la derecha")
    pisan, salen = rotulos_que_se_pisan(fig); plt.close(fig)
    assert len(pisan) == 1 and len(salen) == 1


def _remate_sobre_visera():
    """Un remate (cilindro de radio 2, de 12 a 16 m) sobre una visera (disco de radio 6, de 10 a 12 m), y una foto hecha desde abajo
    (ojo a 1 m) a 30 m del eje, 20 píxeles por metro en el plano del eje: la visera tapa el pie del remate."""
    foto = dict(tipo="frontal", fuente="F1 (prueba)", archivo="F1.jpg", tamano=[1000, 1000], escala=dict(de=[0, 900], a=[200, 900], metros=10.0, mecanismo="google_earth"),
                ancla=dict(punto=[500, 900], vale=[0, 0]), distancia=30.0, ojo=[0.0, 1.0])
    al = lambda z: 900 - 20 * (1 + (z - 1) * 30 / (30 - 6))                                          # fila de lo que está 6 m por delante del eje
    tr = {"vis_p": dict(vista="planta", puntos=circulo(6)), "vis_f": dict(vista="frontal_m", puntos=[[-6, 10], [6, 10], [6, 12], [-6, 12]]),
          "rem_p": dict(vista="planta", puntos=circulo(2)), "rem_f": dict(vista="frontal_m", puntos=[[-2, 12], [2, 12], [2, 16], [-2, 16]]),
          "pie_visto": dict(vista="foto", pieza="remate", puntos=[[470, al(12)], [530, al(12)]]),
          "pie_entero": dict(vista="foto", pieza="remate", puntos=[[470, 900 - 20 * (1 + 11 * 30 / 28)], [530, 900 - 20 * (1 + 11 * 30 / 28)]])}
    return dict(nombre="prueba", vistas={"planta": dict(M), "frontal_m": dict(tipo="frontal", **M), "lateral": dict(M), "foto": foto}, trazos=tr,
                piezas=[dict(id="visera", modo="interseccion", recortes=["vis_p", "vis_f"]), dict(id="remate", modo="interseccion", recortes=["rem_p", "rem_f"])])


def test_camara_de_una_foto_hecha_desde_cerca_y_trazos_a_otro_fondo():
    d = _remate_sobre_visera(); P = tv.camara_de_vista(d, "foto"); x = P @ [2.0, -6.0, 12.0, 1.0]
    assert np.allclose(x[:2] / x[2], [500 + 20 * 2 * 30 / 24, 900 - 20 * (1 + 11 * 30 / 24)])          # la misma perspectiva que silueta()
    assert tv.camara_de_vista(d, "frontal_m") is None
    v = d["vistas"]["foto"]; X = np.array([[3.0, 14.0], [-1.0, 2.0]]); Q = v["ojo"] + (X - v["ojo"]) * 30 / (30 - 4)   # lo que está 4 m por delante, visto en el plano
    assert np.allclose(tv.a_su_fondo(v, Q, -4.0), X)
    d["trazos"]["f"] = dict(vista="foto", puntos=tv.a_pixeles(v, Q, "frontal").tolist(), fondo=-4.0); assert np.allclose(tv.trazo(d, "f")[0], X)
    d["trazos"]["g"] = dict(vista="frontal_m", puntos=[[0, 0], [1, 1]], fondo=2.0)
    with pytest.raises(ValueError, match="desde dónde"): tv.trazo(d, "g")


def test_lo_tapado_se_tapa_al_comparar_con_la_foto():
    d = _remate_sobre_visera(); S = tv.construir(d); R = tv.lo_que_ve_la_camara(d, S, "foto")
    fila_pie = int(900 - 20 * (1 + 11 * 30 / 28)); assert R["ids"][R["pieza"][fila_pie, 500]] == "visera"   # el pie del remate no se ve: delante está la visera
    T = {x["trazo"]: x for x in tv.trazos_contra_lo_que_se_ve(d, S, "foto", R)}
    assert T["pie_visto"]["media_px"] < 3 and T["pie_visto"]["borde_de"] in ("remate", "visera")      # lo que se ve: el canto de la visera
    assert T["pie_entero"]["media_px"] > tv.tolerancia_px(d["vistas"]["foto"]["tamano"])             # el pie entero del remate no está donde lo ve la cámara


def _foto_inclinada():
    """Un fuste (radio 3, de 0 a 10 m) con un disco encima (radio 6, de 10 a 11 m), y una foto hecha desde abajo, inclinada hacia arriba,
    a 40 m: la cámara sale de los anillos (el radio del disco, conocido; la cota del pie, cero) y la foto mide lo demás."""
    from proceso.revolucion import _proyecta, punto_de_contorno
    p = [40.0, 1.6, -0.2, 0.0, 0.0, 900.0]; tam = (800, 800); C = np.array([0.0, -40.0, 1.6])           # cabeceo negativo: mira hacia arriba
    marca = lambda r, z, cual: _proyecta(p, tam, punto_de_contorno(C, r, z, cual))[0].tolist()
    anillos = [dict(pieza="fuste", borde="abajo", radio=None, cota=0.0, marcas={k: marca(3, 0, k) for k in ("izq", "der", "cerca")}),
               dict(pieza="disco", borde="abajo", radio=6.0, cota=None, marcas={k: marca(6, 10, k) for k in ("izq", "der", "cerca")}),
               dict(pieza="disco", borde="arriba", radio=6.0, cota=None, marcas={k: marca(6, 11, k) for k in ("izq", "der", "cerca")})]
    t = np.linspace(-0.6, 0.6, 9) - math.pi / 2; borde = [_proyecta(p, tam, [6 * math.cos(a), 6 * math.sin(a), 11.0])[0].tolist() for a in t]
    vistas = {"planta": dict(M), "frontal": dict(M), "lateral": dict(M), "foto": dict(tipo="foto", fuente="F2 (prueba)", archivo="F2.jpg", tamano=list(tam),
              camara=dict(anillos=anillos, eje=[0.0, 0.0], rumbo=270.0, z0=0.0, escala_de="el radio del disco, de Google Earth"))}
    tr = {"fp": dict(vista="planta", puntos=circulo(3)), "ff": dict(vista="frontal", puntos=[[-3, 0], [3, 0], [3, 10], [-3, 10]]),
          "dp": dict(vista="planta", puntos=circulo(6)), "df": dict(vista="frontal", puntos=[[-6, 10], [6, 10], [6, 11], [-6, 11]]),
          "borde_disco": dict(vista="foto", puntos=borde, plano={"z": 11.0})}
    return dict(nombre="prueba", vistas=vistas, trazos=tr, piezas=[dict(id="fuste", modo="interseccion", recortes=["fp", "ff"]), dict(id="disco", modo="interseccion", recortes=["dp", "df"])]), p, tam


def test_foto_inclinada_situada_por_anillos_mide_y_abate():
    d, p, tam = _foto_inclinada(); v = d["vistas"]["foto"]
    R = tv.anillos_de_foto(v); assert R["error_px"] < 0.5
    assert R["anillos"][0]["radio"] == pytest.approx(3.0, abs=0.05) and R["anillos"][1]["cota"] == pytest.approx(10.0, abs=0.05) and R["anillos"][2]["cota"] == pytest.approx(11.0, abs=0.05)
    from proceso.revolucion import _proyecta
    P = tv.camara_de_vista(d, "foto"); X = np.array([[2.0, -4.0, 7.0], [-5.0, 1.0, 10.5]]); x = (P @ np.c_[X, np.ones(2)].T).T; x = x[:, :2] / x[:, 2:]
    assert np.allclose(x, [_proyecta(p, tam, q)[0] for q in X], atol=0.5)                  # la misma cámara que hizo la foto
    U, tipo = tv.trazo(d, "borde_disco"); assert tipo == "planta" and np.allclose(np.linalg.norm(U, axis=1), 6.0, atol=0.05)   # abatido al plano de arriba del disco
    S = tv.construir(dict(d, piezas=d["piezas"])); X = tv.trazos_contra_lo_que_se_ve(d, S, "foto"); assert X and X[0]["media_px"] < 2


def test_anillos_de_una_foto_comprueban_las_piezas():
    from proceso import comprobaciones as cp
    d, _, _ = _foto_inclinada(); S = tv.construir(d); assert not cp.anillos_de_fotos(d, S)
    d["trazos"]["df"]["puntos"] = [[-6, 9], [6, 9], [6, 10], [-6, 10]]; d["trazos"]["ff"]["puntos"] = [[-3, 0], [3, 0], [3, 9], [-3, 9]]   # el disco, un metro más bajo
    H = cp.anillos_de_fotos(d, tv.construir(d)); assert H and all(h["pieza"] == "disco" for h in H) and any("+1.00" in h["que"] or "+0.9" in h["que"] or "+1.0" in h["que"] for h in H)
    assert not [h for h in cp.fotos_independientes(dict(d, vistas=dict(d["vistas"], frontal=dict(tipo="frontal", fuente="F1", archivo="F1.jpg", tamano=[100, 100],
                                                                                                   escala=dict(de=[0, 0], a=[10, 0], metros=1.0, viene_de="Google"))),
                                                         trazos=dict(d["trazos"], ff=dict(vista="frontal", puntos=[[0, 100], [60, 100], [60, 0], [0, 0]]))))
                if h["gravedad"] == "falla"]


def test_anillo_corrido_del_eje_situa_la_foto_y_da_el_rumbo():
    """La escala es un disco (radio 6, conocido) con el centro corrido (−2, −3) del eje del fuste: el ajuste lo tiene en cuenta y saca
    además desde qué lado está hecha la foto (rumbo 250°)."""
    from proceso.revolucion import _proyecta, _de_lado
    p = [40.0, 1.6, -0.2, 0.0, 0.0, 900.0]; tam = (800, 800); C = np.array([0.0, -40.0, 1.6]); rumbo = 250.0; g = math.radians(270.0 - rumbo)
    c = [math.cos(g) * -2 - math.sin(g) * -3, math.sin(g) * -2 + math.cos(g) * -3]                 # el centro del disco en los ejes del ajuste
    marca = lambda cen, r, z, cual: _proyecta(p, tam, _de_lado(C, cen, r, z, cual))[0].tolist()
    anillos = [dict(pieza="fuste", borde="abajo", radio=None, cota=0.0, marcas={k: marca([0, 0], 3, 0, k) for k in ("izq", "der", "cerca")}),
               dict(pieza="disco", borde="abajo", radio=6.0, cota=None, centro=[-2.0, -3.0], marcas={k: marca(c, 6, 10, k) for k in ("izq", "der", "cerca")}),
               dict(pieza="disco", borde="arriba", radio=6.0, cota=None, centro=[-2.0, -3.0], marcas={k: marca(c, 6, 11, k) for k in ("izq", "der", "cerca")})]
    v = dict(tipo="foto", archivo="F3.jpg", tamano=list(tam), camara=dict(anillos=anillos, eje=[0.0, 0.0], z0=0.0))
    R = tv.anillos_de_foto(v); assert R.get("ambigua") and any(abs(r - rumbo) < 1 for r in R["ambigua"])    # el corrimiento hacia la cámara o hacia atrás: dos cámaras
    v["camara"]["rumbo_aprox"] = 230.0                                                               # «la foto está hecha desde el sur-suroeste»: decide
    R = tv.anillos_de_foto(v); assert R["error_px"] < 0.5 and R["rumbo"] == pytest.approx(rumbo, abs=0.5) and not R.get("ambigua")
    assert R["anillos"][0]["radio"] == pytest.approx(3.0, abs=0.05) and R["anillos"][2]["cota"] == pytest.approx(11.0, abs=0.05)
    d = dict(vistas={"foto": v}); P = tv.camara_de_vista(d, "foto")
    X = np.array([-2 + 6 * math.cos(1.0), -3 + 6 * math.sin(1.0), 10.5]); x = P @ np.r_[X, 1]                                # un punto del disco, en el lugar
    Xe = np.array([math.cos(g) * X[0] - math.sin(g) * X[1], math.sin(g) * X[0] + math.cos(g) * X[1], X[2]])                 # el mismo, en los ejes del ajuste
    assert np.allclose(x[:2] / x[2], _proyecta(p, tam, Xe)[0], atol=0.5)
