"""COMPROBACIÓN DE TAMAÑOS de los dos modelos finales a 1:300 (detalle y molde de microcemento).

Corta cada parte (A base, B tambor) a varias alturas y mide radios desde el eje de cada cuerpo; los compara con el cuadro de cotas (cotas.py)
multiplicado por 1000/300. Escribe MEDIDAS_1-300.md. Si alguna medida se desvía más de 0,05 mm, lo dice y sale con error."""
import sys, math
import numpy as np, trimesh
import edificio as E

K = 1000.0 / 300.0
v = E._v
T = np.array(E.T); PV = np.array(E.P(*E.OFF_V)); PR = np.array(E.P(v["OR_X"], v["OR_Y"])); PB = np.array(E.P(*E.OFF_B))
ZC = 13.60
MODELOS = (("detalle", "Salut_desmontable_1-300", "FINAL_1-300/Salut_1-300_DETALLE_2partes.stl"),
           ("molde", "Salut_desmontable_MICRO_1-300", "FINAL_1-300/Salut_1-300_MOLDE_2partes.stl"))


def partes(nom, final):
    """las dos partes TAL COMO VAN en el archivo final (se mide el archivo que se entrega, no otro), devueltas a su sitio en el edificio:
    A no se mueve; B se devuelve con el desplazamiento que le dio disponer_placa.py. Comprueba que el archivo trae justo esas dos piezas."""
    P_ = trimesh.load(final)
    cu = sorted(P_.split(only_watertight=False), key=lambda c: -(c.bounds[1][1] - c.bounds[0][1]))
    assert len(cu) == 2, f"{final}: {len(cu)} cuerpos"
    A, B = cu
    a0 = trimesh.load(f"{nom}_A_base_ENVIO.stl"); b0 = trimesh.load(f"{nom}_B_tambor_ENVIO.stl")
    B.apply_translation(b0.bounds[0] - B.bounds[0])
    for q, q0, t in ((A, a0, "A"), (B, b0, "B")):
        assert len(q.faces) == len(q0.faces) and abs(q.volume - q0.volume) < 0.5 and np.abs(q.bounds - q0.bounds).max() < 1e-3, f"{final}: la parte {t} no es la pieza generada"
    return A, B, P_


def radios(mesh, z_m, c, sin_escalera=True, rmax=None):
    """radios (m reales) de los vértices del corte horizontal a la cota z_m, medidos desde el eje c; sin el sector de la escalera (±35° de +Y)"""
    s = mesh.section(plane_origin=(0, 0, z_m * K), plane_normal=(0, 0, 1))
    p = np.vstack([d[:, :2] for d in s.discrete]) / K - c
    r = np.hypot(p[:, 0], p[:, 1]); a = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
    ok = np.ones(len(r), bool)
    if sin_escalera: ok &= np.abs(a - math.degrees(E.ESC_ANG)) > 35
    if rmax: ok &= r < rmax
    return r[ok]


def exterior(mesh, z_m, c, n=720):
    """radio exterior (m reales) del corte a la cota z_m en n direcciones desde el eje c: sirve donde hay cosas pegadas (aletas, letras, pirámide)
    que engañan al radio máximo; la mediana es el radio del cilindro, porque lo pegado ocupa pocas direcciones"""
    from manifold3d import Manifold, Mesh
    from shapely.geometry import Polygon as SP, LineString
    from shapely.ops import unary_union
    mm = Manifold(Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32), tri_verts=np.asarray(mesh.faces, dtype=np.uint32)))
    g = unary_union([SP(np.array(P) / K).buffer(0) for P in mm.slice(z_m * K).to_polygons() if len(P) > 2]); out = []
    for i in range(n):
        a = 2 * math.pi * i / n; x = g.intersection(LineString([c, c + 60 * np.array([math.cos(a), math.sin(a)])]))
        out.append(0.0 if x.is_empty else max(math.hypot(q[0] - c[0], q[1] - c[1]) for h in getattr(x, "geoms", [x]) for q in h.coords))
    return np.array(out)


filas = []                                             # (qué, cota real m, esperado mm, {modelo: medido mm})
def fila(que, real, med): filas.append((que, real, real * K, med))


