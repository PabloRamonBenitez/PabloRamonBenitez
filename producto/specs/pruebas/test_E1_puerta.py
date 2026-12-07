"""E1 · La puerta no aprueba lo que no ha mirado (specs/E1_la_puerta_no_aprueba_sin_mirar.md)."""
import hashlib, json, os, subprocess, sys
import pytest
from escena import caja, caso_temporal, doc_de_cajas, frontal_con_camara, hallazgos

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _caja_de_frente(construido=False):
    """Una caja de 10 × 10 × 10 m vista de frente desde 60 m; su cara de delante, trazada en la foto."""
    v, cam = frontal_con_camara()
    d = doc_de_cajas({"caja": caja(-5, 0, 0, 5, 10, 10)}, cam, v)
    if construido:
        d["trazos"]["caja_f"]["construido"] = True
        d["trazos"]["caja_f"].pop("pieza", None)
    return d, cam


def _todas(tmp_path, doc, **archivos):
    from proceso import comprobaciones
    return comprobaciones.todas(caso_temporal(tmp_path / "caso", doc, **archivos))


# ---------- E1.1 y E1.3: contar lo mirado; una pieza sin ningún borde de foto comparado falla ----------
def test_E1_1_cada_comprobacion_dice_cuanto_ha_mirado(tmp_path):
    """Escenario: una caja vista de frente. Se espera: el resultado dice, para cada comprobación, cuántas cosas ha mirado."""
    d, _ = _caja_de_frente()
    R = _todas(tmp_path, d)
    assert "examinados" in R, "las comprobaciones no dicen cuánto han mirado (falta «examinados»)"
    assert isinstance(R["examinados"].get("lo_que_se_ve"), int) and R["examinados"]["lo_que_se_ve"] >= 1


def test_E1_1_mirar_nada_es_falla(tmp_path):
    """Escenario: la caja se construye solo con un trazo «construido» y no hay ningún borde marcado en la foto.
    Se espera: lo_que_se_ve falla diciendo «no ha mirado nada»."""
    d, _ = _caja_de_frente(construido=True)
    R = _todas(tmp_path, d)
    assert hallazgos(R, "lo_que_se_ve", "falla", ["no ha mirado nada"]), "una comprobación que no ha mirado nada no falla"


def test_E1_3_pieza_sin_ningun_borde_comparado_falla(tmp_path):
    """Mismo escenario. Se espera: una falla con el nombre de la pieza: «ningún borde de foto comparado». Ser «construido» no libra."""
    d, _ = _caja_de_frente(construido=True)
    R = _todas(tmp_path, d)
    H = [h for h in hallazgos(R, gravedad="falla", contiene=["ningún borde de foto comparado"]) if h.get("pieza") == "caja"]
    assert H, "la caja se enseñaría sin haberla comparado con ninguna foto"


def test_E1_3_pieza_con_su_borde_comparado_no_falla_por_eso(tmp_path):
    """Escenario: la misma caja, con su cara de delante trazada en la foto (no construida). Se espera: ninguna falla de «ningún borde»."""
    d, _ = _caja_de_frente()
    R = _todas(tmp_path, d)
    assert not hallazgos(R, gravedad="falla", contiene=["ningún borde de foto comparado"])


# ---------- E1.2: una comprobación que se rompe es una falla ----------
def test_E1_2_romperse_es_falla(tmp_path, monkeypatch):
    """Escenario: la comprobación «apoyo» se rompe con un error. Se espera: una falla «no se ha podido comprobar», y la puerta en rojo."""
    from proceso import comprobaciones, puerta
    def rota(*a, **k): raise RuntimeError("error de prueba")
    monkeypatch.setattr(comprobaciones, "apoyo", rota)
    d, _ = _caja_de_frente()
    carpeta = caso_temporal(tmp_path / "caso", d)
    R = comprobaciones.todas(carpeta)
    assert hallazgos(R, "apoyo", "falla", ["no se ha podido comprobar"]), "una comprobación rota cuenta como aviso y deja pasar"
    P = puerta.pasar(carpeta)
    assert not P["se_puede_ensenar"] and any("apoyo" in x for x in P["por_que"])


