"""Pruebas del expediente y del comprobador genérico. La prueba principal: con el expediente del Salut, el comprobador
da lo mismo que maqueta_salut/revision_20.py (fila a fila y en el total)."""
import os, re, sys, copy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import cargar, validar
from expediente.verificador import estado, revisar, texto_estado, FALTA, OK, NO

AQUI = os.path.dirname(os.path.abspath(__file__))
SALUT = os.path.join(AQUI, "..", "..", "casos", "salut")
REVISION_MANUAL = os.path.join(AQUI, "..", "..", "..", "maqueta_salut", "REVISION_20.md")


def _estados_manual():
    out = {}
    for linea in open(REVISION_MANUAL, encoding="utf-8"):
        m = re.match(r"^\| (\d+) \|.*\| \*\*(.+?)\*\* \|", linea)
        if m: out[int(m.group(1))] = m.group(2)
    return out


def test_expediente_salut_valido():
    ex = cargar(SALUT)
    assert validar(ex) == []
    assert len(ex.cotas) == 40 and len(ex.lecturas) > 80 and len(ex.ordenes) > 40


def test_salut_mismo_total_que_la_revision_manual():
    filas, cuenta = revisar(cargar(SALUT))
    assert dict(cuenta) == {OK: 39, FALTA: 1}


def test_salut_mismo_estado_fila_a_fila():
    manual = _estados_manual(); assert len(manual) == 40
    filas, _ = revisar(cargar(SALUT))
    auto = {f["cota"]["n"]: f["texto"] for f in filas}
    distintas = {n: (manual[n], auto.get(n)) for n in manual if manual[n] != auto.get(n)}
    assert distintas == {}, distintas


def _c(v=10.0, tol=0.5): return dict(id="C", nombre="x", valor=v, unidad="m", tolerancia=tol)
def _l(v, *ev): return dict(id="L" + "".join(ev), cota="C", valor=v, evidencias=list(ev), etiqueta="+".join(ev))


def test_regla_dos_referencias():
    assert estado(_c(), [_l(10.1, "F1")])[0] == FALTA
    assert estado(_c(), [_l(10.1, "F1"), _l(9.8, "F2")])[0] == OK
    assert texto_estado(*estado(_c(), [_l(10.1, "F1"), _l(9.8, "F2"), _l(12, "F3")])) == "OK · F3 discordante"
    assert estado(_c(), [_l(10.1, "F1"), _l(12, "F2")])[0] == NO


def test_misma_foto_no_cuenta_dos_veces():
    # dos lecturas sacadas de la misma foto no son dos referencias independientes
    assert estado(_c(), [_l(10.1, "F1"), _l(10.0, "F1")])[0] == FALTA
    assert estado(_c(), [_l(10.1, "F1", "F2"), _l(10.0, "F2")])[0] == FALTA
    assert estado(_c(), [_l(10.1, "F1", "F2"), _l(10.0, "F3")])[0] == OK


def test_validacion_detecta_errores():
    ex = cargar(SALUT); ex = copy.deepcopy(ex)
    ex.lecturas.append(dict(id="X1", cota="NO_EXISTE", valor=1.0, evidencias=["F99"], etiqueta="F99"))
    ex.cotas.append(dict(id="C01", nombre="repetida", valor=1.0, unidad="pies", tolerancia=0.1))
    err = " | ".join(validar(ex))
    assert "cota 'NO_EXISTE' no existe" in err and "evidencia 'F99' no existe" in err
    assert "id repetido 'C01'" in err and "unidad 'pies' desconocida" in err


def test_un_cambio_de_modelo_se_detecta():
    # si el modelo cambia una medida firme, la revisión deja de dar OK en esa fila
    ex = copy.deepcopy(cargar(SALUT))
    c = next(c for c in ex.cotas if c["n"] == 8)                     # altura de planta del barril, 3,10 m
    c["valor"] = 3.40
    filas, cuenta = revisar(ex)
    assert next(f for f in filas if f["cota"]["n"] == 8)["estado"] == NO and cuenta[NO] == 1
