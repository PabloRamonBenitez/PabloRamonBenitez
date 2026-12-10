"""Paso 1 del buscaminas (docs/historico/PROCESO_BUSCAMINAS.md, apartado 2): cada medida es un RANGO que se va cerrando, no un número.

- Cada lectura de una fuente es un rango: valor ± su margen (el suyo si lo trae; si no, la tolerancia de la medida).
- El rango de la medida es la parte común de los rangos de sus lecturas (sin las «internas», que salen del propio modelo).
- Se toma el mayor grupo de lecturas compatibles (con parte común). Las que quedan fuera son DISCORDANTES y se señalan.
- MINA: las fuentes se contradicen y ninguna tiene apoyo de otra, o el modelo queda fuera del rango. Se anota; el modelo no se toca.
- El valor que tiene el modelo fuera del rango = MINA del modelo: lo dicen las fuentes, no el modelo.
- Una medida está CERRADA cuando su rango cabe en la tolerancia (ancho ≤ 2 × tolerancia) y viene de al menos dos fuentes independientes.
- Sin ninguna lectura es SUPUESTA: su rango es el que se declare (por defecto, valor ± 3 × tolerancia) y no se cierra sola.
Uso (desde producto/): python -m expediente.rangos casos/<edificio>   → escribe casos/<edificio>/rangos.json y muestra el resumen."""
import collections, json, os, sys
from .formato import cargar
from .verificador import independientes

CERRADA, ABIERTA, MINA, SUPUESTA = "cerrada", "abierta", "mina", "supuesta"


def rango_lectura(l, cota):
    m = l.get("margen", cota["tolerancia"]); return (l["valor"] - m, l["valor"] + m)


def rango(cota, lecturas):
    """Rango de una medida a partir de sus lecturas. Devuelve un dict con min, max, estado, fuentes independientes y motivo."""
    ls = [l for l in lecturas if l.get("base") != "interna"]
    v, tol = cota["valor"], cota["tolerancia"]
    if not ls:
        a = cota.get("rango_supuesto", [v - 3 * tol, v + 3 * tol])
        return dict(min=a[0], max=a[1], estado=SUPUESTA, fuentes=0, discordantes=[], motivo="ninguna fuente la mide")
    # el mayor grupo de lecturas compatibles (con parte común): las que quedan fuera son DISCORDANTES y se señalan (minas de lectura)
    from itertools import combinations
    mejor = None
    for k in range(len(ls), 0, -1):
        for g in combinations(ls, k):
            lo = max(rango_lectura(l, cota)[0] for l in g); hi = min(rango_lectura(l, cota)[1] for l in g)
            if lo <= hi:
                clave = (independientes(list(g)), k, lo - 1e-9 <= v <= hi + 1e-9)
                if mejor is None or clave > mejor[0]: mejor = (clave, g, lo, hi)
        if mejor: break
    (n, _, dentro), g, lo, hi = mejor
    disc = [l.get("etiqueta") or l["id"] for l in ls if l not in g]
    base = dict(min=lo, max=hi, fuentes=n, discordantes=disc)
    if n < 2 and disc:
        return dict(base, estado=MINA, motivo="las fuentes se contradicen y ninguna tiene apoyo de otra")
    if not dentro:
        return dict(base, estado=MINA, motivo=f"el modelo tiene {v:g}, fuera de lo que dicen las fuentes")
    cerrada = n >= 2 and hi - lo <= 2 * tol + 1e-9
    return dict(base, estado=CERRADA if cerrada else ABIERTA,
                motivo="" if cerrada else ("una sola fuente" if n < 2 else "las fuentes aún dejan un rango más ancho que la tolerancia"))


def rangos(ex):
    por = collections.defaultdict(list)
    for l in ex.lecturas: por[l["cota"]].append(l)
    return [dict(cota=c["id"], nombre=c["nombre"], valor_modelo=c["valor"], unidad=c["unidad"], tolerancia=c["tolerancia"], **rango(c, por[c["id"]]))
            for c in ex.cotas]


def resumen(rs): return dict(collections.Counter(r["estado"] for r in rs))


if __name__ == "__main__":
    ex = cargar(sys.argv[1]); rs = rangos(ex)
    json.dump(dict(formato=1, rangos=rs), open(os.path.join(sys.argv[1], "rangos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(resumen(rs))
    for r in rs:
        if r["estado"] == MINA: print("MINA", r["cota"], r["nombre"], f"[{r['min']:.2f}, {r['max']:.2f}]", r["motivo"])
        elif r["discordantes"]: print("lectura discordante en", r["cota"], r["nombre"], "→", "; ".join(r["discordantes"]))
