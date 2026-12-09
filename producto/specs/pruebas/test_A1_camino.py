"""A1 · Un solo camino, de punta a punta (specs/A1_un_solo_camino.md).

Hoy cada parte funciona (o no) por su cuenta y entre una y otra hay trabajo a mano: el agente deja un manifest que nadie lee, las
fuentes de cada edificio se escriben a mano, el guion de cada edificio hace las cuentas, las medidas de Google se pegan desde el chat,
y el visor se publica sin mirar la puerta. Estas pruebas piden un camino: el nombre del edificio entra y el archivo 3D sale, con un
dueño para cada archivo, la huella de lo que usó cada paso, y personas solo en dos sitios (la medida de Google y las marcas)."""
import json, os, shutil
import pytest
import escena_camino as EC
import escena_e8 as E8

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ORDEN = ["buscar", "clasificar", "leer", "medir", "construir", "comprobar", "examinar", "entregar"]


def _hacer(carpeta, **k):
    from proceso import camino
    return camino.hacer(str(carpeta), busqueda=os.path.join(str(carpeta), "busqueda_guardada.json"), **k)


def _estados(R): return {e["nombre"]: e for e in R["etapas"]}


# ---------- A1.1: las etapas, en orden, cada una con lo que entra y lo que sale ----------
def test_A1_1_las_etapas_y_lo_que_entra_y_sale_de_cada_una():
    """Se espera: proceso/camino.py declara las ocho etapas en este orden, cada una con los archivos que lee y los que escribe."""
    from proceso import camino
    assert [e["nombre"] for e in camino.ETAPAS] == ORDEN
    for e in camino.ETAPAS: assert e.get("entra") and e.get("sale"), f"la etapa «{e['nombre']}» no dice qué lee y qué escribe"


def test_A1_4_cada_archivo_tiene_un_solo_dueno():
    """Se espera: ningún archivo lo escriben dos etapas (hoy dos programas escriben el tres_vistas.json del Instituto)."""
    from proceso import camino
    vistos = {}
    for e in camino.ETAPAS:
        for f in e["sale"]:
            assert f not in vistos, f"«{f}» lo escriben «{vistos[f]}» y «{e['nombre']}»"; vistos[f] = e["nombre"]
    assert camino.ENTRADAS_DE_PERSONAS == EC.ENTRADAS_DE_PERSONAS, "las personas solo ponen el encargo, la medida de Google y las marcas"


