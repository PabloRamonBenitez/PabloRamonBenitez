"""E2 · La cámara por anillos, bien hecha (specs/E2_camara_por_anillos.md).

La torre inventada: fuste (radio 4, de 0 a 11 m), barril (15, de 11 a 29), tambor (13, de 29 a 32), visera (12, de 32 a 34) y remate
(5, de 34 a 41). La foto: a 150 m al sur, a 1,6 m del suelo, mirando a 20 m de altura, focal 1800 px, 1600 × 1200 px. Las marcas las
dibuja la cámara de la prueba (escena.py), nunca las funciones del método."""
import time
import numpy as np
import pytest
from escena import (ANILLOS_VISIBLES, anillos_para_el_metodo, camara_hacia, caso_temporal, cota_de, doc_de_torre, girar_mirada, hallazgos,
                    torre, vista_foto)


def _camara(**k):
    return camara_hacia(270.0, 150.0, 1.6, (0.0, 0.0, 20.0), 1800.0, (1600, 1200), **k)


def _comprobar_medidas(R, T, tol_cota=0.10, tol_radio=0.10):
    for (pieza, borde), a in zip(ANILLOS_VISIBLES, R["anillos"]):
        c, r, z0, z1 = T[pieza]; z = z1 if borde == "arriba" else z0
        assert abs(a["cota"] - z) <= tol_cota, f"{pieza} ({borde}): la foto mide la cota {a['cota']:.2f} m; es {z:.2f} m"
        assert abs(a["radio"] - r) <= tol_radio, f"{pieza} ({borde}): la foto mide el radio {a['radio']:.2f} m; es {r:.2f} m"


# ---------- E2.1 y E2.2: el punto «cerca» y la torre fuera del centro de la foto ----------
@pytest.mark.parametrize("grados", [0, 8, 15])
def test_E2_2_torre_fuera_del_centro_de_la_foto(grados):
    """Escenario: la misma foto, con la torre en el centro, a 8° y a 15° de él. Marcas exactas: izq, der y cerca (el punto más alto o
    más bajo del arco, como lo marca quien señala). Se espera: menos de 0,5 px de error, cotas y radios a ±0,10 m, la distancia de la
    cámara a ±2 % y su altura a ±0,5 m."""
    from proceso import tres_vistas as tv
    T = torre(); cam = girar_mirada(_camara(), grados)
    R = tv.anillos_de_foto(vista_foto(cam, anillos_para_el_metodo(cam, T)))
    assert R["error_px"] < 0.5, f"a {grados}° del centro las marcas exactas se apartan {R['error_px']:.2f} px de la cámara ajustada"
    assert abs(R["camara"]["distancia"] - 150.0) <= 3.0, f"la cámara sale a {R['camara']['distancia']:.1f} m; está a 150 m"
    assert abs(R["camara"]["altura"] - 1.6) <= 0.5, f"la cámara sale a {R['camara']['altura']:.1f} m de altura; está a 1,6 m"
    _comprobar_medidas(R, T)


def test_E2_1_marcas_sueltas_del_borde():
    """Escenario: la torre a 8° del centro; de cada anillo se marcan nueve puntos cualesquiera de su borde (sin decir cuál es izq, der
    o cerca). Se espera: lo mismo que arriba."""
    from proceso import tres_vistas as tv
    T = torre(); cam = girar_mirada(_camara(), 8)
    try: R = tv.anillos_de_foto(vista_foto(cam, anillos_para_el_metodo(cam, T, formato="puntos")))
    except Exception as e: pytest.fail(f"el método no acepta puntos sueltos del borde de un anillo: {e}")
    assert R["error_px"] < 0.5
    _comprobar_medidas(R, T)


# ---------- E2.3: límites físicos ----------
@pytest.mark.parametrize("caso, k", [("bajo_el_suelo", dict(altura=-13.0)), ("muy_ladeada", dict(alabeo=45.0))])
def test_E2_3_camara_imposible_se_rechaza(caso, k):
    """Escenario: marcas que solo encajan con una cámara 13 m bajo el suelo, o ladeada 45°. Se espera: anillos_de_fotos falla diciendo
    que la cámara no es posible (bajo el suelo, o fuera de los límites), en vez de medir con ella."""
    from proceso import comprobaciones as cp, tres_vistas as tv
    T = torre(); altura = k.get("altura", 1.6)
    cam = camara_hacia(270.0, 150.0, altura, (0.0, 0.0, 20.0), 1800.0, (1600, 1200), alabeo=k.get("alabeo", 0.0))
    d = doc_de_torre(T, vistas_extra={"foto": vista_foto(cam, anillos_para_el_metodo(cam, T))})
    H = cp.anillos_de_fotos(d, tv.construir(d))
    buenas = [h for h in H if h["gravedad"] == "falla" and "cámara" in h["que"] and any(w in h["que"] for w in ("suelo", "imposible", "límite", "alabeo"))]
    assert buenas, f"{caso}: la cámara imposible se acepta y se mide con ella ({[h['que'] for h in H] or 'sin hallazgos'})"


