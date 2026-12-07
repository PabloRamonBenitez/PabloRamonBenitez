"""Pruebas del empaquetador de la pantalla (los datos que lee index.html). La pantalla en sí se prueba con pantalla/prueba_navegador.js."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import cargar
from expediente.matriz import resumen
from pantalla.empaquetar import datos, empaquetar, RAIZ

SALUT = os.path.join(os.path.dirname(__file__), "..", "..", "examen", "salut")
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


def test_la_pantalla_lleva_lo_que_toca_y_los_encargos_dicen_que_senalar_y_donde_contestar(tmp_path):
    """La pantalla enseña la misma pasada del buscaminas que el comando del proyecto, y cada encargo con lo que hay que señalar y el
    archivo donde se contesta (o donde decir que no se puede)."""
    import json
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca
    from pantalla.empaquetar import pasada_para_pantalla, tablero_para_pantalla
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.03, fuente=f, metodo="medida")
    P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="ventana", nombre="Ventana", forma="prisma", nivel=3, dentro_de="bloque", cara="frente")]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["bloque", "ventana"], imagenes=[dict(id="foto_7", es_el_edificio="si", vista="suelo", lado="esquina", partes=["bloque", "ventana"])]), open(tmp_path / "fuentes.json", "w"))
    c = str(tmp_path); ejecutar(c)
    A = pasada_para_pantalla(c); assert [a["texto"] for a in A] == [q["texto"] for q in que_toca(c)] and any(a["tipo"] == "toca" for a in A)
    out = tmp_path / "salida"; out.mkdir(); T = tablero_para_pantalla(c, str(out))
    assert T["pasada"] == A and any("Hay que señalar" in e and "abatimientos.json" in e and "no_se_puede.json" in e for e in T["encargos"])