# ---------- E1.4: las comprobaciones del propio documento se juzgan ----------
def _con_comprobacion(otra, de):
    d, cam = _caja_de_frente()
    d["comprobaciones"] = [dict(nombre="ancho de la caja", piezas=["caja"], eje="X", en={"Y": 5.0, "Z": 5.0}, otra=otra, de=de)]
    return d


def test_E1_4_comprobacion_del_documento_fuera_de_margen_falla(tmp_path):
    """Escenario: la caja mide 10 m de ancho y otra fuente dice 10,5 m (un 5 %). Se espera: falla «se sale del margen»."""
    R = _todas(tmp_path, _con_comprobacion(10.5, "google:ancho"))
    assert hallazgos(R, "comprobaciones_del_documento", "falla", ["se sale del margen"])


def test_E1_4_comprobacion_del_documento_dentro_de_margen_pasa(tmp_path):
    """Escenario: otra fuente dice 10,1 m (dentro de máx(0,30 m; 2 %)). Se espera: ninguna falla de esa comprobación."""
    R = _todas(tmp_path, _con_comprobacion(10.1, "google:ancho"))
    assert not hallazgos(R, "comprobaciones_del_documento", "falla")


def test_E1_4_comparar_con_su_propia_fuente_falla(tmp_path):
    """Escenario: la medida se compara con la misma foto de la que sale el ancho de la caja. Se espera: falla «compara con su propia fuente»."""
    R = _todas(tmp_path, _con_comprobacion(10.0, "vista:frontal"))
    assert hallazgos(R, "comprobaciones_del_documento", "falla", ["compara con su propia fuente"])


# ---------- E1.5: una sola manera de saber de qué parte es una pieza ----------
@pytest.mark.parametrize("clave", ["parte", "tablero"])
def test_E1_5_parte_o_tablero_se_ven_igual(tmp_path, clave):
    """Escenario: dos fotos ven la caja y solo una se usa. La pieza dice su parte con «parte» o con «tablero».
    Se espera: en los dos casos, cobertura_de_fotos ve la pieza y dice «1 de las 2»."""
    from proceso import comprobaciones
    d, _ = _caja_de_frente()
    for p in d["piezas"]:
        parte = p.pop("parte"); p[clave] = parte
    fuentes = dict(imagenes=[dict(id="F1", es_el_edificio="si", partes=["caja"]), dict(id="F2", es_el_edificio="si", partes=["caja"])])
    carpeta = caso_temporal(tmp_path / clave, d, fuentes=fuentes)
    H = comprobaciones.cobertura_de_fotos(carpeta, d)
    assert H and "1 de las 2" in H[0]["que"], f"con «{clave}» la cobertura no ve la pieza"


# ---------- E1.6: no se publica nada sin la puerta en verde para ese mismo volumen ----------
def _huella(carpeta):
    return hashlib.sha1(open(os.path.join(carpeta, "tres_vistas.json"), "rb").read()).hexdigest()[:12]


@pytest.mark.parametrize("estado", ["sin_puerta", "roja", "verde_de_otro_volumen"])
def test_E1_6_no_se_publica_sin_la_puerta_en_verde(tmp_path, estado):
    """Escenario: se intenta empaquetar el visor con un volumen cuya puerta no está en verde (o lo está, pero para otro volumen).
    Se espera: se niega, y el error nombra la puerta."""
    from pantalla import empaquetar_stl
    d, _ = _caja_de_frente(); carpeta = caso_temporal(tmp_path / "caso", d)
    if estado != "sin_puerta":
        json.dump(dict(huella=_huella(carpeta) if estado == "roja" else "000000000000", se_puede_ensenar=estado != "roja", por_que=[]),
                  open(os.path.join(carpeta, "puerta.json"), "w"))
    with pytest.raises(Exception, match="(?i)puerta"):
        empaquetar_stl.modelo_de_tres_vistas(carpeta)


