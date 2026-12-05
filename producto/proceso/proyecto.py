"""Un solo comando por proyecto: lleva las fuentes al tablero, lee lo que dependa de él (volúmenes en esquina, piezas situadas), vuelve a
resolver hasta que nada cambie, y escribe planos, peticiones y encargos. Sustituye a ejecutar los pasos a mano y en orden.
Uso (desde producto/): python -m proceso.proyecto casos/<proyecto> [carpeta de imágenes] [carpeta de salida para lámina y volumen]"""
import json, os, sys


CON_LECTOR = {"tablero_base.json", "representacion.json", "cotas.json", "lecturas.json", "evidencias.json", "planos.json", "textos.json", "vistas_arriba.json", "vistas_arriba_lecturas.json",
              "abatimientos.json", "cajas.json", "cajas_lecturas.json", "situaciones.json", "situar_lecturas.json", "fuentes.json", "seleccion.json", "edificio.json",
              "tablero.json", "tablero_estado.json", "planos_tablero.json", "jugadas.json", "encargos.json"}
VISTA_DE_TIPO = {"satelite": "cenital", "ortofoto": "cenital", "plano": "dibujo", "dibujo": "dibujo", "maqueta": "maqueta", "foto": "suelo"}


def _lee(carpeta, n):
    r = os.path.join(carpeta, n); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else None


