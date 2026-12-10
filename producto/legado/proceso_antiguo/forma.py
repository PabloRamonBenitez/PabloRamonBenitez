"""CONGELADO (06/12/2026, aprobado por Pablo): no se toca ni se enseña; sigue funcionando para no romper lo que lo usa. Ver docs/historico/AUDITORIA_5_2026-12-06.md, punto 7.

Motor de forma: la SUPERFICIE real a partir de fotos seguidas cuyas cámaras ya están colocadas (proceso/fotogrametria.colocar).
No necesita tarjeta gráfica. Tres pasos, cada uno comprobado con una escena inventada de la que se conoce la superficie:

  1. profundidad(A, B, ...): de dos fotos vecinas, a qué distancia está cada píxel de la primera. Se enderezan las dos fotos para que
     el mismo punto caiga en la misma fila, se busca cada píxel en la otra en los dos sentidos y solo se guarda si los dos coinciden.
  2. fusionar(mapas): un punto solo vale si al menos otros dos mapas de profundidad lo ven a la misma distancia (1 %).
  3. malla(puntos): superficie continua sobre los puntos, quitando lo que apenas tiene puntos debajo.

Lo que sale NO tiene escala ni vertical: está en las unidades de las cámaras. Ponerlo de pie y en metros es de en_metros(), con medidas
que da el tablero, y esa función dice además cuánto discrepan entre sí las medidas usadas.

Una cámara es {"K": 3×3, "dist": 5 coeficientes o None, "R": 3×3, "t": 3} con  x_cámara = R · x_mundo + t.  Imágenes en BGR."""
import numpy as np, cv2


def _sgbm(mind, nd, bs=5):
    return cv2.StereoSGBM_create(minDisparity=mind, numDisparities=nd, blockSize=bs, P1=8 * bs * bs, P2=32 * bs * bs, uniquenessRatio=10,
                                 speckleWindowSize=200, speckleRange=2, disp12MaxDiff=1, mode=cv2.STEREO_SGBM_MODE_HH)


