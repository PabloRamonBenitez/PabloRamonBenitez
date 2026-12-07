"""Comprobaciones: un volumen que devuelve sus alzados no da ningún fallo; si un trazo dice más de lo que da el volumen, falla y dice cuánto."""
import pytest
import copy
from proceso import comprobaciones as cp


def _doc():
    return {"vistas": {"planta": {"tipo": "planta", "en_metros": True}, "frontal": {"tipo": "frontal", "en_metros": True}},
            "trazos": {"huella": {"vista": "planta", "puntos": [[0, 0], [10, 0], [10, 6], [0, 6]]},
                       "fachada": {"vista": "frontal", "puntos": [[0, 0], [10, 0], [10, 8], [0, 8]]}},
            "piezas": [{"id": "caja", "modo": "interseccion", "recortes": ["huella", "fachada"]}]}


def test_un_volumen_que_devuelve_sus_alzados_pasa_y_uno_que_no_dice_cuanto_falta():
    h, medido = cp.alzados_devueltos(_doc())
    assert not h and len(medido) == 2 and all(m["solape"] > 0.97 for m in medido)
    d = _doc(); d["piezas"][0]["contornos"] = ["torre"]                       # una foto dice que la caja sube a 9,5 m por la izquierda
    d["trazos"]["torre"] = {"vista": "frontal", "puntos": [[0, 0], [10, 0], [10, 8], [3, 8], [3, 9.5], [0, 9.5]]}
    h, _ = cp.alzados_devueltos(d)
    assert len(h) == 1 and h[0]["vista"] == "frontal" and 1.3 < h[0]["numero"] < 1.7, h


def test_barrido_entre_formas_distintas_avisa():
    d = {"piezas": [{"id": "vela", "modo": "barrido", "seccion": [{"en": 0, "trazo": "a"}, {"en": 5, "trazo": "b"}]}]}
    assert cp.barrido_entre_formas(d) and not cp.barrido_entre_formas({"piezas": [{"id": "x", "modo": "barrido", "seccion": "a"}]})


def _dos_cajas(x_arriba):
    """Una caja de 10 × 6 × 4 en el suelo y otra de 4 × 4 × 3 encima, movida x_arriba en X."""
    return {"vistas": {"planta": {"tipo": "planta", "en_metros": True}, "frontal": {"tipo": "frontal", "en_metros": True}},
            "trazos": {"a_planta": {"vista": "planta", "puntos": [[0, 0], [10, 0], [10, 6], [0, 6]]},
                       "a_frente": {"vista": "frontal", "puntos": [[0, 0], [10, 0], [10, 4], [0, 4]]},
                       "b_planta": {"vista": "planta", "puntos": [[x_arriba, 1], [x_arriba + 4, 1], [x_arriba + 4, 5], [x_arriba, 5]]},
                       "b_frente": {"vista": "frontal", "puntos": [[x_arriba, 4], [x_arriba + 4, 4], [x_arriba + 4, 7], [x_arriba, 7]]}},
            "piezas": [{"id": "abajo", "modo": "interseccion", "recortes": ["a_planta", "a_frente"]}, {"id": "arriba", "modo": "interseccion", "recortes": ["b_planta", "b_frente"]}]}


def test_apoyo_y_cuerpos_sueltos():
    from proceso.tres_vistas import construir
    d = _dos_cajas(3.0); S = construir(d)
    assert not cp.apoyo(S, d) and not cp.cuerpos_sueltos(S)
    d = _dos_cajas(8.0); S = construir(d)                                   # la de arriba sobresale la mitad: en el aire
    h = cp.apoyo(S, d); assert len(h) == 1 and h[0]["pieza"] == "arriba" and 0.4 < h[0]["numero"] < 0.6
    d = _dos_cajas(3.0); d["trazos"]["b_frente"]["puntos"] = [[3, 5], [7, 5], [7, 8], [3, 8]]; S = construir(d)    # separada 1 m: flota
    assert any("flota" in x["que"] for x in cp.cuerpos_sueltos(S))


