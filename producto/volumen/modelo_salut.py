"""Construye la malla del Hotel Salut verificado (maqueta_salut/edificio.py, SOLO LECTURA) y la guarda como .npz local.
No modifica maqueta_salut. Uso: python modelo_salut.py  → modelo_salut.npz (verts, caras) en coordenadas del modelo (metros)."""
import os, sys, time, numpy as np
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "maqueta_salut"))
sys.path.insert(0, RAIZ); os.chdir(RAIZ)
t = time.time()
import edificio as E
m = E.edificio(); mesh = m.to_mesh()
v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64); f = np.asarray(mesh.tri_verts).astype(np.int64)
print("estado", m.status(), "vértices", len(v), "triángulos", len(f), "bbox", v.min(0).round(1), v.max(0).round(1), "s", round(time.time() - t, 1))
os.chdir(os.path.dirname(__file__) or "."); np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelo_salut.npz"), v=v, f=f)
import json, ventanas as VT
P = dict(T=[float(x) for x in E.T], RF=float(E.RF), R_B=float(E.R_B), R_AL=float(E.R_AL), R_T=float(E.R_T), R_G=float(E.R_G), R_V=float(E.R_V), R_R=float(E.R_R), R_COL=float(E.R_COL), R_CU=float(E.R_CU),
         suelos=[float(x) for x in E.niveles_suelo()], Z_BI=float(E._v["Z_BI"]), Z_B1=float(E.Z_B1), Z_T1=float(E.Z_T1), Z_G1=float(E.Z_G1), Z_V1=float(E.Z_V1), Z_R1=float(E.Z_R1),
         Z_CU0=float(E.Z_CU0), Z_P1=float(E.Z_P1), FOR_C=float(E._v["FOR_C"]), FOR_R=float(E._v["FOR_R"]), FOR_P=float(E._v["FOR_P"]), W_P=float(E.W_P), L_L=float(E.L_L), Z_ALTO=float(E.Z_ALTO), H_PET=float(E._v["H_PET"]))
json.dump(dict(params=P, catalogo=VT.catalogo()), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelo_salut_cotas.json"), "w"))
print("T =", P["T"], "huecos", len(VT.catalogo()))
