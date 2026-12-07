"""Clasificar, cruzar y seleccionar fuentes (docs/historico/SPEC_FUSION_FUENTES.md, pasos A, B y D). Sirve para cualquier edificio.

Entrada: `<caso>/fuentes.json`, una fila por imagen candidata (fotos, vistas aéreas, maquetas, dibujos), con lo que dicen de ella dos
lectores: el curador automático (campos `curador`) y una lectura visual completa (resto de campos). Las imágenes no se guardan en el
repositorio: solo su identificador, autor y dirección.

    {"formato": 1, "partes": ["parte_a", "parte_b", ...], "lector": "...",
     "imagenes": [{"id": "...", "autor": "...", "fuente": "...", "url": "...", "año": 2019,
                   "curador": {"rechazo": null, "parecido": 0.8, "banda": "street"},
                   "es_el_edificio": "si" | "no" | "entorno" | "dudoso",
                   "vista": "cenital" | "aerea_oblicua" | "suelo" | "interior" | "maqueta" | "dibujo" | "obra" | "detalle" | "recorrido" | "texto",
                   # «recorrido»: un vídeo o una serie de fotos seguidas alrededor del edificio; con él se levanta la forma
                   "partes": ["parte_a", "parte_a|parte_b"],          # «a|b»: una de las dos, sin saber cuál
                   "sirve_para": ["planta", "alzado", "seccion"],
                   "hechos": [{"tipo": "relacion", "rel": "simetria", "entre": ["parte_a", "parte_b"]},
                              {"tipo": "conteo", "parte": "parte_a", "que": "volumenes escalonados", "valor": 3},
                              {"tipo": "existe", "parte": "parte_c", "que": "elemento que el modelo no tiene"}],
                   "nota": "..."}]}

Reglas (las mismas para cualquier edificio):
  - Dos imágenes del mismo autor (o de autor desconocido en la misma fuente) son UNA fuente.
  - Un hecho visto por dos fuentes independientes queda CERRADO; por una, ABIERTO; si alguna lo contradice, MINA. Maquetas y dibujos
    son proyecto: cuentan como fuente, pero un hecho no se cierra sin al menos una foto del edificio construido.
  - Una relación cerrada de igualdad o simetría entre dos partes hace que lo visto de una valga para la otra.
  - Cada parte necesita dos fuentes independientes para cada uso (planta, alzado); lo que falta es la siguiente jugada.
"""
import json, os, re
from collections import defaultdict

USOS = ("planta", "alzado")
PROYECTO = ("maqueta", "dibujo")          # dicen lo proyectado, no lo construido: no cierran un hecho sin una foto del edificio
EQUIVALENCIAS = ("simetria", "igual")
# relaciones en las que importa el orden: «a apoya sobre b» no es «b apoya sobre a»
DIRIGIDAS = ("apoya_sobre", "encima_de", "detras_de", "delante_de", "mas_alto_que", "mas_bajo_que", "sobresale")
VISTA_USO = {"cenital": {"planta"}, "aerea_oblicua": {"planta", "alzado"}, "maqueta": {"planta", "alzado"}, "dibujo": {"planta", "alzado"},
             "suelo": {"alzado"}, "interior": {"seccion"}, "obra": {"seccion"}, "detalle": set(), "recorrido": {"planta", "alzado"}, "texto": set()}


def cargar(caso):
    d = json.load(open(os.path.join(caso, "fuentes.json"), encoding="utf-8"))
    for im in d["imagenes"]:
        im.setdefault("partes", []); im.setdefault("hechos", []); im.setdefault("sirve_para", sorted(VISTA_USO.get(im.get("vista"), set())))
    return d


def autor(im):
    """Clave de independencia: el autor normalizado; sin autor, la fuente entera cuenta como uno solo."""
    a = (im.get("autor") or "").strip().lower()
    a = re.sub(r'^nobody@flickr\.com \("?([^")]+)"?\)$', r"\1", a)
    return a or f"desconocido@{(im.get('fuente') or '?').lower()}"


def utiles(d):
    return [im for im in d["imagenes"] if im.get("es_el_edificio") == "si"]


