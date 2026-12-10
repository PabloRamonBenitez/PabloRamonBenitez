"""Comprobador genérico de dos referencias (regla M9). Lee solo el expediente; no sabe de qué edificio se trata.
Uso (desde producto/): python -m expediente.verificador casos/<edificio>   → escribe casos/<edificio>/revision.md y muestra el resumen."""
import os, sys, collections
from .formato import cargar, validar

FALTA, OK, NO = "FALTA 2ª REF.", "OK", "NO ENCAJA"


def independientes(lecturas):
    """Mayor número de lecturas que no comparten ninguna evidencia entre sí (búsqueda exacta; hay pocas lecturas por cota)."""
    evs = [set(l["evidencias"]) for l in lecturas]

    def mejor(i, usadas):
        if i == len(evs): return 0
        sin = mejor(i + 1, usadas)
        return sin if evs[i] & usadas else max(sin, 1 + mejor(i + 1, usadas | evs[i]))
    return mejor(0, frozenset())


def estado(cota, lecturas, contar_internas=False):
    """Estado de una cota según sus lecturas. Devuelve (estado, etiquetas_discordantes).
    Regla estricta (decisión de Pablo, 01/12/2026): las lecturas «internas», que se calculan solo con otras medidas del propio modelo,
    no son referencias y no cuentan. contar_internas=True aplica la regla anterior (la de la revisión manual de cada caso)."""
    if not contar_internas: lecturas = [l for l in lecturas if l.get("base") != "interna"]
    tol = cota["tolerancia"] + 1e-9
    fuera = [l for l in lecturas if abs(l["valor"] - cota["valor"]) > tol]
    if independientes(lecturas) < 2:
        return (NO, [l["etiqueta"] for l in fuera]) if fuera else (FALTA, [])     # una sola referencia que contradice ya es un conflicto
    dentro = [l for l in lecturas if l not in fuera]
    if not fuera:
        return OK, []
    if independientes(dentro) >= 2:
        return OK, [l["etiqueta"] for l in fuera]
    return NO, [l["etiqueta"] for l in fuera]


def comprobar_decisiones(ex):
    """Cada decisión cerrada vigente contra su magnitud del modelo. Devuelve [(decisión, valor, cumple)]; las no vigentes, con cumple=None."""
    mag = {m["id"]: m["valor"] for m in ex.magnitudes}; out = []
    for d in ex.decisiones:
        if not d.get("vigente"): out.append((d, None, None)); continue
        v, ref, tol = mag[d["magnitud"]], d["valor"], (d.get("tolerancia") or 0) + 1e-9
        ok = {"==": abs(v - ref) <= tol, "<=": v <= ref + tol, ">=": v >= ref - tol, "<": v < ref, ">": v > ref}[d["op"]]
        out.append((d, v, ok))
    return out


def texto_estado(est, disc):
    return f"{est} · {', '.join(disc)} discordante" if (est == OK and disc) else est


def _fmt(x):
    return f"{x:.2f}".replace(".", ",") if isinstance(x, float) else str(x)


def revisar(ex):
    """Devuelve (filas, cuenta): una fila por cota con su estado, y el recuento por estado."""
    filas, cuenta = [], collections.Counter()
    for c in sorted(ex.cotas, key=lambda c: c.get("n", 0)):
        ls = ex.lecturas_de(c["id"]); est, disc = estado(c, ls)
        cuenta[est] += 1
        filas.append(dict(cota=c, lecturas=ls, estado=est, discordantes=disc, texto=texto_estado(est, disc),
                          anterior=texto_estado(*estado(c, ls, contar_internas=True))))
    return filas, cuenta


def cuenta_anterior(filas):
    """Recuento con la regla anterior (contando las lecturas internas), para comparar con la revisión manual de cada caso."""
    return dict(collections.Counter(f["anterior"].split(" ·")[0] for f in filas))


def escribir_revision(ex, filas, cuenta, ruta):
    md = [f"# Revisión de dos referencias: {ex.edificio.get('nombre', '')}", "",
          "Generado por `producto/expediente/verificador.py` a partir del expediente. No se edita a mano.", "",
          "**Regla:** toda medida del modelo tiene que encajar con al menos dos referencias independientes "
          "(que no compartan foto ni fuente). Con una sola no se da por buena. Las lecturas marcadas con ⟲ se calculan solo con otras "
          "medidas del propio modelo: no son referencias y no cuentan (decisión de Pablo, 01/12/2026).", "",
          "Resumen: " + " · ".join(f"{k}: {v}" for k, v in sorted(cuenta.items())), "",
          "Con la regla anterior (contando las ⟲): " + " · ".join(f"{k}: {v}" for k, v in sorted(cuenta_anterior(filas).items())), "",
          "| # | Parte | Medida | Modelo | Referencias | Tolerancia | Estado | Regla anterior | Nota |", "|---|---|---|---|---|---|---|---|---|"]
    for f in filas:
        c = f["cota"]
        refs = " · ".join(f"{'⟲ ' if l.get('base') == 'interna' else ''}{l['etiqueta']}: {_fmt(float(l['valor']))}" for l in f["lecturas"])
        md.append(f"| {c.get('n', '')} | {c.get('parte', '')} | {c['nombre']} | {_fmt(float(c['valor']))} | {refs} | "
                  f"±{_fmt(float(c['tolerancia']))} | **{f['texto']}** | {f['anterior'] if f['anterior'] != f['texto'] else '='} | {c.get('nota', '')} |")
    dec = comprobar_decisiones(ex)
    if dec:
        md += ["", "## Decisiones cerradas", "", "Órdenes del usuario que no se pueden perder, comprobadas con un valor del modelo. "
               "Las «en duda» las contradice una decisión posterior: hay que preguntar.", "",
               "| Id | Orden | Decisión | Valor del modelo | Condición | Estado |", "|---|---|---|---|---|---|"]
        for d, v, ok in dec:
            cond = f"{d['op']} {d['valor']}" + (f" ± {d['tolerancia']}" if d.get("tolerancia") else "") if d.get("vigente") else ""
            est = "**en duda**: " + d.get("nota", "") if ok is None else ("OK" if ok else "**NO SE CUMPLE**")
            md.append(f"| {d['id']} | {d['orden']} | {d['texto']} | {'' if v is None else _fmt(float(v))} | {cond} | {est} |")
    open(ruta, "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(carpeta):
    ex = cargar(carpeta); err = validar(ex)
    if err:
        print("El expediente tiene errores; no se revisa:"); [print(" -", e) for e in err]; return 1
    filas, cuenta = revisar(ex)
    escribir_revision(ex, filas, cuenta, os.path.join(carpeta, "revision.md"))
    dec = comprobar_decisiones(ex); malas = [d["id"] for d, v, ok in dec if ok is False]
    print("Resumen:", dict(sorted(cuenta.items())), "| con la regla anterior:", cuenta_anterior(filas),
          f"| decisiones: {sum(1 for *_, ok in dec if ok)} cumplen, {len(malas)} no", malas, f", {sum(1 for *_, ok in dec if ok is None)} en duda")
    return 0 if not cuenta.get(NO) and not malas else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