def profundidad(A, B, imgA, imgB, puntos, mascaraA=None, mascaraB=None):
    """Mapa de profundidad de la foto A usando la B. puntos: puntos del espacio ya conocidos (los dispersos), que dan entre qué
    distancias buscar y sirven de control. Devuelve None si las dos cámaras están demasiado juntas para medir nada, si una avanza hacia
    la escena respecto a la otra, o si en la foto hay a la vez cosas tan cerca y tan lejos que habría que buscar en más de media foto.
    El mapa: z (profundidad en la foto A enderezada), ok (dónde vale), color, y `control`: error relativo mediano frente a `puntos`."""
    h, w = imgA.shape[:2]; sz = (w, h); dA_ = np.zeros(5) if A.get("dist") is None else np.asarray(A["dist"], float); dB_ = np.zeros(5) if B.get("dist") is None else np.asarray(B["dist"], float)
    Ri, ti, Rj, tj = [np.asarray(x, float) for x in (A["R"], A["t"], B["R"], B["t"])]; Rr = Rj @ Ri.T; tr = tj - Rr @ ti
    R1, R2, P1, P2, _, _, _ = cv2.stereoRectify(np.asarray(A["K"], float), dA_, np.asarray(B["K"], float), dB_, sz, Rr, tr.reshape(3, 1), flags=cv2.CALIB_ZERO_DISPARITY, alpha=0)
    if not 0.5 < P1[0, 0] / float(A["K"][0][0]) < 2.0: return None       # una cámara va hacia delante respecto a la otra: el par no se puede enderezar bien
    m1 = cv2.initUndistortRectifyMap(np.asarray(A["K"], float), dA_, R1, P1, sz, cv2.CV_32FC1); m2 = cv2.initUndistortRectifyMap(np.asarray(B["K"], float), dB_, R2, P2, sz, cv2.CV_32FC1)
    MA0 = np.full((h, w), 255, np.uint8) if mascaraA is None else mascaraA; MB0 = np.full((h, w), 255, np.uint8) if mascaraB is None else mascaraB
    IA = cv2.remap(imgA, *m1, cv2.INTER_LINEAR); IB = cv2.remap(imgB, *m2, cv2.INTER_LINEAR); MA = cv2.remap(MA0, *m1, cv2.INTER_NEAREST); MB = cv2.remap(MB0, *m2, cv2.INTER_NEAREST)
    vert = abs(P2[1, 3]) > abs(P2[0, 3])                          # las cámaras se separan en vertical: se gira todo un cuarto de vuelta
    if vert: IA, IB, MA, MB = [cv2.rotate(x, cv2.ROTATE_90_CLOCKWISE) for x in (IA, IB, MA, MB)]
    bf = P2[1, 3] if vert else -P2[0, 3]                           # focal × separación, con signo
    Xc = (np.asarray(puntos, float) @ Ri.T + ti) @ R1.T; zs = Xc[:, 2]; delante = zs > 1e-9; zz = np.where(delante, zs, 1.0)
    u = Xc[:, 0] / zz * P1[0, 0] + P1[0, 2]; v = Xc[:, 1] / zz * P1[1, 1] + P1[1, 2]
    zs = zs[delante & (u >= 0) & (u < w) & (v >= 0) & (v < h)]     # solo los puntos que caen dentro de la foto: los de fuera (muy cerca, a un lado) no dicen qué distancias hay que buscar
    if len(zs) < 10 or abs(bf) < 1e-9: return None
    zlo, zhi = np.percentile(zs, [1, 99]); d0, d1 = abs(bf) / zhi, abs(bf) / zlo
    if d1 < 4: return None                                         # menos de 4 píxeles de desplazamiento: no se puede medir
    if d1 * 1.3 - d0 * 0.7 > 0.5 * (h if vert else w): return None # habría que buscar en más de media foto (de muy cerca a muy lejos a la vez): ese par no se puede medir
    cambia = bf < 0; L, Rg, ML, MR = (IB, IA, MB, MA) if cambia else (IA, IB, MA, MB)
    mind = int(np.floor(d0 * 0.7)) - 2; nd = int(np.ceil((d1 * 1.3 - d0 * 0.7) / 16) + 1) * 16; pad = max(0, mind + nd)
    gL, gR = [cv2.copyMakeBorder(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), 0, 0, pad, pad, cv2.BORDER_CONSTANT) for x in (L, Rg)]
    d = _sgbm(mind, nd).compute(gL, gR).astype(np.float32)[:, pad:gL.shape[1] - pad] / 16
    dr = _sgbm(mind, nd).compute(gR[:, ::-1].copy(), gL[:, ::-1].copy()).astype(np.float32)[:, ::-1][:, pad:gL.shape[1] - pad] / 16
    hh, ww = d.shape; xs = np.tile(np.arange(ww, dtype=np.float32), (hh, 1)); ys = np.tile(np.arange(hh, dtype=np.float32)[:, None], (1, ww))
    if cambia: dd = dr; ok = (dr > mind) & (np.abs(cv2.remap(d, xs + dd, ys, cv2.INTER_NEAREST) - dd) < 1.0); mk = (MR > 0) & (cv2.remap(ML, xs + dd, ys, cv2.INTER_NEAREST) > 0); col = Rg
    else: dd = d; ok = (d > mind) & (np.abs(cv2.remap(dr, xs - dd, ys, cv2.INTER_NEAREST) - dd) < 1.0); mk = (ML > 0) & (cv2.remap(MR, xs - dd, ys, cv2.INTER_NEAREST) > 0); col = L
    ok &= cv2.erode(mk.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    g = cv2.cvtColor(col, cv2.COLOR_BGR2GRAY).astype(np.float32); contraste = float(g[mk].std()) if mk.any() else 0.0        # el umbral va con el contraste de la propia foto: vale igual para un vídeo oscuro
    liso = cv2.blur(g * g, (9, 9)) - cv2.blur(g, (9, 9)) ** 2 < max(0.25, (0.05 * contraste) ** 2); ok &= ~liso                      # donde no hay dibujo (cielo, fondo liso) no se puede medir
    if vert: dd, col = [cv2.rotate(x, cv2.ROTATE_90_COUNTERCLOCKWISE) for x in (dd, col)]; ok = cv2.rotate(ok.astype(np.uint8), cv2.ROTATE_90_COUNTERCLOCKWISE) > 0
    z = np.where(ok, abs(bf) / np.maximum(dd, 1e-3), 0).astype(np.float32); ok &= (z > zlo * 0.6) & (z < zhi * 1.5)
    m = dict(z=z, ok=ok, color=col, R1=R1, P1=P1, R=Ri, t=ti, centro=-Ri.T @ ti)
    zr, zm, val = _ver_en(m, np.asarray(puntos, float)); m["control"] = float(np.median(np.abs(zr[val] - zm[val]) / zr[val])) if val.sum() >= 30 else None; m["validos"] = float(ok.mean())
    return m


def _al_mundo(m, sel):
    v, u = np.nonzero(sel); z = m["z"][v, u]; f = m["P1"][0, 0]; X = np.c_[(u - m["P1"][0, 2]) * z / f, (v - m["P1"][1, 2]) * z / f, z]
    return ((X @ m["R1"]) - m["t"]) @ m["R"], m["color"][v, u]


def _ver_en(m, Xw):
    """Para cada punto del espacio: su profundidad vista desde el mapa m, la que el mapa tiene en ese píxel, y si el mapa vale ahí."""
    Xc = (Xw @ m["R"].T + m["t"]) @ m["R1"].T; z = Xc[:, 2]; f = m["P1"][0, 0]; zz = np.where(np.abs(z) > 1e-12, z, 1e-12)
    u = np.round(Xc[:, 0] / zz * f + m["P1"][0, 2]); v = np.round(Xc[:, 1] / zz * f + m["P1"][1, 2]); h, w = m["z"].shape
    d = (z > 0) & (u >= 0) & (u < w) & (v >= 0) & (v < h); zm = np.zeros(len(Xw)); val = np.zeros(len(Xw), bool); ui, vi = u[d].astype(int), v[d].astype(int)
    zm[d] = m["z"][vi, ui]; val[d] = m["ok"][vi, ui]; return z, zm, val


def fusionar(mapas, acuerdo=0.01, minimo=2, vecinos=4, control_max=0.015, emitir=None):
    """Puntos del espacio en los que coinciden varios mapas. Un punto vale si lo ven a la misma distancia (1 %) otros `minimo` mapas
    hechos con OTRO par de fotos: un mapa y su gemelo (el mismo par mirado al revés) no se confirman uno a otro. Si solo hay dos pares
    distintos basta con uno, y se dice (`confirmacion` = 1); con un solo par no hay quien confirme y NO sale ningún punto.
    Antes se apartan los mapas sin control (no hay puntos conocidos con que comprobarlos) y los de control malo (más de control_max).
    emitir: uno por mapa, si sus puntos salen o solo vota (los mapas de fotos ya aceptadas confirman, pero sus puntos ya están).
    Devuelve puntos, colores (BGR), el centro de la cámara que vio cada punto, y un resumen con las cuentas y, si no sale nada, el motivo."""
    sale = {id(m): (True if emitir is None else bool(e)) for m, e in zip(mapas, emitir or [True] * len(mapas)) if m is not None}
    hechos = [m for m in mapas if m is not None]; buenos = [m for m in hechos if m["control"] is not None and m["control"] <= control_max]
    res = dict(mapas=len(mapas), rechazados=len(mapas) - len(hechos), sin_control=sum(1 for m in hechos if m["control"] is None),
               control_malo=sum(1 for m in hechos if m["control"] is not None and m["control"] > control_max), mapas_buenos=len(buenos), brutos=0, puntos=0)
    par = [m.get("par") or ("suelto", i) for i, m in enumerate(buenos)]; distintos = len(set(par)); exige = minimo if distintos > minimo else distintos - 1; res["confirmacion"] = max(exige, 0)
    vacio = (np.zeros((0, 3)), np.zeros((0, 3), np.uint8), np.zeros((0, 3)))
    if exige < 1: return (*vacio, dict(res, motivo="no hay dos pares de fotos distintos: nada confirma lo que ve uno solo" if buenos else "ningún mapa pasa el control"))
    cen = np.array([m["centro"] for m in buenos]); P, C, O = [], [], []
    for a, m in enumerate(buenos):
        if not sale[id(m)]: continue
        X, c = _al_mundo(m, m["ok"]); res["brutos"] += len(X); votos = {}
        for b in [b for b in np.argsort(np.linalg.norm(cen - cen[a], axis=1)) if par[b] != par[a]][:vecinos]:
            z, zm, val = _ver_en(buenos[b], X); v = val & (np.abs(z - zm) < acuerdo * np.abs(z)); votos[par[b]] = votos[par[b]] | v if par[b] in votos else v
        s = sum(v.astype(int) for v in votos.values()) >= exige if votos else np.zeros(len(X), bool)
        P.append(X[s]); C.append(c[s]); O.append(np.repeat(m["centro"][None], int(s.sum()), 0))
    if not P: return (*vacio, dict(res, motivo="ninguna de las fotos pedidas tiene un mapa que pase el control"))
    P = np.vstack(P); res["puntos"] = len(P); return P, np.vstack(C), np.vstack(O), res


def malla(puntos, colores, centros, celda=None, detalle=9, quitar=0.10, sin_datos=3.0):
    """Superficie continua sobre los puntos. celda: tamaño al que se igualan los puntos (por defecto, 1/300 de lo que ocupan).
    Se quitan los trozos a más de `sin_datos` celdas de cualquier punto: lo que no se vio no se dibuja.
    centros: desde dónde se vio cada punto (para saber qué lado de la superficie es el de fuera). Devuelve vértices, triángulos y colores."""
    import open3d as o3d
    P = np.asarray(puntos, float); celda = celda or float(np.linalg.norm(np.percentile(P, 98, axis=0) - np.percentile(P, 2, axis=0))) / 300
    hacia = np.asarray(centros, float) - P; hacia /= np.maximum(np.linalg.norm(hacia, axis=1, keepdims=True), 1e-12)
    pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(P); pc.colors = o3d.utility.Vector3dVector(np.asarray(colores)[:, ::-1] / 255.0); pc.normals = o3d.utility.Vector3dVector(hacia)
    pc = pc.voxel_down_sample(celda); pc, _ = pc.remove_statistical_outlier(20, 2.0); hacia = np.asarray(pc.normals).copy()
    pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=5 * celda, max_nn=40)); n = np.asarray(pc.normals); n[(n * hacia).sum(1) < 0] *= -1; pc.normals = o3d.utility.Vector3dVector(n)
    M, dens = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc, depth=detalle); dens = np.asarray(dens); M.remove_vertices_by_mask(dens < np.quantile(dens, quitar))
    arbol = o3d.geometry.KDTreeFlann(pc); V = np.asarray(M.vertices)                 # no se inventa superficie donde no hay puntos debajo
    lejos = np.array([arbol.search_knn_vector_3d(v, 1)[2][0] > (sin_datos * celda) ** 2 for v in V]); M.remove_vertices_by_mask(lejos)
    return np.asarray(M.vertices).copy(), np.asarray(M.triangles).copy(), (np.asarray(M.vertex_colors)[:, ::-1] * 255).astype(np.uint8)


