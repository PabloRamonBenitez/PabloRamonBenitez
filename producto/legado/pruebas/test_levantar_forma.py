"""La flecha entre el tablero y el motor de forma, con edificios INVENTADOS. Primero las piezas (rápidas); después, el comando del
proyecto con una forma ya medida; al final, el camino entero desde un vídeo inventado: tomas → fotos → cámaras → crecer por pasos →
medidas al tablero."""
import json, os
import numpy as np, pytest
from legado.proceso_antiguo import levantar_forma as LF
from legado.proceso_antiguo.tablero import resolver


def m(p, k, v, g, f, **kw): return dict(id=f"{f}:{p}.{k}", pieza=p, variable=k, valor=v, margen=g, fuente=f, metodo="medida", mecanismo=f"medida@{f}", **kw)
def conv(p, k, v=0.0): return dict(id=f"origen:{p}.{k}", pieza=p, variable=k, valor=v, margen=0.0, fuente=None, metodo="origen_de_coordenadas", convenio=True)
def tablero(piezas, medidas): T = dict(formato=1, piezas=piezas, medidas=medidas, reglas=[]); return T, resolver(T).informe()

NAVE = dict(id="nave", nombre="Nave", forma="prisma"); TORRE = dict(id="torre", nombre="Torre", forma="cilindro", variables={"radio": {"eje": "XY"}}); ZOCALO = dict(id="zocalo", nombre="Zócalo", forma="prisma")
def _nave_y_torre(w_de="alzado", xc_torre=30.0, zt_zocalo=0.5, zt_torre=True):
    M = [conv("nave", "x"), conv("nave", "y"), conv("nave", "z"), m("nave", "W", 30, 0.1, w_de), m("nave", "D", 12, 0.1, "planta"), m("nave", "zt", 9, 0.1, "alzado"),
         m("torre", "xc", xc_torre, 0.1, "planta"), m("torre", "yc", 6, 0.1, "planta"), m("torre", "radio", 3, 0.05, "planta"), conv("torre", "z"),
         m("zocalo", "x", -2, 0.1, "planta"), m("zocalo", "W", 40, 0.1, "planta"), m("zocalo", "y", -2, 0.1, "planta"), m("zocalo", "D", 20, 0.1, "planta"), conv("zocalo", "z"), m("zocalo", "zt", zt_zocalo, 0.05, "alzado")]
    return tablero([NAVE, TORRE, ZOCALO], M + ([m("torre", "zt", 21, 0.3, "alzado")] if zt_torre else []))


def test_lo_que_el_tablero_le_da_a_la_forma():
    T, E = _nave_y_torre(); G, notas = LF.magnitudes_del_tablero(T, E)
    assert not notas and G["alto"]["variable"] == ["torre", "zt"] and abs(G["alto"]["min"] - 20.7) < 1e-6 and abs(G["alto"]["max"] - 21.3) < 1e-6
    assert abs(G["largo"]["min"] - 32.617) < 0.01 and abs(G["largo"]["max"] - 33.383) < 0.01 and abs(G["ancho"]["min"] - 11.617) < 0.01     # nave de 30 × 12 con la torre asomando 3 m; el zócalo es suelo
    assert G["largo"]["una"] is None and "medida@planta" in G["largo"]["mecanismos"] and "medida@alzado" in G["largo"]["mecanismos"]       # el ancho de la nave salió del alzado
    G, _ = LF.magnitudes_del_tablero(T, E, suelo="zocalo"); assert abs(G["alto"]["min"] - 20.15) < 1e-6 and abs(G["alto"]["max"] - 20.85) < 1e-6 and G["alto"]["base"] == ["zocalo", "zt"]
    G, notas = LF.magnitudes_del_tablero(*_nave_y_torre(zt_torre=False)); assert not G and "Torre" in notas[0]                               # sin saber lo alto de la torre no hay alto del conjunto
    G, notas = LF.magnitudes_del_tablero(*_nave_y_torre(zt_zocalo=1.7)); assert "alto" in G and "largo" not in G and "Zócalo" in notas[0]    # no se sabe si el zócalo cuenta como edificio
    G, notas = LF.magnitudes_del_tablero(*_nave_y_torre(xc_torre=60.0)); assert "largo" not in G and "una sola mancha" in notas[0]           # dos cuerpos sueltos: la forma solo mide uno


