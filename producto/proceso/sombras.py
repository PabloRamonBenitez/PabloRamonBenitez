"""CONGELADO (06/12/2026, aprobado por Pablo): no se toca ni se enseña; sigue funcionando para no romper lo que lo usa. Ver docs/historico/AUDITORIA_5_2026-12-06.md, punto 7.

La sombra como dato, y el desplome: alturas a partir de UNA vista tomada desde arriba y de lejos (satélite, avión alto).

En una vista así el sensor y el sol están tan lejos que, para toda la imagen:
  - un punto a altura Z sobre su pie se ve desplazado:        visto  = pie + Z · v      (v: lo que se inclina la vista)
  - y su sombra cae, sobre una superficie horizontal, en:      sombra = pie + Z · w      (w: dirección y largo de la sombra por metro)
Así que dos vectores que se pueden señalar en la imagen son paralelos en toda ella y proporcionales a la altura:
  - DESPLOME: del pie de una arista vertical a lo alto de esa arista     = Z · v
  - SOMBRA:   de lo alto de un punto, tal como se ve, a su sombra        = Z · (w − v)
Con una sola pieza de altura conocida en la misma imagen se saca la constante (píxeles por metro de altura) y, con ella, la altura de
las demás. No hace falta la escala de la imagen, ni la fecha, ni la hora, ni saber dónde estaba el satélite.

Lo que se comprueba, para no dar por bueno lo que no lo es:
  - que los vectores de un mismo tipo sean paralelos (si uno no lo es: puntos mal casados, o la sombra no cae en horizontal);
  - que dos referencias, si las hay, den la misma constante;
  - que el vector sea largo frente al error de señalar (si no, el margen sale enorme y se dice).
La altura que sale es siempre sobre la superficie en la que se apoya el pie o cae la sombra: el suelo, o la cubierta de otra pieza.

Cada marca: {"pieza": id, "tipo": "sombra" | "desplome", "desde": [x, y], "hasta": [x, y], "sobre": null | id de la pieza de debajo}
Hoy los puntos se señalan a mano; encontrarlos solo es del lector de fotos (docs/DOCUMENTACION_PRODUCTO.md, paso 7)."""
import math

TIPOS = ("sombra", "desplome")


def _dir_media(vs):
    """Dirección común de varios vectores, pesando más los largos (su dirección es más fiable)."""
    sx = sum(dx for dx, dy in vs); sy = sum(dy for dx, dy in vs); n = math.hypot(sx, sy)
    return (sx / n, sy / n) if n > 1e-9 else None


def alturas(marcas, conocidas, error_px=2.0, tol_grados=6.0):
    """error_px: lo más lejos que puede estar cada punto señalado del verdadero (el vector, con sus dos extremos, hasta el doble).
    marcas: lista de marcas; conocidas: lista paralela con (mín, máx) de la altura ya sabida de esa marca sobre su apoyo, o None.
    Devuelve, por marca: estado ("medida", "unica_referencia", "sin_referencia", "descartada"), el rango de altura que sale de las DEMÁS
    piezas de referencia (nunca de sí misma: así dos referencias se comprueban una a otra) y por qué se descarta, si se descarta."""
    e = 2.0 * error_px; out = [dict(pieza=m["pieza"], tipo=m["tipo"], sobre=m.get("sobre"), estado="sin_referencia") for m in marcas]; avisos = []
    for tipo in TIPOS:
        I = [i for i, m in enumerate(marcas) if m["tipo"] == tipo]
        if not I: continue
        V = {i: (marcas[i]["hasta"][0] - marcas[i]["desde"][0], marcas[i]["hasta"][1] - marcas[i]["desde"][1]) for i in I}
        vivos = list(I)
        for _ in range(len(I)):                                    # se aparta la marca que más se desvía de la dirección común, mientras alguna se desvíe
            u = _dir_media([V[i] for i in vivos])
            if u is None: break
            def desvio(i):
                L = math.hypot(*V[i]); a = math.degrees(math.acos(max(-1.0, min(1.0, (V[i][0] * u[0] + V[i][1] * u[1]) / max(L, 1e-9)))))
                return a - math.degrees(math.atan2(e, max(L, 1e-9)))            # lo que se desvía más allá de lo que explica el error de señalar
            peor = max(vivos, key=desvio)
            if desvio(peor) <= tol_grados or len(vivos) <= 1: break
            vivos.remove(peor); out[peor].update(estado="descartada", motivo="no es paralela a las demás: los dos puntos no son el mismo punto del edificio, o no cae sobre una superficie horizontal")
        if len(vivos) < len(I): avisos.append(f"{tipo}: {len(I) - len(vivos)} marca(s) apartada(s) por no ser paralelas a las demás")
        u = _dir_media([V[i] for i in vivos]) if vivos else None
        if u is None: continue
        L = {i: V[i][0] * u[0] + V[i][1] * u[1] for i in vivos}   # largo a lo largo de la dirección común
        def k_de(i):                                               # píxeles por metro de altura, según la referencia i
            h0, h1 = conocidas[i]; return (max(L[i] - e, 0.0) / h1, (L[i] + e) / h0)
        refs = [i for i in vivos if conocidas[i] and conocidas[i][0] > 0 and L[i] > e]
        for i in vivos:
            out[i].update(largo_px=round(L[i], 1), angulo=round(math.degrees(math.atan2(u[1], u[0])), 1))
            otras = [j for j in refs if marcas[j]["pieza"] != marcas[i]["pieza"]]
            if not otras:
                out[i]["estado"] = "unica_referencia" if i in refs else "sin_referencia"; continue
            ks = [k_de(j) for j in otras]; k0, k1 = max(k[0] for k in ks), min(k[1] for k in ks); discordan = k0 > k1 + 1e-12
            if discordan: k0, k1 = min(k[0] for k in ks), max(k[1] for k in ks)   # las referencias no cuadran entre sí: se da el rango que las abarca y se avisa
            if k0 <= 1e-9: out[i].update(estado="descartada", motivo="la referencia es demasiado corta en la imagen para sacar nada"); continue
            out[i].update(estado="medida", h_min=max(L[i] - e, 0.0) / k1, h_max=(L[i] + e) / k0, referencias=sorted({marcas[j]["pieza"] for j in otras}), referencias_discordantes=discordan,
                          corta=L[i] < 5 * e)
        if any(out[i].get("referencias_discordantes") for i in vivos): avisos.append(f"{tipo}: las piezas de referencia no dan la misma constante; una de sus alturas no es la que se cree, o una marca falla")
    return dict(marcas=out, avisos=avisos)


