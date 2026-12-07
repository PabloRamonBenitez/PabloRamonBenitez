"""Situar una pieza respecto a otra en una sola foto. Edificio inventado: una caja de 40 × 17 × 55 m de la que se sabe todo (la
referencia), un pabellón cuyo pie está en el suelo a 22 m a la derecha y 30 m detrás, y un cuerpo sobre una cubierta a 12 m de alto."""
import numpy as np
from legado.proceso_antiguo.situar import situar, camara, rayo_a_nivel, encargos, error_de_quien_senala, esquinas_3d
from proceso.abatir import camara_de_caja
from legado.proceso_antiguo.tablero import resolver
from proceso.tests.test_cajas import DOS, TRES, TAM, _px, _caras, _cam, W, D, H

PIEZAS = [dict(id="torre", nombre="Torre", forma="prisma", nivel=1), dict(id="pabellon", nombre="Pabellón", forma="prisma", dentro_de="torre"), dict(id="zocalo", nombre="Zócalo", forma="prisma", dentro_de="torre")]


def _m(p, k, v, g=0.05, f="plano"): return dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=g, fuente=f, metodo="medida")
REF = [_m("torre", "x", 0), _m("torre", "W", W), _m("torre", "y", 0), _m("torre", "D", D), _m("torre", "z", 0), _m("torre", "zt", H), _m("zocalo", "zt", 12.0), _m("pabellon", "W", 10.0)]
def _estado(medidas=REF): return resolver(dict(piezas=PIEZAS, medidas=medidas, reglas=[])).informe()


def _sit(P, puntos):
    F, L = _caras(P); return dict(foto="foto_1", mira_desde="delante", epoca="1960", referencia="torre", frente_px=F, lado_px=L, puntos=puntos), camara_de_caja(F, L, TAM)


def test_un_punto_de_altura_conocida_se_situa_con_una_sola_foto():
    for P in (DOS, TRES):                                           # con las verticales corregidas y mirando hacia arriba
        s, c = _sit(P, [dict(pieza="pabellon", punto="pie_delante_izq", px=_px(P, (62.0, 30.0, 0.0)), nivel=dict(pieza="torre", variable="z")),
                        dict(pieza="zocalo", punto="pie_delante_izq", px=_px(P, (45.0, -6.0, 12.0)), nivel=dict(pieza="zocalo", variable="zt"))])
        r, M = situar(s, _estado(), TAM, c["focal"], c["centro"], ruido_caras=0.01, ruido_punto=0.01, n=40)
        assert r["aceptado"] and r["encaje_px"] < 0.5 and np.allclose(r["puntos"][0]["donde"], [62.0, 30.0], atol=0.15) and np.allclose(r["puntos"][1]["donde"], [45.0, -6.0], atol=0.15)
        m = {(x["pieza"], x["variable"]): x for x in M}; assert m[("pabellon", "x")]["mecanismo"] == "situar@foto_1:torre" and m[("pabellon", "x")]["apoyada_en"] == ["medida@plano"] and m[("pabellon", "y")]["epoca"] == "1960"


AEREA = _cam((-35, -70, 50), (25, 12, 8), f=900.0)               # desde arriba y de lado


def _con_ruido(P, veces=25, semilla=5):
    rng = np.random.default_rng(semilla); dentro = 0; anchos = []
    for _ in range(veces):
        F, L = _caras(P); q = np.array(_px(P, (62.0, 30.0, 0.0))) + rng.normal(0, 1.5, 2)
        s = dict(foto="f", mira_desde="delante", referencia="torre", frente_px=(np.array(F) + rng.normal(0, 0.7, (4, 2))).tolist(), lado_px=(np.array(L) + rng.normal(0, 0.7, (4, 2))).tolist(),
                 puntos=[dict(pieza="pabellon", punto="pie_delante_izq", px=q.tolist(), nivel=dict(pieza="torre", variable="z"))])
        c = camara_de_caja(F, L, TAM); r, _ = situar(s, _estado(), TAM, c["focal"], c["centro"], ruido_punto=3.0, n=150); p = r["puntos"][0]
        if not p["aceptado"]: continue
        dentro += p["min"][0] <= 62 <= p["max"][0] and p["min"][1] <= 30 <= p["max"][1]; anchos.append(p["max"][1] - p["min"][1])
    return dentro, float(np.median(anchos))


