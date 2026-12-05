"""Del vídeo (o de una serie de fotos seguidas) a las cámaras colocadas en el espacio. Es la primera mitad del motor de forma; la
segunda, la superficie, está en proceso/forma.py. Vale para cualquier edificio y no mira qué edificio es.

  tomas()      corta un vídeo en tomas (una cámara que se mueve sin saltos; entre toma y toma hay un corte).
  preparar()   guarda los fotogramas de cada toma en su carpeta, con la máscara de lo que no es imagen (rótulos, botones).
  colocar()    coloca las cámaras: una cámara por toma, cada foto casada con todas las demás. Devuelve los trozos que salen.
  puntos_comunes() y paso_por_puntos()   unen dos trozos por los puntos del espacio que sus fotos ven en común.

Lo que sale no tiene escala ni vertical: eso lo pone forma.py con lo que el tablero sabe. Necesita `pip install pycolmap`.
(Las funciones de la primera versión —una cámara por foto, recorte del fotograma, vertical por el plano mayor, unión por centros de
cámara— se retiraron el 05/12/2026: la segunda y la tercera auditoría mostraron que daban resultados falsos sin avisar.)"""
import pathlib, shutil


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
    `fiable` exige al menos `minimo` emparejamientos buenos, repartidos por el espacio (no amontonados en un rincón) y que NO estén
    todos en una línea: sobre una arista el giro alrededor de ella queda libre y el paso sale torcido sin que nada lo delate."""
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
    v = np.linalg.svd(XB[d] - XB[d].mean(0), compute_uv=False); anchura = float(v[1] / max(v[0], 1e-12))      # cuánto se abren los buenos fuera de una línea
    return dict(s=s, R=R, t=t, buenos=int(d.sum()), de=n, reparto=reparto, anchura=anchura, fiable=bool(d.sum() >= minimo and reparto > 0.15 and anchura > 0.1))


def puntos_comunes(base_de_datos, modelo_a, modelo_b):
    """Los puntos del espacio que dos reconstrucciones ven en común: pares de fotos (una de cada trozo) que se casaron al buscar
    parecidos, y de cada pareja de marcas casadas, el punto del espacio que cada trozo le dio. Cada pareja de puntos cuenta una
    sola vez, aunque la vean muchos pares de fotos. Devuelve (XA, XB) emparejados."""
    import numpy as np, pycolmap
    db = pycolmap.Database.open(str(base_de_datos)); ids, geos = db.read_two_view_geometries(); vistos = {}
    ia = {i for i in modelo_a.reg_image_ids()}; ib = {i for i in modelo_b.reg_image_ids()}
    for pid, g in zip(ids, geos):
        i, j = pycolmap.pair_id_to_image_pair(pid); m = np.asarray(g.inlier_matches)
        if len(m) == 0: continue
        if i in ib and j in ia: i, j, m = j, i, m[:, ::-1]
        if not (i in ia and j in ib): continue
        pa, pb = modelo_a.images[i].points2D, modelo_b.images[j].points2D
        for u, v in m:
            if pa[int(u)].has_point3D() and pb[int(v)].has_point3D(): vistos[(pa[int(u)].point3D_id, pb[int(v)].point3D_id)] = 1
    db.close()
    XA = [modelo_a.points3D[a].xyz for a, b in vistos]; XB = [modelo_b.points3D[b].xyz for a, b in vistos]
    return np.array(XA).reshape(-1, 3), np.array(XB).reshape(-1, 3)


# ---------- cortar un vídeo en tomas: cada toma es una cámara que se mueve sin saltos; entre toma y toma hay un corte ----------
def tomas(imagenes, perdida_min=0.15, salto=3.0, minimo=8, zona=None):
    """imagenes: los fotogramas en orden (cualquier iterable de imágenes BGR). Entre dos fotogramas seguidos de una misma toma el
    parecido es alto (la cámara se ha movido un poco); en un corte cae de golpe, a veces a nada y a veces menos (dos tomas del
    mismo edificio se parecen). Hay corte donde se pierde de golpe al menos `perdida_min` del parecido Y eso es `salto` veces más
    que casi todo lo que se venía perdiendo alrededor (así una toma entera muy movida no se toma por una ristra de cortes, y un
    corte vecino no tapa a otro). El parecido se mide con el brillo y el contraste de cada fotograma igualados,
    así que un vídeo oscuro o lavado se corta igual que uno normal. zona: (x0, y0, x1, y1) donde mirar, para dejar fuera rótulos o
    botones fijos. Devuelve la lista de tomas de al menos `minimo` fotogramas: dict(primero, ultimo, repetidos = fracción de
    fotogramas repetidos; un vídeo regrabado de una pantalla repite muchos)."""
    import numpy as np, cv2
    d = []; ant = None                                                # d = 1 − parecido: 0 si son iguales, 1 si no tienen nada que ver
    for f in imagenes:
        if zona: f = f[zona[1]:zona[3], zona[0]:zona[2]]
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 96), interpolation=cv2.INTER_AREA).astype(float); g = (g - g.mean()) / max(g.std(), 1e-6)
        if ant is not None: d.append(1.0 - float((g * ant).mean()))
        ant = g
    d = np.array(d); n = len(d) + 1
    cortes = [0] + [i + 1 for i in range(len(d)) if d[i] > perdida_min and d[i] > salto * max(np.percentile(np.r_[d[max(0, i - 8):i], d[i + 1:i + 9]], 80), 1e-4)] + [n]
    out = []
    for a, b in zip(cortes[:-1], cortes[1:]):
        if b - a >= minimo: out.append(dict(primero=a, ultimo=b - 1, repetidos=float((d[a:b - 1] < 1e-5).mean()) if b - a > 1 else 0.0))
    return out


def fotogramas_de(video):
    """Los fotogramas de un archivo de vídeo, uno a uno, tal como los entrega el archivo."""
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
