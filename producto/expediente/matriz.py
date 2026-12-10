"""Matriz viva zonas × fotos. Cada celda guarda con qué valores de las medidas de su zona se contrastó (`con`).
Si alguna de esas medidas cambia, la celda pasa sola a «?» hasta que se vuelva a contrastar. Nadie la invalida a mano.

Estados de celda: OK = contrastada (medida o superposición) · ≈ = coincide en forma, medida aproximada · NO = conflicto abierto ·
? = se ve en la foto pero no está contrastada con el modelo actual · – = la zona no se ve en esa foto.
Uso (desde producto/): python -m expediente.matriz casos/<edificio>   → escribe casos/<edificio>/matriz.md"""
import collections, os, sys
from .formato import cargar, guardar, validar

EPS = 1e-9
ORDEN = ["OK", "≈", "NO", "?", "–"]


def _zona(ex, zid):
    return next(z for z in ex.zonas["zonas"] if z["id"] == zid)


def cambios(ex, celda):
    """Medidas de la zona que han cambiado desde que se contrastó la celda: lista de (cota, valor_entonces, valor_ahora)."""
    if celda["estado"] == "–":
        return []
    valores = {c["id"]: c["valor"] for c in ex.cotas}; con = celda.get("con") or {}
    out = []
    for cid in _zona(ex, celda["zona"]).get("cotas", []):
        antes = con.get(cid)
        if antes is None or abs(antes - valores[cid]) > EPS:
            out.append((cid, antes, valores[cid]))
    return out


def estado_vivo(ex, celda):
    """Estado de la celda con el modelo de ahora: el guardado, o «?» si alguna medida de su zona ha cambiado."""
    return "?" if cambios(ex, celda) else celda["estado"]


def resumen(ex):
    """Recuento de celdas por estado vivo."""
    c = collections.Counter(estado_vivo(ex, ce) for ce in ex.matriz["celdas"])
    return {k: c.get(k, 0) for k in ORDEN}


def caducadas(ex):
    """Celdas que estaban contrastadas y ya no lo están: lista de (zona, columna, estado_guardado, cambios)."""
    out = []
    for ce in ex.matriz["celdas"]:
        ch = cambios(ex, ce)
        if ch: out.append((ce["zona"], ce["columna"], ce["estado"], ch))
    return out


def contrastar(ex, zona, columna, estado, nota=None):
    """Registra que la celda se ha contrastado ahora, con los valores actuales de las medidas de su zona."""
    ce = next(c for c in ex.matriz["celdas"] if c["zona"] == zona and c["columna"] == columna)
    ce["estado"] = estado
    if nota is not None: ce["nota"] = nota
    ce["con"] = {cid: next(c["valor"] for c in ex.cotas if c["id"] == cid) for cid in _zona(ex, zona).get("cotas", [])}
    return ce


def sin_vinculo(ex):
    """Zonas sin ninguna medida vinculada: sus celdas nunca caducan solas, y eso hay que saberlo."""
    return [z["id"] for z in ex.zonas["zonas"] if not z.get("cotas")]


def generar_md(ex, ruta):
    zs = ex.zonas["zonas"]; cols = ex.zonas["columnas"]; celdas = {(c["zona"], c["columna"]): c for c in ex.matriz["celdas"]}
    r = resumen(ex); base = ex.matriz.get("fecha_base", "")
    md = [f"# Matriz zonas × fotos: {ex.edificio.get('nombre', '')}", "",
          "Generada por `producto/expediente/matriz.py` a partir del expediente. No se edita a mano.", "",
          "**OK** contrastada · **≈** coincide en forma, medida aproximada · **NO** conflicto · **?** caducada o sin contrastar con el modelo actual · **–** no se ve", "",
          f"Celdas contrastadas el {base}. Resumen con el modelo de ahora: " + " · ".join(f"{k} {r[k]}" for k in ORDEN), ""]
    md += ["| Zona | Grupo | " + " | ".join(c["id"] for c in cols) + " |", "|---|---|" + "---|" * len(cols)]
    for z in zs:
        fila = [estado_vivo(ex, celdas[(z["id"], c["id"])]) if (z["id"], c["id"]) in celdas else "" for c in cols]
        md.append(f"| {z['id']} {z['nombre'][:46]} | {z.get('grupo', '')} | " + " | ".join(fila) + " |")
    md += ["", "## Columnas", "", "| Col. | Evidencias | Para qué sirve |", "|---|---|---|"] + [f"| {c['id']} | {', '.join(c['evidencias'])} | {c.get('para_que', '')} |" for c in cols]
    cad = caducadas(ex)
    md += ["", f"## Celdas caducadas ({len(cad)})", "", "Estaban contrastadas y alguna medida de su zona ha cambiado desde entonces.", "",
           "| Zona | Foto | Estado guardado | Medida que cambió (antes → ahora) |", "|---|---|---|---|"]
    nom = {c["id"]: c["nombre"] for c in ex.cotas}
    for z, c, est, ch in cad:
        md.append(f"| {z} | {c} | {est} | " + "; ".join(f"{cid} {nom[cid][:34]}: {a if a is not None else '—'} → {b:g}" for cid, a, b in ch) + " |")
    sv = sin_vinculo(ex)
    md += ["", f"## Zonas sin ninguna medida vinculada ({len(sv)})", "",
           "Sus celdas **no pueden caducar solas** porque ninguna de las 40 medidas de la revisión las toca: " + ", ".join(sv) + "."]
    if ex.matriz.get("conflictos"):
        md += ["", "## Conflictos registrados", "", "| Zona | Qué | Datos | Estado |", "|---|---|---|---|"] + [f"| {c['zona']} | {c['que']} | {c['datos']} | {c['estado']} |" for c in ex.matriz["conflictos"]]
    open(ruta, "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(carpeta):
    ex = cargar(carpeta); err = validar(ex)
    if err: print("El expediente tiene errores:"); [print(" -", e) for e in err]; return 1
    generar_md(ex, os.path.join(carpeta, "matriz.md")); print("Resumen:", resumen(ex), "| caducadas:", len(caducadas(ex))); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
