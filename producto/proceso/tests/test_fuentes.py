"""Clasificar, cruzar y seleccionar fuentes con un edificio inventado: dos alas y un patio."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.fuentes import cargar, seleccionar, hechos, autor, contraste_curador

SIM = {"tipo": "relacion", "rel": "simetria", "entre": ["ala_este", "ala_oeste"]}


def _caso(tmp, imagenes):
    c = tmp / "caso"; c.mkdir()
    json.dump(dict(formato=1, partes=["ala_este", "ala_oeste", "patio"], imagenes=imagenes), open(c / "fuentes.json", "w"))
    return str(c)


def _im(i, a, vista, partes, hechos=(), es="si", **k):
    return dict(id=i, autor=a, fuente="web", vista=vista, partes=list(partes), hechos=list(hechos), es_el_edificio=es, **k)


def test_mismo_autor_cuenta_una_vez_y_simetria_se_cierra_con_dos_autores(tmp_path):
    c = _caso(tmp_path, [_im("a1", "Ana", "suelo", ["ala_este", "ala_oeste"], [SIM]), _im("a2", "ana ", "suelo", ["ala_este", "ala_oeste"], [SIM])])
    h = hechos(cargar(c)); assert h[0]["estado"] == "abierto" and h[0]["fuentes"] == 1
    d = cargar(c); d["imagenes"].append(_im("b1", "Berta", "aerea_oblicua", ["ala_este", "ala_oeste"], [SIM]))
    assert hechos(d)[0]["estado"] == "cerrado"


def test_conteos_distintos_son_mina(tmp_path):
    n = lambda v: {"tipo": "conteo", "parte": "patio", "que": "arcos", "valor": v}
    c = _caso(tmp_path, [_im("a", "Ana", "suelo", ["patio"], [n(5)]), _im("b", "Berta", "suelo", ["patio"], [n(6)])])
    assert hechos(cargar(c))[0]["estado"] == "mina"


def test_la_simetria_cerrada_hace_valer_una_ala_por_la_otra(tmp_path):
    ims = [_im("e1", "Ana", "suelo", ["ala_este"]), _im("e2", "Berta", "suelo", ["ala_este"]),
           _im("x1", "Carla", "aerea_oblicua", ["ala_este|ala_oeste"])]
    sel = seleccionar(cargar(_caso(tmp_path, ims)))
    oeste = next(t for t in sel["tabla"] if t["parte"] == "ala_oeste" and t["uso"] == "alzado")
    assert oeste["fuentes"] == 0                                   # sin simetría, «una de las dos» no cubre ninguna
    ims += [_im("s1", "Dora", "dibujo", ["ala_este", "ala_oeste"], [SIM]), _im("s2", "Eva", "aerea_oblicua", ["ala_este", "ala_oeste"], [SIM])]
    (tmp_path / "otra").mkdir(); sel = seleccionar(cargar(_caso(tmp_path / "otra", ims)))
    oeste = next(t for t in sel["tabla"] if t["parte"] == "ala_oeste" and t["uso"] == "alzado")
    assert oeste["fuentes"] >= 2 and oeste["via"] and sel["equivalencias"]


def test_selecciona_lo_que_hace_falta_y_dice_lo_que_falta(tmp_path):
    ims = [_im(f"r{i}", "Ana", "suelo", ["ala_este"]) for i in range(6)] + [_im("b", "Berta", "suelo", ["ala_este"]),
           _im("c", "Carla", "cenital", ["ala_este", "ala_oeste", "patio"]), _im("d", "Dora", "detalle", ["patio"]),
           _im("n", "Nadie", "suelo", ["patio"], es="no")]
    sel = seleccionar(cargar(_caso(tmp_path, ims)))
    ids = [e["id"] for e in sel["elegidas"]]
    assert sum(1 for i in ids if i.startswith("r")) == 1 and "b" in ids and "c" in ids and "d" not in ids and "n" not in ids
    faltan = {(h["parte"], h["uso"]) for h in sel["huecos"]}
    assert ("patio", "alzado") in faltan and ("ala_este", "alzado") not in faltan and ("patio", "planta") in faltan


def test_autor_desconocido_y_contraste_con_el_curador(tmp_path):
    assert autor({"autor": "", "fuente": "archivo"}) == autor({"autor": None, "fuente": "Archivo"})
    assert autor({"autor": 'nobody@flickr.com ("pepe")'}) == "pepe"
    ims = [_im("a", "Ana", "suelo", ["patio"], curador={"rechazo": "no parece el edificio (sim. 0.6)"}),
           _im("b", "Berta", "suelo", [], es="entorno", curador={"rechazo": None}, nota="otro edificio")]
    t = {x["id"]: x["tipo"] for x in contraste_curador(cargar(_caso(tmp_path, ims)))}
    assert t == {"a": "descartada_por_error", "b": "aceptada_por_error"}


def test_el_proyecto_solo_no_cierra_un_hecho(tmp_path):
    c = _caso(tmp_path, [_im("m", "Archivo", "maqueta", ["ala_este", "ala_oeste"], [SIM]), _im("d", "Delineante", "dibujo", ["ala_este", "ala_oeste"], [SIM])])
    assert hechos(cargar(c))[0]["estado"] == "abierto"
    d = cargar(c); d["imagenes"].append(_im("f", "Fotógrafa", "suelo", ["ala_este", "ala_oeste"], [SIM]))
    assert hechos(d)[0]["estado"] == "cerrado"