def test_vistas_sin_escala_angulos_y_partes(tmp_path):
    import json
    d = {"vistas": {"foto": {"tipo": "frontal", "fuente": "f1"}, "planta": {"tipo": "planta", "fuente": "g", "escala": {"de": [0, 0], "a": [100, 0], "metros": 10}}},
         "trazos": {"p": {"vista": "planta", "puntos": [[0, 0], [100, 0], [100, 60], [0, 60]]}}, "piezas": [{"id": "x", "tablero": "cuerpo", "modo": "extrusion", "trazo": "p", "desde": 0, "hasta": 3}]}
    v = cp.vistas_sin_escala(d)
    assert any(h["vista"] == "foto" and h["gravedad"] == "falla" for h in v) and any(h["vista"] == "planta" and "de dónde" in h["que"] for h in v)
    assert cp.angulos_por_defecto(str(tmp_path), d)[0]["numero"] == 2
    json.dump({"partes": ["cuerpo", "torre"], "imagenes": []}, open(tmp_path / "fuentes.json", "w"))
    assert "torre" in cp.partes_sin_volumen(str(tmp_path), d)[0]["que"]
    json.dump({"medidas": [{"pieza": "cuerpo", "variable": "zt", "valor": 9, "fuente": None, "metodo": "valor_del_modelo_sin_fuente"}]}, open(tmp_path / "tablero.json", "w"))
    assert cp.valores_sin_fuente(str(tmp_path))[0]["pieza"] == "cuerpo"


def _foto(archivo, viene_de, mecanismo="google_earth", **k):
    return dict(tipo="frontal", fuente=f"{archivo} (prueba)", archivo=f"{archivo}.jpg", tamano=[100, 100], escala=dict(de=[0, 90], a=[50, 90], metros=10.0, viene_de=viene_de, mecanismo=mecanismo), **k)


def test_las_medidas_de_una_foto_se_comprueban_con_otra_independiente():
    M = {"en_metros": True}
    d = dict(vistas={"planta": dict(M), "a": _foto("F1", "la visera de Google Earth", distancia=100.0), "b": _foto("F2", "sus anillos frente a los de F1", distancia=101.0)},
             trazos={"p": dict(vista="planta", puntos=[[0, 0], [4, 0], [4, 3], [0, 3]]), "f": dict(vista="a", puntos=[[10, 90], [40, 90], [40, 60], [10, 60]]),
                     "g": dict(vista="b", pieza="caja", puntos=[[10, 90], [40, 90]])},
             piezas=[dict(id="caja", modo="interseccion", recortes=["p", "f"])])
    H = cp.fotos_independientes(d); que = " ".join(h["que"] for h in H if h["gravedad"] == "falla")
    assert "salen de una sola foto" in que and "dice venir de «google_earth» pero sale de otra foto" in que     # F2 toma la escala de F1: no comprueba nada
    d["vistas"]["b"] = _foto("F2", "la visera de Google Earth, medida en esta foto", distancia=60.0)
    assert not [h for h in cp.fotos_independientes(d) if h["gravedad"] == "falla"]                        # otra foto, desde otro sitio, con su escala: comprueba


def test_trazos_en_el_borde_de_la_foto_y_supuestos_que_pesan():
    import manifold3d as m3
    M = {"en_metros": True}
    d = dict(vistas={"planta": dict(M), "a": _foto("F1", "Google")}, trazos={"p": dict(vista="planta", puntos=[[0, 0], [4, 0], [4, 3], [0, 3]]),
                                                                           "f": dict(vista="a", puntos=[[1, 90], [40, 90], [40, 60], [1, 60]])},
             piezas=[dict(id="caja", modo="interseccion", recortes=["p", "f"])])
    H = cp.trazos_en_el_borde(d); assert H and H[0]["gravedad"] == "falla" and "izquierdo" in H[0]["que"]
    d["trazos"]["f"]["sigue_fuera"] = "el final sale de la planta del satélite"; assert cp.trazos_en_el_borde(d)[0]["gravedad"] == "aviso"
    S = dict(piezas={"grande": m3.Manifold.cube((10, 10, 10)), "ala": m3.Manifold.cube((10, 5, 4)).translate((10, 0, 0))}, total=None)
    S["total"] = S["piezas"]["grande"] + S["piezas"]["ala"]
    e = dict(trazos={}, piezas=[dict(id="grande"), dict(id="ala", fondo_supuesto=True)])
    H = cp.supuestos_que_pesan(e, S); assert H[0]["gravedad"] == "falla" and H[0]["numero"] == pytest.approx(200 / 1200, abs=1e-3)
    S["piezas"]["ala"] = m3.Manifold.cube((10, 1, 4)).translate((10, 0, 0)); S["total"] = S["piezas"]["grande"] + S["piezas"]["ala"]
    assert cp.supuestos_que_pesan(e, S)[0]["gravedad"] == "aviso"