def test_contrastar_con_el_tablero():
    G = {"alto": dict(min=20.75, max=21.25, estado="acotada", mecanismos=["a"], texto="alto"), "largo": dict(min=32.6, max=33.4, estado="cerrada", mecanismos=["p"], texto="largo"),
         "ancho": dict(min=11.6, max=12.4, estado="cerrada", mecanismos=["p"], texto="ancho")}
    k = 0.137; enteras = dict(alto="los dos", largo="los dos", ancho="los dos"); en_parte = dict(alto="los dos", largo="como mucho", ancho="como mucho")
    c = LF.contrastar(dict(alto=21 * k, largo=33 * k, ancho=12 * k), G, enteras); assert c["estado"] == "cuadra" and c["referencia"] == "largo" and c["escala"][0] < 1 / k < c["escala"][1]
    c = LF.contrastar(dict(alto=26 * k, largo=33 * k, ancho=12 * k), G, enteras); assert c["estado"] == "no_cuadra" and [x["nombre"] for x in c["comparaciones"] if not x["cuadra"]] == ["alto"]
    c = LF.contrastar(dict(alto=21 * k, largo=20 * k, ancho=9 * k), G, en_parte); assert c["estado"] == "cuadra" and c["referencia"] == "alto"        # vio solo una parte: más corto no contradice
    assert LF.contrastar(dict(alto=21 * k, largo=40 * k, ancho=9 * k), G, en_parte)["estado"] == "no_cuadra"                                          # más largo de lo que hay, sí
    c = LF.contrastar(dict(alto=21 * k, largo=33 * k, ancho=12 * k), G, dict(alto="como mucho", largo="como mucho", ancho="como mucho")); assert c["estado"] == "sin_contrastar" and "escala" not in c
    c = LF.contrastar(dict(alto=21 * k), {"alto": G["alto"]}, enteras); assert c["estado"] == "sin_contrastar" and c["escala"] and "solo hay una" in c["motivo"]


def test_lo_que_la_forma_le_da_al_tablero():
    """La cota de lo más alto entra apoyada en la medida que dio la escala. Si esa medida comparte fuente con la propia cota (el
    ancho de la nave salió del mismo alzado que el alto de la torre), el tablero no la cuenta como independiente; si no, la cierra."""
    k = 0.137; enteras = dict(alto="los dos", largo="los dos", ancho="los dos")
    for w_de, cierra in (("alzado", False), ("planta", True)):
        T, E = _nave_y_torre(w_de=w_de); G, _ = LF.magnitudes_del_tablero(T, E); u = dict(alto=21.05 * k, largo=33 * k, ancho=12 * k); c = LF.contrastar(u, G, enteras)
        M, fuera = LF.medidas_para_el_tablero(u, G, c, enteras, E, "video_inventado"); assert c["referencia"] == "largo" and len(M) == 1 and M[0]["pieza"] == "torre" and M[0]["variable"] == "zt"
        assert M[0]["mecanismo"] == "forma@video_inventado" and "medida@planta" in M[0]["apoyada_en"] and any("conjunto de varias piezas" in f for f in fuera)
        E2 = resolver(dict(T, medidas=T["medidas"] + M)).informe(); zt = next(v for v in E2["variables"] if v["pieza"] == "torre" and v["variable"] == "zt")
        assert (zt["estado"] == "cerrada") == cierra, (w_de, zt)
    c = LF.contrastar(dict(alto=26 * k, largo=33 * k, ancho=12 * k), G, enteras); M, fuera = LF.medidas_para_el_tablero(dict(alto=26 * k, largo=33 * k, ancho=12 * k), G, c, enteras, E, "v")
    assert M == [] and "no cuadra" in fuera[0]                                                                                                       # si no cuadra, no entra nada