# ---------- A. Dos lectores: dónde no coinciden ----------
def contraste_curador(d):
    """Lista las imágenes en que el curador automático y la lectura visual no coinciden: mide cuánto se equivoca el automático."""
    out = []
    for im in d["imagenes"]:
        c = im.get("curador") or {}; si = im.get("es_el_edificio") == "si"
        rech = c.get("rechazo")
        if rech and si and not str(rech).startswith(("descarga", "resolución")):
            out.append(dict(id=im["id"], tipo="descartada_por_error", curador=rech, lectura="es el edificio"))
        elif not rech and c and im.get("es_el_edificio") in ("no", "entorno"):
            out.append(dict(id=im["id"], tipo="aceptada_por_error", curador="aceptada", lectura=im.get("es_el_edificio") + (": " + im["nota"] if im.get("nota") else "")))
    return out


# ---------- D. Cruzar hechos ----------
def _clave(h):
    if h["tipo"] == "relacion":
        entre = tuple(h["entre"]) if h["rel"] in DIRIGIDAS else tuple(sorted(h["entre"]))
        return ("relacion", h["rel"], entre) + ((h["eje"],) if h["rel"] == "sobresale" and h.get("eje") else ())      # sobresalir a lo ancho y en fondo son dos hechos
    if h["tipo"] == "conteo": return ("conteo", h["parte"], h["que"])
    return (h["tipo"], h.get("parte"), h.get("que"))


def hechos(d):
    """Junta los hechos de todas las imágenes. Estado por número de fuentes independientes y contradicciones (conteos distintos o
    negaciones explícitas con `"no": true`)."""
    g = defaultdict(lambda: dict(fotos=[], autores=set(), valores=defaultdict(set), niegan=set(), construido=set()))
    for im in utiles(d):
        for h in im["hechos"]:
            k = _clave(h); e = g[k]; e["fotos"].append(im["id"])
            if h.get("no"): e["niegan"].add(autor(im)); continue
            e["autores"].add(autor(im)); e["valores"][h.get("valor")].add(autor(im))
            if im.get("vista") not in PROYECTO: e["construido"].add(autor(im))
            e.setdefault("ejemplo", h)
            if h.get("eje"): e.setdefault("ejes", defaultdict(int))[h["eje"]] += 1
    out = []
    for k, e in g.items():
        vals = {v: a for v, a in e["valores"].items() if v is not None}
        if e["niegan"] and e["autores"] or len(vals) > 1: estado = "mina"
        elif len(e["autores"]) >= 2 and e["construido"]: estado = "cerrado"
        else: estado = "abierto"
        valor = max(vals, key=lambda v: len(vals[v])) if vals else None
        out.append(dict(clave=list(k), hecho=e.get("ejemplo") or dict(tipo=k[0]), valor=valor, estado=estado,
                        fuentes=len(e["autores"]), fotos=e["fotos"], autores=sorted(e["autores"])))
        if e.get("ejes"): out[-1]["eje"] = max(e["ejes"], key=e["ejes"].get)
    return sorted(out, key=lambda h: ({"mina": 0, "cerrado": 1, "abierto": 2}[h["estado"]], -h["fuentes"]))


def grupos_equivalentes(partes, hs):
    """Partes que las relaciones CERRADAS de igualdad o simetría hacen intercambiables (unión de conjuntos)."""
    padre = {p: p for p in partes}
    def raiz(p):
        while padre.setdefault(p, p) != p: p = padre[p]
        return p
    for h in hs:
        if h["estado"] == "cerrado" and h["clave"][0] == "relacion" and h["clave"][1] in EQUIVALENCIAS:
            a, *resto = h["clave"][2]
            for b in resto: padre[raiz(b)] = raiz(a)
    return {p: raiz(p) for p in padre}


def _celdas(im, eq):
    """Celdas (parte, uso) que una imagen cubre. «a|b» solo cubre si a y b son equivalentes (si no, no se sabe cuál es)."""
    out = set()
    for p in im["partes"]:
        ops = p.split("|")
        if len({eq.get(o, o) for o in ops}) > 1: continue
        for o in ops:
            for u in im["sirve_para"]:
                if u in USOS: out.add((eq.get(o, o), u))
    return out


