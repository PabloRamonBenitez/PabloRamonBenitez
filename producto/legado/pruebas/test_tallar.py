"""Tallar el volumen con siluetas. Cuerpo inventado: una esfera de 6 m de radio con un cubo pegado, visto por cámaras inventadas en anillo
(como un dron que da la vuelta) y desde arriba."""
import numpy as np
from legado.proceso_antiguo.tallar import rejilla, proyectar, tallar, malla, caja_comun

TAM = (320, 240)


def _dentro(P): P = np.asarray(P, float); return (np.linalg.norm(P - [0, 0, 6], axis=1) <= 6) | (np.all(np.abs(P - [8, 0, 3]) <= 3, axis=1))


def _camara(C, mira=(2, 0, 5), f=260.0):
    C, mira = np.array(C, float), np.array(mira, float); z = (mira - C) / np.linalg.norm(mira - C); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.array([x, y, z])
    return np.array([[f, 0, TAM[0] / 2], [0, f, TAM[1] / 2], [0, 0, 1.0]]), R, -R @ C


def _silueta(cam, muestras):
    S = np.zeros((TAM[1], TAM[0]), np.uint8); px, d = proyectar(*cam, muestras); u, v = np.round(px[:, 0]).astype(int), np.round(px[:, 1]).astype(int)
    ok = d & (u >= 0) & (u < TAM[0]) & (v >= 0) & (v < TAM[1]); S[v[ok], u[ok]] = 1
    from scipy.ndimage import binary_closing
    return binary_closing(S, iterations=2).astype(np.uint8)


def _escena(n_anillo=12, n_arriba=4):
    rng = np.random.default_rng(0); M = rng.uniform([-7, -7, 0], [12, 7, 13], (400000, 3)); M = M[_dentro(M)]
    cams = [_camara((2 + 45 * np.cos(a), 45 * np.sin(a), 22)) for a in np.linspace(0, 2 * np.pi, n_anillo, endpoint=False)] + [_camara((2 + 12 * np.cos(a), 12 * np.sin(a), 60)) for a in np.linspace(0.3, 6.5, n_arriba, endpoint=False)]
    return cams, [_silueta(c, M) for c in cams]


def test_lo_que_queda_sin_tallar_es_el_cuerpo():
    cams, sil = _escena(); C, forma = rejilla((-9, -9, -1), (14, 9, 15), 0.5); R = tallar(C, cams, sil, margen_px=1); real = _dentro(C)
    acierto = (R["llena"] & real).sum() / (R["llena"] | real).sum(); assert acierto > 0.80                        # la envolvente coincide con el cuerpo
    assert (real & ~R["llena"] & ~R["niebla"]).sum() < 0.02 * real.sum()                                            # y casi no se ha quitado nada que fuera cuerpo
    m = malla(R["llena"], forma, (-9, -9, -1), 0.5); vol = real.sum() * 0.5 ** 3; assert abs(m.volume - R["llena"].sum() * 0.5 ** 3) < 1e-6 and 0.9 * vol < m.volume < 1.35 * vol      # la malla encierra justo las celdas llenas
    assert abs(m.bounds[1][2] - 12.0) < 1.0 and 0 <= m.bounds[1][0] - 11.0 <= 1.25                                  # lo alto de la esfera y el canto del cubo, en su sitio


def test_una_silueta_mal_recortada_no_se_come_el_edificio():
    cams, sil = _escena(); rota = sil[3].copy(); rota[:, : TAM[0] // 2] = 0; sil2 = sil[:3] + [rota] + sil[4:]       # a una foto le falta media silueta
    C, _ = rejilla((-9, -9, -1), (14, 9, 15), 0.5); real = _dentro(C)
    una = tallar(C, cams, sil2, fuera_min=1, margen_px=1); dos = tallar(C, cams, sil2, fuera_min=2, margen_px=1)
    perdido = lambda R: (real & ~R["llena"] & ~R["niebla"]).sum() / real.sum()
    assert perdido(una) > 0.25 and perdido(dos) < 0.03                                                              # fiarse de una sola foto destroza; pedir dos, no


def test_con_pocas_fotos_no_se_afirma_y_la_zona_comun_encuentra_el_edificio():
    cams, sil = _escena(n_anillo=2, n_arriba=0); C, _ = rejilla((-9, -9, -1), (14, 9, 15), 1.0); R = tallar(C, cams, sil)
    assert R["niebla"].sum() > 0 and not R["llena"].any()                                                           # dos fotos no bastan para dar nada por lleno
    cams, _ = _escena(); lo, hi = caja_comun(cams, [TAM] * len(cams), alcance=60); assert np.all(lo < [-6, -6, 0.5]) and np.all(hi > [11, 6, 12])
