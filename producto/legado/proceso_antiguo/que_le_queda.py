"""Qué le queda a un edificio, con números y en palabras: cuántas medidas tienen dos fuentes, cuántas una y cuántas son supuestas; qué
piezas salen en 3D; y, pieza a pieza, lo siguiente que toca y quién puede conseguirlo (yo leyendo una foto, tú midiendo en Google
Earth, o nadie todavía porque falta una foto o una herramienta). Sale del tablero, de la pasada del buscaminas y de los encargos de la
última vuelta: no decide nada por su cuenta (proceso/buscaminas.py es el único cerebro).
Uso (desde producto/): python -m legado.proceso_antiguo.que_le_queda casos/<edificio>"""
import json, os, re, sys

QUIEN = {"yo": "lo hago yo, leyendo una foto", "tu": "tú, midiendo en Google Earth", "falta_herramienta": "falta una herramienta del programa",
         "falta_fuente": "falta una foto donde se vea", "espera": "espera a otra pieza", "nada": "nada: está todo lo que se puede saber hoy"}


def _lee(carpeta, nombre):
    f = os.path.join(carpeta, nombre)
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None


def sin_codigos(texto, imagenes):
    """Cambia «id de una fuente» por su nombre en palabras (la foto aérea de…, la ortofoto de…)."""
    from .modelo3d import nombre_fuente
    return re.sub(r"(?:\b(?:la foto|la imagen|la fuente|la vista)\s+)?«([^»]+)»",
                  lambda m: nombre_fuente(m.group(1), imagenes) if m.group(1) in imagenes else m.group(0), texto or "")     # una sola pasada: el nombre puede llevar «»


def _quien(paso):
    if paso is None: return "nada"
    if paso.get("tipo") == "espera" or paso.get("espera_a"): return "espera"
    if paso.get("herramienta") and paso.get("herramienta") != "clasificar": return "yo"
    if paso.get("google_earth"): return "tu"
    falta = str(paso.get("falta") or "")
    if paso.get("tipo") == "buscar" or "fuente" in falta: return "falta_fuente"
    if "herramienta" in falta: return "falta_herramienta"
    return "falta_herramienta" if paso.get("texto") else "nada"


def que_le_queda(carpeta):
    from .tablero import resolver
    from .modelo3d import piezas as piezas_3d, _imagenes
    from .proyecto import que_toca
    T = _lee(carpeta, "tablero.json"); E = resolver(T).informe(); M = piezas_3d(T, E, carpeta); imagenes = _imagenes(carpeta)
    Q = que_toca(carpeta); por_pieza = {}
    for q in Q:
        if q.get("pieza") and q["pieza"] not in por_pieza: por_pieza[q["pieza"]] = q
    ed = _lee(carpeta, "edificio.json") or {}; nombre = ed.get("nombre") or os.path.basename(os.path.normpath(carpeta))
    cuenta = dict(cerrada=0, acotada=0, supuesta=0, niebla=0)
    for p in M["piezas"] + M["fuera"]:
        for m in p["medidas"]:
            if not m["convenio"]: cuenta[m["estado"]] = cuenta.get(m["estado"], 0) + 1
    total = sum(cuenta.values()); dib = {p["id"]: p for p in M["piezas"]}; fue = {p["id"]: p for p in M["fuera"]}
    piezas = []
    for p in T["piezas"]:
        if p.get("solo"): continue
        q = por_pieza.get(p["id"]); quien = _quien(q); d = dib.get(p["id"])
        if quien == "nada" and (d is None or d["estado"] != "cerrada"): quien = "falta_fuente"      # sin paso propio y sin cerrar: lo primero es reunir fuentes
        piezas.append(dict(id=p["id"], nombre=p.get("nombre", p["id"]), en_3d=d is not None, estado=(d or {}).get("estado"), estados=(d or {}).get("estados"),
                           falta_para_3d=(fue.get(p["id"]) or {}).get("falta", []), siguiente=sin_codigos((q or {}).get("texto"), imagenes) or None,
                           quien=quien, quien_dicho=QUIEN[quien]))
    para_ti, vistos = [], {}
    for e in (_lee(carpeta, "encargos.json") or {}).get("encargos", []):
        if e.get("herramienta") != "medir_en_google_earth": continue
        nom = next((p.get("nombre", p["id"]) for p in T["piezas"] if p["id"] == e.get("pieza")), e.get("pieza"))
        for x in e.get("pasos") or []:
            if x["id"] in vistos: vistos[x["id"]]["sirve_para"].append(nom); continue
            y = dict(x, sirve_para=[nom], encargo=e["id"]); vistos[x["id"]] = y; para_ti.append(y)
    yo = [dict(pieza=q["pieza"], texto=sin_codigos(q.get("texto"), imagenes)) for q in Q if q.get("pieza") and _quien(q) == "yo"]
    bloqueos = [sin_codigos(q.get("texto"), imagenes) for q in Q if not q.get("pieza")] + [m.get("texto", "") for m in E.get("minas", [])]
    fuera = [p["nombre"] for p in M["fuera"]]
    frase = (f"{cuenta['cerrada']} de {total} medidas confirmadas con dos fuentes; {cuenta['acotada']} con una sola; {cuenta['supuesta']} supuestas"
             + (f"; {cuenta['niebla']} sin ningún dato" if cuenta["niebla"] else "") + f". {len(M['piezas'])} de {len(piezas)} piezas en 3D"
             + (f" (falta {', '.join(fuera)})" if fuera else "") + ".")
    vueltas = (_lee(carpeta, "diario.json") or {}).get("vueltas") or []
    return dict(formato=1, edificio=nombre, ultima_vuelta=(vueltas[-1].get("fecha") if vueltas else None), frase=frase,
                resumen=dict(medidas=cuenta, total=total, piezas=len(piezas), en_3d=len(M["piezas"]), fuera=fuera, contradicciones=len(E.get("minas", []))),
                piezas=piezas, para_ti=para_ti, yo=yo, bloqueos=[b for b in bloqueos if b])


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    R = que_le_queda(sys.argv[1])
    print(R["edificio"]); print(R["frase"])
    for p in R["piezas"]: print(f"  · {p['nombre']}: {p['quien_dicho']}" + (f" — {p['siguiente']}" if p["siguiente"] else ""))
    if R["para_ti"]: print("Para ti (Google Earth):"); [print(f"  · {x['pide']} ({x['como']}); sirve para {', '.join(x['sirve_para'])}") for x in R["para_ti"]]
    for b in R["bloqueos"]: print("  ! " + b)