def unificar_fuentes(carpeta):
    """Una sola lista de fuentes por proyecto. Lo que está en el expediente antiguo (`evidencias.json`) y no en `fuentes.json` se añade,
    con lo que se pueda deducir sin mirar la imagen: el tipo de vista, de su tipo; las piezas que enseña, de lo que se midió en ella.
    Queda marcado como deducido, para que quien clasifique lo revise. Devuelve cuántas ha añadido."""
    ev = _lee(carpeta, "evidencias.json"); F = _lee(carpeta, "fuentes.json") or dict(formato=1, partes=[], imagenes=[])
    if not ev: return 0
    lista = ev.get("evidencias", ev) if isinstance(ev, dict) else ev; lista = list(lista.values()) if isinstance(lista, dict) else lista
    T = _lee(carpeta, "tablero.json") or _lee(carpeta, "tablero_base.json") or {}; piezas = [p["id"] for p in T.get("piezas", []) if not p.get("solo")]
    ya = {im["id"] for im in F["imagenes"]}; n = 0
    for e in lista:
        if not isinstance(e, dict) or e.get("id") in ya: continue
        claves = " ".join((e.get("en_bruto") or {}).keys()); partes = [p for p in piezas if p in claves]
        F["imagenes"].append(dict(id=e["id"], autor=e.get("autor") or e.get("fuente") or f"sin autor ({e['id']})", fuente=e.get("fuente"), url=None, año=None, es_el_edificio="si",
                                  vista=VISTA_DE_TIPO.get(e.get("tipo"), "suelo"), partes=partes, hechos=[], nota="venía del expediente antiguo", clasificada="deducido de lo que se midió en ella; sin revisar")); n += 1
    if n:
        F["partes"] = sorted(set(F.get("partes", [])) | set(piezas)); json.dump(F, open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n


def comprobar(carpeta):
    """Lo que no cuadra dentro de la carpeta de un proyecto, en palabras. No arregla nada: lo dice."""
    P = []; T = _lee(carpeta, "tablero.json"); F = _lee(carpeta, "fuentes.json")
    if not T: return ["no hay tablero: hay que ejecutar el proyecto"]
    piezas = {p["id"] for p in T["piezas"] if not p.get("solo")}
    if not F: P.append("no hay lista de fuentes: no se puede elegir ninguna")
    else:
        ids = {im["id"] for im in F["imagenes"]}; partes = set(F.get("partes", []))
        if partes - piezas: P.append("partes de la lista de fuentes que no son piezas del tablero: " + ", ".join(sorted(partes - piezas)))
        if piezas - partes: P.append("piezas del tablero que ninguna fuente puede enseñar porque no están entre las partes: " + ", ".join(sorted(piezas - partes)))
        citadas = {x for m in T["medidas"] if m.get("fuente") for x in str(m["fuente"]).split("+")}; sin = sorted(x for x in citadas if x not in ids and os.path.splitext(x)[0] not in ids)
        if sin: P.append(f"{len(sin)} fuentes que dan medidas y no están en la lista: " + ", ".join(sin[:8]) + ("…" if len(sin) > 8 else ""))
        sin_partes = [im["id"] for im in F["imagenes"] if im.get("es_el_edificio") == "si" and not im.get("partes")]
        if sin_partes: P.append(f"{len(sin_partes)} fuentes del edificio sin decir qué piezas enseñan")
        sin_rev = sum(1 for im in F["imagenes"] if "sin revisar" in str(im.get("clasificada", "")))
        if sin_rev: P.append(f"{sin_rev} fuentes clasificadas por deducción, sin revisar")
        if T.get("epoca") and not any(im.get("epoca") for im in F["imagenes"]): P.append("el proyecto tiene época y ninguna fuente dice de cuándo es")
    if not T.get("epoca"): P.append("el proyecto no dice de qué época es el edificio que se quiere dibujar")
    if not any(p.get("nivel") or p.get("dentro_de") for p in T["piezas"]): P.append("las piezas no tienen niveles: no se puede trabajar de lo grande a lo pequeño")
    for m in T["medidas"]:
        if (m["pieza"], m["variable"]) and m["pieza"] not in {p["id"] for p in T["piezas"]}: P.append(f"medida {m.get('id')} de una pieza que no existe")
    E = _lee(carpeta, "tablero_estado.json") or {}; neg = [f"{v['pieza']}.{v['variable']}" for v in E.get("variables", []) if v["variable"] in ("W", "D", "H") and v["min"] is not None and v["min"] < -1e-6]
    if neg: P.append("tamaños que pueden salir negativos con lo que se sabe: " + ", ".join(neg))
    huerfanos = sorted(f for f in os.listdir(carpeta) if f.endswith(".json") and f not in CON_LECTOR and not f.startswith("plano_"))
    if huerfanos: P.append(f"{len(huerfanos)} archivos que el sistema actual no lee: " + ", ".join(huerfanos))
    return P


def ejecutar(carpeta, dir_imagenes=None, salida=None, vueltas=4):
    unificar_fuentes(carpeta)
    from proceso import al_tablero, leer_cajas, situar, jugadas, planos_tablero
    from proceso.tablero import resolver
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    escribe = lambda n, d: json.dump(d, open(os.path.join(carpeta, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    antes = None
    for vuelta in range(vueltas):                                   # lo leído en fotos depende del tablero, y el tablero de lo leído: se repite hasta que no cambie
        T = al_tablero.construir(carpeta); E = resolver(T).informe(); escribe("tablero.json", T); escribe("tablero_estado.json", E)
        huella = json.dumps([(v["pieza"], v["variable"], v["min"], v["max"], v["estado"]) for v in E["variables"]])
        if huella == antes: break
        antes = huella
        if dir_imagenes and lee("cajas.json"): leer_cajas.leer_proyecto(carpeta, dir_imagenes)
        situar.leer_proyecto(carpeta, dir_imagenes)
    P = planos_tablero.dibujables(T, E); escribe("planos_tablero.json", P)
    ed = lee("edificio.json") or {}; J = jugadas.peticiones(T, E, lee("fuentes.json"), nombres=[ed["nombre"]] if ed.get("nombre") else [])
    from proceso.entre_fotos import orden_de_puntos
    escribe("jugadas.json", dict(formato=1, resumen=jugadas.resumen(J), caras_para_abatir=jugadas.caras_listas(E, T["piezas"]), peticiones=J, en_espera=jugadas.en_espera(E), orden_de_puntos=orden_de_puntos(E)))
    if salida:
        os.makedirs(salida, exist_ok=True); nombre = os.path.basename(os.path.normpath(carpeta)); planos_tablero.dibujar(P, os.path.join(salida, nombre + ".png"))
        m, _ = planos_tablero.volumen(T, E)
        if m is not None: m.export(os.path.join(salida, nombre + ".stl"))
    return dict(vueltas=vuelta + 1, resumen=E["resumen"], peticiones=jugadas.resumen(J), minas=len(E["minas"]), encargos=len((lee("encargos.json") or {}).get("encargos", [])))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    args = [a for a in sys.argv[1:] if a != "--comprobar"]
    if "--comprobar" not in sys.argv: print(ejecutar(args[0], args[1] if len(args) > 1 else None, args[2] if len(args) > 2 else None))
    for p in comprobar(args[0]): print("  NO CUADRA:", p)
