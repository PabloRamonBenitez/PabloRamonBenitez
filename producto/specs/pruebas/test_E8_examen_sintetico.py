"""E8 · Examen sintético: el programa solo, con datos buenos (specs/E8_examen_sintetico.md).

«Si los datos están bien y el volumen sale mal, el fallo es del programa» (CLAUDE.md, regla 3). Un edificio inventado, con su verdad
exacta: una torre redonda con la visera corrida, junto a un cuerpo bajo. Un satélite (desde la vertical), tres fotos (de frente desde
el sur, desde el sureste inclinada hacia arriba, y desde el aire) y una medida de Google (la visera: 24 m). El lector solo entrega
píxeles y dice qué pieza y qué borde es cada cosa; todo lo demás (escalas, cámaras, rumbos, cotas, radios, volumen) lo hace proceso/."""
import json, os
import pytest
import escena_e8 as E8
from escena import caso_temporal, solape


def _construir(marcas, carpeta):
    from proceso import medir, tres_vistas as tv
    doc = medir.de_marcas(marcas)                       # la etapa «medir» del camino (specs/A1)
    caso_temporal(carpeta, doc, google_earth=dict(medidas=marcas["google"]))
    return doc, tv.construir(doc)


@pytest.mark.lenta
def test_E8_1_con_datos_buenos_sale_el_edificio(tmp_path):
    """Se espera: solape con la verdad de al menos el 90 %, el alto de cada pieza a ±2 %, y la puerta en verde."""
    from proceso import puerta
    doc, S = _construir(E8.marcas(), tmp_path / "caso")
    s = solape(S["total"], E8.solido_de_verdad())
    assert s >= 0.90, f"solape con la verdad: {s * 100:.0f} % (se pide el 90 %)"
    for pieza in list(E8.REDONDAS) + ["cuerpo_bajo"]:
        assert pieza in S["piezas"] and not S["piezas"][pieza].is_empty(), f"falta la pieza «{pieza}»"
        b = S["piezas"][pieza].bounding_box(); h = b[5] - b[2]; v = E8.altura_de(pieza)
        assert abs(h - v) <= 0.02 * v, f"«{pieza}» mide {h:.2f} m de alto; mide {v:.2f} m"
    P = puerta.pasar(str(tmp_path / "caso"))
    assert P["se_puede_ensenar"], "la puerta no deja enseñar un edificio sacado bien de datos buenos: " + "; ".join(P["por_que"][:4])


@pytest.mark.lenta
@pytest.mark.parametrize("estropear, comprobacion", [
    ("foto_dependiente", "fotos_independientes"),     # F2 toma la escala de F1 y no hay F3: lo de F1 queda sin comprobar
    ("anillo_mal_nombrado", "anillos_de_fotos"),       # en F2, el canto de arriba del barril se dice del tambor
    ("foto_estirada", "anillos_de_fotos")])            # F2 está estirada un 5 % en vertical y no hay forma conocida
def test_E8_2_con_un_dato_estropeado_la_puerta_se_pone_en_rojo(tmp_path, estropear, comprobacion):
    """Se espera: la puerta en rojo, y entre sus motivos la comprobación que corresponde."""
    from proceso import puerta
    _construir(E8.marcas(estropear=estropear), tmp_path / "caso")
    P = puerta.pasar(str(tmp_path / "caso"))
    assert not P["se_puede_ensenar"], f"{estropear}: la puerta deja pasar un dato estropeado"
    assert any(x.startswith(comprobacion) for x in P["por_que"]), f"{estropear}: la puerta no dice «{comprobacion}» ({P['por_que'][:4]})"