def parejas(camaras, puntos, base=(0.02, 0.15), avance_max=0.5, giro_max=20.0, zoom_max=1.3, todas=False):
    """Con qué otra foto se mide cada una, elegida por GEOMETRÍA y no por orden: la que está desplazada de lado (no hacia delante),
    ni demasiado cerca ni demasiado lejos para la distancia a la que está el edificio, mirando casi igual y con un zoom parecido.
    Así una toma en la que la cámara avanza de frente, que no se puede emparejar consigo misma, se empareja con fotos de otra toma.
    Devuelve una lista con el índice de la pareja de cada foto, o None si no tiene ninguna que valga; con todas=True, de cada foto
    la lista entera de las que valen, de mejor a peor."""
    P = np.asarray(puntos, float); C = np.array([-np.asarray(c["R"], float).T @ np.asarray(c["t"], float) for c in camaras]); out = []
    for i, a in enumerate(camaras):
        Ra = np.asarray(a["R"], float); z = (P @ Ra.T + np.asarray(a["t"], float))[:, 2]; z = z[z > 0]; cand = []
        if len(z) >= 10:
            prof = float(np.median(z))
            for j, b in enumerate(camaras):
                if j == i: continue
                d = C[j] - C[i]; L = float(np.linalg.norm(d)); r = L / prof
                if L <= 0 or not base[0] <= r <= base[1] or abs(d @ Ra[2]) / L > avance_max: continue
                giro = np.degrees(np.linalg.norm(cv2.Rodrigues(np.asarray(b["R"], float) @ Ra.T)[0])); zoom = max(a["K"][0][0] / b["K"][0][0], b["K"][0][0] / a["K"][0][0])
                if giro > giro_max or zoom > zoom_max: continue
                cand.append((abs(r - 0.06) / 0.06 + giro / giro_max + (zoom - 1) * 3 + (0 if a.get("grupo") == b.get("grupo") else 0.5), j))   # se prefiere la misma toma: misma luz
        cand = [j for _, j in sorted(cand)]; out.append(cand if todas else (cand[0] if cand else None))
    return out


def levantar(camaras, imagenes, puntos, mascaras=None, cada=1, solo=None, intentos=3):
    """De un conjunto de fotos con sus cámaras: un mapa de profundidad por cada `cada` fotos, con la pareja que le toca por geometría
    (parejas(); si con la primera no se puede medir se prueba la siguiente, hasta `intentos`), y la fusión de todos.
    solo: de qué fotos salen puntos. Las demás (fotos de tomas ya aceptadas) hacen de pareja y además CONFIRMAN: sus mapas votan,
    pero sus puntos no se repiten. Devuelve (puntos, colores, centros, resumen); el resumen cuenta las fotos sin pareja, los pares
    que no se pudieron medir y los mapas apartados por el control."""
    cand = parejas(camaras, puntos, todas=True); mapas = []; emitir = []; M = mascaras or [None] * len(camaras); sin_pareja = 0
    for i in range(0, len(camaras), cada):
        pedida = solo is None or i in solo
        if not cand[i]: sin_pareja += pedida; continue
        m = None
        for j in cand[i][:intentos]:
            m = profundidad(camaras[i], camaras[j], imagenes[i], imagenes[j], puntos, M[i], M[j])
            if m is not None: m["par"] = frozenset((i, j)); break      # el mapa de i con j y el de j con i salen del mismo par de fotos: no se confirman entre sí
        mapas.append(m); emitir.append(pedida)
    P, C, O, r = fusionar(mapas, emitir=emitir); r["controles"] = [None if m is None else m["control"] for m, e in zip(mapas, emitir) if e]; r["sin_pareja"] = int(sin_pareja)
    return P, C, O, r


def desde_reconstruccion(carpeta_modelo, carpeta_imagenes, mascara=None, escala=1.0):
    """Lee una reconstrucción dispersa (la que deja fotogrametria.colocar) y la entrega como (cámaras, imágenes, puntos, máscaras) para
    levantar(). escala < 1 reduce las fotos para ir más deprisa. mascara: una imagen común a todas (lo que sí es foto, en blanco), o la
    carpeta donde cada foto tiene la suya (<nombre de la foto>.png). Cada cámara lleva su `grupo`: la carpeta de su toma."""
    import pycolmap, os
    r = pycolmap.Reconstruction(str(carpeta_modelo)); cams, imgs, M = [], [], []
    for im in sorted((i for i in r.images.values() if i.has_pose), key=lambda i: i.name):
        c = r.cameras[im.camera_id]; p = list(c.params); T = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world; modelo = c.model.name
        if modelo == "SIMPLE_PINHOLE": fx = fy = p[0]; cx, cy = p[1], p[2]; dist = [0, 0, 0, 0, 0]
        elif modelo == "PINHOLE": fx, fy, cx, cy = p[:4]; dist = [0, 0, 0, 0, 0]
        elif modelo == "SIMPLE_RADIAL": fx = fy = p[0]; cx, cy = p[1], p[2]; dist = [p[3], 0, 0, 0, 0]
        elif modelo == "RADIAL": fx = fy = p[0]; cx, cy = p[1], p[2]; dist = [p[3], p[4], 0, 0, 0]
        elif modelo == "OPENCV": fx, fy, cx, cy = p[:4]; dist = [p[4], p[5], p[6], p[7], 0]
        else: raise ValueError(f"modelo de cámara no previsto: {modelo}")
        K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]]); K[:2] *= escala; tam = (int(c.width * escala), int(c.height * escala))
        I = cv2.resize(cv2.imread(os.path.join(str(carpeta_imagenes), im.name)), tam, interpolation=cv2.INTER_AREA)
        cams.append(dict(K=K, dist=np.array(dist, float), R=T.rotation.matrix(), t=np.array(T.translation), nombre=im.name, grupo=os.path.dirname(im.name))); imgs.append(I)
        if isinstance(mascara, (str, os.PathLike)):
            mk = cv2.imread(os.path.join(str(mascara), im.name + ".png"), 0); M.append(None if mk is None else cv2.resize(mk, tam, interpolation=cv2.INTER_NEAREST))
        elif mascara is not None: M.append(cv2.resize(mascara, tam, interpolation=cv2.INTER_NEAREST))
    P3 = np.array([q.xyz for q in r.points3D.values()]); return cams, imgs, P3, (M if M and any(m is not None for m in M) else None)


