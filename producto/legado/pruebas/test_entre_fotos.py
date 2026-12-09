"""El mismo punto en varias fotos. Edificio inventado: una fachada de 40 × 12 m y, 10 m detrás, una torre. Tres cámaras inventadas."""
import math
import numpy as np, cv2
from legado.proceso_antiguo.entre_fotos import modelo, llevar, radio, crecer, fuera_del_plano, camara_de_cara, en_metros, medir_fuera_del_plano

TAM = (900, 600); F = 800.0; S = 20          # tamaño de la foto, focal y píxeles por metro de la textura de la fachada
ANCHO, ALTO = 40.0, 12.0


def _camara(C, mira):
    C, mira = np.array(C, float), np.array(mira, float); z = (mira - C) / np.linalg.norm(mira - C); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x)
    K = np.array([[F, 0, TAM[0] / 2], [0, F, TAM[1] / 2], [0, 0, 1.0]]); R = np.array([x, y, z]); return K @ np.c_[R, -R @ C]


CAMS = [_camara((14, -45, 6), (20, 0, 6)), _camara((30, -42, 9), (20, 0, 6)), _camara((4, -40, 3), (20, 0, 6))]      # mundo: X a lo ancho, Y hacia atrás, Z en alto


def _px(P, u, v, fondo=0.0):
    x = P @ np.array([u, fondo, v, 1.0]); return x[:2] / x[2]


def _fachada(repetida, semilla=3):
    rng = np.random.default_rng(semilla); T = np.full((int(ALTO * S), int(ANCHO * S)), 120, np.uint8)
    if repetida:                                                   # rejilla de ventanas idénticas cada 4 m
        for i in range(10):
            for j in range(3): cv2.rectangle(T, (i * 80 + 20, j * 80 + 15), (i * 80 + 55, j * 80 + 60), 40, -1)
    for _ in range(4 if repetida else 60):                          # manchas, rótulos, huecos distintos
        x, y = int(rng.integers(0, T.shape[1] - 40)), int(rng.integers(0, T.shape[0] - 30)); cv2.rectangle(T, (x, y), (x + int(rng.integers(8, 40)), y + int(rng.integers(8, 30))), int(rng.integers(0, 255)), -1)
    return T


def _fotos(repetida=False):
    T = _fachada(repetida); Si = np.array([[1 / S, 0, 0], [0, -1 / S, ALTO], [0, 0, 1.0]]); out = []          # píxel de textura → (a lo ancho, en alto)
    for P in CAMS: out.append(cv2.GaussianBlur(cv2.warpPerspective(T, P[:, [0, 2, 3]] @ Si, TAM, borderValue=200), (3, 3), 0))
    return out


def _trio(u, v, fondo=0.0): return tuple(tuple(_px(P, u, v, fondo)) for P in CAMS)


def test_cada_punto_comun_estrecha_donde_buscar_el_siguiente_y_el_circulo_no_miente():
    rng = np.random.default_rng(1); errores = {k: [] for k in (2, 3, 4, 6)}; dentro = total = 0
    for _ in range(60):
        P = [(float(rng.uniform(2, 38)), float(rng.uniform(1, 11))) for _ in range(7)]; obj = _trio(*P[6])
        for k in errores:
            pares = [(_trio(*q)[0], _trio(*q)[1]) for q in P[:k]]; M, _ = modelo(pares); e = float(np.linalg.norm(llevar(M, obj[0]) - np.array(obj[1])))
            errores[k].append(e); total += 1; dentro += e <= radio(pares, obj[0])
    med = {k: float(np.median(v)) for k, v in errores.items()}
    assert med[2] > med[3] > med[4] and med[4] < 0.01 and med[6] < 0.01                      # con cuatro del mismo plano, exacto
    assert dentro / total > 0.9                                                               # el punto está casi siempre dentro del círculo que se dice


def test_de_dos_puntos_senalados_salen_decenas_y_ninguno_falso():
    fotos = _fotos(); R = crecer(fotos, [_trio(12, 4), _trio(26, 8)]); nuevos = R["puntos"][2:]
    Si = lambda p, P: np.linalg.solve(P[:, [0, 2, 3]], np.array([p[0], p[1], 1.0]))           # de la primera foto a la fachada
    falsos = 0
    for p1, p2, p3 in nuevos:
        uv = Si(p1, CAMS[0]); uv = uv[:2] / uv[2]
        falsos += max(math.dist(p2, _px(CAMS[1], *uv)), math.dist(p3, _px(CAMS[2], *uv))) > 2.5
    assert len(nuevos) >= 20 and falsos == 0
    assert any(r["aceptado"] and r["relacion"] == "homografia" for r in R["registro"])


def test_en_una_fachada_de_ventanas_repetidas_prefiere_callar_a_equivocarse():
    fotos = _fotos(repetida=True); R = crecer(fotos, [_trio(12, 4), _trio(26, 8)]); falsos = 0
    for p1, p2, p3 in R["puntos"][2:]:
        uv = np.linalg.solve(CAMS[0][:, [0, 2, 3]], np.array([p1[0], p1[1], 1.0])); uv = uv[:2] / uv[2]
        falsos += max(math.dist(p2, _px(CAMS[1], *uv)), math.dist(p3, _px(CAMS[2], *uv))) > 2.5
    assert falsos == 0 and any("más de un sitio" in (r.get("motivo") or "") for r in R["registro"])


def test_un_punto_que_no_esta_en_la_fachada_se_delata_solo():
    plano = [(_trio(u, v)[0], _trio(u, v)[1]) for u, v in ((2, 1), (38, 1), (38, 11), (2, 11), (20, 6), (9, 8))]
    torre = _trio(30, 16, fondo=10.0); ventana = _trio(15, 7)
    fuera, cuanto = fuera_del_plano(plano, (torre[0], torre[1])); assert fuera and cuanto > 20      # la torre, 10 m detrás, se aparta decenas de píxeles
    assert not fuera_del_plano(plano, (ventana[0], ventana[1]))[0]