M = {n: partes(f, fin) for n, f, fin in MODELOS}
fila("Altura total montado", E.Z_R1, {n: B.bounds[1][2] / K for n, (A, B, P_) in M.items()})
fila("Tambor, diámetro", 2 * E.R_T, {n: 2 * radios(B, 34.0, T).max() for n, (A, B, P_) in M.items()})
fila("Barril (borde de los forjados), diámetro", 2 * E.R_B, {n: 2 * float(np.median(exterior(B, 20.4, T))) for n, (A, B, P_) in M.items()})
fila("Barril con aletas, diámetro", 2 * math.hypot(E.R_AL, 0.2), {n: 2 * radios(B, 20.4, T).max() for n, (A, B, P_) in M.items()})
fila("Visera, diámetro", 2 * E.R_V, {n: 2 * radios(B, 42.5, PV, False).max() for n, (A, B, P_) in M.items()})
fila("Remate, diámetro", 2 * E.R_R, {n: 2 * float(np.median(exterior(B, 49.5, PR))) for n, (A, B, P_) in M.items()})
fila("Cuello, diámetro", 2 * E.R_CU, {n: 2 * radios(A, 12.0, T, rmax=E.R_CU + 1).max() for n, (A, B, P_) in M.items()})
fila("Columna, diámetro", 2 * E.R_COL, {n: 2 * radios(A, 9.0, T, False, rmax=5.0).max() for n, (A, B, P_) in M.items()})
fila("Plano de corte, altura", ZC, {n: B.bounds[0][2] / K for n, (A, B, P_) in M.items()})
fila("Llave (parte A), diámetro", 9.0, {n: 2 * radios(A, ZC + 1.5, T, False).max() for n, (A, B, P_) in M.items()})
fila("Alojamiento (parte B), diámetro", 9.0 + 2 * 0.1 / K, {n: 2 * radios(B, ZC + 1.5, T, False).min() for n, (A, B, P_) in M.items()})
fila("Llave, largo", 3.0, {n: A.bounds[1][2] / K - ZC for n, (A, B, P_) in M.items()})
fila("Largo de la base (sin cota única: los dos modelos deben medir lo mismo)", (M["detalle"][0].bounds[1][1] - M["detalle"][0].bounds[0][1]) / K, {n: (A.bounds[1][1] - A.bounds[0][1]) / K for n, (A, B, P_) in M.items()})
fila("Ancho de la base (ídem)", (M["detalle"][0].bounds[1][0] - M["detalle"][0].bounds[0][0]) / K, {n: (A.bounds[1][0] - A.bounds[0][0]) / K for n, (A, B, P_) in M.items()})

mal = 0
L = ["# Medidas de los dos modelos finales · escala 1:300 (1 m real = 3,333 mm)", "",
     "Generado por `comprobar_medidas.py`: cada medida se toma cortando **el archivo que se entrega** (carpeta `FINAL_1-300/`) y se compara con el cuadro de cotas × 1000/300.",
     "Tolerancia 0,05 mm. Los cilindros son polígonos de muchos lados: entre dos vértices el radio baja unas centésimas.", "",
     "| Qué | Real (m) | Debe medir (mm) | Detalle (mm) | Molde (mm) | |", "|---|---|---|---|---|---|"]
for que, real, esp, med in filas:
    d = max(abs(med[n] * K - esp) for n in med); ok = d <= 0.05; mal += not ok
    L.append(f"| {que} | {real:.2f} | {esp:.2f} | {med['detalle'] * K:.2f} | {med['molde'] * K:.2f} | {'bien' if ok else 'MAL (%.2f mm)' % d} |")
L += ["", "## Las dos partes dentro de cada archivo", "", "| Modelo | Archivo | Cuerpos | Plataforma (mm) | Parte A, base (mm) | Parte B, tambor (mm) | Volumen |", "|---|---|---|---|---|---|---|"]
for n, f, fin in MODELOS:
    A, B, P_ = M[n]; b = P_.bounds[1] - P_.bounds[0]; a = A.bounds[1] - A.bounds[0]; bb = B.bounds[1] - B.bounds[0]
    cu = P_.split(only_watertight=False)
    okp = len(cu) == 2 and abs(P_.volume - A.volume - B.volume) < 1.0 and all(c.is_watertight for c in cu); mal += not okp
    L.append(f"| {n} | `{fin}` | {len(cu)}{'' if okp else ' MAL'} | {b[0]:.1f} × {b[1]:.1f} × {b[2]:.1f} | {a[0]:.1f} × {a[1]:.1f} × {a[2]:.1f} | {bb[0]:.1f} × {bb[1]:.1f} × {bb[2]:.1f} | {P_.volume / 1000:.1f} cm³ |")
open("MEDIDAS_1-300.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L)); print("\nmedidas fuera de tolerancia:", mal)
sys.exit(1 if mal else 0)