# ---------- A1.2 y A1.5: de punta a punta, sin tocar nada a mano ----------
@pytest.mark.lenta
def test_A1_2_de_punta_a_punta_sin_tocar_nada_a_mano(tmp_path):
    """Escenario: la carpeta solo tiene el encargo, la búsqueda guardada (con una imagen de otro edificio), la medida de Google y las
    marcas del lector. Se espera, sin tocar nada por medio:
      - el agente descarta la imagen del otro edificio y se queda con las tres fotos y el satélite;
      - el archivo 3D entregado se parece a la verdad en al menos un 90 % (solape de volúmenes);
      - la puerta en verde, y la entrega con el archivo 3D y la lámina;
      - camino.json dice, de cada etapa, la huella de lo que leyó y de lo que escribió;
      - todo archivo que no estaba al principio lo ha escrito una etapa."""
    carpeta = tmp_path / "caso"; antes = EC.preparar(carpeta)
    R = _hacer(carpeta); E = _estados(R)
    for n in ORDEN:
        assert E[n]["estado"] in ("hecha", "al_dia", "no_aplica"), f"la etapa «{n}» acaba «{E[n]['estado']}»: {E[n].get('motivo') or E[n].get('falta')}"
    F = json.load(open(carpeta / "fuentes.json", encoding="utf-8"))
    del_edificio = {im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si"}
    assert del_edificio == {"F1", "F2", "F3", "SAT"}, f"el agente se queda con {sorted(del_edificio)}"
    assert json.load(open(carpeta / "puerta.json"))["se_puede_ensenar"] is True
    for f in ("entrega/total.stl", "entrega/lamina.png"): assert (carpeta / f).exists(), f"falta la entrega «{f}»"
    import trimesh, manifold3d as m3
    from escena import solape
    g = trimesh.load(carpeta / "entrega" / "total.stl")
    M = m3.Manifold(m3.Mesh(vert_properties=g.vertices.astype("float32"), tri_verts=g.faces.astype("uint32")))
    s = solape(M, E8.solido_de_verdad()); assert s >= 0.90, f"el archivo 3D entregado se parece a la verdad un {s * 100:.0f} %"
    C = json.load(open(carpeta / "camino.json", encoding="utf-8"))
    for n in ORDEN:
        if E[n]["estado"] == "no_aplica": continue
        assert C[n]["entradas"] and C[n]["salidas"], f"camino.json no guarda las huellas de «{n}»"
    escritos = {f for n in C for f in C[n]["salidas"]}
    nuevos = set(EC._archivos(carpeta)) - set(antes) - {"camino.json"}
    sin_dueno = sorted(f for f in nuevos if not any(f == e or f.startswith(e.rstrip("/") + "/") for e in escritos))
    assert not sin_dueno, f"archivos que ninguna etapa dice haber escrito: {sin_dueno[:5]}"


# ---------- A1.3: nada caducado, nada tocado a mano ----------
@pytest.mark.lenta
def test_A1_3_cambiar_una_entrada_rehace_solo_lo_que_depende_de_ella(tmp_path):
    """Escenario: tras una pasada completa, el lector mueve una marca. Se espera: buscar y clasificar quedan «al_dia»; de leer a entregar
    se rehacen («hecha»)."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta); _hacer(carpeta)
    M = json.load(open(carpeta / "marcas.json", encoding="utf-8")); M["imagenes"][1]["bordes"][0]["puntos"][0][0] += 1.0
    json.dump(M, open(carpeta / "marcas.json", "w", encoding="utf-8"))
    E = _estados(_hacer(carpeta))
    assert E["buscar"]["estado"] == "al_dia" and E["clasificar"]["estado"] == "al_dia"
    for n in ("leer", "medir", "construir", "comprobar", "entregar"): assert E[n]["estado"] == "hecha", f"«{n}» no se rehace al cambiar las marcas"


@pytest.mark.lenta
def test_A1_3_un_archivo_tocado_a_mano_no_se_entrega(tmp_path):
    """Escenario: tras una pasada completa, alguien cambia a mano el tres_vistas.json. Se espera: el camino no entrega y dice que ese
    archivo se ha tocado a mano (su huella no es la que dejó su etapa)."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta); _hacer(carpeta)
    d = json.load(open(carpeta / "tres_vistas.json", encoding="utf-8")); d["nota_a_mano"] = "cambio"
    json.dump(d, open(carpeta / "tres_vistas.json", "w", encoding="utf-8"))
    R = _hacer(carpeta, desde="entregar")
    assert not R["entregado"] and any("a mano" in str(e.get("motivo", "")) for e in R["etapas"]), "se entrega un archivo tocado a mano"


# ---------- A1.6: lo que falta se dice, y no se piden fotos ----------
def test_A1_6_sin_marcas_el_camino_se_para_y_dice_que_falta(tmp_path):
    """Escenario: todo menos las marcas del lector. Se espera: el camino se para en «leer», dice qué imágenes hay que marcar (F1, F2, F3
    y el satélite), no sigue, no entrega y no pide más fotos."""
    carpeta = tmp_path / "caso"; EC.preparar(carpeta, con_marcas=False)
    R = _hacer(carpeta); E = _estados(R)
    assert E["leer"]["estado"] == "falta"
    falta = " ".join(map(str, E["leer"]["falta"]))
    assert all(k in falta for k in ("F1", "F2", "F3", "SAT")), f"no dice qué imágenes marcar: {E['leer']['falta']}"
    assert all(E[n]["estado"] not in ("hecha",) for n in ORDEN[ORDEN.index("leer") + 1:]) and not R["entregado"]
    assert "marc" in falta.lower(), "no dice que lo que falta es marcar"
    assert not any(w in falta.lower() for w in ("más fotos", "otra foto", "nuevas fotos", "fotograma")), "pide fotos en vez de marcas"


# ---------- A1.7: los tres edificios reales pasan por el mismo camino ----------
@pytest.mark.parametrize("caso", ["salut", "crematorio", "instituto"])
def test_A1_7_los_edificios_reales_pasan_por_el_mismo_camino(tmp_path, caso):
    """Escenario: una copia de cada edificio. Se espera: el camino, de «construir» a «comprobar», corre sin errores y deja camino.json
    con las huellas (los tres edificios usan el mismo camino, no un guion cada uno)."""
    from proceso import camino
    copia = tmp_path / caso; shutil.copytree(os.path.join(PRODUCTO, "casos", caso), copia)
    R = camino.hacer(str(copia), desde="construir", hasta="comprobar"); E = _estados(R)
    for n in ("construir", "comprobar"): assert E[n]["estado"] == "hecha", f"{caso}: «{n}» acaba «{E[n]['estado']}»: {E[n].get('motivo')}"
    C = json.load(open(copia / "camino.json", encoding="utf-8")); assert C["construir"]["entradas"] and C["comprobar"]["salidas"]