# ---------------------------------------------------------------- unir con el tablero: de pie y en metros

def de_pie(puntos, camaras, planos=8, desnivel_max=3.0, apoyo_min=0.01):
    """Pone la nube de pie. Quien graba lleva la cámara nivelada, así que el eje horizontal de cada foto es horizontal de verdad:
      - si las cámaras giran lo bastante alrededor del edificio, entre todos esos ejes fijan la vertical, y es SIEMPRE esa: ningún
        plano la cambia (una cuesta suave la torcería sin que se notase). Los planos horizontales solo dicen a qué altura está el
        suelo: el MÁS BAJO de los que tienen apoyo, no el mayor (una cubierta plana no es el suelo). Solo es `fiable` si además los
        ejes caen de verdad en un plano (`desnivel_camaras` pequeño): si no, la cámara no iba nivelada y la vertical no vale;
      - si casi no giran, se toma el plano más poblado que contenga ese eje, y nunca es fiable: en un terreno en cuesta sale
        inclinada, y una fachada fotografiada de frente no se distingue del suelo visto a plomo desde un dron.
    Devuelve (puntos de pie con el suelo en z = 0, {"R", "z0", "fiable", "por", "suelo", "apoyo", "desnivel_camaras"}), o (None, motivo)."""
    import open3d as o3d
    P = np.asarray(puntos, float); arriba = -np.mean([np.asarray(c["R"], float)[1] for c in camaras], axis=0); arriba /= np.linalg.norm(arriba)
    ejes = np.array([np.asarray(c["R"], float)[0] for c in camaras]); _, sv, vt = np.linalg.svd(ejes); giran = bool(sv[1] > 0.2 * sv[0])
    desnivel = float(np.degrees(np.arcsin(min(1.0, np.abs(ejes @ vt[2]).mean()))))      # cuánto se salen los ejes horizontales de las fotos de un mismo plano
    centros = np.array([-np.asarray(c["R"], float).T @ np.asarray(c["t"], float) for c in camaras]); medio = np.median(P, axis=0)
    def hacia_arriba(n):                                               # el sentido lo da el «arriba» de las fotos; si miran a plomo (dron cenital), el lado de las cámaras
        return n * (np.sign(n @ arriba) if abs(n @ arriba) > 0.3 else np.sign(np.median((centros - medio) @ n)) or 1.0)
    vert = hacia_arriba(vt[2]) if giran else None
    pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(P); tam = float(np.linalg.norm(np.percentile(P, 98, axis=0) - np.percentile(P, 2, axis=0)))
    pc = pc.voxel_down_sample(tam / 200); n0 = len(pc.points); validos = []; o3d.utility.random.seed(0)
    for _ in range(planos):
        if len(pc.points) < 200: break
        (a, b, c, d), dentro = pc.segment_plane(tam / 300, 3, 800); n = np.array([a, b, c]); k = np.linalg.norm(n); n, d = n / k, d / k
        if hacia_arriba(n) @ n < 0: n, d = -n, -d
        if giran: vale = np.degrees(np.arccos(np.clip(n @ vert, -1, 1))) < 6
        else: vale = np.degrees(np.arcsin(min(1.0, np.abs(ejes @ n).mean()))) < 10
        if vale and len(dentro) >= apoyo_min * n0: validos.append((n, d, len(dentro), float(np.median(np.asarray(pc.points)[dentro] @ (vert if giran else n)))))
        pc = pc.select_by_index(dentro, invert=True)
    if giran:
        n = vert; cuantos = max((v[2] for v in validos), default=0)
        if validos: bajo = min(validos, key=lambda v: v[3]); z0 = -bajo[3]; suelo = "el más bajo de %d planos horizontales" % len(validos) if len(validos) > 1 else "el único plano horizontal que se ve"
        else: z0 = -float(np.percentile(P @ vert, 0.5)); suelo = "lo más bajo de la nube: no se ve ningún suelo plano"
        por = "las cámaras"
    else:
        if not validos: return None, "las cámaras casi no giran y no se ve ningún plano grande que pueda ser el suelo"
        n, d, cuantos, _ = max(validos, key=lambda v: v[2]); z0 = d; por = "un plano del terreno"; suelo = "el plano más poblado"
    x = np.cross(n, [1.0, 0, 0]); x = x if np.linalg.norm(x) > 0.1 else np.cross(n, [0, 1.0, 0]); x /= np.linalg.norm(x); R = np.vstack([x, np.cross(n, x), n])
    return P @ R.T + [0, 0, z0], dict(R=R, z0=float(z0), fiable=bool(giran and desnivel < desnivel_max), por=por, suelo=suelo, apoyo=cuantos / n0, desnivel_camaras=desnivel)