# ---------- B. Seleccionar ----------
def seleccionar(d, min_fuentes=2):
    """Elige imágenes hasta que cada parte tenga `min_fuentes` autores independientes para planta y para alzado, o hasta que ninguna
    imagen añada nada. Entre las que añaden lo mismo gana la que aporta más hechos y mejor calidad. Devuelve la selección con el
    motivo de cada una, la tabla de cobertura y los huecos (la siguiente jugada)."""
    hs = hechos(d); eq = grupos_equivalentes(d["partes"], hs)
    cand = [im for im in utiles(d) if im["vista"] != "detalle"]
    cob = defaultdict(lambda: defaultdict(list))                 # (parte_canónica, uso) → autor → [ids]
    elegidas = []
    vistos = defaultdict(set)                                   # hecho → autores ya elegidos que lo ven
    def ganancia(im):
        g = 0.0; a = autor(im)
        for c in _celdas(im, eq):                               # casillas hasta min_fuentes + 1 (una de sobra para desempatar minas)
            n = len(cob[c])
            if a not in cob[c] and n <= min_fuentes: g += 2.0 if n < min_fuentes else 0.5
        g += sum(1.0 for h in im["hechos"] if a not in vistos[_clave(h)] and len(vistos[_clave(h)]) < min_fuentes)
        if g == 0: return 0.0
        return g + 0.1 * len(im["hechos"]) + 0.3 * float((im.get("curador") or {}).get("calidad") or 0.5)
    while cand:
        im = max(cand, key=ganancia); g = ganancia(im)
        if g <= 0: break
        a = autor(im); nuevas = []; nh, nc = [], []
        for h in im["hechos"]:
            if a not in vistos[_clave(h)] and len(vistos[_clave(h)]) < min_fuentes: (nuevas.append("ve que " + frase(dict(clave=list(_clave(h)), hecho=h, valor=h.get("valor")))), nh.append(frase(dict(clave=list(_clave(h)), hecho=h, valor=h.get("valor")))))
            vistos[_clave(h)].add(a)
        cand.remove(im)
        for c in sorted(_celdas(im, eq)):
            if a not in cob[c] and len(cob[c]) <= min_fuentes: nc.append(list(c)); nuevas.append(f"vista de {c[0].replace('_', ' ')} para {'la' if c[1] == 'planta' else 'el'} {c[1]}" + ("" if cob[c] else ", primera vista"))
            cob[c][a].append(im["id"])
        elegidas.append(dict(id=im["id"], vista=im["vista"], autor=im.get("autor"), motivo="; ".join(nuevas), hechos=len(im["hechos"]),
                             nuevos_hechos=nh, nuevas_casillas=nc))
    tabla, huecos = [], []
    for p in d["partes"]:
        for u in USOS:
            c = cob[(eq.get(p, p), u)]; n = len(c)
            tabla.append(dict(parte=p, uso=u, fuentes=n, fotos=[i for ids in c.values() for i in ids], via=eq.get(p, p) if eq.get(p, p) != p else None))
            if n < min_fuentes:
                huecos.append(dict(parte=p, uso=u, fuentes=n, busca=("vista desde arriba o aérea" if u == "planta" else "vista desde el suelo") + f" de «{p}»"))
    return dict(elegidas=elegidas, tabla=tabla, huecos=huecos, hechos=hs, equivalencias={p: q for p, q in eq.items() if p != q},
                contraste=contraste_curador(d), total=len(d["imagenes"]), del_edificio=len(utiles(d)))


