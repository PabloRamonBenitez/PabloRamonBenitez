"""El otro motor: la forma real a partir de muchas fotos (fotogrametría). Encuentra por sí solo puntos comunes entre fotos, deduce dónde
estaba cada cámara y levanta una nube de puntos del edificio. Da la forma, sin escala y sin garantía; la escala, la comprobación contra
planos y medidas, y los planos, los pone el tablero. Vale para cualquier edificio y no mira qué edificio es.

Primera versión: solo la parte dispersa (cámaras y nube rala), sin tarjeta gráfica, con ajustes más tolerantes que los de fábrica porque
las fotos de internet son de cámaras, fechas y luces distintas. Devuelve cuántas fotos ha conseguido colocar, que es la medida honrada
de si ese juego de fotos sirve. Necesita `pip install pycolmap`.
Uso (desde producto/): python -m proceso.fotogrametria <carpeta de fotos> <carpeta de trabajo>"""
import json, pathlib, shutil, sys


def levantar(dir_fotos, trabajo, max_puntos=8000):
    import pycolmap
    B = pathlib.Path(trabajo); B.mkdir(parents=True, exist_ok=True); db = B / "base.db"; sal = B / "modelos"
    if db.exists(): db.unlink()
    shutil.rmtree(sal, ignore_errors=True); sal.mkdir()
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = max_puntos; eo.sift.estimate_affine_shape = True; eo.sift.domain_size_pooling = True; eo.sift.peak_threshold = 0.004
    pycolmap.extract_features(db, dir_fotos, camera_mode=pycolmap.CameraMode.PER_IMAGE, extraction_options=eo)
    mo = pycolmap.FeatureMatchingOptions(); mo.guided_matching = True; pycolmap.match_exhaustive(db, matching_options=mo)
    po = pycolmap.IncrementalPipelineOptions(); po.min_num_matches = 10; po.min_model_size = 3; po.multiple_models = True; po.max_num_models = 10
    po.mapper.init_min_num_inliers = 40; po.mapper.abs_pose_min_num_inliers = 15; po.mapper.abs_pose_min_inlier_ratio = 0.1; po.mapper.init_min_tri_angle = 4
    R = pycolmap.incremental_mapping(db, dir_fotos, sal, options=po); total = len([f for f in pathlib.Path(dir_fotos).iterdir() if f.is_file()])
    grupos = sorted([dict(fotos=r.num_reg_images(), puntos=r.num_points3D(), error_px=round(r.compute_mean_reprojection_error(), 2), nombres=sorted(im.name for im in r.images.values() if im.has_pose)) for r in R.values()], key=lambda g: -g["fotos"])
    out = dict(fotos=total, colocadas_en_el_grupo_mayor=grupos[0]["fotos"] if grupos else 0, grupos=grupos,
               sirve=bool(grupos) and grupos[0]["fotos"] >= max(8, 0.5 * total), nota="«sirve» pide que al menos la mitad de las fotos queden en un mismo grupo: si no, hay trozos sueltos que no se sabe cómo casan entre sí")
    json.dump(out, open(B / "resumen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); return out


if __name__ == "__main__":
    r = levantar(sys.argv[1], sys.argv[2]); print(f"{r['fotos']} fotos; {r['colocadas_en_el_grupo_mayor']} colocadas en el grupo mayor; grupos: {[(g['fotos'], g['puntos']) for g in r['grupos']]}; sirve: {r['sirve']}")


# ---------- poner la nube en metros y de pie, con lo que el tablero ya sabe ----------
def vertical_de_las_camaras(R_camaras):
    """La vertical de la escena: casi todas las fotos se hacen con la cámara derecha, así que la media de sus «arriba» es la vertical.
    R_camaras: matrices de giro mundo→cámara. Devuelve (vector unitario, acuerdo mínimo entre cámaras: 1 = todas iguales)."""
    import numpy as np
    U = np.array([-np.asarray(R)[1] for R in R_camaras]); u = np.median(U, axis=0); u /= np.linalg.norm(u); return u, float(min(U @ u))


def escalar_por_altura(puntos, vertical, alto_m, percentiles=(1, 99)):
    """Escala de la nube a partir de UNA altura conocida del edificio (mín, máx en metros): la altura de la nube, del suelo a lo más alto,
    tiene que ser esa. Vale solo si la nube coge el edificio de abajo arriba; por eso devuelve también la planta que saldría (largo y
    ancho de la nube, en metros), para contrastarla con lo que el tablero sepa: si no cuadra, la escala no vale.
    Devuelve dict(m_por_unidad (mín, máx), cota_cero, planta_m (largo, ancho con la escala media))."""
    import numpy as np
    P = np.asarray(puntos, float); u = np.asarray(vertical, float); h = P @ u; lo, hi = np.percentile(h, percentiles); alto = hi - lo
    if alto <= 1e-9: raise ValueError("la nube no tiene altura")
    s = (alto_m[0] / alto, alto_m[1] / alto); H = P - np.outer(h, u); H = H - H.mean(0); _, _, vt = np.linalg.svd(H, full_matrices=False)
    ext = [float(np.percentile(H @ vt[i], 98) - np.percentile(H @ vt[i], 2)) for i in (0, 1)]; sm = sum(s) / 2
    return dict(m_por_unidad=s, cota_cero=float(lo), planta_m=(round(ext[0] * sm, 1), round(ext[1] * sm, 1)))


# ---------- de un vídeo a fotos que sirvan ----------
def fotogramas(video, salida, por_segundo=1.5, recorte=None, prefijo="v", nitidez_min=40.0, negro_max=0.35):
    """Saca fotogramas de un vídeo para el motor: a un ritmo dado, recortando lo que no es imagen (barras y botones de una grabación de
    pantalla; recorte = [x0, y0, x1, y1]), y descartando los borrosos, los que son casi todo negro (rótulos, cortinillas) y los que
    repiten al anterior. Devuelve cuántos guarda y cuántos descarta por cada motivo."""
    import cv2, os, numpy as np
    os.makedirs(salida, exist_ok=True); c = cv2.VideoCapture(video); fps = c.get(cv2.CAP_PROP_FPS) or 30; paso = max(1, int(round(fps / por_segundo))); i = 0; ant = None; cuenta = dict(guardados=0, borrosos=0, negros=0, repetidos=0)
    while True:
        ok, f = c.read()
        if not ok: break
        if i % paso == 0:
            if recorte: f = f[recorte[1]:recorte[3], recorte[0]:recorte[2]]
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); p = cv2.resize(g, (64, 64)).astype(float)
            if (g < 25).mean() > negro_max: cuenta["negros"] += 1
            elif cv2.Laplacian(g, cv2.CV_64F).var() < nitidez_min: cuenta["borrosos"] += 1
            elif ant is not None and np.abs(p - ant).mean() < 2.0: cuenta["repetidos"] += 1
            else:
                cv2.imwrite(os.path.join(salida, f"{prefijo}_{i:05d}.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 95]); cuenta["guardados"] += 1; ant = p
        i += 1
    return cuenta


# ---------- unir trozos: dos reconstrucciones que comparten fotos son la misma escena en dos sistemas de medida ----------
def paso_entre(poses_a, poses_b):
    """El cambio de escala, giro y posición que lleva el trozo A al trozo B, a partir de las fotos que están en los dos. poses: {nombre:
    (R, t)} con x_cámara = R·X + t. Una foto común da el giro; dos, además la escala. Devuelve dict(s, R, t, comunes, desajuste), donde
    desajuste es lo que se apartan las cámaras comunes una vez pasadas, en proporción al tamaño de la escena (0 = casan perfectamente)."""
    import numpy as np
    com = sorted(set(poses_a) & set(poses_b))
    if len(com) < 2: raise ValueError("hacen falta al menos dos fotos comunes para unir dos trozos")
    C = lambda P, n: -np.asarray(P[n][0]).T @ np.asarray(P[n][1]); Ca = np.array([C(poses_a, n) for n in com]); Cb = np.array([C(poses_b, n) for n in com])
    da = [np.linalg.norm(Ca[i] - Ca[j]) for i in range(len(com)) for j in range(i + 1, len(com))]; db = [np.linalg.norm(Cb[i] - Cb[j]) for i in range(len(com)) for j in range(i + 1, len(com))]
    r = [b / a for a, b in zip(da, db) if a > 1e-6 * max(da)]
    if not r: raise ValueError("las fotos comunes están tomadas desde el mismo sitio: no dan la escala")
    s = float(np.median(r)); M = sum(np.asarray(poses_b[n][0]).T @ np.asarray(poses_a[n][0]) for n in com); U, _, Vt = np.linalg.svd(M); R = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
    t = np.median(Cb - s * (Ca @ R.T), axis=0); res = np.linalg.norm(s * (Ca @ R.T) + t - Cb, axis=1); tam = max(np.ptp(Cb, axis=0).max(), 1e-9)
    return dict(s=s, R=R, t=t, comunes=len(com), desajuste=float(np.median(res) / tam))


def unir(trozos, desajuste_max=0.08):
    """trozos: lista de dict(poses, puntos). Lleva todos los que se pueden al sistema del primero (el mayor), encadenando pasos por las
    fotos comunes. Un trozo solo se une si sus cámaras comunes casan (desajuste pequeño): unir mal es peor que no unir. Devuelve
    dict(puntos unidos, poses unidas, unidos=[índices], sueltos=[(índice, motivo)], pasos)."""
    import numpy as np
    T = {0: dict(s=1.0, R=np.eye(3), t=np.zeros(3))}; pasos = []; pend = set(range(1, len(trozos))); motivo = {}
    poses = dict(trozos[0]["poses"]); avance = True
    while pend and avance:
        avance = False
        for i in sorted(pend):
            try: p = paso_entre(trozos[i]["poses"], poses)
            except ValueError as e: motivo[i] = str(e); continue
            if p["desajuste"] > desajuste_max: motivo[i] = f"sus {p['comunes']} fotos comunes no casan (se apartan un {100 * p['desajuste']:.0f} % del tamaño de la escena)"; continue
            T[i] = p; pasos.append(dict(trozo=i, comunes=p["comunes"], desajuste=round(p["desajuste"], 3), escala=round(p["s"], 3))); pend.discard(i); avance = True
            for n, (R, t) in trozos[i]["poses"].items():
                if n not in poses: Rn = np.asarray(R) @ p["R"].T; C = p["s"] * (p["R"] @ (-np.asarray(R).T @ np.asarray(t))) + p["t"]; poses[n] = (Rn, -Rn @ C)
    P = [np.asarray(trozos[0]["puntos"], float)] + [T[i]["s"] * (np.asarray(trozos[i]["puntos"], float) @ T[i]["R"].T) + T[i]["t"] for i in sorted(T) if i]
    return dict(puntos=np.vstack(P), poses=poses, unidos=sorted(T), sueltos=[(i, motivo.get(i, "no comparte fotos con lo ya unido")) for i in sorted(pend)], pasos=pasos)


def vertical_por_suelo(puntos, centros_de_camara, tolerancia=0.01, intentos=600, semilla=0):
    """La vertical como la normal del plano más grande de la escena (el suelo, una plaza), con las cámaras por encima. Vale también cuando
    las fotos están hechas desde un dron mirando hacia abajo, que es justo cuando «el arriba de la cámara» no sirve. tolerancia: fracción del
    tamaño de la escena. Devuelve (vector unitario, fracción de puntos que están en ese plano)."""
    import numpy as np
    P = np.asarray(puntos, float); rng = np.random.default_rng(semilla); tam = np.linalg.norm(np.percentile(P, 95, 0) - np.percentile(P, 5, 0)); mejor = (0, None, None)
    for _ in range(intentos):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]; n = np.cross(b - a, c - a); k = np.linalg.norm(n)
        if k < 1e-12: continue
        n /= k; d = np.abs((P - a) @ n); m = int((d < tolerancia * tam).sum())
        if m > mejor[0]: mejor = (m, n, a)
    m, n, a = mejor; dentro = np.abs((P - a) @ n) < tolerancia * tam; Q = P[dentro]; _, _, vt = np.linalg.svd(Q - Q.mean(0), full_matrices=False); n = vt[2]
    if np.median((np.asarray(centros_de_camara, float) - Q.mean(0)) @ n) < 0: n = -n
    return n, float(dentro.mean())


# ---------- unir trozos por los puntos del espacio que ven en común (aunque no compartan ninguna foto) ----------
def _semejanza(A, B):
    """El cambio de tamaño, giro y posición que mejor lleva los puntos A sobre los B (los dos n×3, emparejados)."""
    import numpy as np
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb; U, S, Vt = np.linalg.svd(b.T @ a / len(A)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / max((a ** 2).sum() / len(A), 1e-18)); return s, R, mb - s * R @ ma


def paso_por_puntos(XA, XB, holgura=0.02, intentos=3000, minimo=12, semilla=0):
    """XA[i] y XB[i] son el MISMO punto del edificio medido en dos trozos (sale de casar las fotos de un trozo con las del otro).
    Muchos emparejamientos serán falsos: se buscan a suertes tríos de puntos y se queda el paso que más emparejamientos explica
    (a menos de `holgura` del tamaño del trozo B). Devuelve dict(s, R, t, buenos, de, fiable) con punto_en_B = s·R·punto_en_A + t;
    `fiable` exige al menos `minimo` emparejamientos buenos y que estén repartidos por el espacio, no amontonados en un rincón."""
    import numpy as np
    XA = np.asarray(XA, float); XB = np.asarray(XB, float); n = len(XA)
    if n < 3: return dict(buenos=0, de=n, fiable=False)
    rng = np.random.default_rng(semilla); tam = float(np.linalg.norm(np.percentile(XB, 95, 0) - np.percentile(XB, 5, 0))) or 1.0; mejor = (0, None)
    for _ in range(intentos):
        i = rng.choice(n, 3, replace=False)
        if np.linalg.norm(np.cross(XA[i[1]] - XA[i[0]], XA[i[2]] - XA[i[0]])) < 1e-9: continue
        s, R, t = _semejanza(XA[i], XB[i])
        if not np.isfinite(s) or s <= 0: continue
        d = np.linalg.norm(s * XA @ R.T + t - XB, axis=1) < holgura * tam; k = int(d.sum())
        if k > mejor[0]: mejor = (k, d)
    k, d = mejor
    if k < 3: return dict(buenos=k, de=n, fiable=False)
    for _ in range(3):                                                # se afina con todos los buenos
        s, R, t = _semejanza(XA[d], XB[d]); d = np.linalg.norm(s * XA @ R.T + t - XB, axis=1) < holgura * tam
        if d.sum() < 3: return dict(buenos=int(d.sum()), de=n, fiable=False)
    reparto = float(np.linalg.norm(np.percentile(XB[d], 90, 0) - np.percentile(XB[d], 10, 0)) / tam)
    return dict(s=s, R=R, t=t, buenos=int(d.sum()), de=n, reparto=reparto, fiable=bool(d.sum() >= minimo and reparto > 0.15))


def puntos_comunes(base_de_datos, modelo_a, modelo_b):
    """Los puntos del espacio que dos reconstrucciones ven en común: pares de fotos (una de cada trozo) que se casaron al buscar
    parecidos, y de cada pareja de marcas casadas, el punto del espacio que cada trozo le dio. Devuelve (XA, XB) emparejados."""
    import numpy as np, pycolmap
    db = pycolmap.Database.open(str(base_de_datos)); ids, geos = db.read_two_view_geometries(); XA, XB = [], []
    ia = {i for i in modelo_a.reg_image_ids()}; ib = {i for i in modelo_b.reg_image_ids()}
    for pid, g in zip(ids, geos):
        i, j = pycolmap.pair_id_to_image_pair(pid); m = np.asarray(g.inlier_matches)
        if len(m) == 0: continue
        if i in ib and j in ia: i, j, m = j, i, m[:, ::-1]
        if not (i in ia and j in ib): continue
        pa, pb = modelo_a.images[i].points2D, modelo_b.images[j].points2D
        for u, v in m:
            if pa[int(u)].has_point3D() and pb[int(v)].has_point3D(): XA.append(modelo_a.points3D[pa[int(u)].point3D_id].xyz); XB.append(modelo_b.points3D[pb[int(v)].point3D_id].xyz)
    return np.array(XA).reshape(-1, 3), np.array(XB).reshape(-1, 3)


# ---------- cortar un vídeo en tomas: cada toma es una cámara que se mueve sin saltos; entre toma y toma hay un corte ----------
def tomas(imagenes, salto=6.0, minimo=8, zona=None):
    """imagenes: los fotogramas en orden (cualquier iterable de imágenes BGR). Un corte es un cambio brusco entre dos fotogramas
    seguidos, muy por encima de lo que venía cambiando alrededor (`salto` veces la mediana de los vecinos). zona: (x0, y0, x1, y1)
    donde mirar, para dejar fuera rótulos o botones fijos. Devuelve [(primero, último)] de cada toma de al menos `minimo`
    fotogramas, y la fracción de fotogramas repetidos de cada una (un vídeo regrabado de una pantalla repite muchos)."""
    import numpy as np, cv2
    d = []; ant = None
    for f in imagenes:
        if zona: f = f[zona[1]:zona[3], zona[0]:zona[2]]
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 96), interpolation=cv2.INTER_AREA).astype(float)
        if ant is not None: d.append(float(np.abs(g - ant).mean()))
        ant = g
    d = np.array(d); n = len(d) + 1
    cortes = [0] + [i + 1 for i in range(len(d)) if d[i] > 8 and d[i] > salto * max(np.median(np.r_[d[max(0, i - 8):i], d[i + 1:i + 9]]), 0.5)] + [n]
    out = []
    for a, b in zip(cortes[:-1], cortes[1:]):
        if b - a >= minimo: out.append(dict(primero=a, ultimo=b - 1, repetidos=float((d[a:b - 1] < 0.15).mean()) if b - a > 1 else 0.0))
    return out