def test_con_error_al_senalar_la_verdad_cae_dentro_del_margen_y_el_margen_lo_dice():
    dentro, ancho = _con_ruido(AEREA); assert dentro >= 23 and ancho < 8                       # desde arriba: la posición en fondo, con pocos metros de margen
    _, a_ras = _con_ruido(DOS); assert a_ras > 4 * ancho                                       # a ras de calle, el pie de algo lejano casi no se puede situar: y el margen lo dice


def test_si_las_marcas_no_encajan_con_las_medidas_de_la_referencia_no_se_mide_nada():
    s, c = _sit(DOS, [dict(pieza="pabellon", punto="pie_delante_izq", px=_px(DOS, (62.0, 30.0, 0.0)), nivel=dict(pieza="torre", variable="z"))])
    mal = [m if m["id"] != "plano:torre.W" else _m("torre", "W", 60.0) for m in REF]            # el tablero cree que la torre mide 60 m de ancho, y mide 40
    r, M = situar(s, _estado(mal), TAM, c["focal"], c["centro"]); assert not r["aceptado"] and "no encajan" in r["motivo"] and not M
    r, M = situar(s, _estado([m for m in REF if m["id"] != "plano:torre.D"]), TAM, c["focal"], c["centro"]); assert not r["aceptado"] and "D" in r["motivo"]


def test_un_punto_del_otro_extremo_necesita_el_tamano_de_la_pieza_y_si_no_lo_dice():
    s, c = _sit(DOS, [dict(pieza="pabellon", punto="pie_delante_der", px=_px(DOS, (72.0, 30.0, 0.0)), nivel=dict(pieza="torre", variable="z")),
                      dict(pieza="zocalo", punto="pie_delante_der", px=_px(DOS, (50.0, -6.0, 12.0)), nivel=dict(pieza="zocalo", variable="zt"))])
    r, M = situar(s, _estado(), TAM, c["focal"], c["centro"], ruido_caras=0.01, ruido_punto=0.01, n=40); m = {(x["pieza"], x["variable"]): x for x in M}
    assert m[("pabellon", "x")]["min"] <= 62.0 <= m[("pabellon", "x")]["max"]                    # 72 − su ancho de 10
    assert ("zocalo", "x") not in m and "hace falta su ancho" in r["puntos"][1]["notas"][0] and ("zocalo", "y") in m


def test_el_algoritmo_pide_lo_que_falta_en_la_foto_que_sirve_y_aprende_de_quien_senala():
    F = dict(imagenes=[dict(id="calle_hoy", es_el_edificio="si", vista="suelo", partes=["torre", "pabellon"], epoca="hoy"),
                       dict(id="aerea_1960", es_el_edificio="si", vista="aerea_oblicua", partes=["torre", "pabellon", "zocalo"], epoca="1960"),
                       dict(id="detalle", es_el_edificio="si", vista="suelo", partes=["pabellon"], epoca="1960")])
    T = dict(piezas=PIEZAS, medidas=REF, reglas=[], epoca="1960"); E = resolver(T).informe(); enc = encargos(T, E, F)
    e = next(x for x in enc if x["pieza"] == "pabellon"); assert e["referencia"] == "torre" and e["foto"] == "aerea_1960" and e["otras"] == ["calle_hoy"]      # la de la época, y que enseñe las dos piezas
    assert "las dos caras de Torre" in e["marcar"][0] and "Pabellón" in e["texto"] and not e["aviso"]
    sin = [m for m in REF if m["id"] != "plano:torre.D"]; e2 = encargos(dict(T, medidas=sin), resolver(dict(T, medidas=sin)).informe(), F)[0]; assert "antes hay que medir el fondo" in e2["aviso"]
    assert error_de_quien_senala([]) == 3.0 and abs(error_de_quien_senala([0.5, 1.0, 2.0, 2.0, 3.0, 1.0]) - 3.0) < 0.01 and error_de_quien_senala([0.1] * 8) == 1.0


