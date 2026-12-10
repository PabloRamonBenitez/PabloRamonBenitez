"""Qué le queda a un edificio (proceso/que_le_queda.py), con un proyecto inventado en una carpeta temporal: las cuentas salen de las
medidas que el 3D enseña, cada pieza dice quién puede conseguir lo que falta, y nada de lo que se enseña lleva códigos de fuentes."""
import json
from legado.proceso_antiguo.que_le_queda import que_le_queda, sin_codigos, _quien


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def test_cuentas_y_quien_puede_conseguir_lo_que_falta(tmp_path):
    bien = [m for var, val in dict(x=0, W=10, y=0, D=5, z=0, zt=3).items() for m in (_m("nave", var, val, "plano", "cota"), _m("nave", var, val, "satelite", "teselas"))]
    T = dict(formato=1, piezas=[dict(id="nave", nombre="Nave", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")],
             medidas=bien + [_m("torre", "x", 2, "F1", "lectura"), _m("torre", "W", 3, "F1", "lectura")], reglas=[])
    json.dump(T, open(tmp_path / "tablero.json", "w")); json.dump(dict(nombre="Edificio de prueba"), open(tmp_path / "edificio.json", "w"))
    json.dump(dict(imagenes=[]), open(tmp_path / "fuentes.json", "w"))
    R = que_le_queda(str(tmp_path))
    assert R["edificio"] == "Edificio de prueba" and R["resumen"]["en_3d"] == 1 and R["resumen"]["fuera"] == ["Torre"]
    assert R["resumen"]["medidas"]["cerrada"] >= 6 and "de" in R["frase"] and "piezas en 3D (falta Torre)" in R["frase"]
    torre = next(p for p in R["piezas"] if p["id"] == "torre")
    assert not torre["en_3d"] and torre["falta_para_3d"] and torre["quien"] != "nada"


def test_sin_codigos_y_quien():
    im = {"F7": dict(id="F7", autor="sin autor (F7)", vista="suelo")}
    assert sin_codigos("La mejor fuente es la foto «F7», y «F7» otra vez; «otra» no se toca.", im) == \
        "La mejor fuente es la foto desde el suelo «F7», y la foto desde el suelo «F7» otra vez; «otra» no se toca."
    assert _quien(dict(herramienta="situar")) == "yo" and _quien(dict(google_earth=True, texto="x")) == "tu"
    assert _quien(dict(falta="una fuente independiente", texto="x")) == "falta_fuente" and _quien(None) == "nada"
