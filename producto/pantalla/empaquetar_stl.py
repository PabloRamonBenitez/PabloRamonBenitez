"""Empaqueta modelos para pantalla/visor_stl.html: el visor STL del proyecto del primer edificio, incorporado al producto tal cual (mismo
aspecto, mismo corte y mismo medir). Lo único que cambia respecto al original es que la lista de modelos, sus partes y su unidad vienen de
los datos, para que sirva con cualquier edificio.

Cada modelo es un .json con sus STL en base64 (el formato del visor original, con dos campos más):
  · una pieza      → {"nombre", "unidad", "nota", "stl"}
  · varias partes  → {"nombre", "unidad", "nota", "partes": [{"nombre", "stl"}]}   (con dos partes aparece «Separar las partes»)
`unidad` es "mm" (maquetas) o "m" (edificios); un .json sin unidad se lee en milímetros, como en el visor original.
`volumen` (opcional, en la unidad del modelo al cubo): el volumen del conjunto cuando las partes se solapan; si falta, el visor suma las partes.
`modelos.json` es la lista del desplegable: [{"clave", "nombre", "archivo", "unidad", "nota"}].

Uso (desde producto/):
  python -m pantalla.empaquetar_stl SALIDA [--tres-vistas casos/<edificio>]... [--tablero casos/<edificio>]... [--stl CLAVE "Nombre" mm|m "Nota" a.stl [b.stl …] [--partes "A base,B tambor"]]...
    --tres-vistas  el volumen sacado de planta, alzado frontal y alzado lateral (proceso/tres_vistas.py), pieza a pieza, en metros
    --tablero  el volumen que sale del tablero de ese edificio, pieza a pieza (proceso/modelo3d.py), en metros
    --stl      uno o varios STL ya hechos (las partes, en su sitio de montaje)
--tres-vistas solo empaqueta un volumen con la puerta en verde para él (puerta.json con su huella; python -m proceso.puerta).
Copia también visor_stl.html a SALIDA. Para verlo: python3 -m http.server --directory SALIDA y abrir visor_stl.html dentro de una página."""
import base64, json, os, shutil, sys

AQUI = os.path.dirname(os.path.abspath(__file__))


def _b64(datos): return base64.b64encode(datos).decode("ascii")


def modelo_de_stl(nombre, stls, unidad="mm", nota="", partes=None):
    """El formato del visor original: una pieza o varias partes. partes: nombres de las partes (si no, el nombre de cada archivo)."""
    if unidad not in ("mm", "m"): raise ValueError("la unidad tiene que ser mm o m")
    lee = lambda f: _b64(open(f, "rb").read())
    if len(stls) == 1: return dict(nombre=nombre, unidad=unidad, nota=nota, stl=lee(stls[0]))
    nombres = list(partes or []) + [os.path.splitext(os.path.basename(f))[0] for f in stls[len(partes or []):]]
    return dict(nombre=nombre, unidad=unidad, nota=nota, partes=[dict(nombre=n, stl=lee(f)) for n, f in zip(nombres, stls)])


def modelo_de_tablero(carpeta):
    """El volumen que sale del tablero de un edificio: una parte por pieza, en metros, con una nota que dice cuánto está confirmado."""
    import numpy as np, trimesh
    from legado.proceso_antiguo.tablero import resolver
    from legado.proceso_antiguo.modelo3d import piezas
    from legado.proceso_antiguo.que_le_queda import que_le_queda
    T = json.load(open(os.path.join(carpeta, "tablero.json"), encoding="utf-8")); M = piezas(T, resolver(T).informe(), carpeta); Q = que_le_queda(carpeta)
    partes = []
    for p in M["piezas"]:
        m = trimesh.Trimesh(np.reshape(p["malla"]["v"], (-1, 3)), np.reshape(p["malla"]["f"], (-1, 3)), process=False)
        partes.append(dict(nombre=p["nombre"], stl=_b64(m.export(file_type="stl"))))
    if not partes: raise ValueError(f"{carpeta}: el tablero no puede dibujar todavía ninguna pieza")
    fuera = [p["nombre"] for p in M["fuera"]]
    nota = "Sale solo del tablero, con piezas simples. " + Q["frase"] + (" Sin dibujar: " + ", ".join(fuera) + "." if fuera else "")
    return dict(nombre=f"{Q['edificio']} · volumen del tablero", unidad="m", nota=nota, partes=partes)


