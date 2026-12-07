"""Fachadas dibujadas de frente, con su rejilla exacta (plantas, paso, huecos), para probar el algoritmo entrenado (specs/A3).
Son dibujos: prueban el programa (que lea bien lo que el modelo ve, que diga «no aplica» cuando no puede), no el acierto en fotos
reales, que se mide aparte (evaluaciones/algoritmo.json)."""
import numpy as np


def fachada(plantas=6, columnas=8, paso=90, ancho=44, alto=48, W=1000, H=800, sin_huecos=False, semilla=0):
    """Una fachada enderezada: cielo arriba, acera abajo, muro con `plantas` × `columnas` ventanas, una planta cada `paso` px.
    Devuelve (imagen RGB, verdad {plantas, paso_px, huecos, por_fila, forjados_y_px})."""
    rng = np.random.default_rng(semilla)
    img = np.zeros((H, W, 3), np.float32)
    y_suelo = H - 60; y_top = y_suelo - (plantas * paso + 60 + paso // 2); x0, x1 = 80, W - 80
    img[:y_suelo] = np.linspace([150, 185, 230], [205, 220, 240], y_suelo)[:, None, :]              # cielo
    img[y_suelo:] = (120, 118, 112)                                                                  # acera
    img[y_top:y_suelo, x0:x1] = (214, 196, 168)                                                      # muro
    img[y_top:y_suelo, x0:x1] += rng.normal(0, 4, (y_suelo - y_top, x1 - x0, 1))
    img[y_top:y_top + 14, x0 - 6:x1 + 6] = (180, 165, 140)                                           # cornisa
    huecos, forjados = 0, []
    paso_x = (x1 - x0) / columnas
    for f in range(plantas):
        y_forjado = y_suelo - 60 - f * paso; forjados.append(float(y_forjado))
        if sin_huecos: continue
        yb = y_forjado - (paso - alto) // 2; ya = yb - alto
        for c in range(columnas):
            cx = x0 + (c + 0.5) * paso_x; xa, xb = int(cx - ancho / 2), int(cx + ancho / 2)
            img[ya - 3:yb + 3, xa - 3:xb + 3] = (232, 230, 226)                                     # marco
            img[ya:yb, xa:xb] = (58, 70, 88); img[ya:yb, xa:xb] += rng.normal(0, 6, (yb - ya, xb - xa, 1))
            img[ya:yb, (xa + xb) // 2 - 1:(xa + xb) // 2 + 2] = (232, 230, 226)                     # parteluz
            img[yb + 3:yb + 9, xa - 6:xb + 6] = (238, 233, 222)                                     # vierteaguas
            huecos += 1
    pxa, pxb = (x0 + x1) // 2 - 30, (x0 + x1) // 2 + 30
    img[y_suelo - 52:y_suelo, pxa:pxb] = (90, 60, 40)                                                # puerta de la planta baja
    verdad = dict(plantas=0 if sin_huecos else plantas, paso_px=float(paso), huecos=huecos, por_fila=0 if sin_huecos else columnas,
                  forjados_y_px=forjados)
    return np.clip(img, 0, 255).astype(np.uint8), verdad


# Rejillas dentro del rango del modelo (ventanas de 10 a 24 px a la entrada del modelo una vez reescalada la cara)
REJILLAS = [dict(plantas=6, columnas=8, paso=90, ancho=44, alto=48), dict(plantas=5, columnas=6, paso=110, ancho=60, alto=60),
            dict(plantas=8, columnas=10, paso=80, ancho=34, alto=40, H=900), dict(plantas=4, columnas=5, paso=130, ancho=70, alto=72),
            dict(plantas=7, columnas=7, paso=95, ancho=50, alto=46, H=900)]
