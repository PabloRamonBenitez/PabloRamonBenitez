"""E5 · La foto contra el volumen, coherente (specs/E5_la_foto_contra_el_volumen.md)."""
import numpy as np
import pytest
from escena import (anillos_para_el_metodo, arco_visible, borde_recto, camara_hacia, caja, caso_temporal, circulo, doc_de_cajas, doc_de_torre,
                    frontal_con_camara, hallazgos, marcas_de_anillo, rect, torre, vista_foto)


def _camara_torre():
    return camara_hacia(270.0, 150.0, 1.6, (0.0, 0.0, 20.0), 1800.0, (1600, 1200))


def test_E5_1_pasa_si_el_noventa_por_ciento_de_los_puntos_cae_en_el_margen(tmp_path):
    """Escenario: una caja vista de frente; el canto de arriba se marca con 10 puntos, 3 de ellos 15 px fuera (la media, 4,5 px, cabe
    en el margen). Se espera: el trazo falla, porque no llega al 90 % de puntos dentro."""
    from proceso import comprobaciones as cp
    v, cam = frontal_con_camara()
    d = doc_de_cajas({"A": caja(-5, 0, 0, 5, 10, 10)}, cam, v)
    P = borde_recto(cam, [-4.5, 0, 10], [4.5, 0, 10], n=10); P[[2, 5, 8], 1] += 15.0
    d["trazos"]["a_arriba"] = dict(vista="frontal", puntos=P.round(2).tolist(), pieza="A")
    H = hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), "lo_que_se_ve", "falla", ["a_arriba"])
    assert H, "un trazo con un 30 % de sus puntos fuera pasa porque su media cabe en el margen"


def test_E5_2_solo_cuenta_el_borde_de_la_pieza_que_dice_el_trazo(tmp_path):
    """Escenario: dos cajas, A y B, separadas 4 m. Un trazo dice ser de A pero está sobre una arista de B. Se espera: falla."""
    from proceso import comprobaciones as cp
    v, cam = frontal_con_camara()
    d = doc_de_cajas({"A": caja(-12, 0, 0, -2, 10, 10), "B": caja(2, 0, 0, 12, 10, 10)}, cam, v)
    d["trazos"]["a_borde"] = dict(vista="frontal", puntos=borde_recto(cam, [2, 0, 1], [2, 0, 9], n=8).round(2).tolist(), pieza="A")
    H = hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), "lo_que_se_ve", "falla", ["a_borde"])
    assert H, "un trazo de A pasa pegado a una arista de B"


def test_E5_3_los_puntos_con_los_que_se_situa_la_camara_no_cuentan_como_prueba(tmp_path):
    """Escenario: la foto de la torre, situada por sus anillos; el único trazo que la «comprueba» repite las marcas de la visera con
    las que se situó la cámara. Se espera: no cuenta, y la foto falla «sin comprobar»."""
    from proceso import comprobaciones as cp
    T = torre(); cam = _camara_torre(); an = anillos_para_el_metodo(cam, T)
    m = next(a["marcas"] for a in an if a["pieza"] == "visera")
    d = doc_de_torre(T, vistas_extra={"foto": vista_foto(cam, an)},
                     trazos_extra={"visera_canto": dict(vista="foto", pieza="visera", puntos=[m["izq"], m["cerca"], m["der"]])})
    H = hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), "lo_que_se_ve", "falla", ["sin comprobar"])
    assert H and H[0].get("vista") == "foto", "los puntos de calibración se cuentan como prueba (0 px de error)"


CALIBRAN = [("fuste", "abajo"), ("barril", "abajo"), ("tambor", "arriba"), ("visera", "arriba")]


def _doc_cero(T_foto, T_volumen, cero):
    """La foto ve la torre T_foto; el volumen es T_volumen. Los anillos que sitúan la cámara son los de CALIBRAN; el canto de arriba del
    barril y el del remate se marcan aparte, como prueba. El cero: el pie del fuste (0 m) o la visera (con la cota que da el volumen)."""
    cam = _camara_torre()
    if cero == "abajo": an = anillos_para_el_metodo(cam, T_foto, cuales=CALIBRAN)
    else: an = anillos_para_el_metodo(cam, T_foto, cuales=CALIBRAN, cero=("visera", "arriba"), cota_del_cero=T_volumen["visera"][3])
    prueba = {}
    for pieza in ("barril", "remate"):
        c, r, z0, z1 = T_foto[pieza]; prueba[pieza + "_canto"] = dict(vista="foto", pieza=pieza, puntos=marcas_de_anillo(cam, c, r, z1, n_puntos=9)["puntos"])
    return doc_de_torre(T_volumen, vistas_extra={"foto": vista_foto(cam, an)}, trazos_extra=prueba)


