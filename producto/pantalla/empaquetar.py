"""CONGELADO (06/12/2026, aprobado por Pablo): no se toca ni se enseña; sigue funcionando para no romper lo que lo usa. Ver docs/historico/AUDITORIA_5_2026-12-06.md, punto 7.

Prepara los datos de la pantalla a partir de un expediente: datos.json (zonas, matriz con su estado de HOY, medidas, cámaras), modelo.stl y
las fotos que existan. Las fotos son de terceros: se copian a una carpeta FUERA del repositorio, nunca al repositorio.
Uso (desde producto/): python -m pantalla.empaquetar casos/<edificio> DIR_FOTOS DIR_SALIDA MODELO.stl|MODELO.npz
  DIR_FOTOS: carpeta con fotos llamadas <id de evidencia>.<ext>; se busca sin distinguir mayúsculas. DIR_SALIDA: carpeta fuera del repositorio."""
import json, os, shutil, sys
from expediente.formato import cargar, validar
from expediente.matriz import cambios, estado_vivo, resumen

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
EXT = (".webp", ".png", ".jpg", ".jpeg")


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


def modelo_stl(destino, modelo):
    """Copia el modelo a la salida como STL en metros. Acepta un .stl o un .npz con vértices «v» y caras «f»."""
    import numpy as np, trimesh
    if modelo.endswith(".npz"):
        d = np.load(modelo); m = trimesh.Trimesh(d["v"], d["f"], process=False)
    else:
        m = trimesh.load(modelo)
    m.export(destino); return len(m.faces)


def estado_piezas(carpeta_caso, ex, fotos, dir_fotos, salida):
    """Dibujo del modelo pintado por estado (estado.png) y una explicación por pieza en lenguaje normal (representador/estado.py)."""
    if not os.path.exists(os.path.join(carpeta_caso, "representacion.json")): return []
    from representador.estado import evaluar, dibujar
    pz, _ = evaluar(carpeta_caso); orto = None
    o = next((e for e in ex.evidencias if e["tipo"] == "satelite" and isinstance(e.get("en_bruto"), dict) and e["en_bruto"].get("origen_modelo_px")), None)
    if o and o["id"] in fotos:
        b = o["en_bruto"]; orto = (os.path.join(salida, fotos[o["id"]]), b["m_px"], *b["origen_modelo_px"])
    dibujar(pz, os.path.join(salida, "estado.png"), orto)
    from representador.construir import a_trimesh
    out = []
    for p in pz:
        t = a_trimesh(p["malla"])
        out.append(dict(id=p["id"], nombre=p["nombre"], estado=p["estado"], dice=p["dice"], frases=p["frases"], fotos=[f for f in p["fotos"] if f in fotos],
                        v=[round(float(x), 2) for x in t.vertices.ravel()], f=[int(i) for i in t.faces.ravel()]))
    return out


def inventarios(carpeta_caso, fotos):
    """Lo que el proceso ha leído en cada fuente (elementos.json), reducido a lo que se dibuja: anillos, rectas largas y ejes."""
    ruta = os.path.join(carpeta_caso, "elementos.json")
    if not os.path.exists(ruta): return {}
    out = {}
    for ev, inv in json.load(open(ruta, encoding="utf-8"))["inventarios"].items():
        if ev not in fotos: continue
        ejes = {i for r in inv["relaciones"] if r["tipo"] == "eje_por_centro" for i in r["elementos"] if "recta" in i}
        fam = [dict(c=[round(x, 1) for x in e["geom_px"]["centro"]], r=[round(x, 1) for x in e["geom_px"]["anillos"]],
                    m=[round(x, 1) for x in (e.get("geom_m") or {}).get("anillos", [])]) for e in inv["elementos"] if e["clase"] == "familia_concentrica"][:5]
        rec = sorted((e for e in inv["elementos"] if e["clase"] == "recta"), key=lambda e: -e["largo_m"])[:30]
        out[ev] = dict(familias=fam, rectas=[dict(a=[round(x, 1) for x in e["geom_px"]["a"]], b=[round(x, 1) for x in e["geom_px"]["b"]],
                                                 m=round(e["largo_m"], 1), eje=e["id"] in ejes) for e in rec])
    return out


def fuentes_elegidas(carpeta_caso, dir_fuentes, salida):
    """La selección de fuentes (proceso/fuentes.py): copia las elegidas, dibuja la cobertura y devuelve el resumen para la pantalla."""
    rs = os.path.join(carpeta_caso, "seleccion.json")
    if not (dir_fuentes and os.path.exists(rs)): return None
    from legado.proceso_antiguo.fuentes import cargar as cargar_fuentes, seleccionar, dibujar as dibujar_cobertura, frase
    sel = seleccionar(cargar_fuentes(carpeta_caso)); os.makedirs(os.path.join(salida, "fuentes"), exist_ok=True); el = []
    for e in sel["elegidas"]:
        for ext in (".jpg", ".png", ".jpeg"):
            src = os.path.join(dir_fuentes, e["id"] + ext)
            if os.path.exists(src):
                from PIL import Image
                im = Image.open(src).convert("RGB"); im.thumbnail((640, 640)); im.save(os.path.join(salida, "fuentes", e["id"] + ".jpg"), quality=85)
                el.append(dict(e, img=f"fuentes/{e['id']}.jpg")); break
    dibujar_cobertura(carpeta_caso, sel, dir_fuentes, os.path.join(salida, "cobertura.png"))
    return dict(total=sel["total"], del_edificio=sel["del_edificio"], elegidas=el, errores_curador=len(sel["contraste"]),
                hechos=[dict(texto=frase(h), estado=h["estado"], fuentes=h["fuentes"], fotos=len(h["fotos"])) for h in sel["hechos"]],
                huecos=[h["busca"] for h in sel["huecos"]])