def test_una_sola_pieza_da_sus_propias_medidas():
    P = [dict(id="cupula", nombre="Cúpula", forma="revolucion", variables={"radio": {"eje": "XY"}})]
    T, E = tablero(P, [conv("cupula", "xc"), conv("cupula", "yc"), conv("cupula", "z"), m("cupula", "radio", 10, 0.3, "planta"), m("cupula", "zt", 20, 0.2, "alzado")])
    G, _ = LF.magnitudes_del_tablero(T, E); assert G["largo"]["una"] == dict(pieza="cupula", redonda=True) and abs(G["largo"]["min"] - 19.4) < 1e-6 and G["largo"]["de"] == [["cupula", "radio"]]
    k = 0.21; u = dict(alto=20 * k, largo=20 * k, ancho=20 * k); lados = dict(alto="los dos", largo="los dos", ancho="los dos"); c = LF.contrastar(u, G, lados)
    M, fuera = LF.medidas_para_el_tablero(u, G, c, lados, E, "v"); assert c["referencia"] == "alto" and [(x["pieza"], x["variable"]) for x in M] == [("cupula", "radio")] and abs(M[0]["valor"] - 10) < 0.3
    B = [dict(id="bloque", nombre="Bloque", forma="prisma")]
    T, E = tablero(B, [conv("bloque", "x"), conv("bloque", "y"), conv("bloque", "z"), m("bloque", "W", 40, 0.5, "a"), m("bloque", "D", 15, 0.5, "b"), m("bloque", "zt", 12, 0.1, "c")])
    G, _ = LF.magnitudes_del_tablero(T, E); u = dict(alto=12 * k, largo=40 * k, ancho=15 * k); c = LF.contrastar(u, G, lados); M, _ = LF.medidas_para_el_tablero(u, G, c, lados, E, "v")
    assert c["referencia"] == "alto" and sorted((x["variable"], round(x["valor"])) for x in M) == [("D", 15), ("W", 40)]                             # el mayor es el ancho: lo sabe el tablero


# ---------------------------------------------------------------- el comando del proyecto, con una forma ya medida

def _proyecto(tmp_path, zt_alzado=2.0, medida=True, forma_json=True):
    """Una cúpula inventada (una esfera de radio 1 apoyada en el suelo), su radio medido en planta por dos fuentes, su alto por un
    alzado; un vídeo entre las fuentes; y, si se pide, la forma ya levantada y medida (en sus unidades: 0,37 por metro)."""
    P = [dict(id="cupula", nombre="Cúpula", forma="revolucion", nivel=1, variables={"radio": {"eje": "XY"}})]
    M = [conv("cupula", "xc"), conv("cupula", "yc"), conv("cupula", "z"), m("cupula", "radio", 1.0, 0.03, "planta"), m("cupula", "radio", 1.0, 0.04, "satelite"), m("cupula", "zt", zt_alzado, 0.05, "alzado")]
    json.dump(dict(formato=1, piezas=P, medidas_declaradas=M, reglas=[]), open(tmp_path / "tablero_base.json", "w"))
    im = lambda i, v, **kw: dict(id=i, autor=i, es_el_edificio="si", vista=v, partes=["cupula"], hechos=[], **kw)
    json.dump(dict(formato=1, partes=["cupula"], imagenes=[im("planta", "dibujo", acotado=True, ejes=["X", "Y"]), im("satelite", "cenital"), im("alzado", "dibujo", acotado=True, ejes=["X", "Z"]), im("video", "recorrido")]), open(tmp_path / "fuentes.json", "w"))
    if forma_json: json.dump(dict(formato=1, fuente="video", cada=2, margen=3, escala_fotos=1.0), open(tmp_path / "forma.json", "w"))
    if medida:
        k = 0.37; md = dict(fuente="video", tomas=dict(dentro=["v1_0", "v1_1"], apartadas={"v1_2": "sola no da superficie"}), diario=[], en_unidades=dict(alto=2.0 * k, largo=2.0 * k, ancho=2.0 * k),
                            lados=dict(alto="los dos", largo="los dos", ancho="los dos"), de_pie=dict(fiable=True, por="las cámaras", suelo="el único plano horizontal que se ve", desnivel_camaras=0.1))
        json.dump(dict(formato=1, fuente="video", medido=md), open(tmp_path / "forma_lecturas.json", "w"))
    return str(tmp_path)


