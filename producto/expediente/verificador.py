"""Comprobador genérico de dos referencias (regla M9). Lee solo el expediente; no sabe de qué edificio se trata.
Uso (desde producto/): python -m expediente.verificador casos/salut   → escribe casos/salut/revision.md y muestra el resumen."""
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
    no son referencias y no cuentan. contar_internas=True aplica la regla anterior (la de maqueta_salut/revision_20.py)."""
    if not contar_internas: lecturas = [l for l in lecturas if l.get("base") != "interna"]
    if independientes(lecturas) < 2:
        return FALTA, []
    tol = cota["tolerancia"] + 1e-9
    fuera = [l for l in lecturas if abs(l["valor"] - cota["valor"]) > tol]
    dentro = [l for l in lecturas if l not in fuera]
    if not fuera:
        return OK, []
    if independientes(dentro) >= 2:
        return OK, [l["etiqueta"] for l in fuera]
    return NO, [l["etiqueta"] for l in fuera]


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
    """Recuento con la regla anterior (contando las lecturas internas), para comparar con maqueta_salut/REVISION_20.md."""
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
    open(ruta, "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(carpeta):
    ex = cargar(carpeta); err = validar(ex)
    if err:
        print("El expediente tiene errores; no se revisa:"); [print(" -", e) for e in err]; return 1
    filas, cuenta = revisar(ex)
    escribir_revision(ex, filas, cuenta, os.path.join(carpeta, "revision.md"))
    print("Resumen:", dict(sorted(cuenta.items())), "| con la regla anterior:", cuenta_anterior(filas))
    return 0 if not cuenta.get(NO) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