def guardar_seleccion(caso, sel):
    json.dump(sel, open(os.path.join(caso, "seleccion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------- Dibujo de la cobertura (para la pantalla) ----------
def dibujar(caso, sel, dir_imagenes, salida, miniatura=(150, 110)):
    """Tabla dibujada: una fila por parte, una columna por uso; verde = 2 fuentes o más, ámbar = 1, rojo = ninguna; con miniaturas de
    las fotos que la sostienen. Debajo, los hechos cruzados. dir_imagenes: carpeta con <id>.<ext> (fuera del repositorio)."""
    from PIL import Image, ImageDraw, ImageFont
    def fuente(t):
        for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
            if os.path.exists(f): return ImageFont.truetype(f, t)
        return ImageFont.load_default()
    F, Fb = fuente(15), fuente(18)
    def mini(i):
        for ext in (".jpg", ".png", ".jpeg"):
            p = os.path.join(dir_imagenes, i + ext)
            if os.path.exists(p):
                im = Image.open(p).convert("RGB"); im.thumbnail(miniatura); return im
    filas = sorted({t["parte"] for t in sel["tabla"]}, key=[t["parte"] for t in sel["tabla"]].index)
    W0, Wc, Hf = 190, 3 * (miniatura[0] + 6) + 10, miniatura[1] + 44
    hs = [h for h in sel["hechos"] if h["clave"][0] in ("relacion", "conteo", "existe")][:14]
    H = 50 + Hf * len(filas) + 40 + 24 * len(hs) + 20
    L = Image.new("RGB", (W0 + Wc * len(USOS), H), "white"); dr = ImageDraw.Draw(L)
    for j, u in enumerate(USOS): dr.text((W0 + j * Wc + 8, 14), "para la " + u if u == "planta" else "para el " + u, fill="black", font=Fb)
    color = {0: (232, 90, 79), 1: (240, 180, 60)}
    for i, p in enumerate(filas):
        y = 50 + i * Hf; dr.text((8, y + 10), p.replace("_", " "), fill="black", font=Fb)
        for j, u in enumerate(USOS):
            t = next(t for t in sel["tabla"] if t["parte"] == p and t["uso"] == u); x = W0 + j * Wc
            dr.rectangle([x + 2, y + 2, x + Wc - 4, y + Hf - 4], outline=color.get(t["fuentes"], (70, 170, 90)), width=5)
            txt = f"{t['fuentes']} fuente" + ("s" if t["fuentes"] != 1 else "") + (f"  (vale lo visto de «{t['via']}»)" if t["via"] else "")
            dr.text((x + 10, y + 8), txt, fill="black", font=F)
            for k, fid in enumerate(t["fotos"][:3]):
                m = mini(fid)
                if m: L.paste(m, (x + 10 + k * (miniatura[0] + 6), y + 30))
    y = 50 + Hf * len(filas) + 14; dr.text((8, y), "Lo que dicen varias fotos a la vez:", fill="black", font=Fb); y += 28
    for h in hs:
        c = {"cerrado": (40, 140, 70), "abierto": (200, 140, 20), "mina": (200, 50, 40)}[h["estado"]]
        dr.text((12, y), f"● {frase(h)} — {h['fuentes']} fuente{'s' if h['fuentes'] != 1 else ''}, {len(h['fotos'])} fotos ({h['estado']})", fill=c, font=F); y += 24
    L.save(salida); return salida


def frase(h):
    """El hecho en palabras, sin códigos."""
    k = h["clave"]; e = h["hecho"]
    if k[0] == "relacion":
        a = " y ".join(x.replace("_", " ") for x in k[2])
        if k[1] in DIRIGIDAS and len(k[2]) == 2:
            u, v = (x.replace("_", " ") for x in k[2]); donde = {"X": " a lo ancho", "Y": " en fondo"}.get(k[3] if len(k) > 3 else None, "")
            return {"apoya_sobre": f"{u} apoya sobre {v}", "encima_de": f"{u} está por encima de {v}", "detras_de": f"{u} está detrás de {v}", "delante_de": f"{u} está delante de {v}",
                    "mas_alto_que": f"{u} llega más alto que {v}", "mas_bajo_que": f"{u} llega menos alto que {v}", "sobresale": f"{u} sobresale de {v} por los dos lados{donde}"}[k[1]]
        return {"simetria": f"{a} son simétricas", "igual": f"{a} son iguales", "paralelo": f"{a} son paralelas",
                "concentrico": f"{a} tienen el mismo centro", "perpendicular": f"{a} son perpendiculares"}.get(k[1], f"{a}: {k[1]}")
    if k[0] == "conteo": return f"{k[1].replace('_', ' ')}: {h['valor']} {k[2]}"
    return f"{(k[1] or '').replace('_', ' ')}: {e.get('que', '')}".strip(": ")
