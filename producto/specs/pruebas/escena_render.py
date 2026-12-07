"""Imágenes inventadas del edificio de escena_e8: lo que vería cada cámara (fotos) y el satélite (desde la vertical), dibujado con la
cámara de escena.py y un z-buffer escrito aquí, nunca con funciones del método. Sirven para que el camino de punta a punta tenga
imágenes de verdad que buscar, clasificar y leer (specs/A1). No son fotos de nadie: se generan en cada prueba y no se guardan."""
import math
import numpy as np

COLORES = {"fuste": (150, 150, 150), "barril": (205, 200, 190), "tambor": (180, 175, 170), "visera": (225, 225, 220), "remate": (170, 165, 160),
           "cuerpo_bajo": (190, 120, 90), "otro": (90, 120, 170)}


def mallas(piezas, segmentos=96):
    """piezas: {id: ("cilindro", centro, radio, z0, z1) | ("caja", x0, y0, z0, x1, y1, z1)} → [(id, V, F)]."""
    import manifold3d as m3
    out = []
    for k, p in piezas.items():
        if p[0] == "cilindro":
            _, c, r, z0, z1 = p; m = m3.Manifold.cylinder(z1 - z0, r, r, segmentos).translate([c[0], c[1], z0])
        else:
            _, x0, y0, z0, x1, y1, z1 = p; m = m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
        g = m.to_mesh(); out.append((k, np.asarray(g.vert_properties, float)[:, :3], np.asarray(g.tri_verts, np.int64)))
    return out


def _pintar(img, zbuf, P2, prof, color):
    """Un triángulo (P2: 3 × 2 en píxeles, prof: 3 profundidades) con prueba de profundidad."""
    H, W = zbuf.shape
    x0, y0 = np.floor(P2.min(0)).astype(int); x1, y1 = np.ceil(P2.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
    if x0 > x1 or y0 > y1: return
    (ax, ay), (bx, by), (cx, cy) = P2; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-12: return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d; l3 = 1 - l1 - l2
    dentro = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    if not dentro.any(): return
    z = l1 * prof[0] + l2 * prof[1] + l3 * prof[2]; zb = zbuf[y0:y1 + 1, x0:x1 + 1]
    mejor = dentro & (z < zb); zb[mejor] = z[mejor]; img[y0:y1 + 1, x0:x1 + 1][mejor] = color


def foto(cam, piezas, cielo=(200, 220, 240), suelo=(120, 125, 115)):
    """Lo que ve la cámara: cielo arriba, suelo abajo y cada pieza con su color, sombreada por la orientación de cada cara."""
    W, H = cam.tam; img = np.zeros((H, W, 3), np.uint8); img[:] = cielo
    zbuf = np.full((H, W), np.inf)
    _pintar(img, zbuf, *_suelo(cam), suelo)
    luz = np.array([0.4, -0.6, 0.7]); luz /= np.linalg.norm(luz)
    for k, V, F in mallas(piezas):
        p = cam.en_camara(V)
        if np.any(p[:, 2] <= 0.1): continue
        uv = cam.proyecta(V)
        for f in F:
            n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); n /= max(np.linalg.norm(n), 1e-12)
            c = np.clip(np.array(COLORES.get(k, COLORES["otro"])) * (0.55 + 0.45 * abs(n @ luz)), 0, 255).astype(np.uint8)
            _pintar(img, zbuf, uv[f], p[f, 2], c)
    return img


def _suelo(cam, L=2000.0):
    """Un triángulo grande de suelo delante de la cámara (para que el suelo no salga del color del cielo)."""
    z = cam.R[2].copy(); z[2] = 0; z /= max(np.linalg.norm(z), 1e-9); x = np.array([z[1], -z[0], 0.0])
    c = np.array([cam.C[0], cam.C[1], 0.0]); P = np.array([c + 5 * z - L * x, c + 5 * z + L * x, c + L * z])
    return cam.proyecta(P), cam.en_camara(P)[:, 2] + 1e4      # siempre detrás de las piezas


def satelite(piezas, tam, m_px, origen, fondo=(110, 120, 105)):
    """El sitio visto desde la vertical (sin perspectiva): cada pieza con su color; lo más alto tapa a lo de debajo."""
    W, H = tam; img = np.zeros((H, W, 3), np.uint8); img[:] = fondo; zbuf = np.full((H, W), np.inf)
    for k, V, F in mallas(piezas):
        uv = np.c_[origen[0] + V[:, 0] / m_px, origen[1] - V[:, 1] / m_px]; prof = -V[:, 2]
        c = np.array(COLORES.get(k, COLORES["otro"]), np.uint8)
        for f in F: _pintar(img, zbuf, uv[f], prof[f], c)
    return img


def guardar(img, ruta):
    from PIL import Image
    Image.fromarray(img).save(ruta)
