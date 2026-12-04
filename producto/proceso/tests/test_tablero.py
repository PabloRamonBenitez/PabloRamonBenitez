"""El tablero (capa 1) con un edificio inventado: un bloque bajo, una torre que apoya en él y una sala gemela de otra.
Medidas verdaderas: bloque 60 × 14 × 8 m; torre 20 × 14 × 40 m sobre el bloque (cota superior 48); salas A y B iguales, de 6 m de alto."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.tablero import resolver


def _m(i, pieza, var, valor, margen, fuente, metodo, **k): return dict(id=i, pieza=pieza, variable=var, valor=valor, margen=margen, fuente=fuente, metodo=metodo, **k)


def _datos():
    return dict(formato=1,
        piezas=[dict(id="bloque", nombre="Bloque bajo"), dict(id="torre", nombre="Torre"), dict(id="sala_a", nombre="Sala A"), dict(id="sala_b", nombre="Sala B"),
                dict(id="t1", nombre="Tramo 1", solo=["W"]), dict(id="t2", nombre="Tramo 2", solo=["W"])],
        medidas=[_m("m1", "bloque", "z", 0.0, 0.05, "alzado", "nivel_escrito"),
                 _m("m2", "bloque", "zt", 8.0, 0.05, "alzado", "nivel_escrito"),
                 _m("m3", "torre", "zt", 48.0, 0.05, "alzado", "nivel_escrito"),
                 _m("m4", "t1", "W", 25.0, 0.02, "alzado", "cota_escrita"), _m("m5", "t2", "W", 35.0, 0.02, "alzado", "cota_escrita"),
                 _m("m6", "bloque", "W", 60.4, 0.6, "satelite", "escala_de_teselas"),
                 _m("m7", "sala_a", "H", 6.1, 0.4, "foto_3", "objeto_de_escala"),
                 _m("m8", "bloque", "D", 14.0, 0.6, "satelite", "escala_de_teselas")],
        reglas=[dict(tipo="apoya_sobre", pieza="torre", sobre="bloque"),
                dict(tipo="cadena", partes=[["t1", "W"], ["t2", "W"]], total=["bloque", "W"]),
                dict(tipo="igual", a=["sala_a", "H"], b=["sala_b", "H"])])


def _v(T, p, k): return T.vars[(p, k)]


def test_cascada_apilamiento_identidad_cadena_e_igualdad():
    T = resolver(_datos())
    assert abs(_v(T, "bloque", "H")["lo"] - 7.9) < 1e-6 and abs(_v(T, "bloque", "H")["hi"] - 8.1) < 1e-6          # identidad: alto = 8 − 0
    assert abs(_v(T, "torre", "z")["lo"] - 7.95) < 1e-6                                                              # apoya sobre el bloque
    h = _v(T, "torre", "H"); assert abs((h["lo"] + h["hi"]) / 2 - 40.0) < 1e-6 and h["hi"] - h["lo"] < 0.25          # nadie midió el alto de la torre: sale en cascada
    w = _v(T, "bloque", "W"); assert 59.9 < w["lo"] and w["hi"] < 60.1                                               # la cadena 25 + 35 estrecha lo del satélite
    b = _v(T, "sala_b", "H"); assert abs(b["lo"] - 5.7) < 1e-6 and b["estado"] == "acotada"                          # la gemela hereda la medida
    assert len(T.cascada) >= 5 and not T.minas


def test_cerrar_exige_dos_mecanismos_distintos():
    T = resolver(_datos())
    assert _v(T, "bloque", "W")["estado"] == "cerrada"            # cotas escritas del alzado + escala del satélite: dos mecanismos
    assert _v(T, "bloque", "H")["estado"] == "acotada"            # dos niveles del mismo plano: un solo mecanismo
    d = _datos(); d["medidas"].append(_m("m9", "bloque", "D", 14.2, 0.1, "satelite", "escala_de_teselas")); T = resolver(d)
    assert _v(T, "bloque", "D")["estado"] == "acotada"            # dos lecturas de la misma vista y el mismo método: siguen siendo una
    d["medidas"].append(_m("m10", "bloque", "D", 14.1, 0.1, "planta", "cota_escrita")); T = resolver(d)
    assert _v(T, "bloque", "D")["estado"] == "cerrada"


def test_minas_de_medida_y_de_regla():
    d = _datos(); d["medidas"].append(_m("x1", "bloque", "D", 19.0, 0.3, "foto_7", "objeto_de_escala")); T = resolver(d)
    m = [x for x in T.minas if x["tipo"] == "medidas"]; assert len(m) == 1 and m[0]["variable"] == "D"
    d = _datos(); d["medidas"].append(_m("x2", "torre", "H", 55.0, 0.5, "foto_9", "objeto_de_escala")); T = resolver(d)
    r = [x for x in T.minas if x["tipo"] == "regla"]; assert len(r) == 1                                             # 55 no cabe con 48 − 8: una sola mina
    assert ["torre", "H"] in r[0]["variables"] and ["torre", "zt"] in r[0]["variables"] and ["bloque", "zt"] in r[0]["variables"]
    assert "foto_9" in r[0]["texto"] and "alzado" in r[0]["texto"]
    assert abs(sum(_v(T, "torre", "H")[k] for k in ("lo", "hi")) / 2 - 55.0) < 1e-6                                  # se anota, no se corrige


def test_dice_que_eje_falta_y_que_hace_falta_para_verlo():
    T = resolver(_datos()); I = T.informe()
    assert _v(T, "torre", "D")["estado"] == "niebla" and I["libres"]["niebla"]["Y"] >= 1
    j = next(j for j in I["jugadas"] if j.get("pieza") == "torre" and j.get("eje") == "Y")
    assert "fondo" in j["texto"] and "desde arriba" in j["texto"] and not any(c in j["texto"] for c in "_{}[]")
    z = next(j for j in I["jugadas"] if j.get("pieza") == "sala_a" and j.get("eje") == "Z" and j["tipo"] == "acotada"); assert "alzado" in z["texto"]
    assert not any(j.get("pieza") in ("t1", "t2") for j in I["jugadas"]) and len(I["jugadas"]) <= 16


def test_supuesto_no_cierra_y_proporcion_propaga():
    d = _datos(); d["medidas"] += [_m("s1", "sala_a", "W", 9.0, 1.5, None, "oficio", supuesto=True)]
    d["reglas"].append(dict(tipo="proporcion", a=["sala_a", "D"], b=["sala_a", "H"], razon=2.0, margen=0.1)); T = resolver(d)
    assert _v(T, "sala_a", "W")["estado"] == "supuesta"
    f = _v(T, "sala_a", "D"); assert f["lo"] < 12.2 < f["hi"] and f["hi"] - f["lo"] < 3.5 and f["estado"] == "acotada"


def test_el_orden_de_las_medidas_no_cambia_el_resultado():
    a = resolver(_datos()).informe(); d = _datos(); d["medidas"].reverse(); d["reglas"].reverse(); b = resolver(d).informe()
    q = lambda I: sorted((v["pieza"], v["variable"], v["estado"], v["min"], v["max"]) for v in I["variables"])
    assert q(a) == q(b)


def test_un_supuesto_que_choca_se_descarta_y_no_es_mina():
    d = _datos(); d["medidas"].append(_m("s9", "bloque", "H", 5.0, 1.0, "texto", "plantas_por_altura_de_planta", supuesto=True)); T = resolver(d)
    assert not T.minas and len(T.descartes) == 1 and "se descarta" in T.descartes[0]["texto"]
    h = _v(T, "bloque", "H"); assert abs(h["lo"] - 7.9) < 1e-6 and h["estado"] == "acotada"


def test_un_plano_de_proyecto_no_cierra_sin_lo_construido():
    d = _datos()
    for m in d["medidas"]:
        if m["fuente"] == "alzado": m["mecanismo"] = "proyecto:plano@alzado"
    d["medidas"].append(_m("p2", "bloque", "W", 60.0, 0.02, "seccion", "cota_escrita", mecanismo="proyecto:plano@seccion"))
    d["medidas"] = [m for m in d["medidas"] if m["id"] != "m6"]; T = resolver(d)
    assert _v(T, "bloque", "W")["estado"] == "acotada"            # dos planos de proyecto: no basta
    d["medidas"].append(_m("m6", "bloque", "W", 60.4, 0.6, "satelite", "escala_de_teselas")); assert _v(resolver(d), "bloque", "W")["estado"] == "cerrada"


def test_lectura_discordante_no_es_mina_si_la_mayoria_tiene_dos_apoyos():
    d = _datos(); d["medidas"] += [_m("a", "bloque", "D", 14.1, 0.2, "planta", "cota_escrita"), _m("b", "bloque", "D", 19.0, 0.3, "foto_7", "objeto_de_escala")]; T = resolver(d)
    assert not T.minas and len(T.discordancias) == 1 and "foto_7" in T.discordancias[0]["texto"] and _v(T, "bloque", "D")["estado"] == "cerrada"


def test_una_relacion_sin_comprobar_no_cierra_y_el_origen_es_un_convenio():
    P = [dict(id="a", nombre="A"), dict(id="b", nombre="B")]
    M = [_m("1", "a", "H", 10.0, 0.05, "plano", "cota_escrita"), _m("2", "a", "H", 10.02, 0.05, "satelite", "sombra"),
         _m("o", "a", "x", 0.0, 0.0, None, "origen_de_coordenadas", convenio=True)]
    T = resolver(dict(piezas=P, medidas=M, reglas=[dict(tipo="igual", a=["a", "H"], b=["b", "H"])]))
    assert _v(T, "a", "H")["estado"] == "cerrada" and _v(T, "b", "H")["estado"] == "acotada" and _v(T, "a", "x")["estado"] == "cerrada"
    T = resolver(dict(piezas=P, medidas=M, reglas=[dict(tipo="igual", a=["a", "H"], b=["b", "H"], comprobada=True)]))
    assert _v(T, "b", "H")["estado"] == "cerrada"


# ---------- épocas ----------
def _ep(datos, epoca="1970"): return resolver(dict(datos, epoca=epoca))


def test_una_diferencia_entre_epocas_es_un_cambio_no_una_mina():
    P = [dict(id="a", nombre="A")]
    M = [_m("1", "a", "W", 60.0, 0.1, "plano_1970", "cota_escrita", epoca="1970"), _m("2", "a", "W", 40.0, 0.5, "satelite_hoy", "escala_de_teselas", epoca="hoy")]
    T = _ep(dict(piezas=P, medidas=M, reglas=[])); w = _v(T, "a", "W")
    assert not T.minas and len(T.cambios) == 1 and "Ha cambiado" in T.cambios[0]["texto"] and abs(w["lo"] - 59.9) < 1e-6 and w["estado"] == "acotada"
    assert len(resolver(dict(piezas=P, medidas=M, reglas=[])).minas) == 1                              # sin época declarada, lo mismo es una mina


def test_lo_que_solo_se_conoce_por_otra_epoca_se_adopta_pero_no_cierra():
    P = [dict(id="a", nombre="A")]
    M = [_m("1", "a", "D", 14.0, 0.1, "satelite_hoy", "escala_de_teselas", epoca="hoy"), _m("2", "a", "D", 14.05, 0.1, "foto_hoy", "objeto_de_escala", epoca="hoy")]
    T = _ep(dict(piezas=P, medidas=M, reglas=[])); d = _v(T, "a", "D")
    assert d["estado"] == "acotada" and d["otra_epoca"] and abs(d["lo"] - 13.95) < 1e-6                 # dos fuentes de hoy coinciden, pero no son de la época
    j = next(j for j in T.informe()["jugadas"] if j.get("pieza") == "a" and j.get("tipo") == "otra_epoca"); assert "otra época" in j["texto"]


def test_si_lo_de_hoy_coincide_con_lo_de_entonces_cuenta_como_otra_fuente():
    P = [dict(id="a", nombre="A")]
    M = [_m("1", "a", "H", 20.0, 0.1, "plano_1970", "cota_escrita", epoca="1970"), _m("2", "a", "H", 20.05, 0.2, "foto_hoy", "objeto_de_escala", epoca="hoy")]
    T = _ep(dict(piezas=P, medidas=M, reglas=[])); assert _v(T, "a", "H")["estado"] == "cerrada" and not T.cambios


def test_lo_deducido_de_un_dato_de_otra_epoca_tampoco_cierra():
    P = [dict(id="a", nombre="A"), dict(id="b", nombre="B")]
    M = [_m("1", "a", "H", 20.0, 0.05, "s1", "x", epoca="hoy"), _m("2", "a", "H", 20.0, 0.05, "s2", "y", epoca="hoy")]
    T = _ep(dict(piezas=P, medidas=M, reglas=[dict(tipo="igual", a=["a", "H"], b=["b", "H"], comprobada=True)])); assert _v(T, "b", "H")["estado"] == "acotada" and _v(T, "b", "H")["otra_epoca"]


# ---------- relaciones comprobadas, no declaradas ----------
def _dos(ha, hb, regla, extra=()):
    P = [dict(id="a", nombre="A"), dict(id="b", nombre="B"), dict(id="c", nombre="C")]
    M = [_m("1", "a", "H", ha, 0.05, "plano", "cota_escrita"), _m("2", "a", "H", ha, 0.05, "foto", "abatimiento"),
         _m("3", "b", "H", hb, 0.05, "plano2", "cota_escrita"), _m("4", "b", "H", hb, 0.05, "foto2", "abatimiento")] + list(extra)
    return resolver(dict(piezas=P, medidas=M, reglas=regla))


def test_una_relacion_con_datos_a_los_dos_lados_queda_comprobada_y_ya_puede_cerrar():
    R = [dict(tipo="igual", a=["a", "H"], b=["b", "H"]), dict(tipo="igual", a=["b", "H"], b=["c", "H"])]
    T = _dos(10.0, 10.02, R); r = {x["texto"]: x["estado"] for x in T.informe()["relaciones"]}
    assert r["A y B tienen igual H"] == "comprobada" and r["B y C tienen igual H"] == "sin_comprobar"
    assert _v(T, "c", "H")["estado"] == "acotada"                                      # C sale de una relación que aún no se ha podido comprobar


def test_una_relacion_que_las_medidas_incumplen_queda_desmentida_y_no_es_mina():
    T = _dos(10.0, 14.0, [dict(tipo="igual", a=["a", "H"], b=["b", "H"])]); r = T.informe()["relaciones"][0]
    assert r["estado"] == "desmentida" and "diferencia" in r["detalle"] and not T.minas
    assert _v(T, "a", "H")["estado"] == "cerrada" and abs(_v(T, "b", "H")["lo"] - 13.95) < 1e-6     # cada una se queda con lo suyo


def test_compatible_pero_con_margen_ancho_no_basta_para_darla_por_buena():
    P = [dict(id="a", nombre="A"), dict(id="b", nombre="B")]
    M = [_m("1", "a", "H", 10.0, 2.0, "foto", "objeto_de_escala"), _m("2", "b", "H", 11.0, 2.0, "foto2", "objeto_de_escala")]
    T = resolver(dict(piezas=P, medidas=M, reglas=[dict(tipo="igual", a=["a", "H"], b=["b", "H"])])); assert T.informe()["relaciones"][0]["estado"] == "compatible"
