"""A2 · El agente busca y clasifica para el método (specs/A2_el_agente.md).

El agente (curador/) existe, pero lo que produce no lo lee nadie: su manifest.json se queda fuera, en inglés, y las fuentes de cada
edificio se escriben a mano. Lo que el método necesita de cada foto (si es el edificio, desde qué lado, qué vista sirve) lo rellena
Claude a mano. Solo se ha ejecutado una vez (el Crematorio), y el 80 % de lo que encontró salió de búsquedas de pago."""
import hashlib, glob, json, os
import pytest
import escena_camino as EC

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAMPOS = ("id", "archivo", "sha256", "url", "fuente", "es_el_edificio", "prueba", "tipo", "vista", "rumbo", "sirve_para", "clasificada_por")


def _clasificar(carpeta, **k):
    from proceso import camino
    return camino.hacer(str(carpeta), busqueda=os.path.join(str(carpeta), "busqueda_guardada.json"), hasta="clasificar", **k)


def _fuentes(carpeta): return {im["id"]: im for im in json.load(open(os.path.join(str(carpeta), "fuentes.json"), encoding="utf-8"))["imagenes"]}


def test_A2_1_lo_que_entrega_el_agente_tiene_todo_lo_que_pide_el_metodo(tmp_path):
    """Escenario: el caso inventado, solo con la búsqueda guardada (sin red). Se espera: fuentes.json (formato 2, en español) con,
    de cada imagen: id, archivo y su huella, url, fuente, si es el edificio (si / no / entorno / dudoso) con su prueba, tipo, vista,
    rumbo de la cámara (o nada), para qué vista sirve y quién la clasificó; y que el esquema lo da por bueno."""
    from proceso import esquema
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False); _clasificar(carpeta)
    F = json.load(open(carpeta / "fuentes.json", encoding="utf-8"))
    assert F.get("formato") == 2
    for im in F["imagenes"]:
        faltan = [c for c in CAMPOS if c not in im]; assert not faltan, f"a «{im.get('id')}» le faltan {faltan}"
        assert im["es_el_edificio"] in ("si", "no", "entorno", "dudoso")
    assert esquema.validar_archivo("fuentes.json", F, str(carpeta)) == []


def test_A2_2_descarta_el_otro_edificio_y_dice_por_que(tmp_path):
    """Escenario: entre lo encontrado hay una torre de otra ciudad. Se espera: esa queda «no», con su prueba (por ejemplo, que está a
    2.000 km); las tres fotos y el satélite quedan «si»."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False); _clasificar(carpeta); F = _fuentes(carpeta)
    assert F["OTRO"]["es_el_edificio"] == "no" and F["OTRO"]["prueba"], "la foto de otro edificio entra en el caso"
    assert all(F[k]["es_el_edificio"] == "si" for k in ("F1", "F2", "F3", "SAT"))


def test_A2_3_el_rumbo_sale_de_la_posicion_de_la_camara_y_si_no_hay_no_se_inventa(tmp_path):
    """Escenario: F1 y F2 traen la posición de la cámara (GPS); F3 no. Se espera: el rumbo de F1 (270°, al sur) y de F2 (315°, al
    sureste) a ±10°; el de F3, vacío (no se adivina); el satélite, vista «cenital» y útil para la planta."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False); _clasificar(carpeta); F = _fuentes(carpeta)
    for k, r in EC.RUMBOS.items():
        assert F[k]["rumbo"] is not None and abs((F[k]["rumbo"] - r + 180) % 360 - 180) <= 10, f"{k}: rumbo {F[k]['rumbo']}; es {r}"
    assert F["F3"]["rumbo"] is None, "sin posición de cámara, el rumbo se adivina"
    assert F["SAT"]["vista"] == "cenital" and "planta" in F["SAT"]["sirve_para"]


def test_A2_4_sin_pago_y_repetible(tmp_path):
    """Escenario: el agente se pasa dos veces con la misma búsqueda guardada. Se espera: las dos dan el mismo fuentes.json, y
    busqueda.json dice que no se ha hecho ninguna búsqueda de pago."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False); _clasificar(carpeta)
    uno = open(carpeta / "fuentes.json", "rb").read(); os.remove(carpeta / "fuentes.json"); os.remove(carpeta / "camino.json")
    _clasificar(carpeta); assert open(carpeta / "fuentes.json", "rb").read() == uno, "el agente no da lo mismo con la misma búsqueda"
    B = json.load(open(carpeta / "busqueda.json", encoding="utf-8")); assert B.get("pago") == 0


def test_A2_5_lo_que_falta_vuelve_al_agente_como_peticion(tmp_path):
    """Escenario: el método pide una foto del lado norte del cuerpo bajo (peticiones.json). Se espera: entre las consultas del agente
    (busqueda.json) hay al menos una ligada a esa petición."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False)
    json.dump(dict(peticiones=[dict(id="p1", pieza="cuerpo_bajo", lado="norte", que="una foto de su lado norte")]), open(carpeta / "peticiones.json", "w"))
    _clasificar(carpeta); B = json.load(open(carpeta / "busqueda.json", encoding="utf-8"))
    assert any(c.get("peticion") == "p1" for c in B.get("consultas", [])), "la petición del método no llega al agente"


def _huella_del_agente():
    h = hashlib.sha1()
    for r in sorted(glob.glob(os.path.join(PRODUCTO, "curador", "*.py"))): h.update(open(r, "rb").read())
    return h.hexdigest()[:12]


def test_A2_6_su_calidad_con_fotos_reales_esta_medida_y_al_dia():
    """Se espera: evaluaciones/agente.json guarda la última medida del agente con fotos reales etiquetadas (las 91 del Crematorio, que
    viven fuera del repositorio), hecha con el código de hoy (misma huella de curador/), y cumple:
      - ninguna o casi ninguna foto ajena dada por buena: precisión de «si» ≥ 0,97 (hoy 41 de 47: 0,87);
      - recupera al menos el 60 % de las fotos del edificio (hoy 0,71);
      - acierta la vista en al menos el 85 % (hoy 0,45).
    El lado de la foto (≥ 90 % con posición de cámara) ya no se pide: lo retiró Pablo el 07/12 (decisión D20 de la memoria)."""
    ruta = os.path.join(PRODUCTO, "evaluaciones", "agente.json"); assert os.path.exists(ruta), "la calidad del agente no está medida (falta evaluaciones/agente.json)"
    E = json.load(open(ruta, encoding="utf-8"))
    assert E["huella_del_codigo"] == _huella_del_agente(), "la medida es de otro código del agente: hay que volver a medir"
    assert E["precision_si"] >= 0.97 and E["recuperacion"] >= 0.60 and E["vista"] >= 0.85, f"no llega: {E}"
