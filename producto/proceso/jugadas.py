"""La siguiente jugada (docs/DOCUMENTACION_PRODUCTO.md, paso 4): de lo que el tablero dice que falta a una petición concreta.

Para cada hueco del tablero (una pieza y un eje del que no se sabe, o se sabe por una sola fuente):
  1. Qué tipo de vista lo enseñaría (desde arriba, de frente, de lado, un plano) y a qué altura de cámara.
  2. ¿Hay ya entre las fuentes del proyecto alguna que sirva y no se haya leído? Si la hay, la jugada es LEERLA, y se dice cómo:
     midiendo en planta con la escala, o abatiendo una cara de la que ya se conocen las cuatro esquinas (proceso/abatir.py).
  3. Si no la hay, la jugada es BUSCARLA: se entrega al agente buscador el lado, la altura de cámara y las palabras de búsqueda.
Nada de esto depende del edificio: sale del tablero y de la lista de fuentes del proyecto.
Uso (desde producto/): python -m proceso.jugadas casos/<proyecto>"""
import json, os, sys
from .tablero import NOMBRE

# eje que falta → vistas que lo enseñan (de las clases de proceso/fuentes.py) y cómo se pide
VISTAS = {"X": dict(vistas=["cenital", "aerea_oblicua", "suelo", "maqueta", "dibujo"], lado="de frente", bandas=["top_down", "elevated_oblique", "street"]),
          "Y": dict(vistas=["cenital", "aerea_oblicua", "suelo", "maqueta", "dibujo"], lado="de costado", bandas=["top_down", "elevated_oblique", "street"]),
          "XY": dict(vistas=["cenital", "aerea_oblicua", "maqueta"], lado="desde arriba", bandas=["top_down", "elevated_oblique"]),
          "Z": dict(vistas=["suelo", "aerea_oblicua", "maqueta", "dibujo"], lado="de frente o de costado", bandas=["street", "elevated_oblique"])}
CARA_DICHA = {"frente": "la fachada de frente", "lado": "el costado", "cubierta": "la cubierta"}
PLANAS = ("prisma", "caja")            # formas con caras planas, que sirven de referencia para abatir
CARA_PARA = {"X": ["frente", "cubierta"], "Y": ["lado", "cubierta"], "Z": ["frente", "lado"], "XY": ["cubierta"]}
PALABRAS = {"top_down": {"es": ["vista aérea", "satélite", "cubierta"], "en": ["aerial view", "satellite", "rooftop"], "uk": ["аерофото", "з висоти", "дах"], "ru": ["аэрофото", "с высоты", "крыша"]},
            "elevated_oblique": {"es": ["dron", "vista aérea"], "en": ["drone", "aerial"], "uk": ["з дрона", "з висоти"], "ru": ["с дрона", "с высоты"]},
            "street": {"es": ["fachada", "lateral", "trasera"], "en": ["facade", "side view", "rear view"], "uk": ["фасад", "вид збоку", "вид ззаду"], "ru": ["фасад", "вид сбоку", "вид сзади"]}}


def caras_listas(estado, piezas):
    """Caras de las que el tablero ya conoce las cuatro esquinas: sirven de referencia para abatir."""
    from .abatir import esquinas_de_cara, CARAS
    out = []
    for p in piezas:
        if p.get("solo") or p.get("forma") not in PLANAS: continue      # solo se abate una cara plana: un cuerpo curvo no tiene caras
        for cara in CARAS:
            E = esquinas_de_cara(estado["variables"], p["id"], cara)
            if E: out.append(dict(pieza=p["id"], nombre=p.get("nombre", p["id"]), cara=cara, ejes=list(E["ejes"]), firme=all(e == "cerrada" for e in E["estados"])))
    return out