def _planta_densa(XY, minimo=3):
    """Los centros de las celdas de la planta que tienen al menos `minimo` puntos, y el tamaño de la celda. Un punto suelto lejos
    del edificio no cuenta: ni estira las medidas ni agranda la rejilla."""
    XY = np.asarray(XY, float); lo, hi = np.percentile(XY, 0.5, axis=0), np.percentile(XY, 99.5, axis=0); ext = float(max(np.max(hi - lo), 1e-12))
    n = int(np.clip(np.sqrt(len(XY) / 12.0), 20, 300)); celda = ext / n; lo = lo - 0.1 * ext; nt = int(1.2 * n) + 2
    ij = np.floor((XY - lo) / celda).astype(np.int64); ok = (ij >= 0).all(1) & (ij < nt).all(1); cuenta = np.bincount(ij[ok, 0] * nt + ij[ok, 1], minlength=nt * nt); k = np.nonzero(cuenta >= minimo)[0]
    return (np.c_[k // nt, k % nt] + 0.5) * celda + lo, celda


def medir(P, minimo=0.05):
    """Tres medidas de lo que sobresale del suelo, en las unidades de la nube: alto, y largo y ancho del rectángulo más ajustado en
    planta. Solo cuenta lo que levanta más de `minimo` del alto (para dejar fuera el suelo), y en planta solo donde hay puntos de
    verdad (un punto suelto no estira nada). OJO: mide lo que se VIO; si las fotos solo rodean media pieza, el fondo sale corto."""
    z = P[:, 2]; alto = float(np.percentile(z, 99.8)); s = z > minimo * alto; C, celda = _planta_densa(P[s, :2])
    if len(C) < 3: return dict(alto=alto, largo=0.0, ancho=0.0, centro=(0.0, 0.0), giro=0.0)
    (cx, cy), (a, b), g = cv2.minAreaRect(C.astype(np.float32))
    return dict(alto=alto, largo=float(max(a, b) + celda), ancho=float(min(a, b) + celda), centro=(float(cx), float(cy)), giro=float(g))


def escala(pares, error_malla=0.02):
    """pares: {nombre: (medida en la nube, (mín, máx) en metros según el tablero)}. Cada medida da un intervalo para «metros por unidad»;
    si todos se cortan, esa es la escala y las medidas CUADRAN; si no, se dice cuáles discrepan y no se elige ninguna en silencio:
    se devuelve la escala de la primera (la que el que llama pone como más fiable) y `cuadran` = False."""
    I = {k: (lo / (m * (1 + error_malla)), hi / (m * (1 - error_malla))) for k, (m, (lo, hi)) in pares.items() if m > 0}
    if not I: return None
    lo, hi = max(i[0] for i in I.values()), min(i[1] for i in I.values()); cuadran = lo <= hi; base = next(iter(I))
    if not cuadran: lo, hi = I[base]
    e = (lo + hi) / 2; por = {k: dict(en_metros=pares[k][0] * e, tablero=pares[k][1], cuadra=I[k][0] <= e <= I[k][1]) for k in I}
    return dict(escala=e, escala_min=lo, escala_max=hi, cuadran=cuadran, discrepan=[k for k, v in por.items() if not v["cuadra"]], medidas=por)


# ---------------------------------------------------------------- el edificio y no lo que lo rodea; cortes para los planos

def donde_miran(camaras):
    """El punto del espacio al que apuntan las cámaras: el más cercano a todos sus ejes de mira. Quien graba un edificio lo tiene
    en el centro del encuadre, así que ese punto cae en él. Si todas miran en paralelo no hay tal punto: devuelve None."""
    A = np.zeros((3, 3)); b = np.zeros(3)
    for c in camaras:
        R = np.asarray(c["R"], float); d = R[2]; o = -R.T @ np.asarray(c["t"], float); M = np.eye(3) - np.outer(d, d); A += M; b += M @ o
    w = np.linalg.eigvalsh(A)
    return None if w[0] < 1e-3 * w[-1] else np.linalg.solve(A, b)


def sujeto(P, foco, minimo=0.08, celda=None):
    """De una nube de pie, lo que es el edificio: en planta, la mancha de puntos que levantan del suelo y que está unida al sitio
    al que miran las cámaras (foco, ya en las coordenadas de pie). Árboles y otros cuerpos separados quedan fuera. Devuelve la
    selección (un booleano por punto) o None si no hay foco o en él no hay nada que levante del suelo."""
    if foco is None: return None
    z = P[:, 2]; alto = float(np.percentile(z, 99.8)); s = z > minimo * alto
    if s.sum() < 100: return None
    lo, hi = np.percentile(P[s, :2], 0.5, axis=0), np.percentile(P[s, :2], 99.5, axis=0); ext = hi - lo; celda = celda or float(np.linalg.norm(ext)) / 250
    lo = lo - 0.05 * ext; n = np.ceil(1.1 * ext / celda).astype(int) + 1                       # la rejilla cubre lo que ocupa casi todo; un punto suelto lejos queda fuera, no la agranda
    ij = np.floor((P[:, :2] - lo) / celda).astype(int); dentro = (ij >= 0).all(1) & (ij < n).all(1); G = np.zeros((n[1], n[0]), np.uint8); G[ij[s & dentro, 1], ij[s & dentro, 0]] = 1
    G = cv2.morphologyEx(G, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); k, lab = cv2.connectedComponents(G, connectivity=8)
    f = np.floor((np.asarray(foco, float)[:2] - lo) / celda).astype(int); ys, xs = np.nonzero(lab)
    if len(xs) == 0: return None
    cerca = np.argmin((xs - f[0]) ** 2 + (ys - f[1]) ** 2)
    if np.hypot(xs[cerca] - f[0], ys[cerca] - f[1]) * celda > 0.25 * float(np.linalg.norm(n * celda)): return None
    sel = np.zeros(len(P), bool); sel[dentro] = lab[ij[dentro, 1], ij[dentro, 0]] == lab[ys[cerca], xs[cerca]]; return sel


def corte(V, T, normal, punto):
    """Corta una malla con un plano. Devuelve los segmentos del corte (n×2×3). Con el plano horizontal sale la planta a esa altura;
    con uno vertical, la sección. Un vértice que cae justo en el plano se toma como de un lado (un pelo por encima): así no salen
    segmentos dobles ni huecos."""
    V = np.asarray(V, float); n = np.asarray(normal, float); n /= np.linalg.norm(n); d = (V - np.asarray(punto, float)) @ n
    d = np.where(d == 0, 1e-9 * max(float(np.ptp(d)), 1e-12), d); D = d[T]; seg = []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):                 # el vértice a queda solo a un lado del plano
        s = (np.sign(D[:, a]) != np.sign(D[:, b])) & (np.sign(D[:, b]) == np.sign(D[:, c]))
        t = T[s]; da, db, dc = D[s, a], D[s, b], D[s, c]; Va, Vb, Vc = V[t[:, a]], V[t[:, b]], V[t[:, c]]
        seg.append(np.stack([Va + (Vb - Va) * (da / (da - db))[:, None], Va + (Vc - Va) * (da / (da - dc))[:, None]], axis=1))
    return np.vstack(seg) if seg else np.zeros((0, 2, 3))


# ---------------------------------------------------------------- casar dos nubes del mismo edificio que no comparten fotos

def casar(A, B, giros=36, holgura=0.03, encaje_min=0.75):
    """Dos nubes del MISMO edificio, cada una ya de pie y con el suelo en z = 0 (de_pie) y sin su entorno (sujeto), pero con tamaño,
    orientación y posición distintos. Al estar de pie solo quedan por hallar el giro alrededor de la vertical, el tamaño y el
    desplazamiento. Se prueba cada giro, se afina acercando las dos nubes, y se mide el encaje: qué parte de cada nube queda
    pegada a la otra (a menos de `holgura` del tamaño), en los dos sentidos. No se elige en silencio: si otro giro bien distinto encaja casi igual
    (edificio simétrico) se devuelve `ambiguo` = True, y solo es `fiable` si además el encaje
    pasa de `encaje_min` y no ha quedado inclinada: dos nubes que apenas comparten un tramo liso encajan a medias en cualquier sitio y NO deben unirse. Devuelve {"s", "R", "t", "encaje", "segundo", "ambiguo", "fiable"} con
    punto_en_B = s · R · punto_en_A + t."""
    import open3d as o3d
    A = np.asarray(A, float); B = np.asarray(B, float); alto = lambda P: float(np.percentile(P[:, 2], 99.8)); tam = lambda P: float(np.linalg.norm(np.percentile(P, 98, axis=0) - np.percentile(P, 2, axis=0)))
    def nube(P, celda):
        pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(P); return pc.voxel_down_sample(celda)
    tB = tam(B); pb = nube(B, tB / 60); pbf = nube(B, tB / 150); rig = o3d.pipelines.registration.TransformationEstimationPointToPoint(False); icp = o3d.pipelines.registration.registration_icp
    cA = np.r_[np.median(A[:, :2], axis=0), 0]; cB = np.r_[np.median(B[:, :2], axis=0), 0]; res = []; base = {alto(B) / alto(A), tB / tam(A)}
    def nota(pa, T, tol):                                              # encaje en los dos sentidos: así encoger una nube hasta un punto no puntúa
        m = o3d.geometry.PointCloud(pa); m.transform(T); return float(np.sqrt((np.asarray(m.compute_point_cloud_distance(pb)) < tol).mean() * (np.asarray(pb.compute_point_cloud_distance(m)) < tol).mean()))
    for s0 in sorted({b * f for b in base for f in (0.88, 1.0, 1.14)}):   # el tamaño se tantea (por el alto y por lo que ocupan); nunca se deja libre
        pa = nube((A - cA) * s0, tB / 60)
        for g in np.arange(giros) * 2 * np.pi / giros:
            T = np.eye(4); T[:3, :3] = [[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]]; T[:3, 3] = cB
            r = icp(pa, pb, 3 * holgura * tB, T, rig, o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=20)); Tr = np.array(r.transformation)
            if Tr[2, 2] < 0.97: continue                               # se ha tumbado: las dos nubes están de pie, no vale
            res.append((nota(pa, Tr, 2 * holgura * tB), float(np.arctan2(Tr[1, 0], Tr[0, 0])), s0, Tr))
    if not res: return None
    res.sort(key=lambda r: -r[0]); f0, g0, s0, T0 = res[0]; mejor = None
    for f in np.linspace(0.92, 1.08, 9):                               # afinado del tamaño alrededor del mejor, con la holgura apretada
        pa = nube((A - cA) * s0 * f, tB / 60); r = icp(pa, pb, 1.5 * holgura * tB, T0, rig, o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=40)); n = nota(pa, np.array(r.transformation), 0.5 * holgura * tB)
        if mejor is None or n > mejor[0]: mejor = (n, s0 * f, np.array(r.transformation))
    _, s1, T = mejor; inclinacion = float(np.degrees(np.arccos(np.clip(T[2, 2], -1, 1))))                 # lo que el encaje libre ha querido tumbar la nube: se anota y cuenta para fiarse
    from scipy.spatial import cKDTree
    g = float(np.arctan2(T[1, 0], T[0, 0])); Ry = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1.0]])   # las dos nubes están de pie: el paso final solo gira alrededor de la vertical
    pa = nube((A - cA) * s1, tB / 60); X = np.asarray(pa.points) @ Ry.T; Bp = np.asarray(pb.points); arbol = cKDTree(Bp); t = T[:3, 3].copy()
    for _ in range(4):
        d, k = arbol.query(X + t); ok = d < holgura * tB
        if ok.sum() < 20: break
        t = t + np.median(Bp[k[ok]] - (X[ok] + t), axis=0)
    T = np.eye(4); T[:3, :3] = Ry; T[:3, 3] = t; encaje = nota(pa, T, holgura * tB)
    def dif(a, b): return abs((a - b + np.pi) % (2 * np.pi) - np.pi)
    otros = [x[0] for x in res if dif(x[1], g0) > np.radians(25)]; segundo = max(otros) if otros else 0.0; R = T[:3, :3]
    ambiguo = bool(segundo > 0.85 * f0)                                # si el encaje libre la tumbaba más de 3°, algo no casa aunque el paso final vaya derecho
    return dict(s=float(s1), R=R, t=T[:3, 3] - s1 * R @ cA, encaje=float(encaje), primero=float(f0), segundo=float(segundo), ambiguo=ambiguo, inclinacion=inclinacion,
                fiable=bool(not ambiguo and encaje >= encaje_min and inclinacion < 3.0))


