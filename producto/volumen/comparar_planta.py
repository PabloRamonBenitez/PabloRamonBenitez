"""Compara la huella de OSM (Nominatim, polígono) con la planta del modelo verificado (maqueta_salut, malla de sintetico/modelo.py).
Encaje rígido (giro + traslación) que maximiza la IoU. Salida: planta_osm_vs_modelo.json y .png."""
import json, math, sys, os, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from scipy.optimize import minimize
AQUI = os.path.dirname(os.path.abspath(__file__))
O = json.load(open(sys.argv[1])); osm = Polygon(O["xy"]).buffer(0)
D = np.load(os.path.join(AQUI, "..", "sintetico", "modelo_salut.npz")); M = trimesh.Trimesh(D["v"], D["f"], process=False)


def corte(z):
    s = M.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); p, _ = s.to_planar(to_2D=np.eye(4)) if False else (None, None)
    pl = s.to_2D(to_2D=np.eye(4))[0] if hasattr(s, "to_2D") else s.to_planar(to_2D=np.eye(4))[0]
    return unary_union([g.buffer(0) for g in pl.polygons_full])


def proyeccion():
    tri = D["v"][D["f"]][:, :, :2]; ps = [Polygon(t) for t in tri if abs(Polygon(t).area) > 1e-6]
    return unary_union([p.buffer(0.01) for p in ps]).buffer(-0.01)


plantas = {"corte a 1 m": corte(1.0), "proyección completa": proyeccion()}
res = {}
for nom, mod in plantas.items():
    mc = mod.centroid; oc = osm.centroid
    mejor = None
    for espejo in (False, True):
        b0 = affinity.scale(osm, -1 if espejo else 1, 1, origin=oc); b0 = affinity.translate(b0, mc.x - oc.x, mc.y - oc.y)
        def iou(p, b0=b0):
            g = affinity.translate(affinity.rotate(b0, p[0], origin=mc), p[1], p[2])
            return -g.intersection(mod).area / g.union(mod).area
        for a in np.arange(0, 360, 3):
            r = minimize(lambda q: iou([a, q[0], q[1]]), [0, 0], method="Nelder-Mead", options=dict(xatol=0.05, fatol=1e-4, maxiter=200))
            if mejor is None or r.fun < mejor[0]: mejor = (r.fun, espejo, a, r.x, iou)
    _, espejo, a, t, iou = mejor
    r = minimize(iou, [a, t[0], t[1]], method="Nelder-Mead", options=dict(xatol=0.01, fatol=1e-6, maxiter=3000))
    b0 = affinity.translate(affinity.scale(osm, -1 if espejo else 1, 1, origin=oc), mc.x - oc.x, mc.y - oc.y)
    g = affinity.translate(affinity.rotate(b0, r.x[0], origin=mc), r.x[1], r.x[2])
    haus = g.exterior.hausdorff_distance(mod.exterior if isinstance(mod, Polygon) else max(mod.geoms, key=lambda q: q.area).exterior)
    res[nom] = dict(iou=round(-r.fun, 3), area_osm=round(osm.area, 1), area_modelo=round(mod.area, 1), giro_grados=round(float(r.x[0]), 2), espejo=bool(espejo), hausdorff_m=round(float(haus), 2))
    res[nom]["osm_encajado_xy"] = [list(map(float, p)) for p in g.exterior.coords]
    res[nom]["_geom"] = (g, mod)
    print(nom, {k: v for k, v in res[nom].items() if k not in ("_geom", "osm_encajado_xy")})
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
f, ax = plt.subplots(1, 2, figsize=(11, 6))
for a, (nom, r) in zip(ax, res.items()):
    g, mod = r.pop("_geom")
    for q in (mod.geoms if isinstance(mod, MultiPolygon) else [mod]): a.fill(*q.exterior.xy, color="0.8", label="modelo verificado")
    a.plot(*g.exterior.xy, "r-", lw=1.5, label="OSM encajado"); a.set_aspect("equal"); a.set_title(f"{nom}: IoU {r['iou']}"); a.legend(loc="lower right", fontsize=8)
plt.tight_layout(); plt.savefig(os.path.join(AQUI, "planta_osm_vs_modelo.png"), dpi=110)
json.dump(res, open(os.path.join(AQUI, "planta_osm_vs_modelo.json"), "w"), ensure_ascii=False, indent=1)
