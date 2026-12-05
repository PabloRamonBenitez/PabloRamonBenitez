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