# ---------------------------------------------------------------- crecer por pasos: descubrir un poco, comprobar, y otra vez

SIN_DIBUJO = 2.0     # niveles de gris (de 255): por debajo de esta variación una superficie es de un solo color y no hay dibujo que comparar


def _tipificar(C, sobre=None):
    """Colores en «desviaciones respecto a su media», canal a canal: así dos tomas con distinta exposición o contraste se pueden
    comparar. sobre: qué puntos se usan para sacar media y desviación. Devuelve (colores tipificados, variación media en niveles)."""
    C = np.asarray(C, float); R = C if sobre is None else C[sobre]; d = R.std(0); return (C - R.mean(0)) / np.maximum(d, 1e-6), float(d.mean())


def coincide(nuevos, nucleo, holgura=0.004, colores_nuevos=None, colores_nucleo=None, tono=0.6):
    """¿La superficie nueva es la misma que la ya levantada, allí donde se solapan? Se miran los puntos nuevos que caen en la zona
    del núcleo (a menos de 5 holguras de algún punto suyo) y se cuenta cuántos quedan pegados (a menos de una holgura; la holgura
    es fracción del tamaño del núcleo). Si se dan los colores, se mira además si cada punto tiene el color de su vecino: una
    toma mal colocada puede resbalar sobre un suelo plano sin despegarse de él, pero el dibujo del suelo ya no casa. Los colores se
    comparan tipificados (cada nube respecto a su media y su contraste en la zona común; `tono` en desviaciones), para que otra
    exposición no aparte una toma buena; si la superficie es de un solo color no hay dibujo que comparar y `dibujo` es None.
    Devuelve {"solape": parte de los nuevos que cae en zona conocida, "acuerdo": parte de esos que coincide en posición,
    "dibujo": parte que coincide en posición y color} (None si no hay solape, colores o dibujo)."""
    import open3d as o3d
    from scipy.spatial import cKDTree
    N = np.asarray(nucleo, float); tam = float(np.linalg.norm(np.percentile(N, 98, axis=0) - np.percentile(N, 2, axis=0))); h = holgura * tam
    con_color = colores_nuevos is not None and colores_nucleo is not None
    def nube(P, C):
        pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(np.asarray(P, float))
        if con_color: pc.colors = o3d.utility.Vector3dVector(np.asarray(C, float) / 255.0)
        pc = pc.voxel_down_sample(h / 2); return np.asarray(pc.points), (np.asarray(pc.colors) * 255 if con_color else None)
    A, CA = nube(nuevos, colores_nuevos); B, CB = nube(N, colores_nucleo)
    d, k = cKDTree(B).query(A); zona = d < 5 * h; pegado = d < h; hay = zona.sum() >= 50; dibujo = None
    if con_color and hay:
        ta, va = _tipificar(CA, zona); tb, vb = _tipificar(CB[k], zona)
        if min(va, vb) >= SIN_DIBUJO: dibujo = float((pegado & (np.abs(ta - tb).mean(1) < tono))[zona].mean())
    return dict(solape=float(zona.mean()), acuerdo=float(pegado[zona].mean()) if hay else None, dibujo=dibujo)


