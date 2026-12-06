"""El volumen visto como en una foto: una imagen sombreada del STL desde un punto de vista (azimut, altura y distancia), para ponerla al
lado de una foto o de un fotograma de vídeo y comparar. Sin bibliotecas de 3D: proyección en perspectiva y un búfer de profundidad.
Uso (desde producto/): python -m proceso.vista3d MODELO.stl SALIDA.png AZIMUT ALTURA [DISTANCIA_EN_RADIOS] [ANCHO ALTO]
  azimut: de dónde mira la cámara, en grados desde el eje X del modelo hacia el Y; altura: grados sobre el horizonte."""
import math, sys
import numpy as np


def vista(V, F, azimut, altura, distancia=2.6, tam=(720, 820), focal=1.6, luz=(0.35, -0.45, 0.82), fondo=(201, 198, 191), aristas=20.0):
    """aristas: dibuja en oscuro los bordes donde la superficie dobla más de esos grados o hay un salto de profundidad (los escalones,
    los cantos); None para no dibujarlos."""
    V = np.asarray(V, float); F = np.asarray(F); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; r = np.linalg.norm(hi - lo) / 2
    a, e = math.radians(azimut), math.radians(altura); d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    ojo = c + d * r * distancia; z = c - ojo; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x)
    C = (V - ojo) @ np.c_[x, y, z]; W, H = tam; f = focal * min(W, H) / 2
    P = np.c_[f * C[:, 0] / C[:, 2] + W / 2, f * C[:, 1] / C[:, 2] + H / 2, C[:, 2]]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    L = np.asarray(luz, float); L /= np.linalg.norm(L); hacia = (ojo - V[F].mean(1)); dot = np.einsum("ij,ij->i", n, hacia)
    n[dot < 0] *= -1; s = 0.38 + 0.62 * np.clip(n @ L, 0, 1)
    img = np.empty((H, W, 3), np.uint8); img[:] = fondo; zb = np.full((H, W), np.inf); cara = np.full((H, W), -1)
    for i, (t, k) in enumerate(zip(P[F], s)):
        if (t[:, 2] <= 0.1).any(): continue
        x0, x1 = int(max(0, np.floor(t[:, 0].min()))), int(min(W - 1, np.ceil(t[:, 0].max()))); y0, y1 = int(max(0, np.floor(t[:, 1].min()))), int(min(H - 1, np.ceil(t[:, 1].max())))
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        w1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; w3 = 1 - w1 - w2
        dentro = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6); Z = w1 * az + w2 * bz + w3 * cz
        sub = zb[y0:y1 + 1, x0:x1 + 1]; ok = dentro & (Z < sub); sub[ok] = Z[ok]; cara[y0:y1 + 1, x0:x1 + 1][ok] = i
        img[y0:y1 + 1, x0:x1 + 1][ok] = (np.array([236, 234, 228]) * k).astype(np.uint8)
    if aristas is not None:
        borde = np.zeros((H, W), bool); cos = math.cos(math.radians(aristas)); Nf = np.vstack([n, [0, 0, 0]])
        for dy, dx in ((0, 1), (1, 0)):
            a1, a2 = cara[:H - dy, :W - dx], cara[dy:, dx:]; z1, z2 = zb[:H - dy, :W - dx], zb[dy:, dx:]
            dobla = np.einsum("ijk,ijk->ij", Nf[a1], Nf[a2]) < cos; fuera = (a1 < 0) != (a2 < 0)
            with np.errstate(invalid="ignore"): salto = np.isfinite(z1) & np.isfinite(z2) & (np.abs(z1 - z2) > 0.004 * np.minimum(z1, z2))
            e = (dobla & (a1 >= 0) & (a2 >= 0)) | fuera | salto; borde[:H - dy, :W - dx] |= e
        img[borde] = (img[borde] * 0.35).astype(np.uint8)
    return img


if __name__ == "__main__":
    import trimesh
    from PIL import Image
    a = sys.argv[1:]; m = trimesh.load(a[0]); tam = (int(a[5]), int(a[6])) if len(a) > 6 else (720, 820)
    Image.fromarray(vista(m.vertices, m.faces, float(a[2]), float(a[3]), float(a[4]) if len(a) > 4 else 2.6, tam)).save(a[1]); print(a[1])
