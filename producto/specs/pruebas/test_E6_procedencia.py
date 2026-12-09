"""E6 · Procedencia y supuestos con datos, no con texto (specs/E6_procedencia_y_supuestos.md)."""
import json, os, shutil, subprocess, sys
import pytest
from escena import caja, caso_temporal, doc_de_cajas, frontal_con_camara, hallazgos, borde_recto

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CASOS = ("salut", "crematorio", "instituto")


# ---------- E6.1: un esquema con versión ----------
@pytest.mark.parametrize("caso", CASOS)
def test_E6_1_cada_edificio_cumple_el_esquema(caso):
    """Se espera: el tres_vistas.json de cada edificio pasa el esquema (formato 2) sin ningún error."""
    from proceso import esquema
    carpeta = os.path.join(PRODUCTO, "casos", caso); doc = json.load(open(os.path.join(carpeta, "tres_vistas.json"), encoding="utf-8"))
    errores = esquema.validar(doc, carpeta)
    assert not errores, f"{caso}: {len(errores)} errores, por ejemplo {errores[:4]}"


def _doc_valido(tmp_path):
    v, cam = frontal_con_camara()
    v["escala"]["de"] = "google:ancho"
    d = doc_de_cajas({"caja": caja(-5, 0, 0, 5, 10, 10)}, cam, v); d["formato"] = 2
    d["vistas"]["planta"]["fuente"] = "google:planta"
    G = dict(medidas=[dict(id="ancho", que="ancho de la fachada", metros=10.0), dict(id="planta", que="la planta medida", metros=None)])
    return d, caso_temporal(tmp_path / "caso", d, google_earth=G)


def test_E6_1_el_esquema_acepta_un_documento_bien_hecho(tmp_path):
    from proceso import esquema
    d, carpeta = _doc_valido(tmp_path)
    assert esquema.validar(d, carpeta) == []


@pytest.mark.parametrize("estropeo, palabra", [
    ("sin_parte", "parte"), ("escala_sin_de", "escala"), ("google_que_no_existe", "no_existe"), ("sin_formato", "formato")])
def test_E6_1_el_esquema_dice_lo_que_falta(tmp_path, estropeo, palabra):
    """Escenario: el documento bien hecho, estropeado de una manera. Se espera: un error que lo nombra."""
    from proceso import esquema
    d, carpeta = _doc_valido(tmp_path)
    if estropeo == "sin_parte": d["piezas"][0].pop("parte")
    if estropeo == "escala_sin_de": d["vistas"]["frontal"]["escala"].pop("de")
    if estropeo == "google_que_no_existe": d["vistas"]["frontal"]["escala"]["de"] = "google:no_existe"
    if estropeo == "sin_formato": d.pop("formato")
    errores = esquema.validar(d, carpeta)
    assert any(palabra in e for e in errores), f"{estropeo}: el esquema no lo dice ({errores})"


# ---------- E6.2 y E6.3: la independencia de las fotos, por procedencia ----------
def test_E6_3_una_foto_que_toma_el_cero_de_otra_no_la_comprueba(tmp_path):
    """Escenario: la foto A da forma a la caja; la foto B, hecha desde otro sitio y con su propia escala de Google, toma su cero de A
    («cero»: {"de": "vista:A"}) y marca el canto de la caja. Se espera: B no cuenta como comprobación independiente de A, y A falla
    por estar sola."""
    from proceso import comprobaciones as cp
    vA, camA = frontal_con_camara(D=60.0, fuente="F1 (foto inventada)")
    d = doc_de_cajas({"caja": caja(-5, 0, 0, 5, 10, 10)}, camA, vA)
    d["vistas"]["A"] = d["vistas"].pop("frontal"); d["trazos"]["caja_f"]["vista"] = "A"
    vB, camB = frontal_con_camara(D=90.0, ojo=(1.0, 2.0), fuente="F2 (otra foto inventada)")
    vB.update(archivo="F2.jpg", cero=dict(de="vista:A")); vB["escala"].update(viene_de="google:otra_medida")
    d["vistas"]["B"] = vB
    d["trazos"]["caja_canto_B"] = dict(vista="B", pieza="caja", puntos=borde_recto(camB, [-4, 0, 10], [4, 0, 10], n=8).round(2).tolist())
    H = cp.fotos_independientes(d, caso_temporal(tmp_path / "caso", d))
    assert [h for h in H if h["gravedad"] == "falla" and h.get("vista") == "A"], "una foto que toma su cero de otra cuenta como independiente"


