"""Los hechos cruzados entre fotos entran en el tablero como relaciones. Edificio inventado: dos alas, un cuerpo redondo y un patio."""
from legado.proceso_antiguo.al_tablero import desde_hechos
from legado.proceso_antiguo.fuentes import hechos, frase
from legado.proceso_antiguo.tablero import resolver

PIEZAS = {p["id"]: p for p in [dict(id="ala_este", nombre="Ala este", forma="prisma"), dict(id="ala_oeste", nombre="Ala oeste", forma="prisma"),
                               dict(id="tambor", nombre="Tambor", forma="cilindro", variables={"radio": {"eje": "XY"}}), dict(id="zocalo", nombre="Zócalo", forma="prisma"),
                               dict(id="arco", nombre="Arco", forma="rara", variables={"flecha": {"eje": "XY"}})]}


def _fuentes(*por_autor):
    """Cada argumento: (autor, vista, [hechos])."""
    return dict(imagenes=[dict(id=f"i{n}", autor=a, es_el_edificio="si", vista=v, partes=[], hechos=h) for n, (a, v, h) in enumerate(por_autor)])


def _rel(rel, a, b, **kw): return dict(tipo="relacion", rel=rel, entre=[a, b], **kw)


def _tablero(sel, medidas):
    d = desde_hechos(sel, PIEZAS)
    return resolver(dict(piezas=list(PIEZAS.values()), medidas=medidas, reglas=d["reglas"])).informe(), d


def _m(pieza, var, valor, fuente, margen=0.05): return dict(id=f"{fuente}:{pieza}.{var}", pieza=pieza, variable=var, valor=valor, margen=margen, fuente=fuente, metodo="medida")
def _v(I, pieza, var): return next(v for v in I["variables"] if v["pieza"] == pieza and v["variable"] == var)


def test_solo_entran_los_hechos_vistos_por_dos_fuentes():
    S = _rel("simetria", "ala_este", "ala_oeste"); A = _rel("apoya_sobre", "tambor", "zocalo")
    sel = dict(hechos=hechos(_fuentes(("ana", "suelo", [S, A]), ("luis", "aerea_oblicua", [S]))))
    d = desde_hechos(sel, PIEZAS)
    assert {r["grupo"] for r in d["reglas"]} == {"Ala este y ala oeste son simétricas"}
    assert d["fuera"] == ["tambor apoya sobre zocalo: lo ha visto una sola fuente"]
    assert all(r["respaldo"]["fuentes"] == 2 for r in d["reglas"])


def test_la_simetria_pasa_lo_medido_de_una_pieza_a_la_otra_sin_cerrarlo():
    S = _rel("simetria", "ala_este", "ala_oeste")
    I, _ = _tablero(dict(hechos=hechos(_fuentes(("ana", "suelo", [S]), ("luis", "suelo", [S])))), [_m("ala_este", "W", 20, "f1"), _m("ala_este", "W", 20.02, "f2"), _m("ala_este", "H", 9, "f1")])
    assert _v(I, "ala_este", "W")["estado"] == "cerrada"
    w = _v(I, "ala_oeste", "W"); assert w["estado"] == "acotada" and w["por_relacion_sin_comprobar"] and abs(w["min"] - 19.97) < 1e-6
    (h,) = I["relaciones_vistas"]; assert h["estado"] == "sin_comprobar" and h["respaldo"]["fuentes"] == 2


def test_si_las_medidas_desmienten_lo_que_dicen_las_fotos_se_dice_en_que():
    S = _rel("simetria", "ala_este", "ala_oeste")
    I, _ = _tablero(dict(hechos=hechos(_fuentes(("ana", "suelo", [S]), ("luis", "suelo", [S])))),
                    [_m("ala_este", "W", 20, "f1"), _m("ala_oeste", "W", 20.03, "f2"), _m("ala_este", "H", 9, "f1"), _m("ala_oeste", "H", 12, "f2")])
    (h,) = I["relaciones_vistas"]; assert h["estado"] == "desmentida" and h["desmentida_en"] == ["alto"] and h["comprobada_en"] == ["ancho"] and "alto" in h["detalle"]
    assert not I["minas"]


