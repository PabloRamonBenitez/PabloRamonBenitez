"""A3 · El algoritmo entrenado, dentro del camino (specs/A3_el_algoritmo.md).

El modelo existe (SegFormer B0 ajustado con 506 fachadas de CMP: ventana, puerta, balcón, cornisa…), funciona sin red y mide lo
mismo que cuando se entrenó (CMP prueba: 0,466 de coincidencia media; ventana 0,59). Pero nada de lo que produce llega al volumen
ni a la puerta: solo se usa con una orden aparte (--detalle) que el guion de cada edificio borra al regenerarse. Escribió una vez:
cuatro «ventanas» en el Crematorio, que no tiene ventanas. Y el programa que cuenta las plantas sobre lo que ve el modelo falla en
3 de 7 rejillas dibujadas: ve las 48 ventanas de una rejilla de 6 × 8 y cuenta 3 plantas."""
import glob, hashlib, json, os
import numpy as np
import pytest
from escena_fachada import REJILLAS, fachada

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAMPOS = ("aplica", "por_que_no", "plantas", "paso", "forjados_px", "filas", "huecos", "modelo_sha256")


def _leer(img, m_por_px):
    from proceso import algoritmo
    return algoritmo.leer_fachada(img, m_por_px=m_por_px)


def test_A3_1_lo_que_devuelve():
    """Escenario: una fachada dibujada (6 plantas × 8 ventanas). Se espera: proceso/algoritmo.py, leer_fachada(imagen, m_por_px),
    devuelve si aplica (y si no, por qué), plantas, paso (en px y en m), forjados, filas, huecos y la huella del modelo que lo leyó."""
    img, _ = fachada(**REJILLAS[0]); R = _leer(img, m_por_px=3.0 / 90)
    faltan = [c for c in CAMPOS if c not in R]; assert not faltan, f"faltan {faltan}"
    assert R["modelo_sha256"] == json.load(open(os.path.join(PRODUCTO, "modelos", "registro.json")))["sha256"]


@pytest.mark.parametrize("i", range(len(REJILLAS)))
def test_A3_2_en_rejillas_dentro_del_rango_cuenta_bien(i):
    """Escenario: cinco fachadas dibujadas de rejilla conocida, con la ventana dentro del tamaño que el modelo reconoce. Se espera:
    las plantas exactas, el paso a menos del 1 % y al menos el 95 % de los huecos."""
    img, V = fachada(**REJILLAS[i]); R = _leer(img, m_por_px=3.0 / V["paso_px"])
    assert R["aplica"], f"dice que no aplica: {R['por_que_no']}"
    assert R["plantas"]["n"] == V["plantas"], f"cuenta {R['plantas']['n']} plantas; hay {V['plantas']}"
    assert abs(R["paso"]["px"] - V["paso_px"]) <= 0.01 * V["paso_px"], f"paso {R['paso']['px']:.1f} px; es {V['paso_px']:.0f}"
    assert len(R["huecos"]) >= 0.95 * V["huecos"], f"ve {len(R['huecos'])} de {V['huecos']} huecos"


@pytest.mark.parametrize("caso", ["sin_huecos", "ventanas_diminutas"])
def test_A3_3_fuera_de_su_rango_dice_que_no_aplica(caso):
    """Escenario: un muro sin ventanas, o ventanas de 5 px (más pequeñas de lo que el modelo puede ver aunque se amplíe). Se espera:
    «aplica»: falso, con el porqué, y ningún número de plantas (hoy da un número igualmente)."""
    if caso == "sin_huecos": img, _ = fachada(sin_huecos=True); m = 3.0 / 90
    else: img, _ = fachada(plantas=6, columnas=30, paso=12, ancho=4, alto=5, W=1000, H=400); m = 3.0 / 12
    R = _leer(img, m_por_px=m)
    assert R["aplica"] is False and R["por_que_no"], "fuera de su rango da un número sin avisar"
    assert R["plantas"] is None