def test_el_comando_del_proyecto_lleva_la_forma_al_tablero(tmp_path):
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca, comprobar
    c = _proyecto(tmp_path); r = ejecutar(c); E = json.load(open(tmp_path / "tablero_estado.json"))
    zt = next(v for v in E["variables"] if v["pieza"] == "cupula" and v["variable"] == "zt"); assert zt["estado"] == "cerrada" and "forma@video" in zt["mecanismos"]       # el alto, que solo daba el alzado, queda cerrado
    L = json.load(open(tmp_path / "forma_lecturas.json")); assert L["contraste"]["estado"] == "cuadra" and L["contraste"]["referencia"] == "largo" and "cuadra" in r["forma"]
    assert any(a["tipo"] == "toma_apartada" for a in L["avisos"]) and not any(a["tipo"] == "no_cuadra" for a in L["avisos"])
    J = json.load(open(tmp_path / "jugadas.json")); assert J["forma"]["avisos"] and not any(p["tipo"] == "resolver" and "forma" in p["texto"] for p in J["peticiones"])
    assert any("Forma levantada con «video»" in q["texto"] for q in que_toca(c)) and not any("forma" in x for x in comprobar(c))
    ejecutar(c); E2 = json.load(open(tmp_path / "tablero_estado.json")); assert E2["variables"] == E["variables"]                                     # repetirlo no cambia nada: la forma no se comprueba contra sí misma


def test_si_la_forma_no_cuadra_no_entra_nada_y_se_pide_resolver(tmp_path):
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca
    c = _proyecto(tmp_path, zt_alzado=2.6); ejecutar(c); L = json.load(open(tmp_path / "forma_lecturas.json")); E = json.load(open(tmp_path / "tablero_estado.json"))
    assert L["contraste"]["estado"] == "no_cuadra" and L["medidas"] == [] and any(a["tipo"] == "no_cuadra" and "alto" in a["texto"] for a in L["avisos"])
    assert not any("forma@video" in v["mecanismos"] for v in E["variables"])
    J = json.load(open(tmp_path / "jugadas.json")); assert any(p["tipo"] == "resolver" and "no cuadra con el tablero" in p["texto"] for p in J["peticiones"])
    assert any(q.get("falta") == "decidir" and "no cuadra" in q["texto"] for q in que_toca(c))


def test_la_pasada_pide_levantar_la_forma_o_decir_como_preparar_el_video(tmp_path):
    from legado.proceso_antiguo.proyecto import ejecutar, que_toca, comprobar
    c = _proyecto(tmp_path, medida=False); ejecutar(c); assert any(q.get("herramienta") == "levantar_forma" and q["fuente"] == "video" for q in que_toca(c))
    os.remove(tmp_path / "forma.json"); assert any(q.get("falta") == "cómo preparar el vídeo" for q in que_toca(c)) and any("falta forma.json" in x for x in comprobar(c))


# ---------------------------------------------------------------- el camino entero, desde un vídeo inventado

