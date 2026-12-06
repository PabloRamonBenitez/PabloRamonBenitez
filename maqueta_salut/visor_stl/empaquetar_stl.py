"""Empaqueta uno o varios STL en un .json que abre visor_stl.html (cada STL, en base64; el visor los lee con fetch).

Uso:  python3 empaquetar_stl.py salida.json "Nombre que sale en el visor" parte1.stl [parte2.stl]
  · una pieza  → {"nombre", "stl"}            (el visor la enseña en gris azulado)
  · dos partes → {"nombre", "partes": [...]}  (A gris azulado, B arena; aparece el deslizador «Separar las partes»)
Las dos partes deben estar en su sitio de montaje (la B encima de la A), no en la plataforma de impresión: son las «_ENVIO.stl» de
salut_desmontable.py (no las «2partes»).

El visor busca dos nombres de archivo junto a la página: salut_desmontable.json (opción «desmontable») y salut_completo.json (opción «completo»).
Ejemplo (desde maqueta_salut/):
  python3 visor_stl/empaquetar_stl.py visor_stl/salut_desmontable.json "Salut desmontable 1:300 · molde" \
      Salut_desmontable_MICRO_1-300_A_base_ENVIO.stl Salut_desmontable_MICRO_1-300_B_tambor_ENVIO.stl
  python3 visor_stl/empaquetar_stl.py visor_stl/salut_completo.json "Salut completo 1:300" Salut_completo_ENVIO.stl"""
import sys, json, base64, os

if len(sys.argv) < 4 or len(sys.argv) > 5:
    sys.exit(__doc__)
salida, nombre, *stls = sys.argv[1:]
b = lambda f: base64.b64encode(open(f, "rb").read()).decode("ascii")
if len(stls) == 1:
    datos = {"nombre": nombre, "stl": b(stls[0])}
else:
    datos = {"nombre": nombre, "partes": [{"nombre": n, "stl": b(f)} for n, f in zip(("A base", "B tambor"), stls)]}
json.dump(datos, open(salida, "w"), ensure_ascii=False)
print(f"{salida}: {os.path.getsize(salida) / 1e6:.2f} MB · {len(stls)} {'pieza' if len(stls) == 1 else 'partes'} · {nombre}")
