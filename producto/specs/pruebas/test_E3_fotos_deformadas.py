"""E3 · Fotos estiradas y recortadas (specs/E3_fotos_estiradas_y_recortadas.md).

La misma torre y la misma foto que en E2, pero la imagen está estirada en vertical o recortada. Los anillos solos no lo pueden ver
nunca: una foto estirada un 5 % encaja igual de bien (0,00 px) y todas sus alturas salen un 5 % más altas."""
import numpy as np
import pytest
from escena import (ANILLOS_VISIBLES, anillos_para_el_metodo, camara_hacia, caso_temporal, circulo_vertical, cota_de, doc_de_torre,
                    hallazgos, torre, vista_foto)


def _camara(**k):
    return camara_hacia(270.0, 150.0, 1.6, (0.0, 0.0, 20.0), 1800.0, (1600, 1200), **k)


def _forma_conocida(cam, radio, ruido=0.0, semilla=0):
    """Un círculo de `radio` m pintado de frente en la cara del barril que mira a la cámara, a 20 m de altura (como un reloj o un ojo de
    buey): sus puntos en la foto, y que su plano mira hacia la cámara."""
    P = circulo_vertical(cam, (0.0, -15.05, 20.0), radio, normal=(0.0, -1.0), n=24)
    if ruido: P = P + np.random.default_rng(semilla).normal(0.0, ruido, P.shape)
    return dict(tipo="circulo", puntos=P.round(2).tolist(), normal="hacia_la_camara")


def _cotas_desconocidas(T, anillos):
    return [(i, cota_de(T, p, b)) for i, ((p, b), a) in enumerate(zip(ANILLOS_VISIBLES, anillos)) if a["cota"] is None]


def test_E3_1_el_estiramiento_sale_de_una_forma_conocida():
    """Escenario: la foto está estirada un 5 % en vertical y tiene un círculo de 3 m de radio pintado de frente. Se espera: el método
    mide el estiramiento (1,05 ± 0,01) con su margen, y con él cada cota sale a menos del 1 % de la verdad."""
    from proceso import tres_vistas as tv
    T = torre(); cam = _camara(aspecto=1.05); an = anillos_para_el_metodo(cam, T)
    R = tv.anillos_de_foto(vista_foto(cam, an, forma_conocida=_forma_conocida(cam, 3.0)))
    assert "aspecto" in R, "el método no mide el estiramiento de la foto (falta «aspecto»)"
    assert abs(R["aspecto"]["valor"] - 1.05) <= 0.01, f"el estiramiento sale {R['aspecto']['valor']:.3f}; es 1,050"
    for i, z in _cotas_desconocidas(T, an):
        assert abs(R["anillos"][i]["cota"] - z) <= max(0.10, 0.01 * z), f"cota {R['anillos'][i]['cota']:.2f} m; es {z:.2f} m"


def test_E3_1_un_estiramiento_escrito_a_mano_falla(tmp_path):
    """Escenario: la vista dice «aspecto»: 1,05 sin ninguna forma conocida marcada en la foto. Se espera: falla «foto_deformada»."""
    from proceso import comprobaciones as cp
    T = torre(); cam = _camara(aspecto=1.05)
    carpeta = caso_temporal(tmp_path / "caso", doc_de_torre(T, vistas_extra={"foto": vista_foto(cam, anillos_para_el_metodo(cam, T), aspecto=1.05)}))
    assert hallazgos(cp.todas(carpeta), "foto_deformada", "falla"), "un estiramiento sin prueba se acepta"


def test_E3_2_un_estiramiento_dudoso_no_se_aplica_y_va_al_margen():
    """Escenario: la foto está estirada un 2 %; la forma conocida es pequeña (0,8 m de radio, unos 20 px) y está marcada con 1 px de
    error, así que su medida no excluye 1,00. Se espera: el estiramiento no se aplica («aplicado»: falso) y el margen de cada cota
    contiene la verdad."""
    from proceso import tres_vistas as tv
    T = torre(); cam = _camara(aspecto=1.02); an = anillos_para_el_metodo(cam, T, ruido=0.5, semilla=3)
    R = tv.anillos_de_foto(vista_foto(cam, an, forma_conocida=_forma_conocida(cam, 0.8, ruido=1.0)), margen=True)
    assert "aspecto" in R and R["aspecto"]["aplicado"] is False, "un estiramiento que no se distingue de 1,00 no debe aplicarse"
    M = R["margen"]["anillos"]
    for i, z in _cotas_desconocidas(T, an):
        assert M[i]["cota"]["min"] <= z <= M[i]["cota"]["max"], f"la cota verdadera {z:.2f} cae fuera de [{M[i]['cota']['min']:.2f}, {M[i]['cota']['max']:.2f}]"


def test_E3_3_un_recorte_va_al_margen():
    """Escenario: la foto está recortada: su centro óptico queda 120 px (el 10 % del alto) por debajo del centro de la imagen. Sin
    líneas de fuga no se puede medir. Se espera: el margen de cada cota contiene la verdad."""
    from proceso import tres_vistas as tv
    T = torre(); cam = _camara(centro=(0.0, 120.0)); an = anillos_para_el_metodo(cam, T)
    R = tv.anillos_de_foto(vista_foto(cam, an), margen=True); M = R["margen"]["anillos"]
    for i, z in _cotas_desconocidas(T, an):
        assert M[i]["cota"]["min"] <= z <= M[i]["cota"]["max"], f"la cota verdadera {z:.2f} cae fuera de [{M[i]['cota']['min']:.2f}, {M[i]['cota']['max']:.2f}]"