def fotogramas_de(video):
    """Los fotogramas de un archivo de vídeo, uno a uno, de pie si el vídeo está grabado en vertical."""
    import cv2
    c = cv2.VideoCapture(video)
    while True:
        ok, f = c.read()
        if not ok: break
        yield f


def preparar(imagenes, lista_de_tomas, salida, nombre, cada=9, margen=3, util=None, tapar=()):
    """Guarda en disco los fotogramas de cada toma, listos para colocar cámaras: una carpeta por toma (así cada toma lleva SU
    cámara: el zoom cambia de una toma a otra, no dentro de una), uno de cada `cada` fotogramas, dejando `margen` fotogramas en
    cada extremo (junto a un corte suele haber fundidos). util: (x0, y0, x1, y1), la parte del fotograma que es imagen de verdad;
    se recorta SOLO eso, sin descentrar más de lo necesario. tapar: rectángulos (x0, y0, x1, y1), ya en la imagen recortada, con
    rótulos o botones fijos: se guardan como máscara y no se buscan puntos en ellos. Devuelve {carpeta de la toma: nº de fotos}."""
    import numpy as np, cv2
    S = pathlib.Path(salida); (S / "img").mkdir(parents=True, exist_ok=True); (S / "mask").mkdir(exist_ok=True); cuenta = {}; M = None
    for i, f in enumerate(imagenes):
        for k, t in enumerate(lista_de_tomas):
            a, b = t["primero"] + margen, t["ultimo"] - margen
            if a <= i <= b and (i - a) % cada == 0:
                if util: f = f[util[1]:util[3], util[0]:util[2]]
                if M is None:
                    M = np.full(f.shape[:2], 255, np.uint8)
                    for (x0, y0, x1, y1) in tapar: M[y0:y1, x0:x1] = 0
                c = f"{nombre}_{k}"; (S / "img" / c).mkdir(exist_ok=True); (S / "mask" / c).mkdir(exist_ok=True); n = f"{c}/f{i:05d}.jpg"
                cv2.imwrite(str(S / "img" / n), f, [cv2.IMWRITE_JPEG_QUALITY, 97]); cv2.imwrite(str(S / "mask" / (n + ".png")), M); cuenta[c] = cuenta.get(c, 0) + 1
    return cuenta