def modelo_de_tres_vistas(carpeta):
    """El volumen sacado de las tres vistas de un edificio (casos/<edificio>/tres_vistas.json): una parte por pieza, en metros.
    Solo con la puerta en verde para ese mismo volumen (E1): si no se ha pasado, está en rojo o se pasó con otro tres_vistas.json, se niega."""
    from proceso import tres_vistas as tv
    from proceso.puerta import en_verde
    ok, por_que = en_verde(carpeta)
    if not ok: raise PermissionError(f"{carpeta}: no se publica sin la puerta en verde para este volumen; {por_que}")
    doc = json.load(open(os.path.join(carpeta, "tres_vistas.json"), encoding="utf-8")); S = tv.construir(doc); M = tv.medidas(doc, S); t = M["total"]
    ed = json.load(open(os.path.join(carpeta, "edificio.json"), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, "edificio.json")) else {}
    partes = [dict(nombre=p.get("nombre", p["id"]), stl=_b64(tv.malla(S["piezas"][p["id"]]).export(file_type="stl"))) for p in doc["piezas"] if p["id"] in S["piezas"]]       # los huecos ya están quitados
    es = lambda x: f"{x:.1f}".replace(".", ",")
    nota = f"Sale de tres vistas: planta de cubiertas, alzado frontal y alzado lateral. Mide {es(t['ancho'])} m de ancho, {es(t['fondo'])} de fondo y {es(t['alto'])} de alto." + (" " + doc["nota"] if doc.get("nota") else "")
    return dict(nombre=" · ".join(x for x in (ed.get("nombre"), doc.get("nombre"), "de tres vistas") if x), unidad="m", nota=nota, partes=partes,
                volumen=round(float(S["total"].volume()), 2))      # las piezas se solapan: el visor enseña el volumen del conjunto, no la suma


def escribir(salida, modelos):
    """modelos: [(clave, modelo)]. Escribe <clave>.json, modelos.json y copia el visor. Devuelve la lista del desplegable."""
    os.makedirs(salida, exist_ok=True); lista = []
    for clave, m in modelos:
        json.dump(m, open(os.path.join(salida, clave + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        n = len(m["partes"]) if "partes" in m else 1
        lista.append(dict(clave=clave, nombre=m["nombre"] + (f" · {n} partes" if n > 1 else ""), archivo=clave + ".json", unidad=m.get("unidad", "mm"), nota=m.get("nota", "")))
    json.dump(lista, open(os.path.join(salida, "modelos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.copy(os.path.join(AQUI, "visor_stl.html"), os.path.join(salida, "visor_stl.html"))
    return lista


def _argumentos(args):
    """[--tres-vistas carpeta], [--tablero carpeta] y [--stl clave nombre unidad nota archivos… [--partes a,b]], en el orden en que se dan."""
    modelos, i = [], 0
    while i < len(args):
        if args[i] == "--tres-vistas":
            carpeta = args[i + 1]; modelos.append((os.path.basename(os.path.normpath(carpeta)) + "_tres_vistas", modelo_de_tres_vistas(carpeta))); i += 2
        elif args[i] == "--tablero":
            carpeta = args[i + 1]; modelos.append((os.path.basename(os.path.normpath(carpeta)), modelo_de_tablero(carpeta))); i += 2
        elif args[i] == "--stl":
            clave, nombre, unidad, nota = args[i + 1:i + 5]; j = i + 5; stls = []
            while j < len(args) and not args[j].startswith("--"): stls.append(args[j]); j += 1
            partes = None
            if j < len(args) and args[j] == "--partes": partes = [x.strip() for x in args[j + 1].split(",")]; j += 2
            if not stls: raise SystemExit(f"--stl {clave}: falta al menos un archivo .stl")
            modelos.append((clave, modelo_de_stl(nombre, stls, unidad, nota, partes))); i = j
        else: raise SystemExit(f"no entiendo «{args[i]}»\n\n{__doc__}")
    return modelos


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(AQUI, ".."))
    if len(sys.argv) < 4: sys.exit(__doc__)
    salida = sys.argv[1]
    for m in escribir(salida, _argumentos(sys.argv[2:])):
        print(f"{m['archivo']}: {os.path.getsize(os.path.join(salida, m['archivo'])) / 1e6:.2f} MB · {m['unidad']} · {m['nombre']}")
