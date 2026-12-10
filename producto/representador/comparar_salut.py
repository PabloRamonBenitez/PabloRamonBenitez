"""Paso 5: el representador frente al modelo verificado del Salut (IoU 3D por vóxeles de 1 m, como la línea base del 0,355).
Mide: solo la base (debe repetir la línea base), base + torre del expediente, y la sensibilidad al único supuesto que mueve la torre
(número de plantas del barril). Escribe examen/salut/representador.md y representador.json.
Uso (desde producto/): python -m representador.comparar_salut  (necesita volumen/modelo_salut.npz: python volumen/modelo_salut.py)"""
import copy, json, os, sys, tempfile
import numpy as np, trimesh
AQUI = os.path.dirname(os.path.abspath(__file__)); PROD = os.path.join(AQUI, "..")
sys.path.insert(0, PROD)
from representador.construir import construir, a_trimesh
from volumen.volumen import iou3d

SALUT = os.path.join(PROD, "examen", "salut")
LINEA_BASE = 0.355          # volumen/volumen_controles.json: planta perfecta del modelo, solo base a 7,3 m


def verificado():
    D = np.load(os.path.join(PROD, "volumen", "modelo_salut.npz")); return trimesh.Trimesh(D["v"], D["f"], process=False)


def variante(cambio):
    """Copia el expediente a una carpeta temporal y modifica su representacion.json con cambio(rep)."""
    import shutil
    d = tempfile.mkdtemp(prefix="rep_"); [shutil.copy(os.path.join(SALUT, f), d) for f in os.listdir(SALUT) if f.endswith(".json")]
    p = os.path.join(d, "representacion.json"); rep = json.load(open(p, encoding="utf-8")); cambio(rep)
    json.dump(rep, open(p, "w", encoding="utf-8"), ensure_ascii=False); return d


def medir(carpeta, B):
    m, piezas, cx = construir(carpeta); A = a_trimesh(m); i, va, vb = iou3d(A, B)
    piezas = [{k: v for k, v in p.items() if k != "malla"} for p in piezas]
    return dict(iou=round(i, 3), vol=round(va), vol_ver=round(vb), piezas=piezas, origen=cx.origen), A


def ejecutar():
    B = verificado(); res = {}
    res["solo base"], _ = medir(variante(lambda r: r.__setitem__("piezas", r["piezas"][:1])), B)
    res["base + torre (expediente)"], A = medir(SALUT, B)
    for n in (5, 7):
        res[f"base + torre con {n} plantas en el barril"], _ = medir(variante(lambda r, n=n: r["parametros"]["N_P"].__setitem__("valor", n)), B)
    # solo la torre: vóxeles por encima del cuello (z > 9,2), donde la base ya no cuenta
    lo = np.minimum(A.bounds[0], B.bounds[0]); hi = np.maximum(A.bounds[1], B.bounds[1])
    g = np.stack(np.meshgrid(*[np.arange(lo[i] + 0.5, hi[i], 1.0) for i in range(3)], indexing="ij"), -1).reshape(-1, 3); g = g[g[:, 2] > 9.2]
    ia, ib = A.contains(g), B.contains(g); torre = round(float((ia & ib).sum() / (ia | ib).sum()), 3)
    return res, torre, A


def escribir(res, torre, ruta_md, ruta_json):
    pr = res["base + torre (expediente)"]; o = pr["origen"]
    cuenta = {t: sum(1 for k, (tt, _) in o.items() if tt == t and "." in k) for t in ("cota", "derivado", "supuesto")}
    md = ["# Representador: el Salut desde su expediente (paso 5)", "", "Generado por `producto/representador/comparar_salut.py`. No se edita a mano.", "",
          "El volumen sale de `examen/salut/representacion.json`: piezas genéricas (prisma, cilindro) cuyas medidas son referencias al expediente "
          "(cotas, cuentas con cotas y lecturas en bruto de fotos, o supuestos declarados). Ningún número del modelo hecho a mano (`maqueta_salut/`) "
          "entra en la torre. La base es la misma que la de la línea base (planta del modelo verificado a 1 m): este paso mide la torre.", "",
          f"**Resultado: IoU 3D {pr['iou']:.3f} frente al modelo verificado** (línea base del bloque extruido: {LINEA_BASE}). "
          f"Volumen {pr['vol']:,} m³ frente a {pr['vol_ver']:,} m³.".replace(",", "."), "",
          f"Solo la torre (vóxeles por encima de 9,20 m): IoU {torre:.3f}.", "",
          "| Variante | IoU 3D | Volumen (m³) |", "|---|---|---|"]
    for k, r in res.items(): md.append(f"| {k} | {r['iou']:.3f} | {r['vol']:,} |".replace(",", "."))
    md += ["", f"Medidas de las piezas: {cuenta['cota']} salen directamente de cotas, {cuenta['derivado']} derivadas, {cuenta['supuesto']} dependen de un supuesto.",
           "", "| Pieza | z0 → z1 (m) | Radio (m) |", "|---|---|---|"]
    for p in pr["piezas"]:
        md.append(f"| {p['id']} | {p['z0']:.2f} → {p['z1']:.2f} | {p.get('r', 0):.2f} |" if "r" in p else f"| {p['id']} | {p['z0']:.2f} → {p['z1']:.2f} | prisma, {p['vertices']} vértices |")
    md += ["", "| Parámetro | Procedencia | De dónde |", "|---|---|---|"]
    for k, (t, f) in o.items():
        if "." not in k: md.append(f"| {k} | {t} | {f} |")
    md += ["", "Lo que no está representado (sigue sin entrar en el volumen): " + "; ".join(json.load(open(os.path.join(SALUT, "representacion.json"), encoding="utf-8"))["no_representado"]) + "."]
    open(ruta_md, "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({k: {kk: vv for kk, vv in r.items() if kk != "origen"} for k, r in res.items()}, open(ruta_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    res, torre, A = ejecutar()
    escribir(res, torre, os.path.join(SALUT, "representador.md"), os.path.join(SALUT, "representador.json"))
    for k, r in res.items(): print(f"{k:45s} IoU {r['iou']:.3f}  vol {r['vol']}  (verificado {r['vol_ver']})")
    print("solo la torre (z > 9,2):", torre)
    if len(sys.argv) > 1: A.export(sys.argv[1])
