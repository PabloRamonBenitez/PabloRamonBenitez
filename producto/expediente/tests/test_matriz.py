"""Pruebas de la matriz viva. Con las medidas del 27/11 la matriz coincide celda a celda con la hoja de maqueta_salut (esto solo demuestra
que la importación es fiel, no que la hoja sea correcta); con las de hoy, caducan las celdas de las zonas cuyas medidas han cambiado."""
import copy, os, sys
import openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import cargar, validar
from expediente.matriz import estado_vivo, resumen, caducadas, contrastar, sin_vinculo, cambios

AQUI = os.path.dirname(os.path.abspath(__file__))
SALUT = os.path.join(AQUI, "..", "..", "examen", "salut")
XLSX = os.path.join(AQUI, "..", "..", "..", "maqueta_salut", "MATRIZ_ZONAS_FOTOS_v2.xlsx")


def _con_base(ex):
    """Copia del expediente con las medidas que tenían el día de la matriz (27/11)."""
    ex = copy.deepcopy(ex)
    for c in ex.cotas: c["valor"] = ex.matriz["cotas_base"][c["id"]]
    return ex


def test_expediente_con_matriz_es_valido():
    ex = cargar(SALUT); assert validar(ex) == []
    assert len(ex.zonas["zonas"]) == 35 and len(ex.zonas["columnas"]) == 29 and len(ex.matriz["celdas"]) == 35 * 29
    assert len(ex.zonas["juntas"]) == 37 and len(ex.matriz["conflictos"]) == 11


def test_con_las_medidas_del_27_nov_reproduce_la_hoja_celda_a_celda():
    ex = _con_base(cargar(SALUT)); assert caducadas(ex) == []
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Matriz v2"]
    cab = [str(c.value) for c in ws[1]]; col_id = {i: h.split("\n")[0] for i, h in enumerate(cab) if h.startswith("C") and "\n" in h and h[1:3].isdigit()}
    n = 0
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[0]: continue
        for i, cid in col_id.items():
            ce = next(c for c in ex.matriz["celdas"] if c["zona"] == r[0] and c["columna"] == cid)
            assert estado_vivo(ex, ce) == r[i], (r[0], cid); n += 1
    assert n == 1015


def test_hoy_caducan_las_celdas_de_las_zonas_con_medidas_cambiadas():
    ex = cargar(SALUT); base = ex.matriz["cotas_base"]
    cambiadas = {c["id"] for c in ex.cotas if abs(c["valor"] - base[c["id"]]) > 1e-9}
    assert len(cambiadas) == 10                                    # 10 de las 40 medidas cambiaron entre el 27/11 y el 01/12
    z_afectadas = {z["id"] for z in ex.zonas["zonas"] if set(z["cotas"]) & cambiadas}
    cad = caducadas(ex)
    assert cad and {z for z, c, e, ch in cad} == {z for z in z_afectadas if any(c["zona"] == z and c["estado"] != "–" for c in ex.matriz["celdas"])}
    r = resumen(ex); assert sum(r.values()) == 1015 and r["?"] == len(cad) and r["–"] == 791 and r["NO"] == 0


def test_una_medida_cambiada_invalida_solo_sus_zonas_y_se_recupera_al_volver():
    ex = _con_base(cargar(SALUT)); antes = resumen(ex)
    c = next(c for c in ex.cotas if c["id"] == "C08"); v0 = c["valor"]; c["valor"] = 3.40          # altura de planta del barril
    afectadas = {z["id"] for z in ex.zonas["zonas"] if "C08" in z["cotas"]}
    assert afectadas == {"Z06", "Z07"}
    assert {z for z, _, _, _ in caducadas(ex)} == afectadas
    assert resumen(ex)["?"] == sum(1 for ce in ex.matriz["celdas"] if ce["zona"] in afectadas and ce["estado"] != "–") > 0
    c["valor"] = v0; assert resumen(ex) == antes                 # vuelve solo, sin tocar la matriz


def test_las_celdas_sin_visibilidad_nunca_caducan():
    ex = cargar(SALUT)
    for c in ex.cotas: c["valor"] += 1.0                          # cambian TODAS las medidas
    assert resumen(ex)["–"] == 791


def test_zonas_sin_medida_vinculada_no_caducan_y_se_declaran():
    ex = cargar(SALUT); sv = sin_vinculo(ex); assert "Z32" in sv and "Z20" in sv and len(sv) == 13
    for c in ex.cotas: c["valor"] += 1.0
    for ce in ex.matriz["celdas"]:
        if ce["zona"] in sv: assert estado_vivo(ex, ce) == ce["estado"]


def test_contrastar_de_nuevo_quita_la_caducidad_solo_de_esa_celda():
    ex = _con_base(cargar(SALUT)); c = next(c for c in ex.cotas if c["id"] == "C08"); c["valor"] = 3.40
    fuera = [ce for ce in ex.matriz["celdas"] if ce["zona"] == "Z06" and ce["estado"] != "–"]; assert len(fuera) >= 2
    contrastar(ex, "Z06", fuera[0]["columna"], "OK", "recontrastada con la altura nueva")
    assert estado_vivo(ex, fuera[0]) == "OK" and cambios(ex, fuera[0]) == []
    assert all(estado_vivo(ex, ce) == "?" for ce in fuera[1:])


def test_validacion_detecta_errores_de_matriz():
    ex = copy.deepcopy(cargar(SALUT))
    ex.matriz["celdas"].append(dict(zona="Z99", columna="C99", estado="quizá", nota="", con={"C77": 1.0}))
    ex.zonas["zonas"][0]["cotas"].append("C88")
    err = " | ".join(validar(ex))
    assert "zona no existe" in err and "columna no existe" in err and "estado 'quizá' no válido" in err
    assert "cota 'C77', que no existe" in err and "cota 'C88' no existe" in err
