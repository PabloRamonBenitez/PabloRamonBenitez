"""Abatir una cara con puntos conocidos y medir sobre ella, con un edificio inventado y una cámara de la que el programa no sabe nada.
Bloque de 60 × 14 × 8 m, conocido. Torre en el mismo plano de fachada: de x = 10 a 30 m, de 8 a 48 m de altura. Un portal de 4 × 3 m."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from proceso.abatir import abatir, a_plano, medir_en_cara, esquinas_de_cara, medidas_para_el_tablero
from legado.proceso_antiguo.tablero import resolver


def _camara(pos, mira, f=2600.0, c=(2000.0, 1500.0)):
    """Cámara de agujero. Devuelve una función: puntos 3D → píxeles."""
    pos, mira = np.array(pos, float), np.array(mira, float); z = mira - pos; z /= np.linalg.norm(z)
    x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.vstack([x, y, z])
    def p(P):
        q = (np.atleast_2d(P) - pos) @ R.T; return np.c_[f * q[:, 0] / q[:, 2] + c[0], f * q[:, 1] / q[:, 2] + c[1]]
    return p


def _fachada(h, v): return [h, 0.0, v]                      # el plano de fachada es y = 0: (a lo ancho, altura)
CAM = _camara([95.0, -70.0, 9.0], [25.0, 0.0, 18.0])       # en escorzo, desde la derecha y algo alta
REF_M = [[0, 0], [60, 0], [60, 8], [0, 8]]


def _px(pts, ruido=0.0, semilla=1):
    q = CAM(np.array([_fachada(*p) for p in pts])); return q + np.random.default_rng(semilla).normal(0, ruido, q.shape)


def test_abatir_devuelve_la_verdadera_magnitud_sin_saber_nada_de_la_camara():
    H, err = abatir(_px(REF_M), REF_M); assert err < 1e-4
    portal = a_plano(H, _px([[40, 0], [44, 0], [44, 3], [40, 3]]))
    assert np.abs(portal - np.array([[40, 0], [44, 0], [44, 3], [40, 3]])).max() < 1e-4          # el portal, en metros
    torre = a_plano(H, _px([[10, 20], [30, 20], [20, 48]])); assert abs(torre[1, 0] - torre[0, 0] - 20) < 1e-4 and abs(torre[2, 1] - 48) < 1e-4


def test_el_margen_cubre_el_error_de_senalar_y_crece_al_alejarse_de_la_referencia():
    R = medir_en_cara(_px(REF_M, 1.0), REF_M, _px([[42, 1.5], [20, 48]], 1.0, semilla=2), ruido_px=1.0)
    (lo_p, lo_t), (hi_p, hi_t) = np.array(R["min"]), np.array(R["max"])
    assert lo_p[0] <= 42 <= hi_p[0] and lo_t[1] <= 48 <= hi_t[1]                                  # la verdad cae dentro del margen
    assert (hi_t[1] - lo_t[1]) > 3 * (hi_p[1] - lo_p[1])                                          # 40 m por encima de una referencia de 8 m: mucho más margen


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def test_lo_abatido_entra_en_el_tablero_y_cierra_con_otra_fuente():
    M = []
    for var, val in dict(x=0, W=60, y=0, z=0, zt=8).items(): M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val, "satelite", "escala_de_teselas")]
    M.append(_m("torre", "y", 0.0, "planta_antigua", "cota_escrita"))                                   # se sabe que la torre está en el plano de la fachada
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], medidas=M, reglas=[])
    E = resolver(T).informe(); assert esquinas_de_cara(E["variables"], "torre", "frente") is None                # la torre aún no sirve de referencia
    marcas = [dict(pieza="torre", que="izquierda", px=_px([[10, 20]])[0].tolist()), dict(pieza="torre", que="derecha", px=_px([[30, 20]])[0].tolist()),
              dict(pieza="torre", que="arriba", px=_px([[20, 48]])[0].tolist()), dict(pieza="torre", que="abajo", px=_px([[20, 8]])[0].tolist())]
    nuevas, nota = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), marcas)
    v = {m["variable"]: m for m in nuevas}; assert set(v) == {"x", "W", "z", "zt"}
    assert v["x"]["min"] <= 10 <= v["x"]["max"] and v["W"]["min"] <= 20 <= v["W"]["max"] and v["zt"]["min"] <= 48 <= v["zt"]["max"]
    assert all(m["mecanismo"] == "abatimiento@foto_7:bloque.frente" for m in nuevas)
    T["medidas"] += nuevas; t = resolver(T); assert t.vars[("torre", "W")]["estado"] == "acotada" and t.vars[("torre", "H")]["estado"] == "acotada"   # H sale en cascada
    T["medidas"].append(_m("torre", "W", 20.0, "planta_antigua", "cota_escrita")); assert resolver(T).vars[("torre", "W")]["estado"] == "cerrada"


# ---------- curvas planas ----------
from proceso.abatir import abatir_curva, reconocer_curva


def _arco_circular(cx, r, n=25): t = np.linspace(0, np.pi, n); return np.c_[cx + r * np.cos(t), r * np.sin(t)]
def _arco_parabolico(cx, luz, flecha, n=25): x = np.linspace(-luz / 2, luz / 2, n); return np.c_[cx + x, flecha * (1 - (2 * x / luz) ** 2)]


def test_un_arco_de_fachada_visto_en_escorzo_se_abate_y_se_reconoce():
    """En la foto, el arco de medio punto es un trozo de elipse deformada; abatido, vuelve a ser una circunferencia de 5 m de radio."""
    R = abatir_curva(_px(REF_M), REF_M, _px(_arco_circular(25, 5.0)), ruido_px=0.0, n=5)
    assert R["tipo"] == "circunferencia" and abs(R["parametros"]["radio"] - 5.0) < 0.01 and abs(R["luz_m"] - 10.0) < 0.01 and abs(R["flecha_m"] - 5.0) < 0.01
    P = abatir_curva(_px(REF_M), REF_M, _px(_arco_parabolico(45, 12.0, 6.0)), ruido_px=0.0, n=5)
    assert P["tipo"] == "parabola" and abs(P["luz_m"] - 12.0) < 0.01 and abs(P["flecha_m"] - 6.0) < 0.01 and P["candidatos"]["circunferencia"] > 5 * P["candidatos"]["parabola"]


def test_con_error_al_senalar_sigue_siendo_circunferencia_y_el_margen_cubre_el_radio():
    R = abatir_curva(_px(REF_M, 1.0), REF_M, _px(_arco_circular(25, 5.0), 1.0, semilla=3), ruido_px=1.0)
    assert R["tipo"] == "circunferencia" and R["margenes"]["radio"][0] <= 5.0 <= R["margenes"]["radio"][1] and R["margenes"]["radio"][1] - R["margenes"]["radio"][0] < 1.5


def test_un_circulo_del_suelo_se_ve_elipse_y_abatido_es_circulo():
    suelo = lambda pts: CAM(np.array([[p[0], p[1], 0.0] for p in pts]))                                  # ahora el plano es el suelo (a lo ancho, en fondo)
    ref = [[0, -30], [60, -30], [60, -5], [0, -5]]; t = np.linspace(0.3, 2.6, 30); anillo = np.c_[30 + 9 * np.cos(t), -18 + 9 * np.sin(t)]
    R = abatir_curva(suelo(ref), ref, suelo(anillo), ruido_px=0.0, n=5)
    assert R["tipo"] == "circunferencia" and abs(R["parametros"]["radio"] - 9.0) < 0.01 and np.abs(np.array(R["parametros"]["centro"]) - [30, -18]).max() < 0.01


def test_gana_la_curva_mas_simple_que_explica_los_puntos():
    x = np.linspace(0, 10, 20); assert reconocer_curva(np.c_[x, 0.5 * x + 1])["tipo"] == "recta"
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False); assert reconocer_curva(np.c_[8 * np.cos(t), 3 * np.sin(t)])["tipo"] == "elipse"
    assert reconocer_curva(np.c_[4 * np.cos(t), 4 * np.sin(t)])["tipo"] == "circunferencia"            # un círculo también es una elipse: gana lo simple


def test_un_abatimiento_guardado_en_el_proyecto_entra_solo_en_el_tablero(tmp_path):
    import json
    from legado.proceso_antiguo.al_tablero import construir
    M = []
    for var, val in dict(x=0, W=60, z=0, zt=8).items(): M.append(dict(_m("bloque", var, val, "plano", "cota_escrita")))
    json.dump(dict(piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    (tmp_path / "planos.json").write_text('{"planos": []}')
    marcas = [dict(pieza="torre", que="izquierda", px=_px([[10, 20]])[0].tolist()), dict(pieza="torre", que="derecha", px=_px([[30, 20]])[0].tolist()), dict(pieza="torre", que="arriba", px=_px([[20, 48]])[0].tolist())]
    json.dump(dict(abatimientos=[dict(foto="foto_7", pieza="bloque", cara_del_tablero="frente", referencia_px=_px(REF_M).tolist(), marcas=marcas)]), open(tmp_path / "abatimientos.json", "w"))
    T = construir(str(tmp_path)); assert not [m for m in T["medidas"] if m["pieza"] == "torre"]            # sin esquinas conocidas no hay nada que abatir
    json.dump(dict(piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], reglas=[], medidas_declaradas=M), open(tmp_path / "tablero_base.json", "w"))
    T = construir(str(tmp_path)); v = {m["variable"]: m for m in T["medidas"] if m["pieza"] == "torre"}
    assert set(v) == {"x", "W", "zt"} and v["W"]["min"] <= 20 <= v["W"]["max"] and v["zt"]["min"] <= 48 <= v["zt"]["max"]


# ---------- de una cara a la contigua ----------
from proceso.abatir import proporcion_de_rectangulo, lado_por_charnela
TAM = (4000, 3000)                                          # la cámara inventada mira por el centro de una imagen de 4000 × 3000


def _cubierta(pts): return CAM(np.array([[p[0], p[1], 8.0] for p in pts]))       # la cubierta del bloque, a 8 m: (a lo ancho, en fondo)
CAM_ALTA = _camara([95.0, -70.0, 45.0], [25.0, 5.0, 8.0])                        # otra cámara, más alta, para ver la cubierta


def test_el_fondo_sale_de_la_arista_comun_y_el_angulo_recto():
    esq = CAM_ALTA(np.array([[0, 0, 8.0], [60, 0, 8.0], [60, 14, 8.0], [0, 14, 8.0]]))                  # arista de fachada (60 m) y luego el fondo
    r, f = proporcion_de_rectangulo(esq, TAM); assert abs(r - 60 / 14) < 1e-6 and abs(f - 2600) < 1e-3   # recupera también la focal, sin que nadie se la dé
    R = lado_por_charnela(esq, TAM, 60.0, ruido_px=1.0); assert abs(R["valor_m"] - 14.0) < 1e-6 and R["min"] <= 14.0 <= R["max"] and R["max"] - R["min"] < 2.0


def test_si_no_es_un_rectangulo_o_la_foto_esta_recortada_no_da_un_numero_falso_sin_avisar():
    esq = CAM_ALTA(np.array([[0, 0, 8.0], [60, 0, 8.0], [60, 14, 8.0], [0, 14, 8.0]]))
    r_recorte, _ = proporcion_de_rectangulo(esq - [300, 100], (2200, 2000))                             # la misma foto, recortada: el centro ya no es el eje
    assert abs(r_recorte - 60 / 14) > 0.2                                                                # el resultado cambia: por eso hay que saber si es un recorte
    import pytest
    with pytest.raises(ValueError): proporcion_de_rectangulo([[109, 107], [301, 124], [292, 216], [78, 245]], (400, 300))      # este no puede ser un rectángulo
    # OJO: muchos cuadriláteros que no son rectángulos pasan sin error. Esta operación no demuestra que la cara sea rectangular: lo supone.


def test_no_mide_por_abatimiento_lo_que_no_esta_en_el_plano():
    M = []
    for var, val in dict(x=0, W=60, y=0, z=0, zt=8).items(): M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val, "satelite", "escala_de_teselas")]
    P = [dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma"), dict(id="disco", nombre="Disco", forma="revolucion")]
    marcas = [dict(pieza="torre", que="arriba", px=_px([[20, 48]])[0].tolist()), dict(pieza="disco", que="arriba", px=_px([[45, 20]])[0].tolist())]
    f = {p["id"]: p["forma"] for p in P}
    def medir(extra):
        T = dict(formato=1, piezas=P, medidas=M + extra, reglas=[]); return medidas_para_el_tablero(resolver(T).informe(), "foto", "bloque", "frente", _px(REF_M).tolist(), marcas, formas=f)
    N, nota = medir([]); assert [m["pieza"] for m in N] == ["torre"] and N[0].get("supuesto") and "disco" in nota           # no se sabe el fondo de la torre: supuesto; el disco, fuera
    N, _ = medir([_m("torre", "y", 0.0, "planta", "cota_escrita")]); assert not N[0].get("supuesto")                          # en el mismo plano: medida normal
    N, nota = medir([_m("torre", "y", 6.0, "planta", "cota_escrita")]); assert not N and "ninguna" in nota                  # 6 m por detrás: no se mide


# ---------- ¿está recortada la foto? ----------
from proceso.abatir import punto_de_fuga, punto_principal_por_fugas, foto_recortada


def _caja_vista(desplaza=(0, 0)):
    """Cubierta del bloque (60 × 14 m, a 8 m) y dos de sus aristas verticales, vistas por la cámara alta. `desplaza` simula un recorte."""
    esq = CAM_ALTA(np.array([[0, 0, 8.0], [60, 0, 8.0], [60, 14, 8.0], [0, 14, 8.0]])) - desplaza
    vert = [[CAM_ALTA(np.array([[x, y, 0.0]]))[0] - desplaza, CAM_ALTA(np.array([[x, y, 8.0]]))[0] - desplaza] for x, y in ((0, 0), (60, 0), (60, 14))]
    return esq, np.array(vert)


def test_tres_direcciones_de_una_caja_dan_el_eje_de_la_camara():
    esq, vert = _caja_vista(); v1 = punto_de_fuga([[esq[0], esq[1]], [esq[3], esq[2]]]); v2 = punto_de_fuga([[esq[1], esq[2]], [esq[0], esq[3]]])
    c, f = punto_principal_por_fugas(v1, v2, punto_de_fuga(vert)); assert np.abs(c - [2000, 1500]).max() < 0.5 and abs(f - 2600) < 1.0
    assert foto_recortada(c, TAM)[0] is False


def test_detecta_el_recorte_y_corrige_la_medida():
    esq, vert = _caja_vista(desplaza=(300, 100)); tam = (2200, 2000)                                    # la misma foto, recortada y descentrada
    mal = lado_por_charnela(esq, tam, 60.0, ruido_px=0.3); assert abs(mal["valor_m"] - 14.0) > 2.0 and "sin comprobar" in mal["recorte"]   # sin verticales: falla y avisa de que no se ha comprobado
    bien = lado_por_charnela(esq, tam, 60.0, ruido_px=0.3, verticales=vert)
    assert "recortada" in bien["recorte"] and "corregido" in bien["recorte"] and abs(bien["valor_m"] - 14.0) < 0.05 and bien["min"] <= 14.0 <= bien["max"]
    esq, vert = _caja_vista(); ok = lado_por_charnela(esq, TAM, 60.0, ruido_px=0.3, verticales=vert); assert ok["recorte"] == "la foto no está recortada" and abs(ok["valor_m"] - 14.0) < 0.05


def test_una_pieza_declarada_en_la_cara_esta_en_su_plano_y_el_centro_se_mide():
    """Una ventana declarada EN la fachada del bloque está en su plano por definición: lo abatido no sale como supuesto. Con solo su
    centro señalado sale dónde está su centro. Y un margen de más en las esquinas de abajo ensancha lo medido."""
    M = []
    for var, val in dict(x=0, W=60, y=0, z=0, zt=8).items(): M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val, "satelite", "escala_de_teselas")]
    P = [dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="portal", nombre="Portal", forma="prisma", nivel=3, dentro_de="bloque", cara="frente")]
    T = dict(formato=1, piezas=P, medidas=M, reglas=[]); E = resolver(T).informe(); en_cara = {"portal": ("bloque", "frente")}
    marcas = [dict(pieza="portal", que=q, px=_px([pt])[0].tolist()) for q, pt in (("izquierda", [40, 1.5]), ("derecha", [44, 1.5]), ("abajo", [42, 0]), ("arriba", [42, 3]))]
    sin, _ = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), marcas); assert all(m.get("supuesto") for m in sin)               # sin saber que está en la cara: supuesto
    con, _ = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), marcas, en_cara=en_cara); v = {m["variable"]: m for m in con}
    assert not any(m.get("supuesto") for m in con) and v["x"]["min"] <= 40 <= v["x"]["max"] and v["W"]["min"] <= 4 <= v["W"]["max"] and v["zt"]["min"] <= 3 <= v["zt"]["max"]
    c, _ = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), [dict(pieza="portal", que="centro", px=_px([[42, 1.5]])[0].tolist())], en_cara=en_cara)
    assert [m["variable"] for m in c] == ["xc"] and c[0]["min"] <= 42 <= c[0]["max"]
    ancho = lambda ms: next(m["max"] - m["min"] for m in ms if m["variable"] == "zt")
    mas, _ = medidas_para_el_tablero(E, "foto_7", "bloque", "frente", _px(REF_M).tolist(), marcas, en_cara=en_cara, margen_extra_m=[[0, 1.5], [0, 1.5], [0, 0], [0, 0]])
    assert ancho(mas) > 1.5 * ancho(con)


def test_solo_se_abate_sobre_una_cara_con_sus_cuatro_esquinas_medidas_no_supuestas():
    """Auditoría 4, punto 3.3: si el ancho del bloque es solo un supuesto, su fachada no sirve de referencia. Abatir sobre ella daría
    medidas firmes que no lo son (un ancho supuesto acabaría como dato acotado)."""
    from legado.proceso_antiguo.jugadas import caras_listas
    m = lambda p, k, v, f, **x: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente=f, metodo="medida", **x)
    M = [m("bloque", k, v, f) for k, v in dict(x=0, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")] + [m("bloque", "W", 60, "nota", supuesto=True)]
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="ventana", nombre="Ventana", forma="prisma", dentro_de="bloque", cara="frente")], medidas=M, reglas=[])
    E = resolver(T).informe(); V = {(v["pieza"], v["variable"]): v for v in E["variables"]}; assert V[("bloque", "W")]["estado"] == "supuesta"
    assert esquinas_de_cara(E["variables"], "bloque", "frente") is None and esquinas_de_cara(E["variables"], "bloque", "lado") is not None
    assert {c["cara"] for c in caras_listas(E, T["piezas"])} == {"lado"}                                     # ni la fachada ni la cubierta
    M2, aviso = medidas_para_el_tablero(E, "foto", "bloque", "frente", [[0, 100], [600, 100], [600, 20], [0, 20]], [dict(pieza="ventana", que="izquierda", px=[300, 60])])
    assert M2 == [] and "un supuesto no sirve de referencia" in aviso


def test_estar_en_el_mismo_plano_se_contesta_igual_tome_la_referencia_que_tome():
    """Auditoría 4, punto 3.4: la torre está al menos 10 m detrás de la fachada del bloque (solo se sabe ese límite). «¿La torre está en
    el plano de la fachada del bloque?» y «¿el bloque está en el plano de la fachada de la torre?» tienen que contestar lo mismo: no."""
    from proceso.abatir import mismo_plano
    m = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.05, fuente=f, metodo="medida")
    M = [m("bloque", k, v, f) for k, v in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items() for f in ("plano", "satelite")] + [m("torre", k, v, f) for k, v in dict(x=20, W=10, z=0, zt=40).items() for f in ("plano", "satelite")]
    detras = dict(tipo="lineal", terminos=[[["torre", "y"], 1], [["bloque", "y"], -1]], min=10, comprobada=True, texto="la torre está al menos 10 m detrás")
    T = dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], medidas=M, reglas=[detras])
    E = resolver(T).informe()
    assert mismo_plano(E["variables"], "bloque", "frente", "torre")[0] == "no" and mismo_plano(E["variables"], "torre", "frente", "bloque")[0] == "no"
    formas = {"bloque": "prisma", "torre": "prisma", "disco": "cilindro"}; en_cara = {"puerta": ("bloque", "frente"), "rotulo": ("bloque", "frente")}
    assert mismo_plano(E["variables"], "disco", "frente", "bloque", formas)[0] == "no" and mismo_plano(E["variables"], "bloque", "frente", "disco", formas)[0] == "no"
    assert mismo_plano(E["variables"], "puerta", "frente", "bloque", en_cara=en_cara)[0] == "si" and mismo_plano(E["variables"], "bloque", "frente", "puerta", en_cara=en_cara)[0] == "si"
    assert mismo_plano(E["variables"], "puerta", "frente", "rotulo", en_cara=en_cara)[0] == "si"           # dos piezas de la misma fachada
