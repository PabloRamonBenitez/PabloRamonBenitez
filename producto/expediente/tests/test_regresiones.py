"""Paso 4: decisiones cerradas y regresiones del Salut. Si un cambio del sistema hace que deje de detectar un error histórico, falla aquí."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import cargar, validar
from expediente.verificador import comprobar_decisiones, estado, FALTA, NO
from expediente import regresiones_salut as R

SALUT = os.path.join(os.path.dirname(__file__), "..", "..", "examen", "salut")


def test_decisiones_del_salut_hoy():
    dec = comprobar_decisiones(cargar(SALUT))
    assert sum(1 for *_, ok in dec if ok) == 12 and not [d for d, v, ok in dec if ok is False]
    assert sorted(d["id"] for d, v, ok in dec if ok is None) == ["D-E8-antigua"]          # la visera de 12,9 de memoria, sustituida por la medida


def test_tacon_en_planta():
    # el saliente de 0,60 del muro no es tacón; un quiebro corto en el contorno del extremo del ala sí
    ex = copy.deepcopy(cargar(SALUT)); m = next(m for m in ex.magnitudes if m["id"] == "tramos_tacon")
    assert m["valor"] == 0 and next(c for c in ex.cotas if c["n"] == 36)["valor"] == 0.6
    m["valor"] = 2
    assert [d["id"] for d, v, ok in comprobar_decisiones(ex) if ok is False] == ["D-E4"]


def test_una_decision_incumplida_se_detecta():
    ex = copy.deepcopy(cargar(SALUT)); next(m for m in ex.magnitudes if m["id"] == "esquinas_90_atras")["valor"] = 1
    assert [d["id"] for d, v, ok in comprobar_decisiones(ex) if ok is False] == ["D-E2a"]


def test_validacion_de_decisiones():
    ex = copy.deepcopy(cargar(SALUT)); ex.decisiones.append(dict(id="X", orden="E0", texto="x", magnitud="no_existe", op="≈", valor=1, vigente=True))
    assert any("decisión 'X'" in e for e in validar(ex))


def test_una_sola_referencia_que_contradice_es_conflicto():
    c = dict(id="C", nombre="x", valor=10.0, unidad="m", tolerancia=0.5)
    assert estado(c, [dict(id="L", cota="C", valor=10.2, evidencias=["F1"], etiqueta="F1")])[0] == FALTA
    assert estado(c, [dict(id="L", cota="C", valor=12.0, evidencias=["F1"], etiqueta="F1")])[0] == NO


def test_regresiones_historicas():
    base, res = R.ejecutar()
    assert base == (set(), set())                                        # el modelo de hoy no tiene fallos
    det = {r["id"] for r in res if r["detectado"]}
    assert det == {"R01", "R02", "R03", "R05", "R06", "R07", "R08", "R09", "R10", "R11"}
    # R04 (banda 9,45) cabe en la tolerancia de sus referencias; R12 (pirámide de la visera) no la comprueba ninguna medida
    assert {r["id"] for r in res if not r["detectado"]} == {"R04", "R12"}


def test_tacon_con_geometria():
    from expediente.exportar_salut import tramos_tacon
    ala = [(0, 0), (12.74, 0), (12.74, 97.4), (0, 97.4)]                                   # extremo recto, como hoy
    con_tacon = [(0, 0), (12.74, 0), (12.74, 96.8), (13.34, 96.8), (13.34, 97.4), (0, 97.4)]   # un quiebro de 0,6 dibujado en planta
    assert tramos_tacon(ala, 97.4) == 0 and tramos_tacon(con_tacon, 97.4) == 2