# ---------- E2.4: márgenes que contienen la verdad ----------
@pytest.mark.lenta
def test_E2_4_los_margenes_contienen_la_verdad():
    """Escenario: 12 fotos inventadas (rumbo y altura distintos) con 1,5 px de ruido en cada marca; el lector dice que señala con
    0,5 px (se queda corto). Se espera: la cota verdadera de cada anillo cae dentro del margen del 95 % en al menos el 90 % de los
    casos. El margen tiene que salir del propio ajuste, no de lo que diga el lector."""
    from proceso import tres_vistas as tv
    T = torre(); dentro = total = 0; fuera = []
    for i in range(12):
        rumbo = 250.0 + 40.0 * i / 11; cam = camara_hacia(rumbo, 130.0 + 5 * i, 1.6 + (i % 3), (0.0, 0.0, 20.0), 1800.0, (1600, 1200))
        an = anillos_para_el_metodo(cam, T, ruido=1.5, semilla=i)
        R = tv.anillos_de_foto(vista_foto(cam, an, rumbo=rumbo, error_px=0.5), margen=True); M = R["margen"]["anillos"]
        for (pieza, borde), a, m in zip(ANILLOS_VISIBLES, an, M):
            if a["cota"] is not None: continue
            z = cota_de(T, pieza, borde); total += 1
            if m["cota"]["min"] <= z <= m["cota"]["max"]: dentro += 1
            else: fuera.append(f"foto {i}, {pieza} {borde}: {z:.2f} fuera de [{m['cota']['min']:.2f}, {m['cota']['max']:.2f}]")
    assert dentro >= 0.9 * total, f"la verdad cae dentro del margen en {dentro} de {total} casos; por ejemplo: {fuera[:3]}"


# ---------- E2.5: rapidez ----------
def _foto_con_visera_corrida():
    T = torre(corrimiento_visera=(-2.5, -5.0)); cam = _camara()
    return T, vista_foto(cam, anillos_para_el_metodo(cam, T), rumbo=None, rumbo_aprox=270.0)


def test_E2_5_un_ajuste_con_rumbo_libre_tarda_poco():
    """Escenario: la visera corrida (−2,5; −5) m, sin rumbo (sale del ajuste). Se espera: el ajuste tarda 5 s o menos, con menos de
    0,5 px de error y el rumbo a ±1°."""
    from proceso import tres_vistas as tv
    T, v = _foto_con_visera_corrida()
    t = time.time(); R = tv.anillos_de_foto(v); s = time.time() - t
    assert R["error_px"] < 0.5 and abs((R["rumbo"] - 270.0 + 180) % 360 - 180) <= 1.0
    assert s <= 5.0, f"el ajuste tarda {s:.0f} s (se piden 5 como mucho)"


def test_E2_5_la_camara_de_cada_foto_se_calcula_una_vez(tmp_path, monkeypatch):
    """Escenario: se pasan todas las comprobaciones a un caso con una foto situada por anillos. Se espera: el ajuste de esa cámara se
    hace una sola vez (el margen sale de él, sin rehacerlo), y todo tarda 20 s o menos."""
    from proceso import comprobaciones as cp, revolucion, tres_vistas as tv
    tv._CAMARAS.clear(); veces = []; original = revolucion.ajustar_conjunto
    def contar(*a, **k):
        if k.get("arranques") is None: veces.append(1)
        return original(*a, **k)
    monkeypatch.setattr(revolucion, "ajustar_conjunto", contar)
    T, v = _foto_con_visera_corrida()
    carpeta = caso_temporal(tmp_path / "caso", doc_de_torre(T, vistas_extra={"foto": v}))
    t = time.time(); cp.todas(carpeta); s = time.time() - t
    assert len(veces) <= 1, f"la cámara de la foto se ajusta {len(veces)} veces en una pasada"
    assert s <= 20.0, f"las comprobaciones tardan {s:.0f} s (se piden 20 como mucho)"


# ---------- E2.6: sin rumbo por defecto ----------
def test_E2_6_sin_rumbo_no_se_pone_uno_por_defecto(tmp_path):
    """Escenario: anillos todos en el eje (no dicen de qué lado está hecha la foto) y la vista no dice su rumbo. Se espera: una falla
    «rumbo sin decir», en vez de poner la cámara al sur sin avisar."""
    from proceso import comprobaciones as cp
    T = torre(); cam = _camara()
    carpeta = caso_temporal(tmp_path / "caso", doc_de_torre(T, vistas_extra={"foto": vista_foto(cam, anillos_para_el_metodo(cam, T), rumbo=None)}))
    assert hallazgos(cp.todas(carpeta), gravedad="falla", contiene=["rumbo sin decir"])
