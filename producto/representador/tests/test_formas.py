"""Catálogo de formas: el programa reconoce cada forma en puntos con ruido y en trozos del modelo real del Salut."""
import os, sys
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from representador.formas import superficie, reconocer, solido_lamina, CATALOGO
from expediente.escala import medir, combinar

NPZ = os.path.join(os.path.dirname(__file__), "..", "..", "volumen", "modelo_salut.npz")
CASOS = {"plano": dict(a=0.2, b=-0.1, c=3), "paraboloide_hiperbolico": dict(x0=1, y0=2, z0=5, k=0.08, theta=0.4),
         "paraboloide_eliptico": dict(x0=0, y0=0, z0=8, a=6, b=9), "cilindro": dict(x0=3, y0=-2, r=7), "cono": dict(x0=0, y0=0, r0=6, tan_a=-0.4),
         "esfera": dict(x0=0, y0=0, z0=1, R=10), "hiperboloide": dict(x0=0, y0=0, a=5, c=8, z0=10), "toro": dict(x0=0, y0=0, R=10, r=2, z0=3)}


@pytest.mark.parametrize("nombre", sorted(CASOS))
def test_reconoce_cada_forma_con_ruido(nombre):
    P = superficie(nombre, CASOS[nombre], 25, 10).reshape(-1, 3) + np.random.default_rng(0).normal(0, 0.03, (625, 3))
    assert reconocer(P, ruido=0.03)[0][0] == nombre


def test_curvatura_distingue_cupula_y_silla():
    r_hp = reconocer(superficie("paraboloide_hiperbolico", CASOS["paraboloide_hiperbolico"], 25, 10).reshape(-1, 3))
    r_es = reconocer(superficie("esfera", CASOS["esfera"], 25, 10).reshape(-1, 3))
    assert r_hp[0][3]["K_mediana"] < 0 < r_es[0][3]["K_mediana"]


def test_lamina_es_solido_cerrado():
    t = solido_lamina(superficie("paraboloide_hiperbolico", CASOS["paraboloide_hiperbolico"], 20, 10), 0.3)
    assert t.is_watertight and t.volume > 0


@pytest.mark.skipif(not os.path.exists(NPZ), reason="falta volumen/modelo_salut.npz")
def test_reconoce_las_piezas_del_salut():
    import trimesh
    D = np.load(NPZ); M = trimesh.Trimesh(D["v"], D["f"], process=False)
    P, fi = trimesh.sample.sample_surface_even(M, 60000, seed=1); N = M.face_normals[fi]
    d = np.hypot(P[:, 0] - 7.92, P[:, 1] - 12.21); h = np.abs(N[:, 2]) < 0.2; rng = np.random.default_rng(0)
    for sel, r in ((h & (P[:, 2] > 33.5) & (P[:, 2] < 38.5) & (d > 12), 13.55), (h & (P[:, 2] > 44) & (P[:, 2] < 50) & (d < 6), 5.10),
                   (h & (P[:, 2] > 9.5) & (P[:, 2] < 14) & (d < 9.5) & (d > 7), 8.6)):
        Q = P[sel]; Q = Q[rng.choice(len(Q), min(1500, len(Q)), replace=False)]; res = reconocer(Q, ruido=0.05)
        assert res[0][0] == "cilindro" and abs(res[0][2]["r"] - r) < 0.1


def test_escala_con_objetos():
    v, s = medir(26.3, 286, "persona_adulta")
    assert abs(v - 18.49) < 0.01 and 1.0 < s < 2.0                   # la sala del crematorio con las dos personas
    v2, s2 = combinar([(18.5, 1.8), (17.0, 1.5)]); assert 17.0 < v2 < 18.5 and s2 < 1.5


def test_regladas_de_las_conchas_son_desarrollables():
    from representador.formas import arco, reglada, cono_general, cilindro_general, desarrollable
    A = arco([0, 0, 0], [1, 0, 0], [0, 0, 1], 16, 18.5); B = arco([0, -15, 0], [1, 0, 0], [0, 0, 1], 9, 10)
    for G in (reglada(A, B), cono_general([2, -40, -3], A, 0.55, 1.0), cilindro_general(A, [0, -1, -0.3], 0, 12)):
        assert desarrollable(G.reshape(-1, 3))[0] and solido_lamina(G, 0.3).is_watertight
    for nom in ("esfera", "paraboloide_hiperbolico"):                 # controles: no son desarrollables
        assert not desarrollable(superficie(nom, CASOS[nom], 30, 10).reshape(-1, 3))[0]
