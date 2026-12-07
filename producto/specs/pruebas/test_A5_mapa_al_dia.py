"""A5 · El mapa del producto, siempre al día (specs/A5_el_mapa_al_dia.md).

«¿Dónde estamos?» lo ha preguntado Pablo 11 veces. El diagrama y los documentos se escriben a mano y se quedan atrás: hoy citan
archivos borrados (ciclo.py, situar_foto.py…) y ponen en el centro el tablero, que ya no manda."""
import glob, json, os, re, shutil
import pytest

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAIZ = os.path.dirname(PRODUCTO)
VIVOS = ["LEEME.md", "docs/ARQUITECTURA.md", "docs/RELEVO.md", "docs/DOCUMENTACION_PRODUCTO.md"] + [os.path.relpath(p, PRODUCTO) for p in glob.glob(os.path.join(PRODUCTO, "specs", "*.md"))]


def test_A5_1_el_mapa_dice_lo_mismo_que_el_codigo():
    """Se espera: docs/ARQUITECTURA.md nombra, en el mismo orden que proceso/camino.py, cada etapa y los archivos que escribe."""
    from proceso import camino
    ruta = os.path.join(PRODUCTO, "docs", "ARQUITECTURA.md"); assert os.path.exists(ruta), "no existe docs/ARQUITECTURA.md"
    texto = open(ruta, encoding="utf-8").read(); pos = []
    for e in camino.ETAPAS:
        assert e["nombre"] in texto, f"el mapa no nombra la etapa «{e['nombre']}»"; pos.append(texto.index(e["nombre"]))
        for f in e["sale"]: assert f in texto, f"el mapa no dice que «{e['nombre']}» escribe «{f}»"
    assert pos == sorted(pos), "el mapa pone las etapas en otro orden que el código"


@pytest.mark.parametrize("caso", ["salut", "crematorio", "instituto"])
def test_A5_2_donde_estamos_en_cada_edificio(tmp_path, caso):
    """Se espera: «python -m proceso.camino --estado casos/<edificio>» (camino.estado) dice, de cada etapa, si está hecha, al día, si
    falta algo (y qué) o si hay un error; sin cambiar nada."""
    from proceso import camino
    copia = tmp_path / caso; shutil.copytree(os.path.join(PRODUCTO, "casos", caso), copia)
    antes = {p: os.path.getmtime(p) for p in glob.glob(str(copia / "**"), recursive=True) if os.path.isfile(p)}
    E = camino.estado(str(copia))
    assert [e["nombre"] for e in E] == [e["nombre"] for e in camino.ETAPAS]
    assert all(e["estado"] in ("hecha", "al_dia", "falta", "error", "no_aplica", "sin_empezar") for e in E)
    assert all(e.get("falta") for e in E if e["estado"] == "falta"), "dice que falta algo sin decir qué"
    despues = {p: os.path.getmtime(p) for p in glob.glob(str(copia / "**"), recursive=True) if os.path.isfile(p)}
    assert antes == despues, "mirar el estado ha cambiado archivos"


def _rutas_citadas(texto):
    for m in re.finditer(r"`([\w./-]+\.(?:py|json|md|html|png|stl))`", texto):
        r = m.group(1)
        if "<" in r or "*" in r or "/" not in r: continue          # solo rutas con carpeta: un nombre suelto depende del párrafo
        yield r


def test_A5_3_los_documentos_vivos_no_citan_archivos_que_no_existen():
    """Se espera: cada archivo que citan los documentos vivos (LEEME, ARQUITECTURA, RELEVO, DOCUMENTACION_PRODUCTO y los specs)
    existe. Lo histórico (auditorías, mapas de días pasados) va a docs/historico/ y no cuenta."""
    rotas = []
    for doc in VIVOS:
        ruta = os.path.join(PRODUCTO, doc)
        if not os.path.exists(ruta): rotas.append(f"{doc} (el propio documento)"); continue
        base = os.path.dirname(ruta)
        for r in _rutas_citadas(open(ruta, encoding="utf-8").read()):
            if not any(os.path.exists(os.path.join(b, r)) for b in (PRODUCTO, RAIZ, base, os.path.join(PRODUCTO, "specs", "pruebas"))):
                rotas.append(f"{doc} → {r}")
    assert not rotas, f"{len(rotas)} citas a archivos que no existen; por ejemplo: {rotas[:6]}"
