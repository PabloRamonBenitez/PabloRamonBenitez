"""REVISIÓN DE GROSORES Y RENDIJAS de un nivel del modelo (0 detalle · 1 molde antiguo · 2 microcemento), pensada a 1:300.

Corta el edificio en horizontal cada 0,25 m y en vertical (radiales por la torre cada 10° y transversales del ala larga y corta) y busca:
  · «fino»:    partes macizas más estrechas que GF (m reales) que sobresalen del resto (muros exentos, chapas, lamas)
  · «rendija»: huecos más estrechos que GR (m reales) entre dos macizos (la silicona se rasga, la resina los ciega)
Los relieves bajos (marcos, alféizares) no cuentan: no son piezas exentas. Agrupa lo que se repite y lo da en mm de maqueta.

Uso: SALUT_MOLDE=2 python3 revisar_grosores.py [GF=0.39] [GR=0.30] [salida.json]"""
import sys, math, json, os
import numpy as np
from shapely.geometry import Polygon as SP
from shapely.ops import unary_union
import edificio as E

GF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.39
GR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.30
SAL = sys.argv[3] if len(sys.argv) > 3 else None
K = 1000.0 / 300.0
AMIN = 0.03                                            # m² de sección: por debajo es un relieve o una esquina, no una pieza
m = E.edificio()
T = np.array(E.T)


def geom(cs):
    ps = [SP(np.array(P)).buffer(0) for P in cs.to_polygons() if len(P) > 2]
    return unary_union(ps) if ps else SP()


def medida(p):
    """grosor ≈ 2·área/perímetro (exacto en una tira larga) y largo ≈ perímetro/2"""
    return 2 * p.area / p.length, p.length / 2


def revisar(g):
    fino = g.difference(g.buffer(-GF / 2, join_style=2).buffer(GF / 2, join_style=2))
    rend = g.buffer(GR / 2, join_style=2).buffer(-GR / 2, join_style=2).difference(g)
    f = [p for p in getattr(fino, "geoms", [fino]) if not p.is_empty and p.area > AMIN]
    r = [p for p in getattr(rend, "geoms", [rend]) if not p.is_empty and p.area > AMIN]
    return f, r


def vertical(p0, d):
    a = math.degrees(math.atan2(d[1], d[0]))
    return geom(m.translate((-p0[0], -p0[1], 0)).rotate((0, 0, -a)).rotate((-90, 0, 0)).slice(0.0))


hall = []                                              # (corte, tipo, x, y, z, grosor, largo)  — todo en m reales
for z in np.arange(0.15, E.Z_R1, 0.25):
    f, r = revisar(geom(m.slice(float(z))))
    for t, ps in (("fino", f), ("rendija", r)):
        for p in ps:
            g_, l_ = medida(p); hall.append(("planta", t, p.centroid.x, p.centroid.y, float(z), g_, l_))
for az in range(0, 360, 10):                           # radiales: el corte queda en el plano (s, z); Y del corte = altura
    d = np.array([math.cos(math.radians(az)), math.sin(math.radians(az))])
    f, r = revisar(vertical(T, d))
    for t, ps in (("fino", f), ("rendija", r)):
        for p in ps:
            s_, zz = p.centroid.x, p.centroid.y
            g_, l_ = medida(p); hall.append((f"radial {az}", t, T[0] + d[0] * s_, T[1] + d[1] * s_, zz, g_, l_))
for y in (25, 40, 55, 70, 85, 96):                     # transversales del ala larga
    f, r = revisar(vertical(np.array([0.0, float(y)]), np.array([1.0, 0.0])))
    for t, ps in (("fino", f), ("rendija", r)):
        for p in ps:
            g_, l_ = medida(p); hall.append((f"transversal y={y}", t, p.centroid.x, float(y), p.centroid.y, g_, l_))


def zona(x, y, z):
    r = math.hypot(x - T[0], y - T[1])
    if r < E.R_AL + 1.5 and z > E.Z_P1 + 0.5:
        if z > E.Z_V1: return "remate y letras"
        if z > E.Z_G1: return "visera"
        if z > E.Z_T1: return "banda acristalada"
        if z > E.Z_B1: return "tambor"
        if z > E._v["Z_BI"]: return "barril (balcones, aletas, escalera)"
        return "cuello, vigas y pie de escalera"
    if z > E.Z_P1 - 0.2: return "terrazas y cubiertas de la base (petos, bar)"
    return "base (fachadas, rampa, logia)"


grupos = {}
for c, t, x, y, z, g_, l_ in hall:
    k = (t, zona(x, y, z), "planta" if c == "planta" else "sección")
    grupos.setdefault(k, []).append((g_, l_, x, y, z))
print(f"nivel {os.environ.get('SALUT_MOLDE', '0')} · fino < {GF} m ({GF * K:.2f} mm) · rendija < {GR} m ({GR * K:.2f} mm) · {len(hall)} hallazgos")
out = []
for (t, zn, co), v in sorted(grupos.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
    gs = np.array([a[0] for a in v]); ls = np.array([a[1] for a in v])
    i = int(np.argmin(gs))
    print(f"  {t:8s} {co:8s} {zn:45s} n={len(v):4d}  grosor {gs.min() * K:.2f}–{np.median(gs) * K:.2f} mm  largo hasta {ls.max() * K:.1f} mm  "
          f"ej. x={v[i][2]:.1f} y={v[i][3]:.1f} z={v[i][4]:.1f}")
    out.append(dict(tipo=t, zona=zn, corte=co, n=len(v), grosor_min_mm=float(gs.min() * K), grosor_med_mm=float(np.median(gs) * K), largo_max_mm=float(ls.max() * K),
                    ejemplos=[[round(float(q), 2) for q in a] for a in sorted(v)[:6]]))
if SAL: json.dump(out, open(SAL, "w"), ensure_ascii=False, indent=1)
