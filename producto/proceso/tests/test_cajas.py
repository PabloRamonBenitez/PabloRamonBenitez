"""Medir un volumen visto en esquina. Caja inventada de 40 × 17 × 55 m con plantas cada 4,2 m y vanos cada 3,3 m, y cámaras inventadas:
una con las verticales corregidas (dos puntos de fuga), como la fotografía de arquitectura, y otra mirando hacia arriba (tres)."""
import numpy as np, cv2
from proceso.abatir import medir_caja, camara_de_caja, ajustar_a_bordes, medir_caja_con_lineas, caras_por_fugas
from legado.proceso_antiguo.leer_cajas import leer

W, D, H = 40.0, 17.0, 55.0; TAM = (1000, 900)


def _cam(C, mira, f=650.0, centro=None, a_nivel=False):
    C, mira = np.array(C, float), np.array(mira, float)
    if a_nivel: mira = np.array([mira[0], mira[1], C[2]])           # plano del cuadro vertical: las verticales salen paralelas
    z = (mira - C) / np.linalg.norm(mira - C); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); cx, cy = centro or (TAM[0] / 2, TAM[1] / 2)
    return np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]]) @ np.c_[np.array([x, y, z]), -np.array([x, y, z]) @ C]


def _px(P, X): x = P @ np.array([*X, 1.0]); return (x[:2] / x[2]).tolist()
def _caras(P, z0=0.0):          # frente: plano y = 0 (x de 0 a W); costado: plano x = 0 (y de 0 a D); arista común en x = 0, y = 0
    return [_px(P, q) for q in ((0, 0, z0), (W, 0, z0), (W, 0, H), (0, 0, H))], [_px(P, q) for q in ((0, D, z0), (0, 0, z0), (0, 0, H), (0, D, H))]


DOS = _cam((-30, -45, 2), (10, 5, 2), centro=(500, 780), a_nivel=True)           # a la altura de la calle, con el eje desplazado hacia abajo
TRES = _cam((-28, -50, 2), (12, 4, 30), f=700.0)                                 # mirando hacia arriba


def test_perspectiva_de_dos_y_de_tres_puntos_de_fuga_dan_el_alto_y_el_fondo():
    for P, tipo in ((DOS, "dos"), (TRES, "tres")):
        F, L = _caras(P); c = camara_de_caja(F, L, TAM); assert c["tipo"].startswith(tipo)
        R = medir_caja(F, L, TAM, W, ruido_px=0.01, holgura_centro=0.0, n=50); assert abs(R["alto"]["valor"] - H) < 0.3 and abs(R["fondo"]["valor"] - D) < 0.2
    Fm, Lm = _caras(DOS); Fm = [[TAM[0] - x, y] for x, y in (Fm[1], Fm[0], Fm[3], Fm[2])]; Lm = [[TAM[0] - x, y] for x, y in (Lm[1], Lm[0], Lm[3], Lm[2])]     # la misma vista en espejo: la arista común, al otro lado
    R = medir_caja(Fm, Lm, TAM, W, ruido_px=0.01, holgura_centro=0.0, n=50); assert abs(R["fondo"]["valor"] - D) < 0.2


def _foto(P):
    im = np.full((TAM[1], TAM[0]), 205, np.uint8); s = 10
    def cara(ancho, a_px, tono):
        T = np.full((int(H * s), int(ancho * s)), tono, np.uint8)
        for k in range(1, int(H / 4.2) + 1): cv2.line(T, (0, int(H * s - k * 42)), (T.shape[1], int(H * s - k * 42)), 40, 3)
        for k in range(1, int(ancho / 3.3) + 1): cv2.line(T, (k * 33, 0), (k * 33, T.shape[0]), 60, 2)
        esq = np.float32([[0, T.shape[0]], [T.shape[1], T.shape[0]], [T.shape[1], 0], [0, 0]]); Hm = cv2.getPerspectiveTransform(esq, np.float32(a_px))
        w = cv2.warpPerspective(T, Hm, TAM); m = cv2.warpPerspective(np.full_like(T, 255), Hm, TAM); im[m > 0] = w[m > 0]
    F, L = _caras(P); cara(D, L, 85); cara(W, F, 125); return cv2.GaussianBlur(im, (3, 3), 0), F, L


def test_en_la_imagen_lo_senalado_a_ojo_se_afina_y_las_lineas_fijan_la_medida():
    g, F, L = _foto(DOS); rng = np.random.default_rng(2); Fa = (np.array(F) + rng.uniform(-3, 3, (4, 2))).tolist()
    Fj, info = ajustar_a_bordes(g, Fa); assert np.abs(np.array(Fj) - np.array(F)).max() < 2.5 and np.abs(np.array(Fj) - np.array(F)).mean() < 1.0 and all(i["fiable"] for i in info)      # de ±3 px a menos de 1 de media
    R = medir_caja_con_lineas(g, F, L, W, 0.2); assert R["fondo"]["min"] <= D <= R["fondo"]["max"] and R["fondo"]["max"] - R["fondo"]["min"] < 4 and min(R["lineas"]) > 10
    r = leer(dict(foto="x", pieza="torre", frente_px=Fa, lado_px=(np.array(L) + rng.uniform(-3, 3, (4, 2))).tolist(), escala="ancho"), g, (W - 0.2, W + 0.2))
    assert not r["inestable"] and abs(r["fondo"]["valor"] - D) < 1.2 and abs(r["planta"]["cada_m"] - 4.2) <= 0.2 and abs(r["alto_visible"]["valor"] - H) < 3


def test_con_el_pie_tapado_basta_un_punto_de_la_arista_y_la_escala_entra_por_las_plantas():
    g, F, L = _foto(TRES); banda_F, banda_L = _caras(TRES, z0=20.0)                               # solo se ve de 20 m para arriba
    Fa = [[banda_F[0][0], banda_F[0][1] + 9], banda_F[1], banda_F[2], banda_F[3]]; La = [banda_L[0], [banda_L[1][0], banda_L[1][1] + 9], banda_L[2], banda_L[3]]    # los pies, mal puestos adrede
    Fq, Lq = caras_por_fugas(g, [Fa[0], [Fa[1][0], Fa[1][1] - 12], Fa[2], Fa[3]], La); assert np.linalg.norm(np.array(Fq[0]) - np.array(Lq[1])) < 1e-6       # un solo pie común
    r = leer(dict(foto="x", pieza="torre", frente_px=Fa, lado_px=La, pie_oculto=True, escala="planta"), g, None, modulo_ref=(4.1, 4.3))
    assert "error" not in r and r["fondo"]["min"] <= D <= r["fondo"]["max"] and abs(r["fondo"]["valor"] - D) < 2.0
