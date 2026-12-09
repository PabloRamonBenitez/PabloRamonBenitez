"""El tablero (capa 1) con un edificio inventado: un bloque bajo, una torre que apoya en él y una sala gemela de otra.
Medidas verdaderas: bloque 60 × 14 × 8 m; torre 20 × 14 × 40 m sobre el bloque (cota superior 48); salas A y B iguales, de 6 m de alto."""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.tablero import resolver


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
    # con la relación «apoya sobre» dada por segura, 55 no cabe con 48 − 8: una sola mina, que nombra las medidas de origen
    d = _datos(); d["reglas"][0]["comprobada"] = True; d["medidas"].append(_m("x2", "torre", "H", 55.0, 0.5, "foto_9", "objeto_de_escala")); T = resolver(d)
    r = [x for x in T.minas if x["tipo"] == "regla"]; assert len(r) == 1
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
    assert r["A y B tienen igual alto"] == "comprobada" and r["B y C tienen igual alto"] == "sin_comprobar"
    assert _v(T, "c", "H")["estado"] == "acotada"                                      # C sale de una relación que aún no se ha podido comprobar


def test_una_relacion_que_las_medidas_incumplen_queda_desmentida_y_no_es_mina():
    T = _dos(10.0, 14.0, [dict(tipo="igual", a=["a", "H"], b=["b", "H"])]); r = T.informe()["relaciones"][0]
    assert r["estado"] == "desmentida" and "diferencia" in r["detalle"] and not T.minas
    assert _v(T, "a", "H")["estado"] == "cerrada" and abs(_v(T, "b", "H")["lo"] - 13.95) < 1e-6     # cada una se queda con lo suyo


def test_compatible_pero_con_margen_ancho_no_basta_para_darla_por_buena():
    P = [dict(id="a", nombre="A"), dict(id="b", nombre="B")]
    M = [_m("1", "a", "H", 10.0, 2.0, "foto", "objeto_de_escala"), _m("2", "b", "H", 11.0, 2.0, "foto2", "objeto_de_escala")]
    T = resolver(dict(piezas=P, medidas=M, reglas=[dict(tipo="igual", a=["a", "H"], b=["b", "H"])])); assert T.informe()["relaciones"][0]["estado"] == "compatible"


# ---------- relaciones vistas en las fuentes: desigualdades y hechos de varias ecuaciones ----------
def _alas(medidas, reglas):
    return resolver(dict(piezas=[dict(id="a", nombre="Ala a", forma="prisma"), dict(id="b", nombre="Ala b", forma="prisma")], medidas=medidas, reglas=reglas)).informe()


def _md(pieza, var, valor, fuente, margen=0.05):
    return dict(id=f"{fuente}:{pieza}.{var}", pieza=pieza, variable=var, valor=valor, margen=margen, fuente=fuente, metodo="medida")


def _var(I, pieza, var): return next(v for v in I["variables"] if v["pieza"] == pieza and v["variable"] == var)


def test_una_desigualdad_acota_por_un_lado_y_no_inventa_el_otro():
    I = _alas([_md("b", "zt", 9.0, "f1")], [dict(tipo="lineal", terminos=[[["a", "zt"], 1], [["b", "zt"], -1]], min=0, texto="a llega más alto que b")])
    v = _var(I, "a", "zt"); assert v["al_menos"] == 8.95 and v["min"] is None and v["max"] is None and v["estado"] == "niebla"
    assert any("no baja de 8.95" in c["texto"] for c in I["cascada"])


def test_una_desigualdad_se_comprueba_o_se_desmiente_con_medidas():
    r = [dict(tipo="lineal", terminos=[[["a", "zt"], 1], [["b", "zt"], -1]], min=0, texto="a llega más alto que b")]
    assert _alas([_md("a", "zt", 12.0, "f1"), _md("b", "zt", 9.0, "f2")], r)["relaciones"][0]["estado"] == "comprobada"
    I = _alas([_md("a", "zt", 7.0, "f1"), _md("b", "zt", 9.0, "f2")], r)
    assert I["relaciones"][0]["estado"] == "desmentida" and not I["minas"]                 # no es una mina entre fuentes: la relación no era cierta
    assert _alas([_md("a", "zt", 9.0, "f1", 0.5), _md("b", "zt", 9.0, "f2", 0.5)], r)["relaciones"][0]["estado"] == "compatible"


