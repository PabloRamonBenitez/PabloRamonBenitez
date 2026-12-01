"""Prepara los datos de la pantalla a partir de un expediente: datos.json (zonas, matriz con su estado de HOY, medidas, cámaras), modelo.stl y
las fotos que existan. Las fotos son de terceros: se copian a una carpeta FUERA del repositorio, nunca al repositorio.
Uso (desde producto/): python -m pantalla.empaquetar casos/salut DIR_FOTOS DIR_SALIDA [MODELO.stl]
  DIR_FOTOS: carpeta con fotos llamadas <id de evidencia>.<ext> (ALAMY.png se asocia a «Alamy»). DIR_SALIDA: carpeta fuera del repositorio."""
import json, os, shutil, sys
from expediente.formato import cargar, validar
from expediente.matriz import cambios, estado_vivo, resumen

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
EXT = (".webp", ".png", ".jpg", ".jpeg")
ALIAS = {"ALAMY": "Alamy"}


def faltan(ex):
    """Qué fotos hacen falta y por qué, sacado del expediente: medidas con menos de dos referencias independientes y zonas que no salen
    en ninguna foto. Cada entrada dice la parte del edificio, el motivo y cómo hacer la foto para que sirva."""
    from expediente.verificador import revisar, independientes
    tipo = {e["id"]: e["tipo"] for e in ex.evidencias}; out = []
    filas, _ = revisar(ex)
    for f in filas:
        c = f["cota"]; ls = [l for l in ex.lecturas if l["cota"] == c["id"] and l.get("base") != "interna"]
        n = independientes(ls) if ls else 0
        if n >= 2: continue
        de = sorted({tipo.get(e, "?") for l in ls for e in l["evidencias"]})
        if not ls: como = "Cualquier foto donde se vea entera, con un objeto de tamaño conocido al lado (persona, coche, puerta corriente, escalón)."
        elif de == ["satelite"]: como = "Una vista desde arriba distinta (otra ortofoto, una foto aérea o de dron) o una foto de frente donde se vea entera con un objeto de escala."
        else: como = "Otra foto, desde otro punto de vista que las que ya hay, con un objeto de tamaño conocido junto a esa parte (persona, coche, puerta corriente)."
        out.append(dict(id=c["id"], parte=c.get("parte", ""), que=c["nombre"],
                        porque=("Ninguna foto ni documento la da: hoy es un supuesto." if not ls else
                                f"Solo hay {n} referencia ({', '.join(sorted({l.get('etiqueta') or '' for l in ls}))[:160]}); hacen falta dos independientes."),
                        como=como))
    for z in (ex.zonas or {}).get("zonas", []):
        if not any(ce["zona"] == z["id"] and ce["estado"] != "–" for ce in ex.matriz.get("celdas", [])):
            out.append(dict(id=z["id"], parte=z.get("grupo", ""), que=z["nombre"], porque="Esta zona no sale en ninguna de las fotos de la matriz.",
                            como="Una foto donde se vea esta zona, aunque sea de lejos; mejor con un objeto de escala cerca."))
    return out


