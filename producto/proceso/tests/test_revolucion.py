"""Un cuerpo redondo como referencia. Torre inventada de anillos sobre un mismo eje: un fuste de radio 8 m entre las cotas 10 y 34, un
tambor de radio 11 con el borde de arriba a 40, y una plaza circular de radio 30 a la cota 1. Cámaras inventadas."""
import numpy as np
from proceso.revolucion import punto_de_contorno, _proyecta, ajustar_camara, anillo, medir_anillos

TAM = (1000, 800)


def _marcas(p, r, z0, z1):
    C = np.array([0.0, -abs(p[0]), p[1]]); f = lambda z, c: _proyecta(p, TAM, punto_de_contorno(C, r, z, c))[0].tolist()
    return {"abajo_izq": f(z0, "izq"), "abajo_der": f(z0, "der"), "arriba_izq": f(z1, "izq"), "arriba_der": f(z1, "der"), "abajo_cerca": f(z0, "cerca"), "arriba_cerca": f(z1, "cerca")}


def _ring(p, r, z): C = np.array([0.0, -abs(p[0]), p[1]]); return [_proyecta(p, TAM, punto_de_contorno(C, r, z, c))[0].tolist() for c in ("izq", "der")]


CALLE = [70.0, 1.7, 0.25, 0.0, 0.03, 900.0]      # a 70 m, a la altura de los ojos, mirando hacia arriba
ALTA = [120.0, 55.0, -0.22, 0.02, -0.04, 1300.0]  # desde un edificio vecino, mirando hacia abajo


def test_de_un_cilindro_conocido_sale_la_camara_sin_decirle_la_focal_ni_la_distancia():
    for p in (CALLE, ALTA):
        c = ajustar_camara(_marcas(p, 8.0, 10.0, 34.0), TAM, 8.0, 10.0, 34.0)
        assert c["error_px"] < 0.2 and abs(c["distancia"] - p[0]) < 0.03 * p[0] and abs(c["altura_de_camara"] - p[1]) < 1.0 and abs(c["focal"] - p[5]) < 0.03 * p[5]


def test_de_otro_anillo_del_mismo_eje_salen_su_radio_y_su_cota_con_dos_puntos():
    for p in (CALLE, ALTA):
        c = ajustar_camara(_marcas(p, 8.0, 10.0, 34.0), TAM, 8.0, 10.0, 34.0)
        i, d = _ring(p, 11.0, 40.0); r, z, e = anillo(c, TAM, i, d); assert abs(r - 11.0) < 0.2 and abs(z - 40.0) < 0.4
        i, d = _ring(p, 30.0, 1.0); r, z, e = anillo(c, TAM, i, d, radio=30.0); assert abs(z - 1.0) < 0.3           # una plaza de radio conocido: sale su cota


def test_con_error_al_senalar_la_verdad_cae_dentro_y_si_la_referencia_no_encaja_no_se_mide():
    i, d = _ring(ALTA, 11.0, 40.0); R = medir_anillos(_marcas(ALTA, 8.0, 10.0, 34.0), TAM, (7.9, 8.1), (9.9, 10.1), (33.9, 34.1), [dict(nombre="tambor", izq=i, der=d)], error_px=1.5, n=60)
    a = R["anillos"][0]; assert R["aceptado"] and a["radio"]["min"] <= 11.0 <= a["radio"]["max"] and a["cota"]["min"] <= 40.0 <= a["cota"]["max"] and a["radio"]["max"] - a["radio"]["min"] < 3
    M = _marcas(ALTA, 8.0, 10.0, 34.0); M["abajo_cerca"] = [M["abajo_cerca"][0] + 60, M["abajo_cerca"][1] - 40]; M["arriba_der"] = [M["arriba_der"][0] + 50, M["arriba_der"][1]]
    R = medir_anillos(M, TAM, (7.9, 8.1), (9.9, 10.1), (33.9, 34.1), [dict(nombre="tambor", izq=i, der=d)], n=10); assert not R["aceptado"] and "no encaja" in R["motivo"]


def test_en_un_proyecto_lo_senalado_entra_en_el_tablero_y_la_pasada_lo_propone(tmp_path):
    import json
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca
    m = lambda p, k, v, f="plano": dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente=f, metodo="medida")
    rd = {"radio": {"eje": "XY"}}; P = [dict(id="fuste", nombre="Fuste", forma="cilindro", variables=rd), dict(id="tambor", nombre="Tambor", forma="cilindro", variables=rd)]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("fuste", "radio", 8.0), m("fuste", "z", 10.0), m("fuste", "zt", 34.0)], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["fuste", "tambor"], imagenes=[dict(id="foto_alta", es_el_edificio="si", vista="aerea_oblicua", partes=["fuste", "tambor"])]), open(tmp_path / "fuentes.json", "w"))
    ejecutar(str(tmp_path)); q = next(x for x in que_toca(str(tmp_path)) if x["pieza"] == "tambor"); assert q["herramienta"] == "medir_anillos" and q["referencia"] == "fuste"
    i, d = _ring(ALTA, 11.0, 40.0)
    json.dump(dict(lecturas=[dict(foto="foto_alta.jpg", tamano=list(TAM), referencia="fuste", marcas=_marcas(ALTA, 8.0, 10.0, 34.0), anillos=[dict(pieza="tambor", borde="arriba", izq=i, der=d)])]), open(tmp_path / "anillos.json", "w"))
    ejecutar(str(tmp_path)); V = {(v["pieza"], v["variable"]): v for v in json.load(open(tmp_path / "tablero_estado.json"))["variables"]}
    r, z = V[("tambor", "radio")], V[("tambor", "zt")]; assert r["estado"] == "acotada" and r["min"] <= 11.0 <= r["max"] and z["min"] <= 40.0 <= z["max"] and r["mecanismos"] == ["anillos@foto_alta:fuste"]