# ---------- E6.4: los supuestos, declarados con su rango ----------
def test_E6_4_un_supuesto_con_rango_se_mide_en_sus_extremos(tmp_path):
    """Escenario: el fondo de la caja no lo ve ninguna foto: se declara supuesto, 10 m, entre 8 y 14. Se espera: supuestos_que_pesan
    reconstruye el volumen en los dos extremos, dice cuánto cambia (un 60 % del total) y falla porque pasa del 10 %."""
    from proceso import comprobaciones as cp
    v, cam = frontal_con_camara(); d = doc_de_cajas({"caja": caja(-5, 0, 0, 5, 10, 10)}, cam, v)
    d["supuestos"] = {"fondo_caja": dict(valor=10.0, rango=[8.0, 14.0], por_que="ninguna foto ve la cara de atrás")}
    d["trazos"]["caja_p"]["puntos"] = [[-5, 0], [5, 0], [5, {"supuesto": "fondo_caja"}], [-5, {"supuesto": "fondo_caja"}]]
    H = hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), "supuestos_que_pesan", "falla", ["fondo_caja"])
    assert H, "un supuesto declarado con su rango no se mide"
    assert any(0.5 <= float(h.get("numero", 0)) <= 0.7 for h in H), f"el número no es lo que cambia el volumen ({[h.get('numero') for h in H]})"


def test_E6_4_un_supuesto_sin_declarar_falla(tmp_path):
    """Escenario: una pieza lleva «alto_supuesto»: 2,0, sin declararlo como supuesto con su rango. Se espera: falla
    «supuesto sin declarar»."""
    from proceso import comprobaciones as cp
    v, cam = frontal_con_camara(); d = doc_de_cajas({"caja": caja(-5, 0, 0, 5, 10, 10)}, cam, v)
    d["piezas"][0]["alto_supuesto"] = 2.0
    assert hallazgos(cp.todas(caso_temporal(tmp_path / "caso", d)), gravedad="falla", contiene=["supuesto sin declarar"])


# ---------- E6.5: regenerar da lo mismo ----------
@pytest.mark.parametrize("caso", CASOS)
def test_E6_5_regenerar_da_lo_mismo(tmp_path, caso):
    """Escenario: se ejecuta el guion del edificio, en una copia aparte, con «--salida». Se espera: escribe solo ahí, y lo que escribe
    es igual al tres_vistas.json guardado (los detalles van en su propio archivo)."""
    copia = tmp_path / "producto"
    shutil.copytree(os.path.join(PRODUCTO, "proceso"), copia / "proceso", ignore=shutil.ignore_patterns("__pycache__", "tests"))
    shutil.copytree(os.path.join(PRODUCTO, "casos", caso), copia / "casos" / caso, ignore=shutil.ignore_patterns("__pycache__"))
    salida = tmp_path / "salida.json"
    r = subprocess.run([sys.executable, f"casos/{caso}/trazar_tres_vistas.py", "--salida", str(salida)], cwd=copia, capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, PYTHONPATH=str(copia)))
    assert salida.exists(), f"{caso}: el guion no escribe en --salida ({(r.stderr or r.stdout)[-500:]})"
    guardado = json.load(open(os.path.join(PRODUCTO, "casos", caso, "tres_vistas.json"), encoding="utf-8"))
    assert json.load(open(salida, encoding="utf-8")) == guardado, f"{caso}: regenerar no da lo mismo que lo guardado"
