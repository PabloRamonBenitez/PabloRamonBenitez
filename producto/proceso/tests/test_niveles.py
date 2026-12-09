"""De lo grande a lo pequeño. Edificio inventado con los cinco niveles: un bloque (volumen fundamental), una torre sobre él (secundario),
un portal en la fachada (hueco), una ventana (ventana) y su marco (carpintería)."""
from legado.proceso_antiguo.tablero import resolver, NIVELES
from legado.proceso_antiguo.jugadas import peticiones, en_espera

PIEZAS = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1),
          dict(id="torre", nombre="Torre", forma="prisma", dentro_de="bloque"),
          dict(id="portal", nombre="Portal", forma="prisma", nivel=3, dentro_de="bloque", cara="frente"),
          dict(id="ventana", nombre="Ventana tipo", forma="prisma", nivel=4, dentro_de="bloque", cara="frente"),
          dict(id="marco", nombre="Marco de la ventana", forma="prisma", dentro_de="ventana", cara="frente")]


def _m(p, k, v, f, g=0.05): return dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=g, fuente=f, metodo="medida")
def _I(medidas): return resolver(dict(piezas=PIEZAS, medidas=medidas, reglas=[])).informe()
def _v(I, p, k): return next(v for v in I["variables"] if v["pieza"] == p and v["variable"] == k)
FACHADA = [_m("bloque", "x", 0, "plano"), _m("bloque", "W", 40, "plano"), _m("bloque", "z", 0, "plano"), _m("bloque", "zt", 12, "plano")]


def test_cada_pieza_sabe_su_nivel_por_lo_declarado_o_por_su_marco():
    N = {n["nivel"]: [p["id"] for p in n["piezas"]] for n in _I([])["niveles"]}
    assert N == {1: ["bloque"], 2: ["torre"], 3: ["portal"], 4: ["ventana"], 5: ["marco"]} and NIVELES[5] == "carpinterías"


def test_sin_el_volumen_no_se_pide_nada_de_lo_demas():
    I = _I([]); T = dict(piezas=PIEZAS, medidas=[]); P = peticiones(T, I)
    assert {p["pieza"] for p in P} == {"bloque"} and all(p["nivel"] == 1 for p in P)                 # solo se pide el volumen fundamental
    assert all(j.get("espera_a") for j in I["jugadas"] if j.get("pieza") != "bloque")
    (e,) = [x for x in en_espera(I) if "Bloque" in x]; assert "Torre" in e and "Portal" in e and "Ventana tipo" in e
    assert any("Marco de la ventana" in x and "Ventana tipo" in x for x in en_espera(I))              # y el marco espera a su ventana


def test_al_atar_la_fachada_se_abre_lo_que_esta_en_ella_y_no_lo_de_mas_abajo():
    I = _I(FACHADA); P = peticiones(dict(piezas=PIEZAS, medidas=FACHADA), I); piden = [p["pieza"] for p in P]
    assert {"torre", "portal", "ventana"} <= set(piden) and "marco" not in piden                      # el marco sigue esperando a la ventana
    niveles = [p["nivel"] for p in P]; assert niveles == sorted(niveles)                               # de lo grande a lo pequeño
    assert next(n for n in I["niveles"] if n["nivel"] == 1)["piezas"][0]["caras_atadas"] == ["frente"]
    b = next(p for p in P if p["pieza"] == "ventana" and p["tipo"] == "buscar"); assert b["para_el_buscador"]["encuadre"] == "de la fachada, de cerca"


def test_lo_que_esta_en_una_cara_cabe_dentro_de_ella():
    I = _I(FACHADA); x = _v(I, "ventana", "x"); assert x["estado"] == "niebla" and x["al_menos"] == -0.05   # solo se sabe que no empieza antes que la fachada
    I = _I(FACHADA + [_m("ventana", "x", 44.0, "foto_3")]); assert I["minas"] and "Ventana tipo" in I["minas"][0]["texto"] and "Bloque" in I["minas"][0]["texto"]
    I = _I(FACHADA + [_m("ventana", "x", 10.0, "foto_3"), _m("ventana", "x", 10.02, "foto_5")])
    x = _v(I, "ventana", "x"); assert x["estado"] == "cerrada" and len(x["mecanismos"]) == 2          # el límite del marco no cuenta como fuente


def test_cada_nivel_pide_su_precision():
    M = FACHADA + [_m("bloque", "D", 14.0, "foto_1", 0.08), _m("bloque", "D", 14.0, "foto_2", 0.08), _m("ventana", "W", 1.2, "foto_1", 0.08), _m("ventana", "W", 1.2, "foto_2", 0.08)]
    I = _I(M); assert _v(I, "bloque", "D")["estado"] == "cerrada" and _v(I, "ventana", "W")["estado"] == "acotada"     # ±8 cm basta para el fondo del bloque, no para una ventana
    I = _I(FACHADA + [_m("ventana", "W", 1.2, "foto_1", 0.03), _m("ventana", "W", 1.2, "foto_2", 0.03)]); assert _v(I, "ventana", "W")["estado"] == "cerrada"


def test_sin_niveles_declarados_todo_sigue_como_antes():
    P = [dict(id="a", nombre="A", forma="prisma"), dict(id="b", nombre="B", forma="prisma")]; I = resolver(dict(piezas=P, medidas=[], reglas=[])).informe()
    assert [n["nivel"] for n in I["niveles"]] == [1] and not any(j.get("espera_a") for j in I["jugadas"])