def test_alturas_libres_avisa_de_un_paso_bajo_que_no_sirve():
    """C10: una losa de 6 × 6 m sobre un pilar, a 1,5 m del suelo: debajo no se puede pasar ni es macizo. A 3 m sí se pasa."""
    import manifold3d as m3
    def losa_sobre_pilar(z):
        pilar = m3.Manifold.cube((1, 1, z)).translate((2.5, 2.5, 0)); losa = m3.Manifold.cube((6, 6, 0.4)).translate((0, 0, z))
        return dict(piezas={"pilar": pilar, "losa": losa}, total=pilar + losa)
    H = cp.alturas_libres(losa_sobre_pilar(1.5)); assert len(H) == 1 and H[0]["gravedad"] == "aviso" and H[0]["numero"] == pytest.approx(1.5, abs=0.05)
    assert not cp.alturas_libres(losa_sobre_pilar(3.0))
    caja = m3.Manifold.cube((6, 6, 4)); assert not cp.alturas_libres(dict(piezas={"caja": caja}, total=caja))


def test_archivo_entregado_mide_el_stl_que_sale():
    """C80: el STL de una caja, leído otra vez, mide lo mismo que la caja."""
    import manifold3d as m3
    caja = m3.Manifold.cube((10, 6, 4)); assert not cp.archivo_entregado(dict(piezas={"caja": caja}, total=caja))
    assert cp.archivo_entregado(dict(piezas={"caja": caja}, total=caja), tolerancia=-1)[0]["comprobacion"] == "archivo_entregado"


def test_fuentes_sin_fecha(tmp_path):
    """C57: una vista sale de una foto que no dice de qué año es: aviso. Con su año, nada."""
    import json
    d = {"vistas": {"frontal": {"tipo": "frontal", "fuente": "F1 (postal)", "archivo": "F1.jpg"}}, "trazos": {}, "piezas": []}
    json.dump({"imagenes": [{"id": "F1", "es_el_edificio": "si", "año": None}]}, open(tmp_path / "fuentes.json", "w"))
    H = cp.fuentes_sin_fecha(str(tmp_path), d); assert len(H) == 1 and H[0]["vista"] == "frontal" and "F1" in H[0]["que"]
    json.dump({"imagenes": [{"id": "F1", "es_el_edificio": "si", "año": 1985}]}, open(tmp_path / "fuentes.json", "w"))
    assert not cp.fuentes_sin_fecha(str(tmp_path), d)


def test_una_pieza_que_ninguna_fuente_compara_no_pasa_la_puerta(tmp_path):
    """Revisión con ojos limpios (07/12): una caja con dos vistas «en metros» que no dicen de qué fuente salen, sin ninguna foto,
    se podía enseñar sin haber mirado nada (C02, C07). Tiene que fallar «ninguna fuente la comprueba»."""
    import json, os
    from proceso import puerta
    R = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    d = dict(nombre="caja inventada", vistas={"planta": dict(tipo="planta", en_metros=True), "frontal": dict(tipo="frontal", en_metros=True)},
             trazos={"p": dict(vista="planta", puntos=R(0, 0, 10, 10)), "f": dict(vista="frontal", puntos=R(0, 0, 10, 10))},
             piezas=[dict(id="caja", parte="caja", modo="interseccion", recortes=["p", "f"])])
    c = tmp_path / "caso"; c.mkdir(); json.dump(d, open(c / "tres_vistas.json", "w"))
    P = puerta.pasar(str(c))
    assert not P["se_puede_ensenar"] and any("ninguna fuente la comprueba" in x for x in P["por_que"])