def test_la_fuente_se_calcula_por_lo_que_ensena_de_cada_eje_y_se_dice_por_que():
    from legado.proceso_antiguo.seleccion import elegir, finura
    alz = dict(id="alzado", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["torre", "pabellon"], epoca="1960")
    aer = dict(id="aerea", es_el_edificio="si", vista="aerea_oblicua", partes=["torre", "pabellon"], epoca="1960"); fre = dict(id="de_frente", es_el_edificio="si", vista="suelo", lado="frente", partes=["pabellon"])
    cos = dict(id="de_costado", es_el_edificio="si", vista="suelo", lado="costado", partes=["pabellon"]); F = dict(imagenes=[fre, aer, cos, alz])
    assert finura(alz, "Y") is None and finura(alz, "X") == 0.05 and finura(cos, "Y") < finura(aer, "Y") < finura(fre, "Y")       # un alzado no dice nada del fondo; de costado se ve mejor que en escorzo
    c, fuera = elegir(F, "pabellon", "X", epoca="1960"); assert [x["fuente"] for x in c][:2] == ["alzado", "de_frente"]
    c, fuera = elegir(F, "pabellon", "Y", epoca="1960"); assert c[0]["fuente"] == "de_costado" and any(d["fuente"] == "alzado" and "no enseña nada en fondo" in d["motivo"] for d in fuera)
    # el encargo dice lo que ya está situado y por qué fuente, lo que falta, y por qué no sirve el alzado
    sit = REF + [_m("pabellon", "x", 62.0, f="alzado"), _m("pabellon", "z", 0.0, f="alzado")]; T = dict(piezas=PIEZAS, medidas=sit, reglas=[], epoca="1960")
    e = next(x for x in encargos(T, resolver(T).informe(), F) if x["pieza"] == "pabellon")
    assert e["falta"] == ["y"] and e["foto"] == "aerea" and "ya está situada a lo ancho y en alto: alzado" in e["texto"] and "Falta situarla en fondo" in e["texto"] and "no enseña nada en fondo" in e["texto"]


def test_auditoria_sin_saber_desde_que_lado_esta_tomada_la_foto_no_se_situa_nada():
    s, c = _sit(DOS, [dict(pieza="pabellon", punto="pie_delante_izq", px=_px(DOS, (62.0, 30.0, 0.0)), nivel=dict(pieza="torre", variable="z"))]); s.pop("mira_desde")
    r, M = situar(s, _estado(), TAM, c["focal"], c["centro"]); assert not r["aceptado"] and "en espejo" in r["motivo"] and not M


def test_auditoria_desde_detras_se_situa_bien_si_se_dice_y_en_espejo_si_se_dice_mal():
    P = _cam((75, 87, 50), (20, 8, 10), f=900.0); c8 = lambda q: _px(P, q)                       # la cámara, detrás del edificio
    Ftras = [c8((W, D, 0)), c8((0, D, 0)), c8((0, D, H)), c8((W, D, H))]; Lado = [c8((W, 0, 0)), c8((W, D, 0)), c8((W, D, H)), c8((W, 0, H))]      # cara trasera y costado x = W, como se ven
    Fo, Lo = (Ftras, Lado) if Ftras[0][0] < Lado[0][0] else (Ftras, Lado)
    s = dict(foto="f", mira_desde="detras", referencia="torre", frente_px=Ftras, lado_px=Lado, puntos=[dict(pieza="pabellon", punto="pie_delante_izq", px=c8((62.0, 30.0, 0.0)), nivel=dict(pieza="torre", variable="z"))])
    cc = camara_de_caja(Ftras, Lado, TAM); r, _ = situar(s, _estado(), TAM, cc["focal"], cc["centro"], ruido_caras=0.01, ruido_punto=0.01, n=40)
    assert r["aceptado"] and np.allclose(r["puntos"][0]["donde"], [62.0, 30.0], atol=0.3)
    r2, _ = situar(dict(s, mira_desde="delante"), _estado(), TAM, cc["focal"], cc["centro"], ruido_caras=0.01, ruido_punto=0.01, n=40)
    assert r2["aceptado"] and not np.allclose(r2["puntos"][0]["donde"], [62.0, 30.0], atol=5)   # por eso no se mide sin saberlo


def test_auditoria_un_alzado_trasero_ensena_el_ancho_al_reves_y_el_origen_es_un_convenio():
    from legado.proceso_antiguo.al_tablero import desde_plano
    plano = dict(escala=dict(m_px=0.1, dispersion=0.01), cotas=[], niveles=[]); cajas = {"a": [100, 10, 500, 200], "b": [600, 10, 700, 200]}
    de = lambda desde: {(m["pieza"], m["variable"]): m for m in desde_plano(dict(id="alz", mira_desde=desde, ejes=dict(h="X", v="Y"), piezas=cajas), plano)["medidas"]}
    D, T = de("delante"), de("detras")
    assert D[("a", "x")].get("convenio") and abs(D[("b", "x")]["valor"] - 50.0) < 1e-9                 # visto de frente: b empieza 50 m a la derecha de a
    assert T[("b", "x")].get("convenio") and abs(T[("a", "x")]["valor"] - 20.0) < 1e-9                 # visto desde atrás: el origen lo pone b, y a empieza 20 m más allá
