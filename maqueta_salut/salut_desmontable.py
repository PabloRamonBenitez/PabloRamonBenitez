"""SALUT DESMONTABLE 1:300 — modelo de máximo detalle en DOS PARTES ENCAJABLES para imprimir en 3D.

  Parte A (base): planta baja, ala larga y corta, rampa, columna y cuello hasta el plano de corte. Lleva una LLAVE cilíndrica
                  hacia arriba (sin costilla: el usuario, 30/11, «un encaje sería suficiente»).
  Parte B (tambor): desde el plano de corte hacia arriba: barril, escalera, tambor, banda, visera y remate. Lleva el ALOJAMIENTO
                  (hueco cilíndrico) con holgura. El tambor puede girar: se alinea a ojo con la caja de escalera.

  Corte: plano horizontal z = 13,60 m real, dentro del cuello (9,20 → 14,51), debajo del fondo del barril y de las vigas radiales (que quedan enteras en B).
  Llave: cilindro Ø 9,0 × 3,0 m. Antigiro opcional (ANTIGIRO): costilla 1,2 × 0,9 m en el lado opuesto a la escalera, DESACTIVADO por defecto. Holgura: 0,1 mm por lado EN EL MODELO (resina), es decir 0,03 m reales a 1:300.
  Escala 1:300 → 1 m real = 3,333 mm de STL; altura total 169,4 mm.
  Versión para el molde de silicona y microcemento (la vigente): SALUT_MOLDE=2 python3 salut_desmontable.py → Salut_desmontable_MICRO_1-300_*.stl.
  (SALUT_MOLDE=1 es la versión antigua, muy simplificada: sus archivos están en HISTORICO/molde_grueso_1-300/.)"""
import os, sys, math
import numpy as np, trimesh
from manifold3d import Manifold, OpType
import edificio as E, stl_limpio as SL

ESCALA = 300.0
K = 1000.0 / ESCALA                      # mm de STL por metro real
ZC = 13.60                               # plano de corte (m): 0,11 m POR DEBAJO del fondo de las 19 vigas (14,51 − VIG_H 0,8 = 13,71); a 13,71 el corte
                                         # coincidía con su cara inferior y dejaba láminas de espesor casi cero pegadas al cuello («pelos»)
RP, HP = 4.5, 3.0                        # llave: radio y largo
KW, KP = 1.2, 0.9                        # costilla: ancho y vuelo más allá del cilindro
HOLG_MM = 0.1                            # holgura por lado en el modelo (mm)
H = HOLG_MM / K                          # holgura por lado en metros reales
DIR = 270.0                              # grados: costilla hacia -y, opuesta a la escalera (que sale hacia +y)
ANTIGIRO = False                         # True: añade costilla y canal (el tambor solo entra en una posición)
T = np.array(E.T)

m = E.edificio()


def en_torre(mm):
    return mm.rotate((0, 0, DIR)).translate((T[0], T[1], 0))


GRANDE = 400.0
arriba = Manifold.cube((GRANDE, GRANDE, 100.0)).translate((T[0] - GRANDE / 2, T[1] - GRANDE / 2, ZC))
abajo = Manifold.cube((GRANDE, GRANDE, 100.0)).translate((T[0] - GRANDE / 2, T[1] - GRANDE / 2, ZC - 100.0))
A = Manifold.batch_boolean([m, abajo], OpType.Intersect)
B = Manifold.batch_boolean([m, arriba], OpType.Intersect)

# --- llave en A (se hunde 0,6 m dentro del cuello para fundirse con él)
llave = E.cil(T, RP, ZC - 0.6, ZC + HP)
costilla = en_torre(E.caja(0.0, RP + KP, -KW / 2, KW / 2, ZC - 0.6, ZC + HP))
A = A + llave + (costilla if ANTIGIRO else Manifold())
# --- alojamiento en B: hueco cilíndrico + canal, con holgura por lado
hueco = E.cil(T, RP + H, ZC - 0.05, ZC + HP + H)
canal = en_torre(E.caja(0.0, RP + KP + H, -KW / 2 - H, KW / 2 + H, ZC - 0.05, ZC + HP + H))
B = B - hueco - (canal if ANTIGIRO else Manifold())

# --- comprobación geométrica del encaje (en metros reales)
solape = Manifold.batch_boolean([A, B], OpType.Intersect).volume()
print(f"solape A∩B: {solape:.6f} m³ (debe ser 0)", flush=True)
print(f"holgura por lado: {HOLG_MM} mm en el modelo = {H:.4f} m reales", flush=True)


def cuerpo_unico(V, F, nombre):
    V2, _ = SL.separar_contactos(V, F)
    t = trimesh.Trimesh(V2, F, process=True)
    partes = sorted(t.split(only_watertight=False), key=lambda p: -len(p.faces))
    for p in partes[1:]:
        b = p.bounds / K
        print(f"{nombre}: quitada pieza suelta x {b[0][0]:.2f}..{b[1][0]:.2f} y {b[0][1]:.2f}..{b[1][1]:.2f} z {b[0][2]:.2f}..{b[1][2]:.2f} m ({len(p.faces)} caras)", flush=True)
    return partes[0].vertices, partes[0].faces


def exporta(man, archivo, nombre, ligero=False):
    mm = man.set_tolerance(0.004) if ligero else man
    me = mm.to_mesh(); V, F = np.asarray(me.vert_properties)[:, :3] * K, np.asarray(me.tri_verts)
    V, F = cuerpo_unico(V, F, nombre)
    trimesh.Trimesh(V, F, process=False).export(archivo)
    c = SL.comprobar(archivo); print(nombre, c, f"{os.path.getsize(archivo) / 1e6:.2f} MB", flush=True)
    return c


# SALUT_MOLDE=2 → versión para molde de microcemento (el detalle con solo lo que no se desmolda cambiado); =1 → versión antigua, muy simplificada
NOM = "Salut_desmontable_MICRO_1-300" if E.MICRO else ("Salut_desmontable_MOLDE_1-300" if E.MOLDE else "Salut_desmontable_1-300")
res = {}
for par, man, tag in (("A", A, "A_base"), ("B", B, "B_tambor")):
    res[par] = exporta(man, f"{NOM}_{tag}.stl", f"parte {par}")
    exporta(man, f"{NOM}_{tag}_ENVIO.stl", f"parte {par} (ligera)", ligero=True)
# conjunto montado (dos cuerpos en un STL) solo para ver en el visor y comprobar; no se imprime
ta = trimesh.load(f"{NOM}_A_base_ENVIO.stl"); tb = trimesh.load(f"{NOM}_B_tambor_ENVIO.stl")
trimesh.util.concatenate([ta, tb]).export(f"{NOM}_montado_VISTA.stl")
for par, f in (("A", f"{NOM}_A_base.stl"), ("B", f"{NOM}_B_tambor.stl")):
    t = trimesh.load(f); b = t.bounds[1] - t.bounds[0]
    print(f"parte {par}: caja {b[0]:.1f} × {b[1]:.1f} × {b[2]:.1f} mm · volumen {t.volume / 1000:.1f} cm³", flush=True)
print("llave: Ø %.2f × %.2f mm · alojamiento Ø %.2f × %.2f mm" % (2 * RP * K, HP * K, 2 * (RP + H) * K, (HP + H) * K), flush=True)
print("FIN", flush=True)