def _vista_en_palabras(r):
    """Una relación vista en las fotos, con lo que las medidas dicen de ella."""
    n = (r.get("respaldo") or {}).get("fuentes"); t = r["texto"] + (f" (lo dicen {n} fuentes independientes)" if n else ""); lista = lambda xs: ", ".join(xs)
    if r["estado"] == "desmentida": cola = f"las medidas no lo cumplen en: {lista(r['desmentida_en'])}" + (f". Se cumple en: {lista(r['comprobada_en'])}" if r["comprobada_en"] else "")
    elif r["estado"] == "comprobada": cola = "las medidas lo confirman"
    elif r["estado"] == "comprobada_en_parte": cola = f"las medidas lo confirman en: {lista(r['comprobada_en'])}. Falta medir a los dos lados: {lista(r['sin_comprobar_en'])}"
    else: cola = "todavía no hay medidas a los dos lados para comprobarlo; mientras, lo medido en una pieza vale para la otra, sin darlo por cerrado"
    return dict(estado=r["estado"], texto=f"{t}: {cola}.")


def pasada_para_pantalla(carpeta_caso):
    """Lo que toca ahora en cada pieza, en palabras: la misma pasada del buscaminas que da `python -m legado.proceso_antiguo.proyecto <caso> --que-toca`.
    Cada paso: toca (con qué herramienta y fuente), se para (y por qué) o espera (a que se ate su marco)."""
    from legado.proceso_antiguo.proyecto import que_toca
    try: Q = que_toca(carpeta_caso)
    except Exception as e: return [dict(tipo="aviso", texto=f"No se ha podido calcular lo que toca: {e}")]
    return [dict(tipo="toca" if q.get("herramienta") else "espera" if q.get("espera_a") else "parado" if q.get("falta") else "dato", texto=q["texto"]) for q in Q]


