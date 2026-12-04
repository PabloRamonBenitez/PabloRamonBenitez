"""MONTA LA CARPETA FINAL_1-300/ con todos los archivos que cuentan y su LEEME.txt.

Cada dato del LEEME (tamaño, volumen, triángulos, huella digital) se lee del propio archivo; las medidas contra cotas salen de MEDIDAS_1-300.md
(que escribe comprobar_medidas.py y que se vuelve a ejecutar aquí: si alguna medida se sale de 0,05 mm, no monta nada).
Los dos archivos «2partes» ya existen (disponer_placa.py); aquí se añaden las piezas sueltas a malla completa, la probeta y las imágenes.
Uso: python3 montar_final.py"""
import os, sys, shutil, hashlib, subprocess
import numpy as np, trimesh
import stl_limpio as SL

D = "FINAL_1-300"
MODELOS = (("DETALLE", "Salut_desmontable_1-300"), ("MOLDE", "Salut_desmontable_MICRO_1-300"))
os.makedirs(f"{D}/piezas_sueltas", exist_ok=True); os.makedirs(f"{D}/prueba_encaje", exist_ok=True); os.makedirs(f"{D}/imagenes", exist_ok=True)

# 0) las medidas contra el cuadro de cotas, sobre los dos archivos «2partes» que se entregan
r = subprocess.run([sys.executable, "comprobar_medidas.py"], capture_output=True, text=True)
if r.returncode != 0: sys.exit("comprobar_medidas.py: hay medidas fuera de tolerancia\n" + r.stdout[-1500:])

# 1) piezas sueltas a malla completa, apoyadas en la mesa (z = 0) con la esquina en el origen; la forma no cambia, solo la posición
sueltas = []
for tag, nom in MODELOS:
    for par, nombre in (("A", "A_base"), ("B", "B_tambor")):
        t = trimesh.load(f"{nom}_{nombre}.stl"); v0 = t.volume
        t.apply_translation(-t.bounds[0])
        out = f"{D}/piezas_sueltas/Salut_1-300_{tag}_{nombre}.stl"; t.export(out)
        c = SL.comprobar(out); assert c["estanco"] and c["no_manifold"] == 0 and c["abiertas"] == 0 and c["cuerpos"] == 1, (out, c)
        assert abs(trimesh.load(out).volume - v0) < 0.5, out
        sueltas.append((tag, par, out))

# 2) probeta y imágenes
shutil.copy("Prueba_encaje_1-300.stl", f"{D}/prueba_encaje/Prueba_encaje_1-300.stl")
for f in ("dos_modelos.png", "diferencias_detalle_molde.png"):
    if os.path.exists(f"{D}/{f}"): shutil.move(f"{D}/{f}", f"{D}/imagenes/{f}")


def fm(x, n=1): return f"{x:.{n}f}".replace(".", ",")
def sha(f): return hashlib.sha256(open(f, "rb").read()).hexdigest()


def ficha(f, que, uso):
    t = trimesh.load(f); b = t.bounds[1] - t.bounds[0]; c = SL.comprobar(f)
    assert c["estanco"] and c["no_manifold"] == 0 and c["abiertas"] == 0, (f, c)
    n = c["cuerpos"]
    return (f"{os.path.relpath(f, D)}\n"
            f"    Qué es:   {que}\n"
            f"    Para qué: {uso}\n"
            f"    Tamaño:   {fm(b[0])} × {fm(b[1])} × {fm(b[2])} mm (ancho × largo × alto) · volumen {fm(t.volume / 1000)} cm³\n"
            f"    Malla:    {c['caras']} triángulos · {fm(os.path.getsize(f) / 1e6, 2)} MB · {n} {'cuerpo' if n == 1 else 'cuerpos'} · cerrada, sin aristas abiertas ni dobles\n"
            f"    Huella:   {sha(f)[:16]} (SHA-256; sirve para comprobar que es este archivo)\n")


# 3) medidas contra cotas, de MEDIDAS_1-300.md
filas = []
for ln in open("MEDIDAS_1-300.md", encoding="utf-8"):
    c = [x.strip() for x in ln.strip().strip("|").split("|")]
    if len(c) == 6 and (c[5] == "bien" or c[5].startswith("MAL")):
        assert c[5] == "bien", ln
        filas.append(c)
ancho = max(len(f[0]) for f in filas)
co = lambda x: x.replace(".", ",")
tabla = "\n".join(f"    {f[0].ljust(ancho)}   debe {co(f[2]).rjust(6)}   detalle {co(f[3]).rjust(6)}   molde {co(f[4]).rjust(6)}" for f in filas)