def test_el_orden_importa_en_las_relaciones_con_direccion():
    A, B = _rel("detras_de", "ala_este", "zocalo"), _rel("detras_de", "zocalo", "ala_este")
    hs = hechos(_fuentes(("ana", "suelo", [A]), ("luis", "suelo", [A]), ("eva", "suelo", [B])))
    assert len(hs) == 2 and frase(hs[0]) == "ala este está detrás de zocalo" and hs[0]["estado"] == "cerrado" and hs[1]["estado"] == "abierto"
    I, _ = _tablero(dict(hechos=hs), [_m("zocalo", "y", 0, "f1"), _m("zocalo", "D", 6, "f1")])
    y = _v(I, "ala_este", "y"); assert y["al_menos"] == 5.9 and y["min"] is None and y["estado"] == "niebla"                  # solo se sabe que empieza detrás del zócalo


def test_cualquier_forma_se_situa_igual_por_borde_tamano_y_centro():
    C = _rel("concentrico", "tambor", "zocalo"); V = _rel("sobresale", "tambor", "zocalo", eje="Y")
    hs = hechos(_fuentes(("ana", "aerea_oblicua", [C, V]), ("luis", "cenital", [C, V])))
    M = [_m("zocalo", "x", 0, "f1"), _m("zocalo", "W", 30, "f1"), _m("zocalo", "y", 0, "f1"), _m("zocalo", "D", 10, "f1"), _m("tambor", "radio", 8, "f2")]
    I, d = _tablero(dict(hechos=hs), M); medio = lambda k: (_v(I, "tambor", k)["min"] + _v(I, "tambor", k)["max"]) / 2
    assert abs(medio("xc") - 15) < 1e-6 and abs(medio("yc") - 5) < 1e-6          # el centro del tambor es el del zócalo
    assert abs(medio("W") - 16) < 1e-6 and abs(medio("x") - 7) < 1e-6 and abs(medio("y") + 3) < 1e-6     # y de ahí, con su radio, dónde empieza
    sob = next(r for r in I["relaciones_vistas"] if "sobresale" in r["texto"]); assert sob["texto"] == "Tambor sobresale de zocalo por los dos lados en fondo"
    # con un tambor de radio 3 el hecho «sobresale en fondo» no puede ser: centro en 5, va de 2 a 8, dentro del zócalo (0 a 10)
    M2 = M[:-1] + [_m("tambor", "radio", 3, "f2"), _m("tambor", "yc", 5, "f2")]
    I2, _ = _tablero(dict(hechos=hs), M2); sob = next(r for r in I2["relaciones_vistas"] if "sobresale" in r["texto"]); assert sob["estado"] == "desmentida"


def test_lo_que_no_se_sabe_pasar_a_numeros_se_dice_y_no_se_inventa():
    P = _rel("paralelo", "ala_este", "ala_oeste"); X = _rel("simetria", "ala_este", "torre_que_no_existe"); Q = _rel("detras_de", "arco", "zocalo"); V = _rel("sobresale", "tambor", "zocalo")
    hs = hechos(_fuentes(("ana", "suelo", [P, X, Q, V]), ("luis", "suelo", [P, X, Q, V])))
    d = desde_hechos(dict(hechos=hs), PIEZAS); assert {r["grupo"] for r in d["reglas"]} == {"Arco está detrás de zocalo"} and len(d["fuera"]) == 3     # una forma rara también se sitúa
    f = " | ".join(d["fuera"]); assert "alineadas con los ejes" in f and "no son piezas del tablero" in f and "en qué dirección" in f


def test_un_hecho_solo_de_maqueta_o_dibujo_no_entra():
    S = _rel("igual", "ala_este", "ala_oeste")
    d = desde_hechos(dict(hechos=hechos(_fuentes(("ana", "maqueta", [S]), ("luis", "dibujo", [S])))), PIEZAS)
    assert not d["reglas"] and "una sola fuente" in d["fuera"][0]
