"""Pruebas del empaquetador de la pantalla (los datos que lee index.html). La pantalla en sí se prueba con pantalla/prueba_navegador.js."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import cargar
from expediente.matriz import resumen
from pantalla.empaquetar import datos, empaquetar, RAIZ

SALUT = os.path.join(os.path.dirname(__file__), "..", "..", "casos", "salut")
NPZ = os.path.join(os.path.dirname(__file__), "..", "..", "volumen", "modelo_salut.npz")


def test_datos_coinciden_con_la_matriz():
    ex = cargar(SALUT); d = datos(ex, {"F01": "fotos/F01.webp"})
    vivo = {}
    for c in d["celdas"]: vivo[c["vivo"]] = vivo.get(c["vivo"], 0) + 1
    r = resumen(ex)
    assert {k: vivo.get(k, 0) for k in ("OK", "≈", "?", "NO")} == {k: r[k] for k in ("OK", "≈", "?", "NO")}
    assert len(d["celdas"]) == sum(r[k] for k in ("OK", "≈", "?", "NO")) == 224          # las celdas «no se ve» no se envían
    assert d["resumen"] == r and len(d["zonas"]) == 35 and len(d["columnas"]) == 29 and len(d["camaras"]) == 2


def test_toda_celda_caducada_explica_por_que():
    d = datos(cargar(SALUT), {})
    cad = [c for c in d["celdas"] if c["vivo"] == "?"]; assert len(cad) == 56
    for c in cad:
        assert c["cambios"] and all(x["antes"] != x["ahora"] for x in c["cambios"])
    assert all(not c["cambios"] for c in d["celdas"] if c["vivo"] != "?")


def test_la_camara_de_f73_se_marca_no_utilizable():
    cams = {c["evidencia"]: c for c in datos(cargar(SALUT), {})["camaras"]}
    assert cams["F01"]["usable"] is True and cams["F73"]["usable"] is False


def test_no_deja_fotos_dentro_del_repositorio():
    with pytest.raises(SystemExit):
        empaquetar(SALUT, SALUT, os.path.join(RAIZ, "producto", "pantalla_tmp"), NPZ)


@pytest.mark.skipif(not os.path.exists(NPZ), reason="falta volumen/modelo_salut.npz (python volumen/modelo_salut.py)")
def test_empaqueta_fotos_solo_de_evidencias_conocidas(tmp_path):
    fotos = tmp_path / "in"; fotos.mkdir()
    for n in ("ALAMY.png", "F01.webp", "F99.webp", "notas.txt"): (fotos / n).write_bytes(b"x")
    r = empaquetar(SALUT, str(fotos), str(tmp_path / "out"), NPZ)
    d = json.load(open(tmp_path / "out" / "datos.json", encoding="utf-8"))
    assert d["fotos"] == {"Alamy": "fotos/ALAMY.png", "F01": "fotos/F01.webp"} and r["fotos"] == 2
    assert (tmp_path / "out" / "modelo.stl").stat().st_size > 1_000_000 and (tmp_path / "out" / "index.html").exists()