def tablero_para_pantalla(carpeta_caso, salida):
    """Lo que el tablero del proyecto sabe y no sabe, para enseñarlo: los planos sacados de él (imagen), lo que se contradice, lo que ha
    cambiado entre épocas, lo que no se puede dibujar y las peticiones, todo en palabras corrientes. Vale para cualquier proyecto con tablero.json."""
    rt = os.path.join(carpeta_caso, "tablero.json")
    if not os.path.exists(rt): return None
    from legado.proceso_antiguo.tablero import resolver
    from legado.proceso_antiguo.planos_tablero import dibujables, dibujar
    from legado.proceso_antiguo.jugadas import peticiones, agrupar, en_espera
    T = json.load(open(rt, encoding="utf-8")); E = resolver(T).informe(); P = dibujables(T, E); dibujar(P, os.path.join(salida, "planos_tablero.png"))
    lee = lambda n: json.load(open(os.path.join(carpeta_caso, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta_caso, n)) else None
    J = peticiones(T, E, lee("fuentes.json"), nombres=[(lee("edificio.json") or {}).get("nombre")] if (lee("edificio.json") or {}).get("nombre") else [])
    tramos = [t for v in P["vistas"].values() for t in v["tramos"]]; cuenta = lambda k: sum(t["trazo"] == k for t in tramos)
    return dict(epoca=E["epoca_del_proyecto"], piezas=sum(1 for p in T["piezas"] if not p.get("solo")), resumen=E["resumen"],
                lineas=dict(confirmadas=cuenta("continua"), una_fuente=cuenta("discontinua"), supuestas=cuenta("punteada"), otra_epoca=cuenta("otra_epoca")),
                minas=[m["texto"] for m in E["minas"]], cambios=[c["texto"] for c in E["cambios_entre_epocas"]], discordantes=[x["texto"] for x in E["lecturas_discordantes"]],
                descartados=[x["texto"] for x in E["supuestos_descartados"]], avisos=P["avisos"] + T.get("notas_de_alturas", []), vistas=[_vista_en_palabras(r) for r in E.get("relaciones_vistas", [])],
                no_entran=T.get("hechos_que_no_entran", []),
                encargos=[e["texto"] + (f" Aviso: {e['aviso']}." if e.get("aviso") else "") + (f" Hay que señalar: {'; '.join(e['marcar'])}." if e.get("marcar") else "")
                          + (f" Se contesta en {e['responde_en']}" + (", o en no_se_puede.json si ahí no se puede." if e.get("si_no_se_puede") else ".") if e.get("responde_en") else "")
                          for e in (lee("encargos.json") or {}).get("encargos", [])],
                pasada=pasada_para_pantalla(carpeta_caso),
                colaboracion=(lee("situar_lecturas.json") or {}).get("colaboracion"),
                niveles=[dict(nombre=n["nombre"], piezas=len(n["piezas"]), atadas=n["atadas"], abierto=n["abierto"]) for n in E.get("niveles", [])] if len(E.get("niveles", [])) > 1 else [], espera=en_espera(E),
                no_se_puede=[dict(vista=v, nombre=x["nombre"], falta=x["falta"]) for v, D in P["vistas"].items() for x in D["no_se_puede"]],
                peticiones=agrupar(J, {p["id"]: p.get("nombre", p["id"]) for p in T["piezas"]}), peticiones_total=len(J),
                forma=(lambda L: dict(resumen=L.get("resumen"), avisos=[a["texto"] for a in L.get("avisos", []) if a["tipo"] != "toma_apartada"],
                                      apartadas=sum(1 for a in L.get("avisos", []) if a["tipo"] == "toma_apartada"), dentro=len((L.get("medido") or {}).get("tomas", {}).get("dentro", []))) if L else None)(lee("forma_lecturas.json")))


def empaquetar(carpeta_caso, dir_fotos, salida, stl, dir_fuentes=None):
    if os.path.abspath(salida).startswith(RAIZ + os.sep):
        raise SystemExit("La salida lleva fotos de terceros: tiene que estar FUERA del repositorio.")
    ex = cargar(carpeta_caso); err = validar(ex)
    if err: raise SystemExit("Expediente no válido:\n" + "\n".join(err))
    ids = {e["id"] for e in ex.evidencias}
    os.makedirs(os.path.join(salida, "fotos"), exist_ok=True); fotos = {}
    for f in sorted(os.listdir(dir_fotos)):
        base, ext = os.path.splitext(f)
        if ext.lower() not in EXT: continue
        ev = base if base in ids else next((i for i in ids if i.lower() == base.lower()), None)
        if ev is None: continue
        shutil.copy(os.path.join(dir_fotos, f), os.path.join(salida, "fotos", f)); fotos[ev] = f"fotos/{f}"
    json.dump(datos(ex, fotos), open(os.path.join(salida, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    n = modelo_stl(os.path.join(salida, "modelo.stl"), stl)
    d = json.load(open(os.path.join(salida, "datos.json"), encoding="utf-8")); d["piezas"] = estado_piezas(carpeta_caso, ex, fotos, dir_fotos, salida); d["inventarios"] = inventarios(carpeta_caso, fotos)
    rp = os.path.join(carpeta_caso, "planta_cubiertas.json")                      # la planta de cubiertas: el primer plano, antes que el volumen
    if os.path.exists(rp):
        from proceso.planta_cubiertas import dibujar as dibujar_planta, comparar_con_modelo
        P = json.load(open(rp, encoding="utf-8")); C = comparar_con_modelo(P, carpeta_caso) if os.path.exists(os.path.join(carpeta_caso, "representacion.json")) else None
        if P["evidencia"] in fotos:
            dibujar_planta(P, os.path.join(salida, fotos[P["evidencia"]]), os.path.join(salida, "planta.png"), C)
            d["planta"] = dict(coincide=(C or {}).get("iou"), automaticos=sum(e["origen"] == "automatico" for e in P["elementos"]),
                               trazados=sum(e["origen"] == "trazado" for e in P["elementos"]), deducidos=sum(e["origen"] == "simetria" and e["tipo"] != "dudoso" for e in P["elementos"]),
                               sin_ver=[e["nombre"] for e in P["elementos"] if e["tipo"] == "sin_ver" and not e.get("sustituido_por")], deducciones=P.get("deducciones", []))
    d["fuentes"] = fuentes_elegidas(carpeta_caso, dir_fuentes, salida)
    d["tablero"] = tablero_para_pantalla(carpeta_caso, salida)
    if d["tablero"]: d.pop("planta", None)                          # con tablero, los planos salen de él: la planta trazada a mano sobre una sola vista deja de enseñarse
    lee = lambda n, k: (json.load(open(os.path.join(carpeta_caso, n), encoding="utf-8")).get(k, []) if os.path.exists(os.path.join(carpeta_caso, n)) else [])
    d["diario"] = lee("diario.json", "vueltas")[-5:]; d["preguntas"] = [q for q in lee("preguntas.json", "preguntas") if q["estado"] == "pendiente"]
    json.dump(d, open(os.path.join(salida, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    import base64     # donde no se sirven STL (artefactos de Claude) el modelo viaja como texto
    open(os.path.join(salida, "modelo_stl_base64.txt"), "w").write(base64.b64encode(open(os.path.join(salida, "modelo.stl"), "rb").read()).decode())
    shutil.copy(os.path.join(AQUI, "index.html"), os.path.join(salida, "index.html"))
    return dict(fotos=len(fotos), triangulos=n, faltan=len(datos(ex, fotos)["faltan"]))


if __name__ == "__main__":
    r = empaquetar(*sys.argv[1:6]); print(r)