def _plano(p, r, z): C = np.array([0.0, -abs(p[0]), p[1]]); return {c: _proyecta(p, TAM, punto_de_contorno(C, r, z, c))[0].tolist() for c in ("izq", "der", "cerca", "lejos")}


def test_circulos_planos_una_plaza_conocida_da_la_altura_de_la_plataforma_que_tiene_encima():
    from proceso.revolucion import ajustar_conjunto, medir_conjunto
    DRON = [150.0, 90.0, -0.52, 0.01, 0.02, 1100.0]                 # desde lo alto: se ven enteros los dos círculos
    A = [dict(radio=38.0, cota=0.0, marcas=_plano(DRON, 38.0, 0.0)), dict(radio=22.6, cota=None, marcas=_plano(DRON, 22.6, 1.4)), dict(radio=None, cota=None, marcas=_plano(DRON, 9.0, 6.0))]
    R = ajustar_conjunto(A, TAM); assert R["error_px"] < 0.3 and abs(R["anillos"][1]["cota"] - 1.4) < 0.15 and abs(R["anillos"][2]["radio"] - 9.0) < 0.2 and abs(R["anillos"][2]["cota"] - 6.0) < 0.3
    M = medir_conjunto(A, TAM, error_px=1.0, n=40, margenes=[dict(radio=0.05), dict(radio=0.3), {}]); c = M["anillos"][1]["cota"]
    assert M["aceptado"] and c["min"] <= 1.4 <= c["max"] and c["max"] - c["min"] < 4                 # 1,4 m de escalón, visto desde lejos: sale, con el margen que toca


def test_el_cilindro_es_el_mismo_caso_dos_anillos_del_mismo_radio():
    from proceso.revolucion import ajustar_conjunto
    m = _marcas(ALTA, 8.0, 10.0, 34.0); A = [dict(radio=8.0, cota=10.0, marcas=dict(izq=m["abajo_izq"], der=m["abajo_der"], cerca=m["abajo_cerca"])), dict(radio=8.0, cota=34.0, marcas=dict(izq=m["arriba_izq"], der=m["arriba_der"], cerca=m["arriba_cerca"])),
                                                 dict(radio=None, cota=None, marcas=dict(zip(("izq", "der"), _ring(ALTA, 11.0, 40.0))))]
    R = ajustar_conjunto(A, TAM); assert abs(R["anillos"][2]["radio"] - 11.0) < 0.3 and abs(R["anillos"][2]["cota"] - 40.0) < 0.5 and abs(R["camara"]["focal"] - 1300) < 60


def test_en_un_proyecto_una_plaza_de_radio_conocido_da_la_altura_de_lo_que_tiene_encima(tmp_path):
    import json
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca
    rd = {"radio": {"eje": "XY"}}; P = [dict(id="plaza", nombre="Plaza", forma="cilindro", variables=rd), dict(id="plataforma", nombre="Plataforma", forma="cilindro", variables=rd)]
    m = lambda p, k, v: dict(id=f"sat:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente="satelite", metodo="medida")
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=[m("plaza", "radio", 38.0), m("plataforma", "radio", 22.6)], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    json.dump(dict(formato=1, partes=["plaza", "plataforma"], imagenes=[dict(id="dron", es_el_edificio="si", vista="aerea_oblicua", partes=["plaza", "plataforma"])]), open(tmp_path / "fuentes.json", "w"))
    ejecutar(str(tmp_path)); assert next(x for x in que_toca(str(tmp_path)) if x["pieza"] == "plataforma")["herramienta"] == "medir_anillos"
    DRON = [150.0, 90.0, -0.52, 0.01, 0.02, 1100.0]
    json.dump(dict(lecturas=[dict(foto="dron.jpg", tamano=list(TAM), error_al_senalar_px=1.0, conjunto=[dict(pieza="plaza", borde="arriba", cota_convenio=0.0, marcas=_plano(DRON, 38.0, 0.0)), dict(pieza="plataforma", borde="arriba", marcas=_plano(DRON, 22.6, 1.4))])]), open(tmp_path / "anillos.json", "w"))
    ejecutar(str(tmp_path)); V = {(v["pieza"], v["variable"]): v for v in json.load(open(tmp_path / "tablero_estado.json"))["variables"]}; z = V[("plataforma", "zt")]
    assert z["estado"] == "acotada" and z["min"] <= 1.4 <= z["max"]