def datos(ex, fotos):
    """Estructura que lee la pantalla. El estado vivo se calcula aquí, con la misma lógica que expediente/matriz.py (una sola fuente).
    Sin matriz (edificio recién empezado), las «zonas» son las partes de las medidas y cada foto del expediente es una columna sin contrastar."""
    from expediente.escala import OBJETOS
    nom = {c["id"]: c["nombre"] for c in ex.cotas}; celdas = []
    if ex.matriz:
        for ce in ex.matriz["celdas"]:
            if ce["estado"] == "–": continue                                   # las celdas «no se ve» no se envían: ocupan y no dicen nada
            celdas.append(dict(zona=ce["zona"], columna=ce["columna"], guardado=ce["estado"], vivo=estado_vivo(ex, ce), nota=ce.get("nota", ""),
                               cambios=[dict(cota=c, nombre=nom[c], antes=a, ahora=b) for c, a, b in cambios(ex, ce)]))
        zonas, columnas, juntas, conflictos, fb, res = ex.zonas["zonas"], ex.zonas["columnas"], ex.zonas["juntas"], ex.matriz["conflictos"], ex.matriz["fecha_base"], resumen(ex)
    else:
        partes = list(dict.fromkeys(c.get("parte", "Edificio") for c in ex.cotas))
        zonas = [dict(id=f"P{i+1}", grupo="Partes", nombre=p, cotas=[c["id"] for c in ex.cotas if c.get("parte") == p]) for i, p in enumerate(partes)]
        fotos_ev = [e for e in ex.evidencias if e["tipo"] in ("foto", "satelite")]
        columnas = [dict(id=e["id"], evidencias=[e["id"]], para_que=(e.get("fuente") or "")[:140]) for e in fotos_ev]
        for z in zonas:
            evs = {ev for l in ex.lecturas if l["cota"] in z["cotas"] for ev in l["evidencias"]}
            celdas += [dict(zona=z["id"], columna=e["id"], guardado="·", vivo="·", nota="", cambios=[]) for e in fotos_ev if e["id"] in evs]
        juntas, conflictos, fb = [], [], None; res = {"OK": 0, "≈": 0, "?": 0, "NO": 0}
    return dict(edificio=ex.edificio, fecha_base=fb, resumen=res, sin_matriz=not ex.matriz,
                cotas=[{k: c[k] for k in ("id", "n", "parte", "nombre", "valor", "unidad", "tolerancia")} for c in ex.cotas],
                zonas=zonas, columnas=columnas, juntas=juntas, conflictos=conflictos, celdas=celdas, camaras=ex.camaras, fotos=fotos,
                origen_vinculos=(ex.zonas or {}).get("origen_vinculos", ""), faltan=faltan(ex),
                objetos_escala=[dict(id=k, medida=v[0], margen=v[1], que=v[2], nota=v[3]) for k, v in OBJETOS.items()])


def modelo_stl(destino, stl=None):
    """STL en metros: el indicado, o el modelo verificado del Salut (volumen/modelo_salut.npz, se genera con python volumen/modelo_salut.py)."""
    import numpy as np, trimesh
    if stl:
        m = trimesh.load(stl); m.export(destino); return len(m.faces)
    npz = os.path.join(RAIZ, "producto", "volumen", "modelo_salut.npz")
    if not os.path.exists(npz): raise SystemExit("Falta volumen/modelo_salut.npz: ejecuta  python volumen/modelo_salut.py")
    d = np.load(npz); m = trimesh.Trimesh(d["v"], d["f"], process=False); m.export(destino)
    return len(m.faces)


def estado_piezas(carpeta_caso, ex, fotos, dir_fotos, salida):
    """Dibujo del modelo pintado por estado (estado.png) y una explicación por pieza en lenguaje normal (representador/estado.py)."""
    if not os.path.exists(os.path.join(carpeta_caso, "representacion.json")): return []
    from representador.estado import evaluar, dibujar
    pz, _ = evaluar(carpeta_caso); orto = None
    o = next((e for e in ex.evidencias if e["tipo"] == "satelite" and isinstance(e.get("en_bruto"), dict) and e["en_bruto"].get("origen_modelo_px")), None)
    if o and o["id"] in fotos:
        b = o["en_bruto"]; orto = (os.path.join(salida, fotos[o["id"]]), b["m_px"], *b["origen_modelo_px"])
    dibujar(pz, os.path.join(salida, "estado.png"), orto)
    return [dict(id=p["id"], nombre=p["nombre"], estado=p["estado"], dice=p["dice"], frases=p["frases"], fotos=[f for f in p["fotos"] if f in fotos]) for p in pz]


def empaquetar(carpeta_caso, dir_fotos, salida, stl=None):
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
    n = modelo_stl(os.path.join(salida, "modelo.stl"), stl)
    d = json.load(open(os.path.join(salida, "datos.json"), encoding="utf-8")); d["piezas"] = estado_piezas(carpeta_caso, ex, fotos, dir_fotos, salida)
    json.dump(d, open(os.path.join(salida, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    import base64     # donde no se sirven STL (artefactos de Claude) el modelo viaja como texto
    open(os.path.join(salida, "modelo_stl_base64.txt"), "w").write(base64.b64encode(open(os.path.join(salida, "modelo.stl"), "rb").read()).decode())
    shutil.copy(os.path.join(AQUI, "index.html"), os.path.join(salida, "index.html"))
    return dict(fotos=len(fotos), triangulos=n, faltan=len(datos(ex, fotos)["faltan"]))


if __name__ == "__main__":
    r = empaquetar(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None); print(r)
