"""Paso 5: el representador construye el volumen solo con referencias al expediente y supera la línea base del bloque extruido."""
import copy, json, os, shutil, sys, tempfile
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from representador.construir import construir, Contexto
from expediente.formato import cargar

SALUT = os.path.join(os.path.dirname(__file__), "..", "..", "examen", "salut")
NPZ = os.path.join(os.path.dirname(__file__), "..", "..", "volumen", "modelo_salut.npz")


def _rep(): return json.load(open(os.path.join(SALUT, "representacion.json"), encoding="utf-8"))


def test_salut_se_construye_con_sus_piezas():
    m, piezas, cx = construir(SALUT)
    assert [p["id"] for p in piezas] == ["base", "columna", "cuello", "barril", "tambor", "banda", "visera", "remate"]
    assert m.volume() > 25000 and m.status().name == "NoError"
    vis = next(p for p in piezas if p["id"] == "visera"); assert vis["r"] == 12.23             # la cota 3 del expediente, no un número aparte
    assert cx.origen["N_P"][0] == "supuesto" and cx.origen["barril.r"][0] == "derivado" and cx.origen["visera.r"][0] == "cota"
    assert cx.origen["remate.z1"][0] == "supuesto"                                              # depende del número de plantas


def test_cambiar_una_cota_cambia_el_volumen():
    ex = cargar(SALUT); d = tempfile.mkdtemp()
    for f in os.listdir(SALUT):
        if f.endswith(".json"): shutil.copy(os.path.join(SALUT, f), d)
    c = json.load(open(os.path.join(d, "cotas.json"), encoding="utf-8"))
    for x in c["cotas"]:
        if x["id"] == "C03": x["valor"] = 14.0
    json.dump(c, open(os.path.join(d, "cotas.json"), "w", encoding="utf-8"), ensure_ascii=False)
    assert next(p for p in construir(d)[1] if p["id"] == "visera")["r"] == 14.0


def test_numeros_sin_fuente_no_se_admiten():
    cx = Contexto(cargar(SALUT), {"parametros": {}})
    with pytest.raises(ValueError, match="sin fuente"): cx.valor(12.5, "x")
    with pytest.raises(ValueError, match="tipo"): cx.valor({"valor": 3}, "x")
    with pytest.raises(ValueError, match="no permitida"): cx.valor({"expr": "__import__('os')"}, "x")
    assert cx.valor(0, "x") == 0.0


@pytest.mark.skipif(not os.path.exists(NPZ), reason="falta volumen/modelo_salut.npz (python volumen/modelo_salut.py)")
def test_supera_la_linea_base():
    import numpy as np, trimesh
    from representador.construir import a_trimesh
    from volumen.volumen import iou3d
    D = np.load(NPZ); B = trimesh.Trimesh(D["v"], D["f"], process=False)
    i, _, _ = iou3d(a_trimesh(construir(SALUT)[0]), B)
    assert i > 0.36 and i > 0.7


def test_crematorio_primera_pasada():
    from expediente.verificador import revisar
    cr = os.path.join(os.path.dirname(__file__), "..", "..", "casos", "crematorio")
    ex = cargar(cr); filas, cuenta = revisar(ex)
    assert len(ex.cotas) == 13 and sum(1 for f in filas if f["estado"] == "OK") == 2        # el Muro (documentos) y la plataforma (cerrada por el ciclo con dos vistas aéreas)
    assert next(c for c in ex.cotas if c["id"] == "C04")["valor"] == 17.8                # medida con personas como escala
    m, piezas, cx = construir(cr)
    assert [p["tipo"] for p in piezas] == ["cilindro", "cilindro", "tronco_arcos", "tronco_arcos"] and cx.origen["sala_norte.a"][0] == "supuesto"
    assert m.status().name == "NoError" and m.volume() > 0
    assert not [o for o in ex.ordenes if o["grupo"] == "Preguntas a Pablo"]