@pytest.mark.lenta
def test_A3_4_lo_que_lee_entra_en_el_camino_y_la_puerta_lo_usa(tmp_path):
    """Escenario: una caja de 21 m de alto vista de frente, cuya foto (una fachada de 6 plantas de 3 m: 18 m) está en la carpeta del
    caso. Se espera: la puerta pasa el algoritmo por esa foto y falla «plantas_de_las_fotos»: la foto cuenta 6 plantas de 3,0 m y el
    volumen mide 21 m (C06: lo que se cuenta en la foto, el volumen lo tiene)."""
    from PIL import Image
    from proceso import comprobaciones as cp
    from escena import caja, caso_temporal, doc_de_cajas, frontal_con_camara, hallazgos
    img, V = fachada(**REJILLAS[0]); os.makedirs(tmp_path / "caso" / "imagenes", exist_ok=True)
    Image.fromarray(img).save(tmp_path / "caso" / "imagenes" / "F1.png")
    v, cam = frontal_con_camara(); v["archivo"] = "imagenes/F1.png"; v["fachada"] = dict(pieza="caja", m_por_px=3.0 / V["paso_px"])
    d = doc_de_cajas({"caja": caja(-12, 0, 0, 12, 10, 21)}, cam, v)
    H = hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), "plantas_de_las_fotos", "falla")
    assert H, "lo que cuenta el algoritmo en la foto no llega a la puerta"


def test_A3_5_un_solo_modelo_registrado():
    """Se espera: modelos/registro.json dice cuál es el modelo vigente (nombre, versión, archivo, huella, con qué se entrenó), su
    archivo existe con esa huella, y no hay otros pesos sueltos en el repositorio (hoy: tres copias más en entrenamiento/)."""
    ruta = os.path.join(PRODUCTO, "modelos", "registro.json"); assert os.path.exists(ruta), "no hay registro del modelo vigente"
    R = json.load(open(ruta, encoding="utf-8")); archivo = os.path.join(PRODUCTO, "modelos", R["archivo"])
    assert hashlib.sha256(open(archivo, "rb").read()).hexdigest() == R["sha256"]
    pesos = [p for e in ("*.safetensors", "*.bin", "*.pt", "*.pth", "*.ckpt") for p in glob.glob(os.path.join(PRODUCTO, "**", e), recursive=True)]
    otros = sorted(os.path.relpath(p, PRODUCTO) for p in pesos if os.path.abspath(p) != os.path.abspath(archivo))
    assert not otros, f"pesos sueltos fuera del registro: {otros[:5]}"


def test_A3_6_su_calidad_esta_medida_y_al_dia():
    """Se espera: evaluaciones/algoritmo.json guarda la última medida, hecha con el modelo registrado (misma huella), y cumple:
    CMP prueba ≥ 0,46 de coincidencia media y ventana ≥ 0,59; en rejillas dibujadas, plantas exactas en todas, paso a menos del 1 %
    y huecos ≥ 95 %; y en la prueba ciega del Salut, acierto y cobertura por separado (hoy 9 de 33, sin abstenerse nunca)."""
    ruta = os.path.join(PRODUCTO, "evaluaciones", "algoritmo.json"); assert os.path.exists(ruta), "la calidad del algoritmo no está guardada"
    E = json.load(open(ruta, encoding="utf-8")); R = json.load(open(os.path.join(PRODUCTO, "modelos", "registro.json"), encoding="utf-8"))
    assert E["modelo_sha256"] == R["sha256"], "la medida es de otro modelo"
    assert E["cmp_miou"] >= 0.46 and E["cmp_ventana"] >= 0.59
    assert E["rejillas"]["plantas_exactas"] == 1.0 and E["rejillas"]["paso_error_max"] <= 0.01 and E["rejillas"]["huecos"] >= 0.95
    assert "acierto" in E["salut_ciega"] and "cobertura" in E["salut_ciega"]
