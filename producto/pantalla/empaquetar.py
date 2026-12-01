"""Prepara los datos de la pantalla a partir de un expediente: datos.json (zonas, matriz con su estado de HOY, medidas, cámaras), modelo.stl y
las fotos que existan. Las fotos son de terceros: se copian a una carpeta FUERA del repositorio, nunca al repositorio.
Uso (desde producto/): python -m pantalla.empaquetar casos/salut DIR_FOTOS DIR_SALIDA
  DIR_FOTOS: carpeta con fotos llamadas <id de evidencia>.<ext> (ALAMY.png se asocia a «Alamy»). DIR_SALIDA: carpeta fuera del repositorio."""
import json, os, shutil, sys
from expediente.formato import cargar, validar
from expediente.matriz import cambios, estado_vivo, resumen

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
EXT = (".webp", ".png", ".jpg", ".jpeg")
ALIAS = {"ALAMY": "Alamy"}


def datos(ex, fotos):
    """Estructura que lee la pantalla. El estado vivo se calcula aquí, con la misma lógica que expediente/matriz.py (una sola fuente)."""
    nom = {c["id"]: c["nombre"] for c in ex.cotas}
    celdas = []
    for ce in ex.matriz["celdas"]:
        if ce["estado"] == "–": continue                                   # las celdas «no se ve» no se envían: ocupan y no dicen nada
        celdas.append(dict(zona=ce["zona"], columna=ce["columna"], guardado=ce["estado"], vivo=estado_vivo(ex, ce), nota=ce.get("nota", ""),
                           cambios=[dict(cota=c, nombre=nom[c], antes=a, ahora=b) for c, a, b in cambios(ex, ce)]))
    return dict(edificio=ex.edificio, fecha_base=ex.matriz["fecha_base"], resumen=resumen(ex),
                cotas=[{k: c[k] for k in ("id", "n", "parte", "nombre", "valor", "unidad", "tolerancia")} for c in ex.cotas],
                zonas=ex.zonas["zonas"], columnas=ex.zonas["columnas"], juntas=ex.zonas["juntas"], conflictos=ex.matriz["conflictos"],
                celdas=celdas, camaras=ex.camaras, fotos=fotos, origen_vinculos=ex.zonas.get("origen_vinculos", ""))


def modelo_stl(destino):
    """STL en metros del modelo verificado (volumen/modelo_salut.npz). Se genera con python volumen/modelo_salut.py."""
    import numpy as np, trimesh
    npz = os.path.join(RAIZ, "producto", "volumen", "modelo_salut.npz")
    if not os.path.exists(npz): raise SystemExit("Falta volumen/modelo_salut.npz: ejecuta  python volumen/modelo_salut.py")
    d = np.load(npz); m = trimesh.Trimesh(d["v"], d["f"], process=False); m.export(destino)
    return len(m.faces)


def empaquetar(carpeta_caso, dir_fotos, salida):
    if os.path.abspath(salida).startswith(RAIZ + os.sep):
        raise SystemExit("La salida lleva fotos de terceros: tiene que estar FUERA del repositorio.")
    ex = cargar(carpeta_caso); err = validar(ex)
    if err: raise SystemExit("Expediente no válido:\n" + "\n".join(err))
    ids = {e["id"] for e in ex.evidencias}
    os.makedirs(os.path.join(salida, "fotos"), exist_ok=True); fotos = {}
    for f in sorted(os.listdir(dir_fotos)):
        base, ext = os.path.splitext(f)
        if ext.lower() not in EXT: continue
        ev = ALIAS.get(base, base)
        if ev not in ids: continue
        shutil.copy(os.path.join(dir_fotos, f), os.path.join(salida, "fotos", f)); fotos[ev] = f"fotos/{f}"
    json.dump(datos(ex, fotos), open(os.path.join(salida, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    n = modelo_stl(os.path.join(salida, "modelo.stl"))
    import base64     # donde no se sirven STL (artefactos de Claude) el modelo viaja como texto
    open(os.path.join(salida, "modelo_stl_base64.txt"), "w").write(base64.b64encode(open(os.path.join(salida, "modelo.stl"), "rb").read()).decode())
    shutil.copy(os.path.join(AQUI, "index.html"), os.path.join(salida, "index.html"))
    return dict(fotos=len(fotos), triangulos=n, resumen=resumen(ex))


if __name__ == "__main__":
    r = empaquetar(sys.argv[1], sys.argv[2], sys.argv[3]); print(r)