# cada nivel pide un encuadre distinto: el volumen se ata con fotos lejanas; la carpintería, con fotos de cerca
ENCUADRE = {1: "con el edificio entero, de lejos o desde arriba", 2: "con el edificio entero, de lejos o desde arriba", 3: "con la fachada entera", 4: "de la fachada, de cerca", 5: "de detalle, muy de cerca"}
PALABRAS_NIVEL = {4: {"es": ["ventanas"], "en": ["windows"]}, 5: {"es": ["detalle carpintería"], "en": ["window detail"]}}


def en_espera(estado):
    """Lo que todavía no toca buscar, en una frase por marco: «3 piezas (huecos y salientes, ventanas) esperan a que se ate Bloque»."""
    por = {}
    for n in estado.get("niveles", []):
        for p in n["piezas"]:
            if p["espera_a"]: por.setdefault(p["espera_a"], []).append((p["nombre"], n["nombre"]))
    nombre = {p["id"]: p["nombre"] for n in estado.get("niveles", []) for p in n["piezas"]}
    return [f"{len(v)} pieza{'s' if len(v) > 1 else ''} ({', '.join(dict.fromkeys(b for _, b in v))}) espera{'n' if len(v) > 1 else ''} a que se ate {nombre.get(m, m)}: {', '.join(a for a, _ in v)}" for m, v in por.items()]


def _ve(im, pieza):
    return any(pieza in parte.split("|") for parte in im.get("partes", []))


