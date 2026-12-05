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
