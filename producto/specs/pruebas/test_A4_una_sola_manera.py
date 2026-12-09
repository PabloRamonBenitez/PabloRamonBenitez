"""A4 · Una sola manera de hacer cada cosa (specs/A4_una_sola_manera.md).

Hoy hay seis maneras de describir una cámara, cinco de construir un volumen, dos de dibujar planos y dos visores; el bucle antiguo
del tablero sigue vivo junto al camino nuevo y la puerta lo arrastra. Cuando dos piezas hacen lo mismo de dos maneras, dejan de dar
lo mismo sin que nadie se entere (ya pasa: la puerta no aplica el «desplazamiento» de una cámara y la orden suelta sí)."""
import ast, glob, hashlib, json, os, subprocess, sys
import numpy as np
import pytest

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DORADAS = os.path.join(os.path.dirname(__file__), "datos", "camaras_doradas.json")


def test_A4_1_una_sola_camara_en_el_codigo():
    """Se espera: proceso/camara.py tiene la única cámara (una clase «Camara» que se crea desde una matriz, desde parámetros, desde
    anillos o desde «distancia» y «ojo»), y ningún otro módulo de proceso/ define sus propias funciones de proyectar."""
    from proceso import camara
    assert hasattr(camara, "Camara"), "no hay una clase Camara única en proceso/camara.py"
    for c in ("desde_P", "desde_parametros", "desde_anillos", "desde_distancia"):
        assert hasattr(camara.Camara, c), f"la cámara única no se puede crear «{c}»"
    propias = []
    for r in glob.glob(os.path.join(PRODUCTO, "proceso", "*.py")):
        if os.path.basename(r) == "camara.py": continue
        for n in ast.walk(ast.parse(open(r, encoding="utf-8").read())):
            if isinstance(n, ast.FunctionDef) and n.name in ("_K", "_R", "_proyecta", "proyectar", "centro_optico", "camara"):
                propias.append(f"{os.path.basename(r)}:{n.name}")
    assert not propias, f"funciones de cámara fuera de proceso/camara.py: {', '.join(sorted(propias))}"


@pytest.mark.parametrize("i", range(3))
def test_A4_2_unir_las_camaras_no_cambia_ningun_pixel(i):
    """Se espera: cada cámara fija de los edificios (vistas con «distancia») proyecta igual que antes de unir las cámaras (±0,1 px).
    Los valores de antes están en specs/pruebas/datos/camaras_doradas.json (hacer_doradas.py los guarda; si el edificio cambia a
    propósito, se vuelven a guardar antes de tocar las cámaras)."""
    sys.path.insert(0, os.path.dirname(DORADAS)); import hacer_doradas as HD
    D = json.load(open(DORADAS)); v = D["vistas"][i]
    ruta = os.path.join(PRODUCTO, "casos", v["caso"], "tres_vistas.json")
    if hashlib.sha1(open(ruta, "rb").read()).hexdigest()[:12] != v["huella"]:
        pytest.fail(f"{v['caso']} ha cambiado desde que se guardaron las cámaras: vuelve a guardarlas (hacer_doradas.py) ANTES de tocar las cámaras")
    x = np.array(HD.proyectar(json.load(open(ruta, encoding="utf-8")), v["vista"]))
    assert np.abs(x - np.array(v["pixeles"])).max() <= 0.1, f"{v['caso']} · {v['vista']}: la cámara proyecta distinto que antes"


LEGADO = ["proceso.tablero", "proceso.buscaminas", "proceso.jugadas", "proceso.al_tablero", "proceso.proyecto", "proceso.que_le_queda",
          "proceso.forma", "proceso.levantar_forma", "proceso.fotogrametria", "proceso.situar", "proceso.sombras", "proceso.seleccion",
          "proceso.fuentes", "proceso.alzado", "proceso.leer_cajas", "proceso.entre_fotos", "proceso.planos_tablero", "proceso.modelo3d",
          "proceso.tallar", "proceso.inventario_planta", "representador", "expediente", "volumen"]


@pytest.mark.lenta
def test_A4_3_el_camino_entero_no_carga_el_legado(tmp_path):
    """Escenario: el caso de punta a punta de A1, entero. Se espera: no se carga ningún módulo del legado ni otro generador de volumen."""
    sys.path.insert(0, os.path.dirname(__file__)); import escena_camino as EC
    carpeta = tmp_path / "caso"; EC.preparar(carpeta)
    codigo = ("import json, sys; sys.path.insert(0, %r); from proceso import camino; camino.hacer(%r, busqueda=%r); "
              "print(json.dumps(sorted(sys.modules)))") % (PRODUCTO, str(carpeta), str(carpeta / "busqueda_guardada.json"))
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, cwd=PRODUCTO, timeout=1800)
    assert r.returncode == 0, r.stderr[-2000:]
    cargados = json.loads(r.stdout.strip().splitlines()[-1])
    malos = sorted({m for m in cargados for x in LEGADO if m == x or m.startswith(x + ".")})
    assert not malos, f"el camino carga el legado: {', '.join(malos)}"


PRUEBAS_DEL_LEGADO = ["test_buscaminas.py", "test_tablero.py", "test_jugadas.py", "test_hechos_al_tablero.py", "test_situar.py", "test_forma.py",
                      "test_levantar_forma.py", "test_fotogrametria.py", "test_sombras.py", "test_proyecto.py", "test_que_le_queda.py",
                      "test_planos_tablero.py", "test_modelo3d.py", "test_tallar.py", "test_inventario_planta.py", "test_alzado.py",
                      "test_entre_fotos.py", "test_leer_plano.py", "test_vista_arriba.py", "test_planta_cubiertas.py"]


def test_A4_4_las_pruebas_del_legado_no_corren_con_las_del_camino():
    """Se espera: las pruebas de lo congelado viven con lo congelado (legado/), no entre las del camino (hoy gastan la mitad del tiempo)."""
    quedan = [f for f in PRUEBAS_DEL_LEGADO if os.path.exists(os.path.join(PRODUCTO, "proceso", "tests", f))]
    assert not quedan, f"pruebas del legado entre las del camino: {', '.join(quedan)}"