def test_E1_6_con_la_puerta_en_verde_se_publica(tmp_path):
    """Escenario: la puerta está en verde para este mismo volumen. Se espera: se empaqueta."""
    from pantalla import empaquetar_stl
    d, _ = _caja_de_frente(); carpeta = caso_temporal(tmp_path / "caso", d)
    json.dump(dict(huella=_huella(carpeta), se_puede_ensenar=True, por_que=[]), open(os.path.join(carpeta, "puerta.json"), "w"))
    assert empaquetar_stl.modelo_de_tres_vistas(carpeta)


def test_E1_6_la_puerta_deja_su_resultado_con_la_huella(tmp_path):
    """Se espera: pasar la puerta deja puerta.json con la huella del tres_vistas.json que ha mirado y si se puede enseñar."""
    from proceso import puerta
    d, _ = _caja_de_frente(); carpeta = caso_temporal(tmp_path / "caso", d)
    puerta.pasar(carpeta)
    ruta = os.path.join(carpeta, "puerta.json"); assert os.path.exists(ruta), "la puerta no deja su resultado"
    P = json.load(open(ruta)); assert P["huella"] == _huella(carpeta) and isinstance(P["se_puede_ensenar"], bool)


# ---------- E1.7: la puerta solo depende de las comprobaciones del volumen ----------
# El legado (el bucle del tablero, lo congelado) y lo que es de otras etapas del camino (el agente, curador/): nada de eso es de la puerta.
NO_SON_DE_LA_PUERTA = ["proceso.tablero", "proceso.buscaminas", "proceso.jugadas", "proceso.al_tablero", "proceso.proyecto", "proceso.que_le_queda",
          "proceso.forma", "proceso.levantar_forma", "proceso.fotogrametria", "proceso.situar", "proceso.sombras", "proceso.seleccion",
          "proceso.fuentes", "proceso.alzado", "proceso.leer_cajas", "proceso.entre_fotos", "proceso.planos_tablero", "proceso.modelo3d",
          "representador", "expediente", "curador"]


def test_E1_7_la_puerta_no_carga_el_legado(tmp_path):
    """Escenario: se pasa la puerta a un caso con su tablero antiguo al lado. Se espera: no se carga ningún módulo del legado ni de
    otras etapas (el agente es la etapa «buscar», no es legado, pero tampoco es de la puerta)."""
    d, _ = _caja_de_frente()
    carpeta = caso_temporal(tmp_path / "caso", d, tablero=dict(medidas=[dict(pieza="caja", variable="H", fuente=None, metodo="a_ojo")]))
    codigo = ("import json, sys; sys.path.insert(0, %r); from proceso import puerta; puerta.pasar(%r); "
              "print(json.dumps(sorted(m for m in sys.modules)))") % (PRODUCTO, carpeta)
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, cwd=PRODUCTO, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    cargados = json.loads(r.stdout.strip().splitlines()[-1])
    malos = sorted({m for m in cargados for x in NO_SON_DE_LA_PUERTA if m == x or m.startswith(x + ".")})
    assert not malos, f"la puerta carga módulos que no son suyos: {', '.join(malos)}"


def test_E1_7_lo_del_proceso_va_aparte_y_no_bloquea(tmp_path):
    """Escenario: el tablero antiguo tiene una medida sin fuente. Se espera: la puerta no la cuenta entre sus motivos;
    va en un informe aparte («informe_del_proceso»)."""
    from proceso import puerta
    d, _ = _caja_de_frente()
    carpeta = caso_temporal(tmp_path / "caso", d, tablero=dict(medidas=[dict(pieza="caja", variable="H", fuente=None, metodo="a_ojo")]))
    P = puerta.pasar(carpeta)
    assert not any("valores_sin_fuente" in x for x in P["por_que"]), "una comprobación del proceso antiguo bloquea la puerta"
    assert any(h.get("comprobacion") == "valores_sin_fuente" for h in P.get("informe_del_proceso", [])), "falta el informe aparte del proceso"