def medidas_para_el_tablero(estado, vista):
    """estado: el informe del tablero; vista: {"id", "epoca"?, "error_al_senalar_px"?, "marcas": [...]}. Las alturas conocidas se toman del
    propio tablero (solo las que vienen de medidas, no las supuestas). Devuelve (medidas con el contrato del tablero, notas en palabras)."""
    V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}
    def sabido(p, k):
        v = V.get((p, k)); return v if v and v["min"] is not None and v["estado"] in ("acotada", "cerrada") else None
    def conocida(m):                                               # altura de la marca sobre su apoyo, y los mecanismos de los que viene
        if not m.get("sobre"):
            h = sabido(m["pieza"], "H"); return ((h["min"], h["max"]), set(h["mecanismos"])) if h else (None, set())
        a, b = sabido(m["pieza"], "zt"), sabido(m["sobre"], "zt")
        return ((a["min"] - b["max"], a["max"] - b["min"]), set(a["mecanismos"]) | set(b["mecanismos"])) if a and b and a["min"] > b["max"] else (None, set())
    marcas = vista["marcas"]; C = [conocida(m) for m in marcas]; R = alturas(marcas, [c[0] for c in C], vista.get("error_al_senalar_px", 2.0)); M, notas = [], list(R["avisos"])
    de = {m["pieza"]: c[1] for m, c in zip(marcas, C) if c[0]}
    for i, (m, r) in enumerate(zip(marcas, R["marcas"])):
        quien = f"{m['pieza']} ({m['tipo']})"
        if r["estado"] == "descartada": notas.append(f"{quien}: {r['motivo']}"); continue
        if r["estado"] == "unica_referencia": notas.append(f"{quien}: es la única pieza de altura conocida en esta vista; sirve de referencia, no se mide a sí misma"); continue
        if r["estado"] == "sin_referencia": notas.append(f"{quien}: no hay en esta vista ninguna pieza de altura conocida con una marca de este tipo"); continue
        lo, hi = r["h_min"], r["h_max"]; var = "H"
        if m.get("sobre"):
            b = sabido(m["sobre"], "zt")
            if not b: notas.append(f"{quien}: sale {lo:.1f}–{hi:.1f} m sobre {m['sobre']}, pero no se sabe a qué altura está {m['sobre']}"); continue
            lo, hi, var = lo + b["min"], hi + b["max"], "zt"
        apoyo = sorted(set().union(*(de.get(p, set()) for p in r["referencias"])) | (set(sabido(m["sobre"], "zt")["mecanismos"]) if m.get("sobre") else set()))
        M.append(dict(id=f"{vista['id']}:{m['pieza']}.{var}:{m['tipo']}{i}", pieza=m["pieza"], variable=var, min=lo, max=hi, valor=(lo + hi) / 2, fuente=vista["id"],
                      metodo=f"{m['tipo']}_en_vista_desde_arriba", lector="sombras", mecanismo=f"alturas@{vista['id']}", apoyada_en=apoyo, epoca=vista.get("epoca"),
                      supuesto=bool(r["referencias_discordantes"])))
        if r["corta"]: notas.append(f"{quien}: el vector es corto frente al error de señalar; el margen sale ancho")
    return M, notas
