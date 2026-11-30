"""Paso C: volumen automático (LOD1) = huella × altura, y comparación 3D con el modelo verificado (IoU por vóxeles de 1 m).
Alturas: las que dé la foto medida (plantas × paso) o, si no hay, las de OSM (building:levels × 3,1 m, SUPUESTO)."""
import json, os, numpy as np, trimesh
from manifold3d import Manifold, CrossSection
AQUI = os.path.dirname(os.path.abspath(__file__))


def extruye(xy, z0, z1):
    return Manifold.extrude(CrossSection([np.asarray(xy[:-1] if xy[0] == xy[-1] else xy, float)]), z1 - z0).translate((0, 0, z0))


def a_trimesh(m):
    me = m.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)


def iou3d(a, b, paso=1.0):
    lo = np.minimum(a.bounds[0], b.bounds[0]); hi = np.maximum(a.bounds[1], b.bounds[1])
    g = np.stack(np.meshgrid(*[np.arange(lo[i] + paso / 2, hi[i], paso) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    ia, ib = a.contains(g), b.contains(g)
    return float((ia & ib).sum() / max((ia | ib).sum(), 1)), float(ia.sum() * paso ** 3), float(ib.sum() * paso ** 3)


if __name__ == "__main__":
    P = json.load(open(os.path.join(AQUI, "planta_osm_vs_modelo.json")))["corte a 1 m"]
    tags = json.load(open(os.path.join(AQUI, "osm_salut_nominatim.json")))[0]["extratags"]
    niveles = int(tags.get("building:levels", 1)); h = niveles * 3.1
    vol = extruye(P["osm_encajado_xy"], 0, h); A = a_trimesh(vol); A.export(os.path.join(AQUI, "salut_LOD1_osm.stl"))
    D = np.load(os.path.join(AQUI, "..", "sintetico", "modelo_salut.npz")); B = trimesh.Trimesh(D["v"], D["f"], process=False)
    i, va, vb = iou3d(A, B)
    r = dict(fuente_planta="OSM (Nominatim), encajada al modelo", altura_m=h, altura_fuente=f"OSM building:levels={niveles} × 3,1 m (SUPUESTO)",
             iou_3d=round(i, 3), volumen_auto_m3=round(va), volumen_verificado_m3=round(vb))
    json.dump(r, open(os.path.join(AQUI, "volumen_salut.json"), "w"), ensure_ascii=False, indent=1); print(r)
