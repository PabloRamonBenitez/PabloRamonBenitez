"""Leer un plano acotado inventado, del que se conocen todas las medidas: tiene que recuperarlas, sacar la escala y señalar la cota y
la marca de nivel puestas mal a propósito."""
import os, shutil, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
pytestmark = pytest.mark.skipif(shutil.which("tesseract") is None, reason="falta Tesseract (apt install tesseract-ocr)")

MPX = 0.05                       # el plano inventado: 5 cm por píxel
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _plano(ruta, parciales=("16 000", "18 000", "16 000"), total="50 000", niveles=("0.000", "8.000", "20.000")):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("L", (1400, 720), 255); d = ImageDraw.Draw(im); f = ImageFont.truetype(F, 15); gris = 110
    d.rectangle([100, 360, 1100, 520], outline=40, width=2); d.rectangle([420, 120, 780, 360], outline=40, width=2)        # un bloque bajo y una torre
    xs = [100, 420, 780, 1100]
    def cota_h(y, a, b, txt):
        d.line([a, y, b, y], fill=gris, width=1)
        for x in (a, b): d.line([x, y - 7, x, y + 7], fill=gris, width=1)
        w = d.textlength(txt, font=f); d.text(((a + b) / 2 - w / 2, y - 19), txt, fill=gris, font=f)
    for (a, b), t in zip(zip(xs, xs[1:]), parciales): cota_h(600, a, b, t)
    d.line([100, 600, 1100, 600], fill=gris, width=1); cota_h(650, 100, 1100, total)
    for y, t in zip((520, 360, 120), niveles):                                                                               # marcas de nivel a la derecha
        d.text((1240, y - 20), t, fill=gris, font=f); d.line([1235, y, 1300, y], fill=gris, width=1)
    cap = Image.new("L", (400, 26), 255); dc = ImageDraw.Draw(cap)                                                           # una cota vertical: 20 m de alto total
    w = dc.textlength("20 000", font=f); dc.text((200 - w / 2, 4), "20 000", fill=gris, font=f)
    im.paste(cap.rotate(90, expand=True), (30, 120)); d.line([60, 120, 60, 520], fill=gris, width=1)
    for y in (120, 520): d.line([53, y, 67, y], fill=gris, width=1)
    im.save(ruta)


def test_recupera_cotas_escala_cadena_y_niveles(tmp_path):
    from proceso.leer_plano import leer, medir, frases
    r = str(tmp_path / "plano.png"); _plano(r); P = leer(r)
    h = sorted(c["valor_m"] for c in P["cotas"] if c["eje"] == "horizontal"); assert h == [16.0, 16.0, 18.0, 50.0]
    assert [c["valor_m"] for c in P["cotas"] if c["eje"] == "vertical"] == [20.0]
    assert abs(P["escala"]["m_px"] - MPX) < 0.0005 and P["escala"]["cotas_que_cuadran"] == 5
    assert [k["estado"] for k in P["cadenas"]] == ["suma"] and P["cadenas"][0]["suma_m"] == 50.0
    assert sorted(n["valor_m"] for n in P["niveles"]) == [0.0, 8.0, 20.0] and all(n["estado"] == "cuadra" for n in P["niveles"])
    assert P["misma_escala_en_los_dos_ejes"] is True
    m, margen = medir(P, [420, 120], [780, 120]); assert abs(m - 18.0) < 0.2 and margen < 0.5            # el ancho de la torre, que no está acotado arriba
    assert not any("no cuadra" in t or "NO coincide" in t for t in frases(P))


def test_senala_la_cota_y_el_nivel_que_estan_mal(tmp_path):
    from proceso.leer_plano import leer, frases
    r = str(tmp_path / "malo.png"); _plano(r, parciales=("16 000", "24 000", "16 000"), niveles=("9.000", "8.000", "20.000")); P = leer(r)
    mala = [c for c in P["cotas"] if c["estado"] == "no_cuadra"]; assert [c["valor_m"] for c in mala] == [24.0]
    assert [k["estado"] for k in P["cadenas"]] == ["no_suma"]
    n = next(n for n in P["niveles"] if n["valor_m"] == 9.0); assert n["estado"] == "no_cuadra" and abs(n["deberia_ser_m"]) < 0.3
    t = " ".join(frases(P)); assert "no cuadra" in t and "NO coincide" in t and "debería ser" in t


def test_interpretar_unidades():
    from proceso.leer_plano import interpretar
    assert interpretar("22 371") == (22.371, "mm") and interpretar("23.050") == (23.05, "m") and interpretar("11,500") == (11.5, "m")
    assert interpretar("12") is None and interpretar("abc") is None and interpretar("") is None


def test_una_cadena_de_cotas_se_pasa_una_sola_vez_aunque_dos_piezas_tengan_el_mismo_ancho():
    """Una banda que recorre toda la fachada tiene el mismo ancho que el bloque: la cadena de tramos acotados ya entró con el bloque; no
    se repiten sus tramos como piezas nuevas (eso llenaba el diario de «tramos» que no son nada)."""
    from legado.proceso_antiguo.al_tablero import desde_plano
    cota = lambda a, b, v, y: dict(eje="horizontal", estado="cuadra", valor_m=v, p0=[a, y], p1=[b, y], largo_px=b - a)
    lectura = dict(escala=dict(m_px=0.1, dispersion=0.002), cotas=[cota(0, 400, 40.0, 900), cota(400, 1000, 60.0, 900), cota(0, 1000, 100.0, 950)],
                   niveles=[dict(y=100, valor_m=20.0, estado="cuadra"), dict(y=300, valor_m=0.0, estado="cuadra")])
    pl = dict(id="alzado", proyecto=True, ejes=dict(h="X", v="Z"), piezas=dict(bloque=[0, 200, 1000, 300], banda=[0, 240, 1000, 260]))
    d = desde_plano(pl, lectura)
    tramos = [p["id"] for p in d["piezas"] if "tramo" in p["id"]]; assert tramos == ["alzado_bloque_tramo1", "alzado_bloque_tramo2"]
    assert len([r for r in d["reglas"] if r["tipo"] == "cadena"]) == 1
    W = {m["pieza"]: m["valor"] for m in d["medidas"] if m["variable"] == "W" and m["pieza"] in ("bloque", "banda")}; assert W == {"bloque": 100.0, "banda": 100.0}   # las dos tienen su ancho, por la cota total
