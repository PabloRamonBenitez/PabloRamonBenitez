"""El 3D del tablero pieza a pieza (proceso/modelo3d.py), con edificios inventados: cada forma sale con las medidas del tablero, una
pieza girada se gira de verdad, lo que no se puede dibujar no se inventa y se dice qué falta, una pieza en una fachada se dibuja en ese
plano, y cada medida dice de dónde sale en palabras, sin códigos."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.tablero import resolver
from legado.proceso_antiguo.modelo3d import piezas, malla_total, de_donde, nombre_fuente


def _m(pieza, var, val, fuente, metodo, **k): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo, **k)
def _bien(pieza, **vals):
    return [m for var, val in vals.items() for m in (_m(pieza, var, val, "plano", "cota_escrita"), _m(pieza, var, val, "satelite", "escala_de_teselas"))]
def _modelo(T): return piezas(T, resolver(T).informe())
def _caja(M, pid):
    p = next(p for p in M["piezas"] if p["id"] == pid); V = np.reshape(p["malla"]["v"], (-1, 3)); return p, V.min(0), V.max(0)


def test_una_caja_y_un_cilindro_salen_con_sus_medidas_y_su_estado():
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="cilindro", variables={"radio": {"eje": "XY"}})],
             medidas=_bien("bloque", x=0, W=10, y=0, D=5, z=0, zt=3) + _bien("torre", xc=20, yc=0, radio=2, z=0, zt=4), reglas=[])
    M = _modelo(T)
    p, lo, hi = _caja(M, "bloque"); assert np.allclose(lo, [0, 0, 0], atol=0.05) and np.allclose(hi, [10, 5, 3], atol=0.05)
    assert p["estado"] == "cerrada" and p["estados"]["tamano"] == "cerrada" and not p["simplificada"]
    p, lo, hi = _caja(M, "torre"); assert np.allclose(lo, [18, -2, 0], atol=0.05) and np.allclose(hi, [22, 2, 4], atol=0.05)
    assert len(malla_total(M).faces) == sum(len(p["malla"]["f"]) // 3 for p in M["piezas"])


def test_una_concha_girada_se_gira_y_baja_hacia_atras():
    def concha(girada):
        T = dict(formato=1, piezas=[dict(id="sala", nombre="Sala", forma="tronco_arcos", girada=girada,
                                         variables={"semiancho": {"eje": "XY"}, "largo": {"eje": "XY"}, "razon_trasera": {"eje": "Z"}})],
                 medidas=_bien("sala", xc=0, yc=0, z=0, H=8, semiancho=4, largo=10, razon_trasera=0.5), reglas=[])
        return _caja(_modelo(T), "sala")
    p, lo, hi = concha(0.0); assert np.allclose(lo[:2], [-4, -5], atol=0.1) and np.allclose(hi, [4, 5, 8], atol=0.1)
    p, lo, hi = concha(90.0); assert np.allclose(lo[:2], [-5, -4], atol=0.1) and np.allclose(hi, [5, 4, 8], atol=0.1)
    V = np.reshape(p["malla"]["v"], (-1, 3)); atras = V[V[:, 0] < -4.9]
    assert abs(atras[:, 2].max() - 4.0) < 0.1                          # el arco trasero, a la mitad de alto (razón 0,5)
    assert not {m["variable"] for m in p["medidas"]} & {"x", "y", "W", "D"}      # en una pieza girada, el ancho y el fondo del tablero no son suyos
    assert p["estados"]["tamano"] == "cerrada"


def test_lo_que_no_se_puede_dibujar_no_se_inventa_y_dice_que_falta():
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma")], medidas=_bien("bloque", x=0, W=10, D=5, z=0, zt=3), reglas=[])
    M = _modelo(T)
    assert not M["piezas"] and M["fuera"][0]["nombre"] == "Bloque" and "posición en fondo" in M["fuera"][0]["falta"]


def test_una_pieza_en_la_fachada_se_dibuja_en_ese_plano_sin_fondo_propio():
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="puerta", nombre="Puerta", forma="prisma", dentro_de="bloque", cara="frente")],
             medidas=_bien("bloque", x=0, W=60, y=0, D=14, z=0, zt=8) + _bien("puerta", x=20, W=4, z=0, zt=3), reglas=[])
    M = _modelo(T)
    p, lo, hi = _caja(M, "puerta")
    assert abs((lo[1] + hi[1]) / 2 - 0.0) < 0.05 and hi[1] - lo[1] < 0.5        # en el plano del frente del bloque
    assert p["simplificada"] and "fachada" in p["simplificada"]
    assert not {m["variable"] for m in p["medidas"]} & {"y", "yc", "D"}          # su fondo lo da la fachada: ni se lista ni cuenta
    assert "niebla" not in p["estados"].values() and p["estados"]["tamano"] == "cerrada"


def test_cada_medida_dice_de_donde_sale_en_palabras():
    imagenes = {"F09": dict(id="F09", autor="sin autor (F09)", vista="suelo"),
                "Fx": dict(id="Fx", autor="https://commons.wikimedia.org/wiki/File:x.jpg (Ana Pérez, CC BY-SA 4.0, 2013)", vista="aerea_oblicua"),
                "ortofoto": dict(id="ortofoto", autor="Esri", vista="cenital")}
    assert nombre_fuente("F09", imagenes) == "la foto desde el suelo «F09»"
    assert nombre_fuente("Fx", imagenes) == "la foto aérea de Ana Pérez (2013)"
    assert nombre_fuente("ortofoto", imagenes) == "la ortofoto de Esri"
    for mec in ("evidencia@F09", "huella@ortofoto", "objeto@Fx", "satelite@bing", "google_earth", "convenio", "anillos@F09:tambor", "caja@Fx", "abatimiento@Fx"):
        t = de_donde(mec, imagenes); assert "@" not in t and "_" not in t, t
    assert de_donde("objeto@Fx", imagenes).startswith("personas o coches")