def test_un_hecho_de_varias_ecuaciones_se_cuenta_como_uno():
    g = dict(grupo="Ala a y ala b son simétricas", respaldo=dict(fuentes=3))
    R = [dict(g, tipo="igual", a=["a", v], b=["b", v], que=q) for v, q in (("W", "ancho"), ("D", "fondo"), ("H", "alto"))]
    M = [_md("a", "W", 20.0, "f1"), _md("b", "W", 20.02, "f2"), _md("a", "H", 9.0, "f1"), _md("b", "H", 12.0, "f2"), _md("a", "D", 8.0, "f1")]
    I = _alas(M, R); (h,) = I["relaciones_vistas"]
    assert h["estado"] == "desmentida" and h["comprobada_en"] == ["ancho"] and h["desmentida_en"] == ["alto"] and h["sin_comprobar_en"] == ["fondo"]
    d = _var(I, "b", "D"); assert d["min"] == 7.95 and d["por_relacion_sin_comprobar"] and d["estado"] == "acotada"   # el fondo pasa a la otra ala, sin cerrar
    assert _var(I, "b", "H")["max"] == 12.05                                                    # lo desmentido no propaga: cada ala conserva su alto


def test_un_supuesto_no_estrecha_un_dato_medido_y_lo_medido_sustituye_al_supuesto():
    R = [dict(tipo="igual", a=["a", "H"], b=["b", "H"])]
    M = [_md("a", "H", 18.0, "f1", 1.5), dict(id="s", pieza="b", variable="H", valor=17.8, margen=0.5, fuente=None, metodo="supuesto", supuesto=True)]
    I = _alas(M, R); a, b = _var(I, "a", "H"), _var(I, "b", "H")
    assert (a["min"], a["max"]) == (16.5, 19.5)                                               # el supuesto (17.3–18.3) no recorta lo medido
    assert (b["min"], b["max"]) == (16.5, 19.5) and b["estado"] == "acotada" and b["por_relacion_sin_comprobar"]
    assert any("en lugar del supuesto" in c["texto"] for c in I["cascada"])


def test_una_relacion_sin_comprobar_no_toca_un_dato_ya_cerrado():
    # a está cerrada por dos fuentes; de b no hay medida; c tiene una, más estrecha. «a = b» y «b = c» no están comprobadas: lo de c llega a b, pero no recorta a
    P = [dict(id=k, nombre=k.upper(), forma="prisma") for k in "abc"]
    R = [dict(tipo="igual", a=["a", "W"], b=["b", "W"]), dict(tipo="igual", a=["b", "W"], b=["c", "W"])]
    M = [_md("a", "W", 20.0, "f1", 0.12), _md("a", "W", 20.02, "f2", 0.12), _md("c", "W", 20.1, "f3", 0.01)]
    I = resolver(dict(piezas=P, medidas=M, reglas=R)).informe(); a = _var(I, "a", "W")
    assert a["estado"] == "cerrada" and not a["por_relacion_sin_comprobar"] and (a["min"], a["max"]) == (19.9, 20.12)
    assert (_var(I, "b", "W")["min"], _var(I, "b", "W")["max"]) == (20.09, 20.11) and _var(I, "b", "W")["estado"] == "acotada"


def test_toda_pieza_se_situa_igual_y_el_radio_fija_el_ancho():
    P = [dict(id="t", nombre="Tambor", forma="cilindro", variables={"radio": {"eje": "XY"}}), dict(id="c", nombre="Caja", forma="prisma")]
    M = [_md("t", "xc", 15.0, "f1"), _md("t", "radio", 8.0, "f1"), _md("c", "x", 2.0, "f1"), _md("c", "W", 10.0, "f1")]
    I = resolver(dict(piezas=P, medidas=M, reglas=[])).informe(); medio = lambda p, k: (_var(I, p, k)["min"] + _var(I, p, k)["max"]) / 2
    assert abs(medio("t", "W") - 16) < 1e-9 and abs(medio("t", "x") - 7) < 1e-9 and abs(medio("c", "xc") - 7) < 1e-9
    assert "centro" not in " ".join(j["texto"] for j in I["jugadas"])                         # el centro no se pide aparte: sale del borde y el tamaño


