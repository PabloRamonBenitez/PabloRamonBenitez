"""La cadena de mando (proceso/cadena.py): para cada pieza elige fuente y método por vista, el modo de volumen, y compara con el tablero."""
import json, os, sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from proceso import cadena as C


def fuentes():
    im = lambda i, vista, lado=None, partes=("nave",), **k: dict(id=i, es_el_edificio="si", vista=vista, lado=lado, partes=list(partes), **k)
    return dict(partes=["nave", "torre", "puerta"], imagenes=[
        im("frente_1", "suelo", "frente"), im("lado_1", "suelo", "costado"), im("esquina_1", "suelo", "esquina"), im("arriba_1", "cenital"),
        im("obra_1", "obra"), im("sin_lado", "suelo"), im("otra", "suelo", "frente", partes=("torre",)), im("copia", "suelo", "frente", misma_que="frente_1")])


def test_elige_la_fuente_y_el_metodo_de_cada_vista():
    F = fuentes(); P = dict(planos=[dict(id="alzado_1", titulo="Alzado", ejes=dict(h="X", v="Z"), piezas={"nave": [0, 0, 1, 1]})])
    fr = C.fuentes_para_vista(F, P, "nave", "frontal")
    assert [x["fuente"] for x in fr][:2] == ["alzado_1", "frente_1"] and fr[0]["metodo"] == "plano acotado" and fr[1]["metodo"] == "alzado casi de frente"
    assert "esquina_1" in [x["fuente"] for x in fr if x["metodo"] == "abatimiento"]                   # en escorzo: se abate
    assert "obra_1" not in [x["fuente"] for x in fr] and "otra" not in [x["fuente"] for x in fr]       # una foto de obra no mide; otra pieza no cuenta
    assert [x["fuente"] for x in fr].count("frente_1") + [x["fuente"] for x in fr].count("copia") == 1  # la misma foto con dos nombres cuenta una vez
    la = C.fuentes_para_vista(F, P, "nave", "lateral"); assert la[0]["fuente"] == "lado_1" and la[0]["metodo"] == "alzado casi de frente"
    pl = C.fuentes_para_vista(F, P, "nave", "planta"); assert pl[0]["fuente"] == "arriba_1"
    assert any(x["metodo"] == "por clasificar" for x in C.fuentes_para_vista(F, {}, "nave", "frontal"))


def test_modo_de_volumen_segun_la_forma():
    assert C.modo_de_volumen("cilindro", False)[0] == "barrido por la altura"
    assert C.modo_de_volumen("tronco_arcos", True)[0].startswith("cono")                 # una superficie de rectas, no un barrido entre secciones (C77, C18)
    assert "supuesto" in C.modo_de_volumen("tronco_arcos", False)[0]
    assert not any("barrido a lo largo" in C.modo_de_volumen(f, t)[0] for f in ("concha", "cono", "reglada") for t in (True, False))
    assert C.modo_de_volumen("prisma", False)[0] == "extrusión del alzado" and C.modo_de_volumen("prisma", True)[0] == "intersección de las tres vistas"


def test_compara_con_el_tablero():
    tr = dict(desde=[0, 0, 0], hasta=[10.0, 6.0, 4.0])
    V = dict(W=dict(estado="cerrada", min=9.9, max=10.1), D=dict(estado="acotada", min=8.0, max=9.0), H=dict(estado="supuesta", min=1, max=9))
    r = {c["que"]: c for c in C.comprobar(V, tr)}
    assert r["ancho"]["cuadra"] and not r["fondo"]["cuadra"] and "alto" not in r                    # un supuesto no comprueba nada
    V = dict(z=dict(estado="acotada", min=5.0, max=6.0), zt=dict(estado="acotada", min=3.8, max=4.2))
    assert C.comprobar(V, tr)[0]["que"] == "coronación"                                              # pieza que no arranca del suelo: se compara su coronación


def test_cadena_de_un_edificio_inventado(tmp_path):
    from legado.proceso_antiguo.tablero import resolver
    T = dict(formato=1, piezas=[dict(id="nave", forma="prisma", variables={"W": {"eje": "X"}}), dict(id="puerta", forma="prisma", dentro_de="nave", cara="frente")],
             medidas=[dict(id="m1", pieza="nave", variable="W", valor=10.0, margen=0.1, fuente="google_earth", metodo="regla", mecanismo="google_earth"),
                      dict(id="m2", pieza="nave", variable="W", valor=10.05, margen=0.1, fuente="plano", metodo="cota", mecanismo="plano")], reglas=[])
    json.dump(T, open(tmp_path / "tablero.json", "w")); json.dump(resolver(T).informe(), open(tmp_path / "tablero_estado.json", "w"))
    json.dump(fuentes(), open(tmp_path / "fuentes.json", "w")); json.dump(dict(medidas=[dict(pieza="nave", variable="W", valor=10.0)]), open(tmp_path / "google_earth.json", "w"))
    M = {"en_metros": True}
    doc = dict(vistas={"planta": dict(tipo="planta", **M), "frontal": dict(tipo="frontal", fuente="frente_1", **M), "lateral": dict(tipo="lateral", fuente="lado_1", **M)},
               trazos={"p": dict(vista="planta", puntos=[[0, 0], [10, 0], [10, 6], [0, 6]]), "f": dict(vista="frontal", puntos=[[0, 0], [10, 0], [10, 4], [0, 4]]),
                       "l": dict(vista="lateral", puntos=[[0, 0], [6, 0], [6, 4], [0, 4]])},
               piezas=[dict(id="caja", tablero="nave", modo="interseccion", recortes=["p", "f", "l"]), dict(id="anexo", modo="extrusion", trazo="p", desde=4, hasta=5)])
    json.dump(doc, open(tmp_path / "tres_vistas.json", "w"))
    R = C.escribir(str(tmp_path)); P = {p["id"]: p for p in R["piezas"]}
    assert [p["id"] for p in R["piezas"]] == ["nave", "puerta"]                                       # de lo grande a lo pequeño
    assert P["nave"]["estado"] == "trazada" and P["nave"]["trazada"]["vistas"] == {"planta": None, "frontal": "frente_1", "lateral": "lado_1"}
    assert P["nave"]["comprobaciones"][0]["que"] == "ancho" and P["nave"]["comprobaciones"][0]["cuadra"]
    assert P["puerta"]["estado"] == "detalle por colocar" and "alzado de su pieza madre" in P["puerta"]["modo"]
    assert R["lugar"]["metodo"] == "captura de Google Earth con medidas" and R["sin_tablero"] == ["anexo"]
    assert os.path.exists(tmp_path / "cadena.json") and any("nave (trazada" in f for f in C.frases(R))


def test_formas_inventadas_se_dicen_pieza_a_pieza():
    from proceso.cadena import formas_inventadas
    D3 = {"trazos": {"a": {"vista": "frontal", "puntos": [], "construido": True, "nota": "CONSTRUIDO: media elipse"},
                     "b": {"vista": "lateral", "puntos": [], "nota": "visto en la foto"},
                     "c": {"vista": "frontal", "puntos": [], "nota": "SUPUESTO por las fotos de detrás"}},
          "piezas": [{"id": "vela", "modo": "cono", "bases": [{"frontal": "a", "lateral": "b"}]}, {"id": "arco", "modo": "barrido", "seccion": "c", "guias": ["b"]},
                     {"id": "cuerpo", "modo": "interseccion", "recortes": ["b"]}]}
    F = {f["pieza"]: f["trazos"] for f in formas_inventadas(D3)}
    assert F == {"vela": ["a"], "arco": ["c"]}