L = []
L.append("""SALUT · HOTEL SALUT (KYIV, 1984) · MAQUETA A ESCALA 1:300 · ARCHIVOS FINALES
=============================================================================
Montada el 04/12. Todas las medidas están en milímetros de maqueta (1 m real = 3,333 mm).

QUÉ IMPRIMIR
  1. PRIMERO la probeta (prueba_encaje/): se imprime en minutos y dice si el encaje de las dos partes entra bien en tu impresora.
  2. Para hacer el molde de silicona y rellenarlo de microcemento: Salut_1-300_MOLDE_2partes.stl
     (sin barandillas, con petos y balcones reforzados para que se pueda desmoldar).
  3. Salut_1-300_DETALLE_2partes.stl es el modelo con todo el detalle, para ver o enseñar. Sus barandillas miden 0,2–0,3 mm:
     pueden no salir, o salir rotas, incluso en resina. Por eso existe el de molde.

LOS DOS MODELOS
  Los dos miden lo mismo y llevan las dos partes dentro, separadas 10 mm: la BASE (parte A: planta baja, alas, rampa y columna)
  y el TAMBOR (parte B: la torre redonda, de los pisos al remate). El tambor encaja en la base con una llave redonda
  (Ø 30,0 × 10 mm en la base, hueco de Ø 30,2 mm en el tambor: 0,1 mm de holgura por lado).
  Cada archivo ocupa 238 × 342 × 124 mm. La base mide 342 mm de largo: no cabe en una impresora de resina pequeña.

QUÉ CAMBIA EN EL MODELO DE MOLDE (y nada más)
  - Barandillas fuera (las de barrotes y las de chapa).
  - Petos y muros sueltos de menos de 1,5 mm: engordados a 1,5 mm hacia dentro; por fuera no cambian.
  - Poyetes de los balcones y borde del tambor: macizos por detrás (el hueco atrapaba la silicona). La ranura queda como surco.
  - Lamas sueltas de la escalera (0,27 mm): macizas.
  Las letras van pegadas al cilindro del remate en los dos. Ventanas, marcos, vigas y aletas son iguales.
  (La imagen imagenes/diferencias_detalle_molde.png lo enseña: detalle a la izquierda, molde a la derecha.)

LOS ARCHIVOS
""")
L.append("-- Raíz: los dos modelos, con las dos partes dentro --\n")
L.append(ficha(f"{D}/Salut_1-300_MOLDE_2partes.stl", "Modelo para molde de microcemento: base y tambor.", "Imprimir el máster del molde. Malla ligera (tolerancia 0,013 mm respecto a la completa, mismo volumen): vale para imprimir y para enviar a proveedores."))
L.append(ficha(f"{D}/Salut_1-300_DETALLE_2partes.stl", "Modelo con todo el detalle: base y tambor.", "Ver y enseñar; imprimir solo si quieres todo el detalle y aceptas que barandillas y lamas pueden fallar. Malla ligera, igual que el de molde."))
L.append("\n-- piezas_sueltas/: lo mismo, una pieza por archivo y a malla completa (sin simplificar) --\n"
         "Cada pieza va apoyada en la mesa (z = 0) con la esquina en el origen. La B va con su cara de corte (la del hueco del encaje) abajo;\n"
         "cómo orientarla al imprimir lo decide quien imprime. Úsalas si el servicio de impresión pide una pieza por archivo.\n")
for tag, par, out in sueltas:
    q = "BASE (parte A), con la llave del encaje." if par == "A" else "TAMBOR (parte B), con el hueco del encaje."
    L.append(ficha(out, f"{q} Versión {'con todo el detalle' if tag == 'DETALLE' else 'para molde'}.", "Imprimir esta pieza sola."))
L.append("\n-- prueba_encaje/ --\n")
L.append(ficha(f"{D}/prueba_encaje/Prueba_encaje_1-300.stl", "Probeta: una llave igual que la del modelo (Ø 30,0 × 10 mm) y cuatro bloques con el hueco a cuatro holguras por lado: 0,05 · 0,10 · 0,15 · 0,20 mm (1 a 4 muescas en el borde).",
               "Imprimir antes que nada: la holgura que entre bien, con la mano y sin forzar, se anota y se regeneran las dos partes con ella (hoy 0,10). Con FDM haría falta 0,2–0,3."))
L.append("\n-- imagenes/ --\n"
         "dos_modelos.png: los dos modelos con sus medidas.\n"
         "diferencias_detalle_molde.png: qué cambia del detalle (izquierda) al molde (derecha).\n")
L.append(f"""
MEDIDAS COMPROBADAS (cortando los dos archivos «2partes» y comparando con las cotas × 1000/300; tolerancia 0,05 mm; todas dentro)
{tabla}
  «Debe» son los mm que da la cota real a esta escala. Los cilindros son polígonos de muchos lados: entre dos vértices el radio baja unas centésimas.

LO QUE NO ESTÁ PROBADO
  - No se ha hecho ninguna colada de microcemento: el límite de 1,5 mm es una regla práctica. En el molde quedan aletas y vigas de 1,3 mm de grueso
    y marcos de 0,1–0,5 mm de relieve, siempre pegados al cuerpo. Si algo se desportilla en la primera colada, se engorda y se regenera.
  - La holgura de 0,1 mm del encaje no está probada en ninguna impresora (para eso es la probeta).
""")
open(f"{D}/LEEME.txt", "w", encoding="utf-8").write("\n".join(L))
if os.path.exists(f"{D}/LEEME.md"): os.remove(f"{D}/LEEME.md")
print(open(f"{D}/LEEME.txt", encoding="utf-8").read())