def test_si_la_relacion_no_es_segura_y_las_medidas_no_la_cumplen_se_duda_de_la_relacion():
    # la misma contradicción, pero la relación solo estaba declarada: no es una mina entre fuentes, es la relación la que no cuadra, y se pide decidir
    d = _datos(); d["medidas"].append(_m("x2", "torre", "H", 55.0, 0.5, "foto_9", "objeto_de_escala")); I = resolver(d).informe()
    assert not I["minas"]; r = next(x for x in I["relaciones"] if x["tipo"] == "apoya_sobre"); assert r["estado"] == "desmentida"
    assert any(j["tipo"] == "relacion" and "apoya sobre" in j["texto"] for j in I["jugadas"])


# ---------- lo que encontró la auditoría del 05/12/2026 (casos mínimos) ----------
def _uno(medidas, piezas=None, reglas=(), epoca=None):
    d = dict(piezas=piezas or [dict(id="a", nombre="A", forma="prisma")], medidas=medidas, reglas=list(reglas))
    if epoca: d["epoca"] = epoca
    return resolver(d).informe()


def test_auditoria_un_dato_deducido_no_cierra_si_aquello_de_lo_que_sale_no_esta_cerrado():
    I = _uno([_md("a", "z", 0.0, "fA", 0.02), _md("a", "H", 10.0, "fB", 0.02)]); assert _var(I, "a", "zt")["estado"] == "acotada"       # nadie ha medido dos veces la cota superior


def test_auditoria_dos_medidas_que_cuelgan_de_la_misma_escala_cuentan_como_una():
    M = [dict(_md("a", "D", 17.0, f, 0.05), mecanismo=f"caja@{f}", apoyada_en=["proyecto:plano@p"]) for f in ("f1", "f2")]
    assert _var(_uno(M), "a", "D")["estado"] == "acotada"


def test_auditoria_un_supuesto_no_estrecha_ni_gana_a_una_medida_y_el_orden_no_importa():
    sup = lambda v, g: dict(id=f"s{v}", pieza="a", variable="W", valor=v, margen=g, fuente=None, metodo="supuesto", supuesto=True)
    w = _var(_uno([_md("a", "W", 10.0, "f1", 2.0), sup(11.5, 1.0)]), "a", "W"); assert (w["min"], w["max"]) == (8.0, 12.0)
    I = _uno([_md("a", "W", 10.0, "f1", 0.5), sup(20.0, 1.0), sup(20.5, 1.0)]); w = _var(I, "a", "W"); assert w["estado"] == "acotada" and (w["min"], w["max"]) == (9.5, 10.5) and not I["minas"] and I["supuestos_descartados"]
    A, B = _md("a", "W", 10.0, "f1", 0.5), _md("a", "W", 20.0, "f2", 0.5)
    for orden in ([A, B], [B, A]):                                                             # dos fuentes que se contradicen: no se elige bando
        I = _uno(orden); w = _var(I, "a", "W"); assert len(I["minas"]) == 1 and (w["min"], w["max"]) == (9.5, 20.5) and w["estado"] == "acotada"


def test_auditoria_dos_lecturas_gruesas_que_se_rozan_no_dan_un_dato_fino_y_la_posicion_no_depende_del_origen():
    assert _var(_uno([_md("a", "W", 10.0, "fA", 1.0), _md("a", "W", 11.95, "fB", 1.0)]), "a", "W")["estado"] == "acotada"
    lejos = [_md("a", "x", 160.0, "fA", 1.5), _md("a", "x", 160.2, "fB", 1.5), _md("a", "W", 5.0, "fA", 0.02)]
    assert _var(_uno(lejos), "a", "x")["estado"] == "acotada"                                  # ±1,5 m no cierra la posición de una pieza de 5 m, esté donde esté


def test_auditoria_dos_fuentes_de_otra_epoca_que_discrepan_son_un_cambio_y_la_epoca_puede_venir_como_numero():
    I = _uno([dict(_md("a", "W", 10.0, "f1"), epoca="hoy"), dict(_md("a", "W", 20.0, "f2"), epoca="2010")], epoca="1971"); assert not I["minas"] and I["cambios_entre_epocas"]
    I = _uno([dict(_md("a", "W", 10.0, "f1"), epoca=1971), dict(_md("a", "W", 10.02, "f2"), epoca="1971")], epoca="1971"); assert _var(I, "a", "W")["estado"] == "cerrada" and not _var(I, "a", "W")["de_otra_epoca"]


