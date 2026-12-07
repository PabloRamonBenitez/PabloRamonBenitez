"""E4 · Cada medida a su profundidad: la lección del 11 % (specs/E4_cada_medida_a_su_profundidad.md).

Una torre redonda de 12 m de radio y 30 m de alto, fotografiada de frente desde 110 m (a su eje), a 1,6 m del suelo. La escala sale
del ancho de su silueta (24 m, de Google Earth); el alto, de los cantos de arriba y de abajo en el frente de la torre, que está 12 m
más cerca de la cámara que el eje. Si todo se pasa a metros con la escala del eje, la torre sale de 33,3 m (+11 %) y hoy ninguna
comprobación lo ve. Es el error que dio los pisos de 3,10 m de la maqueta."""
import math
import numpy as np
import pytest
from escena import Camara, caso_temporal, circulo, hallazgos

R_, H_, D_, OJO, F_, TAM = 12.0, 30.0, 110.0, 1.6, 1500.0, (1400, 1000)


def _torre_de_frente(fondo_frente=None, fondo_escala=None, con_camara=True):
    cam = Camara((0.0, -D_, OJO), (0.0, 0.0, OJO), F_, TAM)
    al = math.acos(R_ / D_); fi = -math.pi / 2
    tl, tr = [(R_ * math.cos(fi + s * al), R_ * math.sin(fi + s * al), OJO) for s in (-1, 1)]
    (uL, vm), (uR, _) = sorted(cam.proyecta([tl, tr]).tolist())
    v_arriba = float(cam.proyecta([[0.0, -R_, H_]])[0, 1]); v_abajo = float(cam.proyecta([[0.0, -R_, 0.0]])[0, 1])
    banda = [[uL - 60, v_abajo], [uR + 60, v_abajo], [uR + 60, v_arriba], [uL - 60, v_arriba]]
    escala = dict(de=[uL, vm], a=[uR, vm], metros=2 * R_, viene_de="google:diametro_de_la_torre", mecanismo="google_earth")
    if fondo_escala: escala["fondo"] = fondo_escala
    frontal = dict(tipo="frontal", fuente="F1 (foto inventada)", archivo="F1.jpg", tamano=list(TAM), escala=escala,
                   ancla=dict(punto=[TAM[0] / 2, TAM[1] / 2], vale=[0.0, OJO]))
    if con_camara: frontal.update(distancia=D_, ojo=[0.0, OJO])
    t_banda = dict(vista="frontal", puntos=np.round(banda, 2).tolist(), pieza="torre")
    if fondo_frente: t_banda["fondo"] = fondo_frente
    return dict(nombre="torre de frente", vistas=dict(planta=dict(tipo="planta", en_metros=True, fuente="google:planta"), frontal=frontal),
                trazos=dict(torre_p=dict(vista="planta", puntos=circulo(0.0, 0.0, R_)), torre_banda=t_banda),
                piezas=[dict(id="torre", parte="torre", modo="interseccion", recortes=["torre_p", "torre_banda"])])


def test_E4_1_una_pieza_redonda_sin_camara_falla(tmp_path):
    """Escenario: la foto se usa como alzado sin decir desde dónde está hecha (sin «distancia») y construye una pieza redonda.
    Se espera: falla «misma_profundidad»: «necesita cámara»."""
    from proceso import comprobaciones as cp
    carpeta = caso_temporal(tmp_path / "caso", _torre_de_frente(con_camara=False))
    assert hallazgos(cp.todas(carpeta), "misma_profundidad", "falla", ["necesita cámara"])


def test_E4_2_con_el_fondo_de_cada_cosa_la_torre_mide_30_m():
    """Escenario: los cantos se marcan en el frente («fondo»: «frente») y la escala en la silueta («fondo»: «silueta»); el método
    calcula esas profundidades desde la planta. Se espera: la torre mide 30,0 ± 0,1 m y arranca en 0,0 ± 0,1 m."""
    from proceso import tres_vistas as tv
    d = _torre_de_frente(fondo_frente="frente", fondo_escala="silueta")
    try: S = tv.construir(d)
    except Exception as e: pytest.fail(f"el método no entiende «fondo»: «frente» / «silueta»: {e}")
    b = S["piezas"]["torre"].bounding_box()
    assert abs(b[2]) <= 0.1 and abs((b[5] - b[2]) - H_) <= 0.1, f"la torre va de {b[2]:.2f} a {b[5]:.2f} m; va de 0 a 30 m"


def test_E4_3_un_fondo_mal_puesto_falla_con_su_numero(tmp_path):
    """Escenario: los mismos trazos sin decir a qué fondo están (todo en el plano del eje). Se espera: falla «misma_profundidad» con
    el error de tamaño en % (el frente está 12 m más cerca: un 12 %)."""
    from proceso import comprobaciones as cp
    carpeta = caso_temporal(tmp_path / "caso", _torre_de_frente())
    H = hallazgos(cp.todas(carpeta), "misma_profundidad", "falla")
    assert H, "la torre sale un 11 % más alta y ninguna comprobación lo ve"
    assert any(10.0 <= float(h.get("numero", 0)) <= 14.0 for h in H), f"el número no es el error de tamaño en % ({[h.get('numero') for h in H]})"
