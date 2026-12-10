"""La MEMORIA del proyecto (specs/M_la_memoria.md): memoria/memoria.json → memoria/MEMORIA.md, y el arranque de cada sesión.

Uso (desde producto/):
  python -m proceso.memoria              rehace memoria/MEMORIA.md desde memoria/memoria.json
  python -m proceso.memoria --arranque   enseña lo que hay que saber al empezar: intención, decisiones vigentes, lo que falta en cada
                                         edificio (de su puerta.json o comprobaciones.json) y las preguntas pendientes
La memoria no lleva cifras de la maqueta ni del examen: la lee también un lector a ciegas."""
import json, os, sys

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RUTA = os.path.join(PRODUCTO, "memoria", "memoria.json")
PAGINA = os.path.join(PRODUCTO, "memoria", "MEMORIA.md")


def leer(ruta=RUTA):
    return json.load(open(ruta, encoding="utf-8"))


def _fecha(f):
    a, m, d = (f or "").split("-") if f and f.count("-") == 2 else ("", "", "")
    return f"{d}/{m}/{a}" if a else (f or "")


def pagina(M):
    """El texto de memoria/MEMORIA.md: sale entero de la memoria, siempre igual para la misma memoria."""
    L = ["# Memoria del proyecto", "",
         "Sale de `memoria/memoria.json` con `python -m proceso.memoria`. **No se edita a mano:** se cambia memoria.json y se rehace.", ""]
    if M.get("que_es"): L += [M["que_es"], ""]
    L += ["## Intención: lo que quiere Pablo, en sus palabras", ""]
    for x in M.get("intencion", []):
        L.append(f"- **{_fecha(x['fecha'])}** ({x['de']}): «{x['cita']}»" + (f" → {x['que_quiere']}" if x.get("que_quiere") else ""))
    L += ["", "## Decisiones", ""]
    for d in M.get("decisiones", []):
        L.append(f"- **{d['id']} · {_fecha(d['fecha'])} · {d['estado']}.** {d['decision']} *Por qué:* {d['por_que']}"
                 + (f" *Se descartó:* {d['descartado']}" if d.get("descartado") else "")
                 + (f" *Se queda:* {d['se_queda']}" if d.get("se_queda") else "")
                 + (f" *Afecta a:* {', '.join(d['afecta'])}." if d.get("afecta") else ""))
    L += ["", "## Conocimiento: lo aprendido, y la prueba que lo vigila", ""]
    for c in M.get("conocimiento", []):
        L.append(f"- {c['leccion']} *Vigila:* `{c['prueba']}`." + (f" *De dónde:* {c['de_donde']}." if c.get("de_donde") else ""))
    L += ["", "## Componentes", "", "| Pieza | Qué es | Estado | Dónde | Calidad medida |", "|---|---|---|---|---|"]
    for k, c in M.get("componentes", {}).items():
        nombre = f"etapa «{c['etapa']}»" if c.get("etapa") else k
        cal = c.get("calidad") or (f"`{c['evaluacion']}`" if c.get("evaluacion") else "—")
        L.append(f"| {nombre} | {c['que']} | {c['estado']} | `{c['donde']}` | {cal} |")
    L += ["", "## Aportes de Pablo, y dónde están a salvo", ""]
    for a in M.get("aportes", []):
        d = a.get("donde") or {}
        sitio = f"`{d['repositorio']}`" if d.get("repositorio") else f"{d.get('fuera')} (huella `{str(d.get('huella'))[:16]}`)"
        L.append(f"- **{_fecha(a['fecha'])}** · {a['que']}: {sitio}")
    L += ["", "## Preguntas a Pablo", ""]
    for p in M.get("preguntas", []):
        L.append(f"- **{_fecha(p['fecha'])} · {p['estado']}.** {p['pregunta']}" + (f" → {p['respuesta']}" if p.get("respuesta") else "")
                 + (f" ({p['nota']})" if p.get("nota") else ""))
    L += ["", "## Documentos vivos", ""] + [f"- `{d}`" for d in M.get("documentos_vivos", [])]
    return "\n".join(L) + "\n"


def lo_que_falta(carpeta_casos=os.path.join(PRODUCTO, "casos")):
    """De cada edificio, lo que dice su última puerta (puerta.json) o, si no hay, sus comprobaciones (sin abrir el examen)."""
    out = []
    if not os.path.isdir(carpeta_casos): return out
    for c in sorted(os.listdir(carpeta_casos)):
        base = os.path.join(carpeta_casos, c)
        if not os.path.exists(os.path.join(base, "tres_vistas.json")): continue
        p, cp = os.path.join(base, "puerta.json"), os.path.join(base, "comprobaciones.json")
        try:
            if os.path.exists(p):
                P = json.load(open(p, encoding="utf-8"))
                motivos = [m for m in P.get("por_que", []) if not m.lower().startswith(("examen", "parar"))]
                out.append(f"{c}: {'se puede enseñar' if P.get('se_puede_ensenar') else 'no se puede enseñar'}"
                           + (f"; {len(motivos)} fallo(s) de las comprobaciones" if motivos else ""))
            elif os.path.exists(cp):
                C = json.load(open(cp, encoding="utf-8"))
                out.append(f"{c}: {C.get('resumen', {}).get('fallan', '?')} fallo(s) de las comprobaciones (sin puerta pasada)")
            else: out.append(f"{c}: sin comprobar todavía")
        except (ValueError, OSError): out.append(f"{c}: su resultado no se puede leer")
    return out


def arranque(M=None):
    M = M or leer()
    L = ["MEMORIA DEL PROYECTO (producto/memoria/MEMORIA.md). Léela antes de hacer nada; manda CLAUDE.md.", "", "Intención (Pablo):"]
    L += [f"  - {_fecha(x['fecha'])}: «{x['cita']}»" for x in M.get("intencion", [])]
    L += ["", "Decisiones vigentes:"] + [f"  - {d['id']}: {d['decision']}" for d in M.get("decisiones", []) if d.get("estado") == "vigente"]
    L += ["", "Lo que falta en cada edificio:"] + [f"  - {x}" for x in lo_que_falta()]
    pend = [p for p in M.get("preguntas", []) if p.get("estado") == "pendiente"]
    L += ["", "Preguntas pendientes (no se le vuelven a hacer; se miran aquí):"] + ([f"  - {p['pregunta']}" for p in pend] or ["  - ninguna"])
    prog = os.path.join(PRODUCTO, "memoria", "PROGRESO.md")
    if os.path.exists(prog): L += ["", "Trabajo en curso: producto/memoria/PROGRESO.md"]
    return "\n".join(L)


if __name__ == "__main__":
    if "--arranque" in sys.argv: print(arranque())
    else:
        open(PAGINA, "w", encoding="utf-8").write(pagina(leer())); print(f"escrito {os.path.relpath(PAGINA, PRODUCTO)}")