@pytest.mark.parametrize("error, falla", [(0.019, False), (0.04, True)])
def test_E5_4_el_mismo_veredicto_pongas_donde_pongas_el_cero(error, falla):
    """Escenario: la foto mide la torre un 1,9 % (o un 4 %) más alta que el volumen. Se sitúa con el cero abajo o con el cero en la
    visera. Se espera: con 1,9 %, ni anillos_de_fotos ni lo_que_se_ve fallan, con un cero ni con otro; con 4 %, fallan las dos con
    los dos ceros. El margen es el 2 % del tramo medido desde el cero, el mismo en las dos comprobaciones."""
    from proceso import comprobaciones as cp, tres_vistas as tv
    T_foto = torre(); T_vol = torre(escala_alturas=1.0 / (1.0 + error)); veredictos = {}
    for cero in ("abajo", "arriba"):
        d = _doc_cero(T_foto, T_vol, cero); S = tv.construir(d)
        veredictos[(cero, "anillos_de_fotos")] = any(h["gravedad"] == "falla" for h in cp.anillos_de_fotos(d, S))
        veredictos[(cero, "lo_que_se_ve")] = any(h["gravedad"] == "falla" and h.get("vista") == "foto" for h in cp.lo_que_se_ve(d, S))
    assert all(v == falla for v in veredictos.values()), f"con un {error * 100:.1f} % se esperaba {'falla' if falla else 'pasa'} en todo: {veredictos}"


def test_E5_5_una_foto_con_camara_ya_tiene_escala():
    """Escenario: una vista «foto» situada por anillos, con un radio conocido de Google Earth («escala_de»), sin «escala» aparte.
    Se espera: vistas_sin_escala no le pide otra."""
    from proceso import comprobaciones as cp
    T = torre(); cam = _camara_torre()
    d = doc_de_torre(T, vistas_extra={"foto": vista_foto(cam, anillos_para_el_metodo(cam, T))})
    assert not [h for h in cp.vistas_sin_escala(d) if h.get("vista") == "foto"], "a una foto con cámara se le pide una escala de adorno"


def test_E5_6_recto_contra_curvo_en_cualquier_foto_con_camara(tmp_path):
    """Escenario: un cilindro de 3 m de radio visto de frente desde 60 m; su canto de arriba se ve curvo (una flecha del 3,6 %), pero se
    marca recto, y tan cerca que cabe en el margen de distancia. Se espera: falla «recto» contra «curvo»."""
    from proceso import comprobaciones as cp, tres_vistas as tv
    v, cam = frontal_con_camara(D=60.0, ojo=(0.0, 5.5), f=1000.0, tam=(1000, 800))
    m = marcas_de_anillo(cam, (0.0, 3.0), 3.0, 10.0)
    recto = np.linspace(m["izq"], m["der"], 5).round(2).tolist()
    d = dict(nombre="cilindro", vistas=dict(planta=dict(tipo="planta", en_metros=True, fuente="google:planta"),
                                           alzado=dict(tipo="frontal", en_metros=True, fuente="google:alzado"), foto=v),
             trazos=dict(c_p=dict(vista="planta", puntos=circulo(0.0, 3.0, 3.0)), c_f=dict(vista="alzado", puntos=rect(-3, 0, 3, 10)),
                         canto=dict(vista="foto", pieza="cilindro", puntos=recto)),
             piezas=[dict(id="cilindro", parte="cilindro", modo="interseccion", recortes=["c_p", "c_f"])])
    S = tv.construir(d); X = [x for x in tv.trazos_contra_lo_que_se_ve(d, S, "foto") if x["trazo"] == "canto"]
    assert X and X[0]["media_px"] < tv.tolerancia_px(v["tamano"]), "el escenario no aísla la forma: el trazo ya falla por distancia"
    H = [h for h in cp.todas(caso_temporal(tmp_path / "caso", d))["hallazgos"] if h["gravedad"] == "falla" and "recto" in h["que"] and "curvo" in h["que"]]
    assert H, "un borde curvo del volumen pasa contra un trazo recto de la foto"
