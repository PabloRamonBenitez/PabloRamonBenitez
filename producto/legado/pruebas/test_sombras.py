"""La sombra como dato. Edificio inventado visto desde un satélite inventado: se generan las marcas con la geometría exacta (visto = pie +
Z·v, sombra = pie + Z·w) y se comprueba que el programa devuelve las alturas sin que nadie le diga v, w ni la escala."""
import math, random
from legado.proceso_antiguo.sombras import alturas, medidas_para_el_tablero
from legado.proceso_antiguo.tablero import resolver

V_, W_ = (0.9, 2.1), (-3.2, 1.4)        # píxeles por metro de altura: inclinación de la vista y sombra. El programa no los conoce
PIES = {"torre": (400, 300), "nave": (150, 520), "tambor": (620, 180), "anexo": (300, 100)}
ALTOS = {"torre": 60.0, "nave": 9.0, "tambor": 22.0, "anexo": 14.0}


def _marca(pieza, tipo, alto=None, sobre=None, ruido=0.0, rng=None):
    px, py = PIES[pieza]; z = ALTOS[pieza] if alto is None else alto
    def mov(x, y):                                                 # cada punto señalado cae a menos de `ruido` píxeles del verdadero
        if not rng: return [x, y]
        a, d = rng.uniform(0, 6.2832), ruido * rng.random() ** 0.5; return [x + d * math.cos(a), y + d * math.sin(a)]
    visto = mov(px + z * V_[0], py + z * V_[1]); sombra = mov(px + z * W_[0], py + z * W_[1])
    return dict(pieza=pieza, tipo=tipo, sobre=sobre, desde=mov(px, py) if tipo == "desplome" else visto, hasta=visto if tipo == "desplome" else sombra)


def test_con_una_altura_conocida_salen_las_demas_sin_escala_ni_hora():
    M = [_marca(p, "sombra") for p in ("torre", "nave", "tambor")]
    R = alturas(M, [(59.5, 60.5), None, None], error_px=1.0)["marcas"]
    assert R[0]["estado"] == "unica_referencia"                                               # la referencia no se mide a sí misma
    for r, p in zip(R[1:], ("nave", "tambor")):
        assert r["estado"] == "medida" and r["h_min"] <= ALTOS[p] <= r["h_max"] and r["h_max"] - r["h_min"] < 2.0


def test_el_desplome_da_lo_mismo_que_la_sombra_por_otro_camino():
    M = [_marca("torre", "desplome"), _marca("tambor", "desplome"), _marca("torre", "sombra"), _marca("tambor", "sombra")]
    R = alturas(M, [(59.5, 60.5), None, (59.5, 60.5), None], error_px=1.0)["marcas"]
    assert all(r["h_min"] <= 22.0 <= r["h_max"] for r in (R[1], R[3])) and R[1]["tipo"] == "desplome"


def test_con_ruido_al_senalar_la_verdad_cae_dentro_del_margen():
    rng = random.Random(7); fallos = 0
    for _ in range(200):
        M = [_marca(p, "sombra", ruido=2.0, rng=rng) for p in ("torre", "nave", "tambor", "anexo")]
        R = alturas(M, [(59.0, 61.0), None, None, None], error_px=2.0)["marcas"]
        fallos += sum(not (r["h_min"] <= ALTOS[r["pieza"]] <= r["h_max"]) for r in R[1:] if r["estado"] == "medida")
    assert fallos == 0


def test_dos_referencias_se_comprueban_una_a_otra():
    M = [_marca(p, "sombra") for p in ("torre", "tambor", "nave")]
    R = alturas(M, [(59.5, 60.5), (21.5, 22.5), None], error_px=1.0)
    assert R["marcas"][0]["estado"] == "medida" and R["marcas"][0]["referencias"] == ["tambor"] and R["marcas"][0]["h_min"] <= 60 <= R["marcas"][0]["h_max"]
    assert not R["avisos"] and not R["marcas"][2]["referencias_discordantes"]
    # si la altura que se creía de una de las dos no es cierta, se nota: no dan la misma constante
    R = alturas(M, [(59.5, 60.5), (29.5, 30.5), None], error_px=1.0)
    assert R["marcas"][2]["referencias_discordantes"] and any("no dan la misma constante" in a for a in R["avisos"])
    assert not (R["marcas"][0]["h_min"] <= 60 <= R["marcas"][0]["h_max"])                     # y la torre, medida desde el tambor, ya no sale 60


def test_una_marca_que_no_es_paralela_se_aparta_y_se_dice():
    M = [_marca(p, "sombra") for p in ("torre", "tambor", "nave")]; mala = _marca("anexo", "sombra"); mala["hasta"] = [mala["desde"][0] + 40, mala["desde"][1] + 30]
    R = alturas(M + [mala], [(59.5, 60.5), None, None, None], error_px=1.0)
    assert R["marcas"][3]["estado"] == "descartada" and "no es paralela" in R["marcas"][3]["motivo"] and R["marcas"][1]["estado"] == "medida"


def test_la_sombra_que_cae_sobre_otra_cubierta_da_la_altura_sobre_ella():
    # el tambor está sobre la nave: su sombra cae en la cubierta de la nave, y mide 22 − 9 = 13 m sobre ella
    M = [_marca("torre", "sombra"), _marca("tambor", "sombra", alto=13.0, sobre="nave")]
    P = [dict(id=p, nombre=p.capitalize(), forma="prisma") for p in ("torre", "nave", "tambor")]
    med = lambda p, k, v, f: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.2, fuente=f, metodo="medida")
    D = dict(piezas=P, reglas=[], medidas=[med("torre", "H", 60, "plano"), med("torre", "z", 0, "plano"), med("nave", "zt", 9, "plano")])
    N, notas = medidas_para_el_tablero(resolver(D).informe(), dict(id="satelite_x", epoca="hoy", error_al_senalar_px=1.0, marcas=M))
    (m,) = N; assert m["pieza"] == "tambor" and m["variable"] == "zt" and m["min"] <= 22.0 <= m["max"] and m["mecanismo"] == "alturas@satelite_x" and m["epoca"] == "hoy"
    assert m["apoyada_en"] == ["medida@plano"] and any("única pieza de altura conocida" in n for n in notas)


def test_lo_sacado_por_sombra_no_cuenta_como_fuente_aparte_de_aquello_en_lo_que_se_apoya():
    P = [dict(id=p, nombre=p.capitalize(), forma="prisma") for p in ("torre", "nave")]
    med = lambda p, k, v, f, g=0.05: dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=g, fuente=f, metodo="medida")
    base = [med("torre", "H", 60, "plano"), med("nave", "H", 9, "plano")]
    M = [_marca("torre", "sombra"), _marca("nave", "sombra")]
    def estado_de_nave(medidas):
        D = dict(piezas=P, reglas=[], medidas=list(medidas)); N, _ = medidas_para_el_tablero(resolver(D).informe(), dict(id="sat", error_al_senalar_px=0.2, marcas=M))
        D["medidas"] += N; return next(v for v in resolver(D).informe()["variables"] if v["pieza"] == "nave" and v["variable"] == "H")
    v = estado_de_nave(base); assert v["estado"] == "acotada" and len(v["mecanismos"]) == 2      # plano + sombra apoyada en el mismo plano: sigue siendo una sola fuente
    # si la altura de la torre viene de otra fuente (un telémetro), la sombra sí es un segundo apoyo para la nave
    v = estado_de_nave([med("torre", "H", 60, "telemetro"), med("nave", "H", 9, "plano")]); assert v["estado"] == "cerrada"