def peticiones(tablero, estado, fuentes=None, nombres=(), idiomas=("es", "en")):
    """Una petición por hueco (pieza y eje), de más a menos urgente. `fuentes`: el contenido de fuentes.json del proyecto, si existe."""
    nombre = {p["id"]: p.get("nombre", p["id"]) for p in tablero["piezas"]}; leido = {(m.get("fuente"), m["pieza"], m["variable"]) for m in tablero.get("medidas", [])}
    formas = {p["id"]: p.get("forma") for p in tablero["piezas"]}; refs = caras_listas(estado, tablero["piezas"]); ims = [im for im in (fuentes or {}).get("imagenes", []) if im.get("es_el_edificio") == "si"]; out = []
    for j in estado["jugadas"]:
        if j["tipo"] == "mina":
            out.append(dict(tipo="resolver", texto=j["texto"], accion="decidir cuál de las fuentes vale, o conseguir una tercera que desempate")); continue
        if j.get("espera_a"): continue                              # su marco aún no está atado: no toca buscarlo (ver en_espera)
        if j["tipo"] == "relacion":
            out.append(dict(tipo="resolver", texto=j["texto"], accion="comprobar las medidas de las dos piezas o la lectura de las fotos: una de las dos cosas no es cierta")); continue
        eje, pieza = j["eje"], j["pieza"]; V = VISTAS[eje]
        # Qué fuente da ESTE dato antes y mejor: lo calcula proceso/seleccion.py (qué ejes enseña cada fuente y con qué finura)
        from .seleccion import elegir
        epoca = estado.get("epoca_del_proyecto"); elegidas, descartadas = elegir(fuentes, pieza, eje, j["variables"], leido, epoca); ya = [c["im"] for c in elegidas if c["im"].get("vista") in V["vistas"]]
        if j["tipo"] == "otra_epoca": ya = [im for im in ya if epoca and str(im.get("epoca")) == str(epoca)]       # antes de buscar fuera: ¿hay ya una fuente de la época del proyecto sin leer?
        if j["tipo"] == "otra_epoca" and not ya:                               # lo que hay es de otra época: hace falta una fuente de la del proyecto (fotos antiguas, planos, archivo)
            out.append(dict(tipo="buscar", pieza=pieza, eje=eje, estado="otra_epoca", falta=j["variables"], lado=V["lado"], texto=j["texto"],
                            para_el_buscador=dict(epoca=estado.get("epoca_del_proyecto"), debe_verse=nombre[pieza], lado=V["lado"], consultas=[f'"{n}" {estado.get("epoca_del_proyecto") or ""}'.strip() for n in list(nombres)[:2]])))
            continue
        # solo vale abatir una cara de otra pieza si esta pieza está en ese mismo plano (o, al menos, no se sabe que no lo esté)
        from .abatir import mismo_plano
        cand = [(r, mismo_plano(estado["variables"], r["pieza"], r["cara"], pieza, formas)[0]) for r in refs if r["pieza"] != pieza and r["cara"] in CARA_PARA[eje]]
        apoyo = [r for r, q in cand if q == "si"]; dudoso = [r for r, q in cand if q == "no_se_sabe"]; descartado = [r for r, q in cand if q == "no"]
        niv = j.get("nivel", 1); p = dict(tipo="leer" if ya else "buscar", pieza=pieza, eje=eje, estado=j["tipo"], falta=j["variables"], lado=V["lado"], nivel=niv)
        if ya:
            im = ya[0]; por_planta = im["vista"] == "cenital"
            if im.get("acotado"): como, frase = "leyendo sus cotas y midiendo a escala sobre el dibujo", "Es un dibujo acotado: se lee directamente, con sus cotas y su escala."
            elif por_planta: como, frase = "midiendo sobre ella con su escala", "Se puede medir sobre ella con su escala."
            elif apoyo:
                como = f"abatiendo {CARA_DICHA[apoyo[0]['cara']]} de {apoyo[0]['nombre']}, que ya se conoce, y señalando en la foto los bordes de {nombre[pieza]}"; frase = "Se puede sacar " + como + "."
            elif dudoso:
                como = f"abatiendo {CARA_DICHA[dudoso[0]['cara']]} de {dudoso[0]['nombre']}, si {nombre[pieza]} está en su mismo plano (no se sabe)"
                frase = f"Se podría sacar {como}; mientras no se compruebe, lo medido será un supuesto."
            elif descartado:
                como, frase = "ninguna cara conocida está en su plano", f"No se puede abatir sobre {descartado[0]['nombre']}: {nombre[pieza]} no está en el plano de ninguna de sus caras conocidas. Por ahora solo daría proporciones."
            else: como, frase = "solo proporciones", "Todavía no hay ninguna cara conocida con la que abatirla: por ahora solo daría proporciones."
            p.update(porque=next(c["porque"] for c in elegidas if c["im"] is im), no_sirven=[d for d in descartadas if "no enseña nada" in d["motivo"]][:3])
            p.update(fuente=im["id"], vista="dibujo acotado" if im.get("acotado") else im["vista"], otras=[x["id"] for x in ya[1:4]], como=como,
                     texto=f"{nombre[pieza]} ({' y '.join(NOMBRE.get(k, k) for k in j['variables'])}): ya hay una imagen sin leer que lo enseña ({im['vista'].replace('_', ' ')}). {frase}")
        else:
            banda = V["bandas"][0] if niv <= 2 else "street"; pal = [w for i in idiomas for w in (PALABRAS_NIVEL.get(niv, {}).get(i) or PALABRAS[banda].get(i, [])[:2])]
            p.update(para_el_buscador=dict(altura_de_camara=banda, lado=V["lado"], debe_verse=nombre[pieza], encuadre=ENCUADRE.get(niv, ENCUADRE[1]),
                                           consultas=[f'"{n}" {w}' for n in list(nombres)[:2] for w in pal] or pal),
                     texto=f"{nombre[pieza]} ({' y '.join(NOMBRE.get(k, k) for k in j['variables'])}): "
                           + ("no hay ninguna imagen sin leer que lo enseñe" if ims else "el proyecto no tiene lista de imágenes") + ". Hay que buscar una vista "
                           + ("desde arriba" if banda == "top_down" else V["lado"]) + f", {ENCUADRE.get(niv, ENCUADRE[1])}, donde se vea {nombre[pieza]}.")
        out.append(p)
    return out