def test_una_contradiccion_dice_lo_que_dice_cada_fuente():
    """Encontrado con el tercer edificio: con dos fuentes que empatan, el texto de la contradicción enseñaba para la primera el rango ya
    abierto a las dos (y parecían solaparse). Cada fuente tiene que salir con lo suyo."""
    from legado.proceso_antiguo.tablero import resolver
    m = lambda f, lo, hi: dict(id=f"{f}:banda.z", pieza="banda", variable="z", min=lo, max=hi, valor=(lo + hi) / 2, fuente=f, metodo="medida")
    I = resolver(dict(formato=1, piezas=[dict(id="banda", nombre="Banda", forma="prisma")], medidas=[m("alzado", 6.1, 6.7), m("foto", 3.5, 6.07)], reglas=[])).informe()
    t = I["minas"][0]["texto"]; assert ("6.10–6.70" in t and "3.50–6.07" in t and "3.50–6.70" not in t), t


def test_una_contradiccion_entre_el_dibujo_del_proyecto_y_lo_construido_lo_dice():
    """Auditoría 4, punto 3.2: si un plano del proyecto y una foto de lo construido no coinciden, puede que se construyera distinto de
    como se dibujó. Sigue siendo una contradicción (se anota, no se corrige), pero el texto lo dice."""
    M = [dict(id="alzado:b.zt", pieza="b", variable="zt", valor=8.0, margen=0.1, fuente="alzado", metodo="cota_escrita", mecanismo="proyecto:plano@alzado"),
         dict(id="foto:b.zt", pieza="b", variable="zt", valor=6.0, margen=0.2, fuente="foto", metodo="abatimiento", mecanismo="abatimiento@foto")]
    E = resolver(dict(formato=1, piezas=[dict(id="b", nombre="Bloque", forma="prisma")], medidas=M, reglas=[])).informe()
    m = next(m for m in E["minas"] if m.get("variable") == "zt"); assert m["proyecto_frente_a_obra"] and "dibujo del proyecto" in m["texto"]
    M[1]["mecanismo"] = "proyecto:plano@seccion"                                                          # dos dibujos del proyecto que no coinciden: no es eso
    E = resolver(dict(formato=1, piezas=[dict(id="b", nombre="Bloque", forma="prisma")], medidas=M, reglas=[])).informe()
    m = next(m for m in E["minas"] if m.get("variable") == "zt"); assert not m["proyecto_frente_a_obra"] and "dibujo del proyecto" not in m["texto"]


def test_dos_lecturas_de_la_misma_fuente_que_apenas_se_rozan_no_afinan_el_dato():
    """Dos lecturas de la misma imagen (39,0 ± 1 y 37,1 ± 1) solo coinciden en 0,1 m: cruzarlas daría un radio de 38,0–38,1 m, una
    precisión falsa que además pasaba a lo que se deduce de él (el ancho). Se juntan; y si se solapan de verdad, sí se cruzan."""
    m = lambda i, v, f, mec: dict(id=i, pieza="plaza", variable="radio", valor=v, margen=1.0, fuente=f, metodo="lectura", mecanismo=mec)
    P = [dict(id="plaza", nombre="Plaza", forma="cilindro", variables={"radio": {"eje": "XY"}})]
    E = resolver(dict(formato=1, piezas=P, medidas=[m("a", 39.01, "orto", "evidencia@orto"), m("b", 37.11, "orto", "evidencia@orto")], reglas=[])).informe()
    V = {(v["pieza"], v["variable"]): v for v in E["variables"]}; r, w = V[("plaza", "radio")], V[("plaza", "W")]
    assert abs(r["min"] - 36.11) < 0.01 and abs(r["max"] - 40.01) < 0.01 and w["max"] - w["min"] > 7                      # se juntan; el ancho hereda la duda
    E = resolver(dict(formato=1, piezas=P, medidas=[m("a", 39.0, "orto", "evidencia@orto"), m("b", 38.6, "orto", "evidencia@orto")], reglas=[])).informe()
    r = {(v["pieza"], v["variable"]): v for v in E["variables"]}[("plaza", "radio")]; assert abs(r["min"] - 38.0) < 0.01 and abs(r["max"] - 39.6) < 0.01   # se solapan de verdad: se cruzan
    E = resolver(dict(formato=1, piezas=P, medidas=[m("a", 39.01, "orto", "evidencia@orto"), m("c", 37.11, "bing", "satelite@bing")], reglas=[])).informe()
    r = {(v["pieza"], v["variable"]): v for v in E["variables"]}[("plaza", "radio")]; assert abs(r["max"] - r["min"] - 0.1) < 0.01            # de fuentes distintas, sí se cruzan