def ajustar(nuevos, nucleo, colores_nuevos=None, colores_nucleo=None, holgura=0.004, tono=0.6, alcance=0.12):
    """Recoloca una nube que ya está CERCA de su sitio (colocada a ojo de buen cubero por la reconstrucción) contra la ya levantada.
    Búsqueda directa: se prueban pequeños cambios de tamaño y de posición, de uno en uno y cada vez más finos, y se guarda el que
    hace que más puntos queden pegados a la otra nube Y con su mismo color (el dibujo impide resbalar sobre un suelo plano; los
    colores, tipificados como en coincide()). No gira la nube ni busca más allá de `alcance` (12 % en tamaño y en posición): si
    está en otro sitio no la encuentra, y eso lo dirá la comprobación de después. Devuelve {"s", "R", "t", "coincide"} con
    recolocado = s·R·punto + t."""
    import open3d as o3d
    from scipy.spatial import cKDTree
    Q = np.asarray(nuevos, float); N = np.asarray(nucleo, float); tam = float(np.linalg.norm(np.percentile(N, 98, axis=0) - np.percentile(N, 2, axis=0))); c = np.median(Q, axis=0); h = holgura * tam
    con_color = colores_nuevos is not None and colores_nucleo is not None
    def nube(P, C, celda):
        pc = o3d.geometry.PointCloud(); pc.points = o3d.utility.Vector3dVector(P)
        if con_color: pc.colors = o3d.utility.Vector3dVector(np.asarray(C, float) / 255.0)
        pc = pc.voxel_down_sample(celda); return np.asarray(pc.points), (np.asarray(pc.colors) * 255 if con_color else None)
    B, CB = nube(N, colores_nucleo, h / 2); A, CA = nube(Q, colores_nuevos, h); arbol = cKDTree(B)
    if len(A) > 30000: q = np.random.default_rng(0).choice(len(A), 30000, replace=False); A, CA = A[q], (CA[q] if con_color else None)
    if con_color:
        CA, va = _tipificar(CA); CB, vb = _tipificar(CB); con_color = min(va, vb) >= SIN_DIBUJO
    def nota(p):                                                       # p = (tamaño, dx, dy, dz); el tamaño se aplica alrededor del centro de la nube
        d, k = arbol.query((A - c) * p[0] + c + p[1:4], distance_upper_bound=2 * h); ok = d < h
        if con_color: ok[ok] &= np.abs(CA[ok] - CB[k[ok]]).mean(1) < tono
        return float(ok.mean())
    p = np.array([1.0, 0, 0, 0]); mejor = nota(p); paso = np.array([0.04, 0.04 * tam, 0.04 * tam, 0.04 * tam])
    while paso[0] > 0.001:
        mejora = False
        for i in range(4):
            for sg in (1, -1):
                q = p.copy(); q[i] += sg * paso[i]
                if abs(q[0] - 1) > alcance or np.abs(q[1:]).max() > alcance * tam: continue
                n = nota(q)
                if n > mejor: p, mejor, mejora = q, n, True
        if not mejora: paso = paso / 2
    s_, t_ = float(p[0]), c - p[0] * c + p[1:4]
    return dict(s=s_, R=np.eye(3), t=t_, coincide=coincide(s_ * Q + t_, N, holgura, colores_nuevos, colores_nucleo, tono))


def cuerpos(P, nivel=0.5, celda=None, minimo=0.02):
    """Los cuerpos altos de un edificio ya de pie y separado de su entorno: en planta, las manchas de puntos por encima de `nivel`
    del alto. De cada uno: el centro en planta DE ESA PARTE ALTA (no el de su huella en el suelo: una pieza que se inclina tiene
    la cima desplazada), su alto y cuánto ocupa. Ordenados de mayor a menor."""
    z = P[:, 2]; alto = float(np.percentile(z, 99.8)); s = z > nivel * alto; Q = P[s]
    if len(Q) < 50: return []
    lo, hi = np.percentile(P[:, :2], 0.5, axis=0), np.percentile(P[:, :2], 99.5, axis=0); celda = celda or float(np.linalg.norm(hi - lo)) / 200; n = np.ceil((hi - lo) / celda).astype(int) + 1
    ij = np.floor((Q[:, :2] - lo) / celda).astype(int); d = (ij >= 0).all(1) & (ij < n).all(1); Q, ij = Q[d], ij[d]
    G = np.zeros((n[1], n[0]), np.uint8); G[ij[:, 1], ij[:, 0]] = 1; G = cv2.morphologyEx(G, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); k, lab = cv2.connectedComponents(G, connectivity=8); de = lab[ij[:, 1], ij[:, 0]]; out = []
    for c in range(1, k):
        m = de == c
        if m.sum() >= minimo * len(Q): out.append(dict(centro=(float(np.median(Q[m, 0])), float(np.median(Q[m, 1]))), alto=float(np.percentile(Q[m, 2], 99.5)), puntos=int(m.sum())))
    return sorted(out, key=lambda c: -c["puntos"])