def test_con_una_cara_conocida_en_dos_fotos_sale_en_metros_lo_que_esta_fuera_de_ella():
    esq_m = [(0, 0), (ANCHO, 0), (ANCHO, ALTO), (0, ALTO)]; E = [[_px(P, u, v) for u, v in esq_m] for P in CAMS]
    (P1, f1), (P2, f2) = camara_de_cara(E[1], esq_m, TAM), camara_de_cara(E[2], esq_m, TAM); assert abs(f1 - F) < 1 and abs(f2 - F) < 1      # la focal sale sola
    t = _trio(30, 16, fondo=10.0); X = en_metros(P1, P2, t[1], t[2])
    assert abs(X[0] - 30) < 0.01 and abs(X[1] - 16) < 0.01 and abs(-X[2] - 10) < 0.01          # una esquina de la torre: 30 m a lo ancho, 16 de alto, 10 de fondo
    # con 1 píxel de error al señalar: dos fotos bien separadas y en escorzo dan el fondo con ±1,5 m…
    M, _ = medir_fuera_del_plano(E[1], E[2], esq_m, TAM, TAM, t[1], t[2], error_px=1.0)
    assert M["min"][2] <= -10 <= M["max"][2] and M["max"][2] - M["min"][2] < 3
    # …y si una de las dos ve la cara casi de frente, el margen sale varias veces más ancho: lo dice el margen, no hay que adivinarlo
    N, _ = medir_fuera_del_plano(E[0], E[1], esq_m, TAM, TAM, t[0], t[1], error_px=1.0)
    assert N["min"][2] <= -10 <= N["max"][2] and N["max"][2] - N["min"][2] > 2 * (M["max"][2] - M["min"][2])


def test_una_cara_vista_de_frente_no_da_la_focal_y_se_dice():
    P = _camara((20, -45, 6), (20, 0, 6)); esq_m = [(0, 0), (ANCHO, 0), (ANCHO, ALTO), (0, ALTO)]
    Pc, motivo = camara_de_cara([_px(P, u, v) for u, v in esq_m], esq_m, TAM); assert Pc is None and "de frente" in motivo


# ---------- de lo grande a lo pequeño: por dónde se empieza y cómo se sigue ----------
from legado.proceso_antiguo.entre_fotos import orden_de_puntos, cara_de_frente, ritmo
from legado.proceso_antiguo.tablero import resolver

ESQ_M = [(0, 0), (ANCHO, 0), (ANCHO, ALTO), (0, ALTO)]


def test_el_orden_de_los_puntos_sale_de_los_niveles_y_no_del_contraste():
    P = [dict(id="bloque", nombre="Bloque", forma="prisma", nivel=1), dict(id="torre", nombre="Torre", forma="prisma", dentro_de="bloque"),
         dict(id="ventana", nombre="Ventana tipo", forma="prisma", nivel=4, dentro_de="bloque", cara="frente")]
    m = lambda k, v: dict(id=f"plano:bloque.{k}", pieza="bloque", variable=k, valor=v, margen=0.05, fuente="plano", metodo="medida")
    O = orden_de_puntos(resolver(dict(piezas=P, medidas=[], reglas=[])).informe())
    assert [x["pieza"] for x in O["pasos"]] == ["bloque"] * 3 and all(x["como"] == "señalar" for x in O["pasos"]) and len(O["en_espera"]) == 2   # primero, solo el volumen
    O = orden_de_puntos(resolver(dict(piezas=P, medidas=[m("x", 0), m("W", 40), m("z", 0), m("zt", 12)], reglas=[])).informe())
    v = next(x for x in O["pasos"] if x["pieza"] == "ventana"); assert v["como"] == "buscar" and v["cara"] == "frente" and "se buscan dentro de ella" in v["texto"]
    assert [x["nivel"] for x in O["pasos"]] == sorted(x["nivel"] for x in O["pasos"]) and not O["en_espera"]


def test_con_las_cuatro_esquinas_de_la_cara_se_busca_solo_dentro_de_ella():
    fotos = _fotos(); esquinas = [_trio(u, v) for u, v in ESQ_M]; mitad = [_px(CAMS[0], u, v) for u, v in ((0, 0), (20, 0), (20, ALTO), (0, ALTO))]
    R = crecer(fotos, esquinas, dentro=mitad)
    nuevos = R["puntos"][4:]; assert len(nuevos) >= 15
    for p1, _, _ in nuevos:
        uv = np.linalg.solve(CAMS[0][:, [0, 2, 3]], np.array([p1[0], p1[1], 1.0])); assert uv[0] / uv[2] <= 20.5          # ninguno fuera de la media fachada pedida


def test_con_la_cara_de_frente_las_ventanas_repetidas_son_un_ritmo():
    foto = _fotos(repetida=True)[1]; cara = cara_de_frente(foto, [_px(CAMS[1], u, v) for u, v in ESQ_M], ANCHO, ALTO)
    R = ritmo(cara); assert R["a_lo_ancho"] and abs(R["a_lo_ancho"]["cada_m"] - 4.0) <= 0.2 and R["a_lo_ancho"]["veces"] == 10       # diez ventanas, una cada 4 m
    assert R["en_alto"] and abs(R["en_alto"]["cada_m"] - 4.0) <= 0.2
    variada = cara_de_frente(_fotos()[1], [_px(CAMS[1], u, v) for u, v in ESQ_M], ANCHO, ALTO)
    assert ritmo(variada)["a_lo_ancho"] is None                                                # donde no hay repetición, no se inventa