def colocar(carpeta, max_puntos=6000, lado_max=1500):
    """Coloca en el espacio las cámaras de las fotos preparadas con preparar() (carpeta/img/<toma>/..., carpeta/mask/...): una
    cámara por toma, puntos solo fuera de lo tapado, y cada foto casada con todas las demás (también las de otras tomas: es lo que
    permite que tomas distintas acaben en el mismo trozo). Devuelve los trozos que salen, de mayor a menor: dict(carpeta del
    modelo, fotos, puntos, error en píxeles, fotos por toma, focal de cada toma). Tarda: minutos para un centenar de fotos."""
    import pycolmap
    D = pathlib.Path(carpeta); db = D / "base.db"; sal = D / "sparse"
    if db.exists(): db.unlink()
    shutil.rmtree(sal, ignore_errors=True); sal.mkdir()
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = max_puntos; eo.sift.peak_threshold = 0.004; eo.max_image_size = lado_max
    ro = pycolmap.ImageReaderOptions(); ro.camera_model = "SIMPLE_RADIAL"
    if (D / "mask").exists(): ro.mask_path = str(D / "mask")
    pycolmap.extract_features(db, D / "img", camera_mode=pycolmap.CameraMode.PER_FOLDER, reader_options=ro, extraction_options=eo)
    mo = pycolmap.FeatureMatchingOptions(); mo.guided_matching = True; pycolmap.match_exhaustive(db, matching_options=mo)
    po = pycolmap.IncrementalPipelineOptions(); po.multiple_models = True; po.min_model_size = 5; R = pycolmap.incremental_mapping(db, D / "img", sal, options=po); out = []
    for k, r in R.items():
        por, foc = {}, {}
        for im in r.images.values():
            if im.has_pose: g = im.name.split("/")[0]; por[g] = por.get(g, 0) + 1; foc[g] = round(float(r.cameras[im.camera_id].params[0]))
        out.append(dict(modelo=str(sal / str(k)), fotos=r.num_reg_images(), puntos=r.num_points3D(), error_px=round(r.compute_mean_reprojection_error(), 2), tomas=por, focales=foc))
    return sorted(out, key=lambda m: -m["fotos"])
