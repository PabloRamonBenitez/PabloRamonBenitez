"""Dispone las dos partes del desmontable (A base y B tambor) en una plataforma, en un solo STL con dos cuerpos, para pedir presupuesto.
A queda donde está; B se desplaza a su derecha con 10 mm de separación, alineada por delante con A y apoyada por su cara de corte (z = 0).
Uso: python3 disponer_placa.py [Salut_desmontable_1-300 | Salut_desmontable_MICRO_1-300] [_ENVIO] [salida.stl]
  sin segundo argumento: partes completas → <nombre>_A+B_para_presupuesto.stl
  con _ENVIO: partes de baja resolución (malla ligera, misma forma) → <nombre>_A+B_baja_resolucion.stl
  un tercer argumento da el archivo de salida (p. ej. FINAL_1-300/Salut_1-300_MOLDE_2partes.stl)"""
import sys, numpy as np, trimesh
import stl_limpio as SL

NOM = sys.argv[1] if len(sys.argv) > 1 else "Salut_desmontable_1-300"
SUF = sys.argv[2] if len(sys.argv) > 2 else ""
SEP = 10.0
A = trimesh.load(f"{NOM}_A_base{SUF}.stl"); B = trimesh.load(f"{NOM}_B_tambor{SUF}.stl")
B.apply_translation((A.bounds[1][0] + SEP - B.bounds[0][0], A.bounds[0][1] - B.bounds[0][1], -B.bounds[0][2]))
salida = sys.argv[3] if len(sys.argv) > 3 else (f"{NOM}_A+B_baja_resolucion.stl" if SUF else f"{NOM}_A+B_para_presupuesto.stl")
trimesh.util.concatenate([A, B]).export(salida)
t = trimesh.load(salida); b = t.bounds[1] - t.bounds[0]
print(SL.comprobar(salida)); print(f"placa {b[0]:.1f} × {b[1]:.1f} × {b[2]:.1f} mm · {t.volume / 1000:.1f} cm³ · {salida}")
