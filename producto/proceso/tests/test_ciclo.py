"""El ciclo mínimo de punta a punta, con un edificio inventado: una plataforma circular con una sola lectura apuntada.
Entra una segunda vista desde arriba y la medida se cierra sola; una mina se anota; la memoria evita releer."""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from expediente.formato import Expediente, guardar, cargar
from proceso.ciclo import vuelta, responder

MPX = 0.2


def _vista(ruta, radios_m, semilla, brillo):
    im = np.full((800, 800), brillo, np.uint8)
    for r, g in radios_m: cv2.circle(im, (400, 400), int(r / MPX), g, 3)
    im = np.clip(im + np.random.default_rng(semilla).normal(0, 6, im.shape), 0, 255).astype(np.uint8); cv2.imwrite(ruta, im)


def _proyecto(tmp, valor_modelo=16.0, segunda=True):
    caso, fotos = str(tmp / "caso"), str(tmp / "fotos"); os.makedirs(fotos)
    bruto = dict(m_px=MPX, origen_modelo_px=[400, 400])
    evs = [dict(id="vista_a", tipo="satelite", fuente="inventada", fecha=None, en_bruto=bruto)]
    _vista(os.path.join(fotos, "vista_a.png"), [(16, 210), (9, 50)], 0, 120)
    if segunda:
        evs.append(dict(id="vista_b", tipo="satelite", fuente="inventada, otra toma", fecha=None, en_bruto=bruto))
        _vista(os.path.join(fotos, "vista_b.png"), [(16.1, 40), (9, 220)], 7, 140)
    ex = Expediente(carpeta=caso, edificio=dict(id="x", nombre="Edificio inventado"), evidencias=evs,
                    cotas=[dict(id="C01", n=1, parte="Plataforma", nombre="Radio de la plataforma", valor=valor_modelo, unidad="m", tolerancia=0.6, nota="", magnitud="radio")],
                    lecturas=[dict(id="C01-L1", cota="C01", valor=16.0, evidencias=["vista_a"], etiqueta="vista_a", metodo=None, base="literal")])
    guardar(ex, caso); return caso, fotos


def test_una_medida_pasa_sola_de_una_a_dos_referencias(tmp_path):
    caso, fotos = _proyecto(tmp_path)
    e, J = vuelta(caso, fotos, "prueba")
    assert e["resumen"] == {"cerrada": 1}
    f = json.load(open(os.path.join(caso, "fisicos.json")))["fisicos"]; ligado = next(x for x in f if x["cota"] == "C01")
    assert {o["evidencia"] for o in ligado["observaciones"]} == {"vista_a", "vista_b"}
    ls = [l for l in cargar(caso).lecturas if l.get("origen") == "proceso"]; assert len(ls) == 1 and ls[0]["evidencias"] == ["vista_b"] and ls[0]["margen"] > 0
    assert any("Emparejado solo" in x for x in e["frases"])


def test_la_memoria_no_relee_y_el_diario_crece(tmp_path):
    caso, fotos = _proyecto(tmp_path)
    vuelta(caso, fotos); e2, _ = vuelta(caso, fotos)
    assert any("Ya leídas" in x for x in e2["frases"]) and not any("He leído entera" in x for x in e2["frases"])
    assert len(json.load(open(os.path.join(caso, "diario.json")))["vueltas"]) == 2


def test_entra_una_fuente_nueva_y_el_ciclo_cuenta_que_cambio(tmp_path):
    caso, fotos = _proyecto(tmp_path, segunda=False)
    e1, J1 = vuelta(caso, fotos); assert e1["resumen"] == {"abierta": 1} and any(j["que"] == "Buscar una segunda fuente" for j in J1)
    ex = cargar(caso); ex.evidencias.append(dict(id="vista_b", tipo="satelite", fuente="otra toma", fecha=None, en_bruto=dict(m_px=MPX, origen_modelo_px=[400, 400])))
    guardar(ex, caso); _vista(os.path.join(fotos, "vista_b.png"), [(16.1, 40), (9, 220)], 7, 140)
    e2, _ = vuelta(caso, fotos, "fuente nueva")
    assert e2["cambios"] == [dict(cota="C01", nombre="Radio de la plataforma", de="abierta", a="cerrada")]


def test_una_mina_se_anota_y_no_toca_el_modelo(tmp_path):
    caso, fotos = _proyecto(tmp_path, valor_modelo=18.0)           # el modelo dice 18; las dos vistas dicen 16
    e, _ = vuelta(caso, fotos)
    assert e["minas"] == ["C01"] and cargar(caso).cotas[0]["valor"] == 18.0


def test_el_segundo_anillo_sin_medida_queda_como_elemento_y_la_respuesta_de_la_persona_lo_liga(tmp_path):
    caso, fotos = _proyecto(tmp_path)
    ex = cargar(caso); ex.cotas.append(dict(id="C02", n=2, parte="Patio", nombre="Radio del patio", valor=9.2, unidad="m", tolerancia=1.5, nota="")); guardar(ex, caso)
    e, J = vuelta(caso, fotos)
    q = [j for j in J if j["que"] == "Responder"]; assert len(q) == 1 and "¿Es «Radio del patio»?" in q[0]["detalle"]
    assert e["resumen"] == {"cerrada": 1, "supuesta": 1}             # el ciclo no espera: lo demás sigue
    responder(caso, q[0]["id"], "si"); e2, _ = vuelta(caso, fotos, "respuesta")
    assert e2["resumen"] == {"cerrada": 2}


def test_un_anillo_no_se_confunde_con_otra_medida_parecida(tmp_path):
    # una medida de 14 m apuntada en la misma vista no debe quedarse con el anillo de 16
    caso, fotos = _proyecto(tmp_path); ex = cargar(caso)
    ex.cotas.append(dict(id="C02", n=2, parte="Otra", nombre="Otra cosa de 14 m", valor=14.0, unidad="m", tolerancia=0.6, nota="", magnitud="radio"))
    ex.lecturas.append(dict(id="C02-L1", cota="C02", valor=14.0, evidencias=["vista_a"], etiqueta="vista_a", metodo=None, base="literal")); guardar(ex, caso)
    e, _ = vuelta(caso, fotos)
    f = json.load(open(os.path.join(caso, "fisicos.json")))["fisicos"]
    assert [x["cota"] for x in f if x["cota"]] == ["C01"] and e["resumen"] == {"cerrada": 1, "abierta": 1} and not e["minas"]
