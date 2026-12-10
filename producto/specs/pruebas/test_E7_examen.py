"""E7 · El examen mide el método, no el guion (specs/E7_el_examen_mide_el_metodo.md)."""
import ast, glob, json, os
import pytest

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROHIBIDOS = {"math", "numpy", "scipy", "cv2", "shapely", "manifold3d"}


@pytest.mark.parametrize("guion", sorted(glob.glob(os.path.join(PRODUCTO, "casos", "*", "trazar_tres_vistas.py"))), ids=lambda r: r.split(os.sep)[-2])
def test_E7_1_los_guiones_no_hacen_cuentas(guion):
    """Se espera: el guion de cada edificio solo apunta píxeles, nombres, medidas de Google y declaraciones; no importa nada para
    calcular (math, numpy…). Las cuentas (focales, distancias, cámaras, metros) las hace proceso/, probado con edificios inventados."""
    arbol = ast.parse(open(guion, encoding="utf-8").read()); usados = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import): usados |= {a.name.split(".")[0] for a in n.names}
        if isinstance(n, ast.ImportFrom) and n.module: usados.add(n.module.split(".")[0])
    assert not (usados & PROHIBIDOS), f"el guion hace cuentas: importa {', '.join(sorted(usados & PROHIBIDOS))}"


def test_E7_2_un_intento_que_no_cambia_el_volumen_no_cuenta(tmp_path):
    """Escenario: se apunta un intento, se cambia solo una nota del tres_vistas.json (el volumen construido es el mismo) y se vuelve a
    apuntar. Se espera: el historial sigue teniendo un solo intento; lo que cuenta es la huella del volumen, no la del archivo."""
    from proceso import examen
    carpeta = tmp_path / "caso"; carpeta.mkdir()
    R = dict(solape=0.6, distancia_media=1.5, alto_metodo=45.9, aprobado=False, huella_volumen="a1b2c3d4e5f6")
    (carpeta / "tres_vistas.json").write_text(json.dumps(dict(nota="uno"))); examen.apuntar(str(carpeta), dict(R))
    (carpeta / "tres_vistas.json").write_text(json.dumps(dict(nota="dos"))); H, _ = examen.apuntar(str(carpeta), dict(R))
    assert len(H) == 1, f"un cambio que no toca el volumen cuenta como otro intento ({len(H)} intentos)"


SACADOS_DE_LA_RESPUESTA = ["edificio.json", "evidencias.json", "cotas.json", "lecturas.json", "ordenes.json", "magnitudes.json", "decisiones.json",
                           "camaras.json", "zonas.json", "matriz.json", "matriz.md", "tablero.json", "tablero_estado.json", "rangos.json",
                           "examen.json", "examen_historial.json", "examen_resultado.json"]


def test_E7_3_en_el_caso_no_queda_nada_de_la_respuesta():
    """Se espera: en casos/salut/ no queda ningún archivo sacado de la maqueta ni del examen; todo eso vive en examen/salut/."""
    quedan = [f for f in SACADOS_DE_LA_RESPUESTA if os.path.exists(os.path.join(PRODUCTO, "casos", "salut", f))]
    assert not quedan, f"junto a las fuentes del Salut sigue habiendo archivos de la respuesta: {', '.join(quedan)}"


def test_E7_3_el_metodo_no_lee_la_respuesta():
    """Se espera: ningún módulo de proceso/ (salvo examen.py) nombra la maqueta ni lo exportado de ella."""
    malos = []
    for r in glob.glob(os.path.join(PRODUCTO, "proceso", "*.py")):
        if os.path.basename(r) == "examen.py": continue
        texto = open(r, encoding="utf-8").read()
        if any(x in texto for x in ("maqueta_salut", "modelo_salut_cotas", "examen/salut")): malos.append(os.path.basename(r))
    assert not malos, f"módulos del método que nombran la respuesta: {', '.join(malos)}"


@pytest.mark.parametrize("solapes, parar", [
    ([0.60, 0.60, 0.60], False),             # el primero marca el número; dos intentos sin mejorar: todavía no
    ([0.60, 0.60, 0.60, 0.60], True),        # tres intentos seguidos sin mejorar al mejor de antes: se para
    ([0.60, 0.55, 0.62, 0.60, 0.61], False),  # el tercero mejoró: se cuenta desde él
    ([0.60, 0.62, 0.61, 0.62, 0.60], True)])
def test_E7_4_la_regla_de_los_tres_intentos(solapes, parar):
    """Se espera: se para cuando tres intentos seguidos no mejoran al mejor de los anteriores (CLAUDE.md, regla 5, escrita igual)."""
    from proceso import examen
    assert examen.hay_que_parar(solapes) is parar
