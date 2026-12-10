"""Empaqueta uno o dos STL en un .json que abre visor_stl.html (cada STL, en base64; el visor los lee con fetch).

Uso:  python3 empaquetar_stl.py salida.json "Nombre que sale en el visor" pieza.stl [pieza_B.stl] [--piezas=Base,Tambor]
  · un STL       → {"nombre", "stl"}: si trae varias piezas sueltas (como los «2partes» de FINAL_1-300), el visor las separa,
                   les da un color a cada una (A gris azulado, B arena…) y enseña la medida de cada una. Sin deslizador.
  · dos STL      → {"nombre", "partes"}: las dos partes en su sitio de montaje (las «_ENVIO.stl» de salut_desmontable.py);
                   aparece el deslizador «Separar las partes».
  · --piezas=…   → nombres de las piezas por orden (el visor pone primero la más grande: la base).

El visor busca estos tres archivos junto a la página (desde maqueta_salut/):
  python3 visor_stl/empaquetar_stl.py salut_molde_2piezas.json "Bajo detalle (molde) · 2 piezas separadas · 1:300" \\
      FINAL_1-300/Salut_1-300_MOLDE_2partes.stl --piezas=Base,Tambor
  python3 visor_stl/empaquetar_stl.py salut_detalle_2piezas.json "Alto detalle · 2 piezas separadas · 1:300" \\
      FINAL_1-300/Salut_1-300_DETALLE_2partes.stl --piezas=Base,Tambor
  python3 visor_stl/empaquetar_stl.py salut_molde_montado.json "Bajo detalle (molde) · montado · 1:300" \\
      Salut_desmontable_MICRO_1-300_A_base_ENVIO.stl Salut_desmontable_MICRO_1-300_B_tambor_ENVIO.stl --piezas=Base,Tambor"""
import sys, json, base64, os

piezas = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--piezas=")), None)
args = [a for a in sys.argv[1:] if not a.startswith("--piezas=")]
if len(args) < 3 or len(args) > 4:
    sys.exit(__doc__)
salida, nombre, *stls = args
b = lambda f: base64.b64encode(open(f, "rb").read()).decode("ascii")
if len(stls) == 1:
    datos = {"nombre": nombre, "stl": b(stls[0])}
else:
    datos = {"nombre": nombre, "partes": [{"nombre": n, "stl": b(f)} for n, f in zip(("A base", "B tambor"), stls)]}
if piezas:
    datos["piezas"] = piezas
json.dump(datos, open(salida, "w"), ensure_ascii=False)
print(f"{salida}: {os.path.getsize(salida) / 1e6:.2f} MB · {len(stls)} STL · {nombre}")