def crecer(tomas, levanta, enlaza, comprueba=None, solape_min=0.05, acuerdo_min=0.6, dibujo_min=0.5):
    """El edificio se levanta POR PASOS, y cada paso se comprueba antes de dar el siguiente:
      1. cada toma se levanta sola (levanta(toma, apoyo) -> (puntos, colores, centros, resumen), en las medidas propias de esa
         toma; apoyo = tomas ya aceptadas cuyas fotos pueden hacer de pareja; al principio, ninguna);
      2. el núcleo es la mayor de las tomas que, sola, pasa la comprobación (comprueba(puntos, tomas que están dentro) ->
         (vale, nota), p. ej. contra medidas del tablero, y solo con las cámaras de las tomas que ya han entrado). Si la mayor no
         la pasa se prueba la siguiente; si ninguna, no hay edificio y se dice;
      3. las demás se intentan de una en una: enlaza(toma, núcleo) da el paso a las medidas del núcleo ({"s","R","t","fiable"});
         la toma solo entra si el paso es fiable, si su superficie COINCIDE con la ya levantada donde se solapan (en posición y,
         si hay dibujo, en dibujo), y si el conjunto sigue pasando la comprobación. Si no, se aparta con su motivo.
         Si está cerca pero no encaja, antes de apartarla se recoloca contra lo ya levantado (ajustar) y se vuelve a comprobar.
         Una toma que sola no daba superficie se reintenta usando como pareja las fotos de lo ya aceptado (solo sirve si sus
         cámaras están en las mismas medidas que las del núcleo: de eso se ocupa quien da `levanta`);
      4. lo apartado se reintenta cada vez que el núcleo crece (ahora hay más con qué casarlo), hasta que una vuelta no añade nada.
    Sin `comprueba` el resultado va marcado `contrastado` = False: está levantado, pero nadie lo ha contrastado con medidas.
    tomas: lista de dict con al menos "nombre". Devuelve dict(puntos, colores, centros, origen (de qué toma de `dentro` es cada
    punto), dentro=[nombres], pasos={toma: el paso (s, R, t) que la lleva a las medidas del núcleo, recolocación incluida},
    apartadas={nombre: motivo}, contrastado, diario=[lo que pasó en cada paso, en palabras])."""
    diario = []; L = {}; sin = {}; apartadas = {}; pasos = {}
    def fin(P, C, O, origen, dentro):
        for n in pend_final: diario.append(f"{n}: apartada: {apartadas[n]}")
        return dict(puntos=P, colores=C, centros=O, origen=origen, dentro=dentro, pasos=pasos, apartadas=apartadas, contrastado=bool(comprueba) and bool(dentro), diario=diario)
    for t in tomas:
        P, C, O, r = levanta(t, [])
        if len(P) < 1000: sin[t["nombre"]] = t; diario.append(f"{t['nombre']}: sola no da superficie ({r.get('motivo') or str(r.get('sin_pareja', 0)) + ' fotos sin pareja'}); se reintentará apoyada en lo ya levantado")
        else: L[t["nombre"]] = (t, P, C, O); diario.append(f"{t['nombre']}: sola da {len(P)} puntos")
    orden = sorted(L, key=lambda n: -len(L[n][1])); nucleo = None; vacio = (np.zeros((0, 3)), np.zeros((0, 3), np.uint8), np.zeros((0, 3)), np.zeros(0, int))
    for n in orden:                                                    # el núcleo: la mayor de las que, solas, pasan la comprobación
        if comprueba is None: nucleo = n; diario.append(f"núcleo {n}: SIN CONTRASTAR con medidas (no se ha dado con qué)"); break
        vale, nota = comprueba(L[n][1], [L[n][0]])
        if vale: nucleo = n; diario.append(f"núcleo {n}: {nota}"); break
        apartadas[n] = f"sola no pasa la comprobación: {nota}"; diario.append(f"{n}: no vale como núcleo: {nota}")
    if nucleo is None:
        for n in sin: apartadas[n] = "sola no da superficie"
        pend_final = []; diario.append("ninguna toma pasa sola la comprobación: no hay núcleo del que partir" if orden else "ninguna toma da superficie"); return fin(*vacio, [])
    t0, P, C, O = L[nucleo]; origen = np.zeros(len(P), int); dentro = [nucleo]; tomas_dentro = [t0]; pasos[nucleo] = dict(s=1.0, R=np.eye(3), t=np.zeros(3)); pend = [n for n in orden if n != nucleo] + list(sin); avance = True
    mal = lambda c: c["acuerdo"] is not None and (c["acuerdo"] < acuerdo_min or (c["dibujo"] is not None and c["dibujo"] < dibujo_min))
    while pend and avance:
        avance = False
        for n in list(pend):
            if n in sin:                                               # sola no daba nada: se intenta con las fotos de lo ya aceptado como pareja
                Pn, Cn, On, rr = levanta(sin[n], tomas_dentro)
                if len(Pn) < 1000: apartadas[n] = "ni sola ni apoyada en lo ya levantado da superficie (sus fotos no tienen pareja útil)"; continue
                L[n] = (sin[n], Pn, Cn, On)
            t, Pn, Cn, On = L[n]; e = enlaza(t, dict(tomas=tomas_dentro, puntos=P))
            if not e or not e.get("fiable"): apartadas[n] = "no se puede colocar respecto a lo ya levantado"; continue
            Q = e["s"] * Pn @ np.asarray(e["R"]).T + e["t"]; c = coincide(Q, P, colores_nuevos=Cn, colores_nucleo=C); recolocada = False
            if c["solape"] >= solape_min and mal(c):                   # está cerca pero no encaja: se recoloca contra lo ya levantado y se vuelve a mirar
                j = ajustar(Q, P, Cn, C)
                if j and not mal(j["coincide"]):
                    e = dict(s=j["s"] * e["s"], R=j["R"] @ np.asarray(e["R"]), t=j["s"] * j["R"] @ np.asarray(e["t"]) + j["t"], fiable=True)
                    Q = e["s"] * Pn @ e["R"].T + e["t"]; c = j["coincide"]; recolocada = True
            if c["solape"] < solape_min or c["acuerdo"] is None: apartadas[n] = f"colocada, pero casi no solapa con lo ya levantado ({100 * c['solape']:.0f} %): no se puede comprobar"; continue
            if c["acuerdo"] < acuerdo_min: apartadas[n] = f"colocada, pero su superficie no coincide con la ya levantada (solo el {100 * c['acuerdo']:.0f} % donde solapan)"; continue
            if c["dibujo"] is not None and c["dibujo"] < dibujo_min: apartadas[n] = f"colocada y pegada a la superficie, pero el dibujo no coincide (solo el {100 * c['dibujo']:.0f} %): está desplazada, o la luz cambió mucho entre tomas"; continue
            P2 = np.vstack([P, Q]); nota = None
            if comprueba:
                vale, nota = comprueba(P2, tomas_dentro + [dict(t, paso=e)])
                if not vale: apartadas[n] = f"coincide, pero con ella el conjunto deja de cuadrar: {nota}"; continue
            origen = np.r_[origen, np.full(len(Q), len(dentro))]; P, C, O = P2, np.vstack([C, Cn]), np.vstack([O, e["s"] * On @ np.asarray(e["R"]).T + e["t"]])
            dentro.append(n); tomas_dentro.append(dict(t, paso=e)); pend.remove(n); apartadas.pop(n, None); avance = True
            pasos[n] = dict(s=float(e["s"]), R=np.asarray(e["R"], float), t=np.asarray(e["t"], float))
            diario.append(f"{n}: entra{' tras recolocarla contra lo ya levantado' if recolocada else ''}{' (apoyada en fotos ya aceptadas)' if n in sin else ''} (solapa el {100 * c['solape']:.0f} %, coincide el {100 * c['acuerdo']:.0f} %"
                          + (f", dibujo el {100 * c['dibujo']:.0f} %" if c["dibujo"] is not None else ", sin dibujo que comparar") + f"); el edificio tiene ya {len(P)} puntos" + (f"; {nota}" if nota else ""))
    pend_final = pend; return fin(P, C, O, origen, dentro)