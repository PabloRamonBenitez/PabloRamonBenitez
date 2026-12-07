"""Paso 1 del buscaminas: las medidas como rangos que se cierran."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.rangos import rango, rangos, resumen, CERRADA, ABIERTA, MINA, SUPUESTA
from expediente.formato import cargar

SALUT = os.path.join(os.path.dirname(__file__), "..", "..", "examen", "salut")
def _c(v=10.0, tol=0.5): return dict(id="C", nombre="x", valor=v, unidad="m", tolerancia=tol)
def _l(v, ev, m=None): d = dict(id="L" + ev, cota="C", valor=v, evidencias=[ev], etiqueta=ev); d.update({"margen": m} if m else {}); return d


def test_dos_fuentes_que_coinciden_cierran():
    r = rango(_c(), [_l(10.1, "F1"), _l(9.9, "F2")]); assert r["estado"] == CERRADA and abs(r["min"] - 9.6) < 1e-9 and abs(r["max"] - 10.4) < 1e-9


def test_una_fuente_deja_abierta_y_ninguna_es_supuesta():
    assert rango(_c(), [_l(10.1, "F1")])["estado"] == ABIERTA
    assert rango(_c(), [])["estado"] == SUPUESTA


def test_la_tercera_que_discrepa_se_senala_sin_invalidar():
    r = rango(_c(), [_l(10.1, "F1"), _l(9.9, "F2"), _l(12.0, "F3")]); assert r["estado"] == CERRADA and r["discordantes"] == ["F3"]


def test_dos_que_se_contradicen_son_mina():
    assert rango(_c(), [_l(10.0, "F1"), _l(12.0, "F2")])["estado"] == MINA


def test_modelo_fuera_del_rango_comun_es_mina_aunque_cada_foto_encaje_sola():
    # cada lectura está a menos de 0,5 del modelo (10,0), pero juntas solo admiten [10,3; 10,4]: el modelo queda fuera
    r = rango(_c(), [_l(10.4, "F1"), _l(9.9, "F2", 0.5), _l(10.8, "F3")]); assert r["estado"] == MINA and "fuera" in r["motivo"]


def test_el_margen_propio_de_la_lectura_manda():
    assert rango(_c(tol=0.5), [_l(10.0, "F1", 0.05), _l(10.3, "F2", 0.05)])["estado"] == MINA


def test_salut_hoy():
    rs = rangos(cargar(SALUT)); s = resumen(rs)
    assert s == {CERRADA: 34, ABIERTA: 5, MINA: 1}
    assert [r["cota"] for r in rs if r["estado"] == MINA] == ["C01"]          # radio del tambor: el modelo 4 cm por encima de lo que admiten las tres fotos juntas