def agrupar(P, nombres_de_pieza):
    """Las peticiones que piden lo mismo de la misma manera se juntan en una sola frase, para leerlas de un vistazo."""
    G = {}
    for p in P:
        if p["tipo"] == "resolver": G[("resolver", p["texto"])] = dict(tipo="resolver", texto=p["texto"]); continue
        k = (p["tipo"], p.get("vista"), p.get("como")) if p["tipo"] == "leer" else (p["tipo"], p.get("lado"), p.get("estado"))
        G.setdefault(k, dict(tipo=p["tipo"], piezas={}, p=p))["piezas"].setdefault(p["pieza"], []).extend(p.get("falta", []))
    out = []
    for k, g in G.items():
        if "piezas" not in g: out.append(g); continue
        lista = "; ".join(f"{nombres_de_pieza.get(pz, pz)} ({', '.join(dict.fromkeys(NOMBRE.get(v, v) for v in vs))})" for pz, vs in g["piezas"].items()); p = g["p"]
        if p["tipo"] == "leer":
            cola = {"midiendo sobre ella con su escala": "Se puede medir sobre ella con su escala.", "leyendo sus cotas y midiendo a escala sobre el dibujo": "Es un dibujo acotado: se lee directamente, con sus cotas y su escala.", "solo proporciones": "Todavía no hay ninguna cara conocida con la que abatir: por ahora solo daría proporciones."}.get(p["como"], "Se puede sacar " + p["como"] + ".")
            out.append(dict(tipo="leer", texto=f"Ya hay imágenes sin leer ({p['vista'].replace('_', ' ')}) que enseñan: {lista}. {cola}"))
        else:
            motivo = {"niebla": "no se sabe nada", "supuesta": "solo hay un supuesto", "acotada": "solo lo dice una fuente", "otra_epoca": "solo se conoce por fuentes de otra época"}.get(p.get("estado"), "falta")
            out.append(dict(tipo="buscar", texto=f"Hace falta una vista {p['lado']} de: {lista}. Motivo: {motivo}."))
    return out


def de_la_forma(lecturas):
    """Lo que la forma levantada con un vídeo dice que hay que resolver: dónde no cuadra con el tablero (forma_lecturas.json,
    proceso/levantar_forma.py). Las tomas apartadas no piden nada nuevo: se dicen junto a las jugadas."""
    return [dict(tipo="resolver", texto=a["texto"], accion="comprobar la medida del tablero o la forma levantada: una de las dos no es cierta")
            for a in (lecturas or {}).get("avisos", []) if a["tipo"] == "no_cuadra"]


def resumen(P):
    return dict(leer=sum(p["tipo"] == "leer" for p in P), buscar=sum(p["tipo"] == "buscar" for p in P), resolver=sum(p["tipo"] == "resolver" for p in P))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from proceso.tablero import resolver
    carpeta = sys.argv[1]; lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    T = lee("tablero.json"); E = resolver(T).informe(); ed = lee("edificio.json") or {}
    L = lee("forma_lecturas.json"); P = peticiones(T, E, lee("fuentes.json"), nombres=[ed["nombre"]] if ed.get("nombre") else []) + de_la_forma(L)
    from proceso.entre_fotos import orden_de_puntos
    json.dump(dict(formato=1, resumen=resumen(P), caras_para_abatir=caras_listas(E, T["piezas"]), peticiones=P, en_espera=en_espera(E), orden_de_puntos=orden_de_puntos(E),
                   forma=dict(resumen=(L or {}).get("resumen"), avisos=(L or {}).get("avisos", [])) if L else None), open(os.path.join(carpeta, "jugadas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(resumen(P), "| caras que ya sirven de referencia:", [f"{c['nombre']} ({c['cara']})" for c in caras_listas(E, T["piezas"])])
    for p in P[:8]: print(" ", p["tipo"].upper() + ":", p["texto"])
    for e in en_espera(E): print("  ESPERA:", e)