W, H, F = 320, 240, 350.0
_rng = np.random.default_rng(21)
def _textura(n=1024):
    import cv2
    t = sum(cv2.resize(_rng.random((n // s, n // s)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) / (i + 1) for i, s in enumerate((2, 6, 20, 64)))
    t = (t - t.min()) / (t.max() - t.min()); return (np.dstack([t, np.roll(t, 37, 0), np.roll(t, 91, 1)]) * 255).astype(np.uint8)

def _camara(c, hacia=(0, 0, 0.7)):
    c = np.array(c, float); z = np.array(hacia, float) - c; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); R = np.vstack([x, np.cross(z, x), z]); return R, -R @ c

def _pintar(R, t, TS, TE):
    """Lanza un rayo por píxel contra la cúpula (esfera de radio 1 y centro (0, 0, 1)) y el suelo (z = 0), los dos con dibujo."""
    import cv2
    u, v = np.meshgrid(np.arange(W), np.arange(H)); d = np.dstack([(u - W / 2) / F, (v - H / 2) / F, np.ones_like(u, float)]).reshape(-1, 3) @ R; o = -R.T @ t
    ts = np.where(d[:, 2] < -1e-9, -o[2] / np.minimum(d[:, 2], -1e-9), np.inf); oc = o - [0, 0, 1.0]; a = (d * d).sum(1); b = 2 * d @ oc; cc = oc @ oc - 1; disc = b * b - 4 * a * cc
    te = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf); esf = te < ts; tt = np.minimum(ts, te); X = o + d * tt[:, None]; n = len(TS)
    xs = np.where(esf, (np.arctan2(X[:, 1], X[:, 0]) / (2 * np.pi) + 0.5) * (n - 1), (X[:, 0] / 14 + 0.5) * (n - 1)); ys = np.where(esf, np.arccos(np.clip(X[:, 2] - 1, -1, 1)) / np.pi * (n - 1), (X[:, 1] / 14 + 0.5) * (n - 1))
    ok = np.isfinite(tt) & (xs >= 0) & (xs < n - 1) & (ys >= 0) & (ys < n - 1); mx, my = xs.astype(np.float32).reshape(H, W), ys.astype(np.float32).reshape(H, W)
    img = np.where(esf.reshape(H, W, 1), cv2.remap(TE, mx, my, cv2.INTER_LINEAR), cv2.remap(TS, mx, my, cv2.INTER_LINEAR)); img[~ok.reshape(H, W)] = 0; return img


def test_el_camino_entero_desde_un_video_inventado(tmp_path):
    """Un vídeo inventado de dos tomas: una vuelta y media baja alrededor de la cúpula y, tras un corte, otra más alta que cierra la
    vuelta. Todo lo hace el sistema: cortar en tomas, preparar las fotos, colocar las cámaras, crecer por pasos comprobando contra el
    tablero, medir y llevar al tablero lo que corresponde. Al final, el alto de la cúpula, que solo daba un alzado, queda cerrado."""
    pytest.importorskip("pycolmap")
    from legado.proceso_antiguo.proyecto import ejecutar
    TS, TE = _textura(), _textura(); poses = [_camara((6 * np.cos(np.radians(g)), 6 * np.sin(np.radians(g)), 3.0)) for g in range(0, 201, 4)]
    poses += [_camara((6 * np.cos(np.radians(g)), 6 * np.sin(np.radians(g)), 4.5)) for g in range(160, 381, 4)]; video = [_pintar(R, t, TS, TE) for R, t in poses]
    caso = tmp_path / "caso"; caso.mkdir(); c = _proyecto(caso, medida=False); trabajo = str(tmp_path / "trabajo")
    r = ejecutar(c, forma_trabajo=trabajo, videos=[video])
    lev = json.load(open(os.path.join(trabajo, "forma_levantada.json"))); hecho = json.load(open(os.path.join(trabajo, "colocar.json")))
    assert sorted(os.listdir(os.path.join(trabajo, "img"))) == ["v1_0", "v1_1"]                                                                      # dos tomas: el corte se ha visto
    assert hecho[0]["fotos"] >= 0.9 * sum(len(os.listdir(os.path.join(trabajo, "img", d))) for d in ("v1_0", "v1_1")) and len(hecho[0]["tomas"]) == 2   # y las cámaras de las dos están en un mismo trozo
    assert lev["dentro"] and set(lev["dentro"]) == {"v1_0", "v1_1"} and lev["contrastado"], lev["diario"]
    L = json.load(open(os.path.join(c, "forma_lecturas.json"))); assert L["medido"]["de_pie"]["fiable"] and L["medido"]["lados"]["largo"] == "los dos" and L["contraste"]["estado"] == "cuadra", L
    assert [(x["pieza"], x["variable"]) for x in L["medidas"]] == [("cupula", "zt")] and abs(L["medidas"][0]["valor"] - 2.0) < 0.15, L["medidas"]
    E = json.load(open(os.path.join(c, "tablero_estado.json"))); zt = next(v for v in E["variables"] if v["pieza"] == "cupula" and v["variable"] == "zt")
    assert zt["estado"] == "cerrada" and "forma@video" in zt["mecanismos"] and "cuadra" in r["forma"]
    from legado.proceso_antiguo import forma                                                                                                                        # las cámaras colocadas son las de verdad (salvo escala, giro y sitio)
    cams, _, _, _ = forma.desde_reconstruccion(hecho[0]["modelo"], os.path.join(trabajo, "img"), None, 1.0); verdad = {}
    for d in ("v1_0", "v1_1"):
        for f in sorted(os.listdir(os.path.join(trabajo, "img", d))): verdad[f"{d}/{f}"] = -poses[int(f[1:6])][0].T @ poses[int(f[1:6])][1]
    A = np.array([-c_["R"].T @ c_["t"] for c_ in cams]); B = np.array([verdad[c_["nombre"]] for c_ in cams]); from legado.proceso_antiguo.fotogrametria import _semejanza
    s, Rg, tg = _semejanza(A, B); assert np.median(np.linalg.norm(s * A @ Rg.T + tg - B, axis=1)) < 0.05                                             # 5 cm sobre una vuelta de 12 m
