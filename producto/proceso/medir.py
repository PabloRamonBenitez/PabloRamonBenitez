"""MEDIR: de las marcas del lector al documento de tres vistas, sin cuentas a mano (specs/E8; la etapa «medir» del camino, specs/A1).

El lector solo entrega píxeles y dice qué es cada cosa (marcas.json):
  {"nombre", "google": [{"id", "pieza", "que": "diametro"|"ancho"|…, "metros"}],
   "piezas": [{"id", "forma": "redonda"|"prisma", "vuelo"?}],
   "suelo": {"pieza", "borde": "abajo"},                     el borde que está en el suelo (cota 0)
   "origen": {"imagen", "punto": [u, v]},                    dónde está el origen del lugar en la imagen de arriba
   "imagenes": [{"id", "tipo": "satelite"|"foto", "tamano", "norte": "arriba"?, "escala_de"?,
                 "bordes": [{"pieza", "que": "contorno"|"anillo_arriba"|"anillo_abajo"|"arista_arriba", "lado"?, "puntos": [[u, v]…]}]}]}
Todo lo demás lo hace el programa:
  1. el satélite: su escala sale de una medida de Google de una pieza redonda que se ve desde arriba (el diámetro del círculo que se
     ajusta a su contorno); con el origen y el norte arriba, es la planta de cubiertas;
  2. cada foto: su cámara sale de los anillos de los cuerpos redondos (proceso/revolucion.py: con un radio conocido —Google— y una cota
     conocida —el suelo—, la foto mide la cota y el radio de los demás anillos, con su margen);
  3. de cada pieza redonda: su centro y su radio, del satélite si se ve desde arriba y si no, de las fotos; sus cotas, la mediana de lo
     que miden las fotos; el borde que nadie mide, donde empieza o acaba la pieza de encima o de debajo (se apoya en ella);
  4. de cada prisma: su planta, del satélite; su altura, de sus aristas de arriba en las fotos, llevadas por su rayo al plano vertical
     de ese lado de la planta.
Nada depende del edificio."""
import json, math, sys, os
import numpy as np


def _circulo(P):
    """Círculo que mejor pasa por unos puntos (ajuste algebraico): (centro, radio)."""
    P = np.asarray(P, float); A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:2]; return c, float(math.sqrt(max(x[2] + c @ c, 0.0)))


def _circulo_px(c, r, n=96):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.round(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 3).tolist()


def de_marcas(M):
    """Las marcas del lector (ver arriba) → el documento de tres vistas (formato de proceso/tres_vistas.py)."""
    piezas = {p["id"]: p for p in M["piezas"]}; redondas = [k for k, p in piezas.items() if p.get("forma") == "redonda"]
    G = {g["pieza"]: g for g in M.get("google", []) if g.get("pieza")}
    sat = next((im for im in M["imagenes"] if im.get("tipo") == "satelite"), None)
    if sat is None: raise ValueError("falta la imagen de arriba (satélite): sin ella no hay planta")
    if sat.get("norte", "arriba") != "arriba": raise ValueError("la imagen de arriba tiene que tener el norte arriba")
    # ---- 1. el satélite: escala de una medida de Google de una pieza redonda vista desde arriba ----
    contornos = {b["pieza"]: b["puntos"] for b in sat["bordes"] if b.get("que") == "contorno"}
    circ_px = {k: _circulo(contornos[k]) for k in redondas if k in contornos}
    ref = next((k for k in circ_px if k in G and G[k].get("que") in ("diametro", "diámetro")), None)
    if ref is None: raise ValueError("ninguna medida de Google da la escala del satélite: hace falta el diámetro de una pieza redonda que se vea desde arriba")
    c_ref, r_ref = circ_px[ref]; s = float(G[ref]["metros"]) / (2 * r_ref)          # metros por píxel del satélite
    o = np.asarray((M.get("origen") or {}).get("punto") or sat.get("origen"), float)
    a_m = lambda P: np.c_[(np.asarray(P, float)[:, 0] - o[0]) * s, -(np.asarray(P, float)[:, 1] - o[1]) * s]
    a_px = lambda X: np.c_[o[0] + np.asarray(X, float)[:, 0] / s, o[1] - np.asarray(X, float)[:, 1] / s]
    vistas = {"planta": dict(tipo="planta", fuente=f"{sat['id']} (imagen de arriba)", archivo=f"{sat['id']}.png", tamano=sat.get("tamano"),
                             escala=dict(de=f"google:{G[ref].get('id', ref)}", puntos=[[float(c_ref[0] - r_ref), float(c_ref[1])], [float(c_ref[0] + r_ref), float(c_ref[1])]],
                                         metros=float(G[ref]["metros"]), mecanismo="google_earth", nota=f"el diámetro de «{ref}» visto desde arriba"),
                             ancla=dict(punto=o.tolist(), vale=[0.0, 0.0]))}
    centro = {k: a_m([c])[0] for k, (c, r) in circ_px.items()}; radio_sat = {k: r * s for k, (c, r) in circ_px.items()}
    eje = centro[max(radio_sat, key=radio_sat.get)] if radio_sat else np.zeros(2)       # el eje: el del cuerpo redondo más grande visto desde arriba
    # ---- 2. cada foto, situada por sus anillos ----
    suelo = M.get("suelo") or {}; fotos = [im for im in M["imagenes"] if im.get("tipo") == "foto"]
    from .tres_vistas import anillos_de_foto, camara_de_foto

    sin_fijar = {}                                                                   # radios medidos, los fije o no la foto (último recurso)

    def situar(im, radios_de_otras):
        """La vista «foto» de una imagen, situada por sus anillos, y lo que mide: [(pieza, borde, cota o None, radio o None)]."""
        anillos = []
        for b in im["bordes"]:
            if not str(b.get("que", "")).startswith("anillo_") or b["pieza"] not in piezas: continue
            borde = b["que"].split("_", 1)[1]; k = b["pieza"]
            r = float(G[k]["metros"]) / 2 if k in G and G[k].get("que") in ("diametro", "diámetro") else radio_sat.get(k) or radios_de_otras.get(k)
            de = "escala" if k in G and G[k].get("que") in ("diametro", "diámetro") else "satelite" if k in radio_sat else "otras_fotos" if k in radios_de_otras else None
            a = dict(pieza=k, borde=borde, radio=(round(r, 3) if r else None), radio_de=de,  # Google (la escala), el satélite (con la escala de Google) u otras fotos
                     cota=(0.0 if (suelo.get("pieza") == k and suelo.get("borde", "abajo") == borde) else None), marcas={"puntos": b["puntos"]})
            if k in centro and np.hypot(*(centro[k] - eje)) > 0.05: a["centro"] = [round(float(x), 3) for x in centro[k] - eje]
            anillos.append(a)
        cam = dict(anillos=anillos, eje=[round(float(x), 3) for x in eje], z0=0.0,
                   escala_de=(im["escala_de"] if im.get("escala_de") else f"google:{G[ref].get('id', ref)}"))
        cam["situada_con"] = [cam["escala_de"]] + (["vista:planta"] if any(a["radio_de"] == "satelite" for a in anillos) else [])   # con qué se sitúa (specs/E6)
        v = dict(tipo="foto", fuente=f"{im['id']} (foto)", archivo=f"{im['id']}.png", tamano=im["tamano"], camara=cam)
        R = anillos_de_foto(v)
        if R.get("ambigua"): cam["rumbo_aprox"] = R["ambigua"][0]; R = anillos_de_foto(v)
        if R.get("imposible") or R.get("rumbo") is None: return v, []
        Mg = (anillos_de_foto(v, margen=True).get("margen") or {}).get("anillos") or [{}] * len(anillos)
        def fija(m, x):                                                            # un radio que la foto no fija (anillo casi de canto) no se usa
            r = m.get("radio") or {}; return not r or (r.get("max", x) - r.get("min", x)) / 2 <= 0.15 * max(abs(x), 1e-6)
        for a, x, m in zip(anillos, R["anillos"], Mg):
            if a["radio"] is None:
                rm = (m.get("radio") or {}); sin_fijar.setdefault(a["pieza"], []).append(((rm.get("max", 1e9) - rm.get("min", -1e9)) / 2, float(x["radio"])))
        return v, [(a["pieza"], a["borde"], float(x["cota"]) if a["cota"] is None else None,
                    float(x["radio"]) if a["radio"] is None and fija(m, float(x["radio"])) else None)
                   for a, x, m in zip(anillos, R["anillos"], Mg)]

    # primera vuelta: con los radios de Google y del satélite; segunda: el radio de lo que no se ve desde arriba, de las OTRAS fotos
    # (un anillo visto casi de canto, como el pie de un fuste, no fija su radio y estropea la cámara)
    primera = {im["id"]: situar(im, {}) for im in fotos}; medidas = {}
    todos = {}
    for v, L in primera.values():
        for k, _, _, r in L:
            if r is not None: todos.setdefault(k, []).append(r)
    mediana = {k: float(np.median(x)) for k, x in todos.items()}
    for im in fotos:
        v, L = primera[im["id"]]
        malos = {k: mediana[k] for k, _, _, r in L if r is not None and k in mediana and abs(r - mediana[k]) > 0.10 * mediana[k]}
        malos.update({a["pieza"]: mediana[a["pieza"]] for a in v["camara"]["anillos"]                  # el que no fijó, de las demás
                      if a["radio"] is None and a["pieza"] in mediana and not any(k == a["pieza"] and r is not None for k, _, _, r in L)})
        if malos: v, L = situar(im, malos)                                          # esa foto no fija ese radio: se lo dan las demás
        vistas["foto_" + im["id"]] = v
        for k, borde, z, r in L:
            if z is not None: medidas.setdefault((k, borde), []).append(z)
            if r is not None: medidas.setdefault((k, "radio"), []).append(r)
    # ---- 3. las piezas redondas ----
    cotas = {}
    for k in redondas:
        for borde in ("abajo", "arriba"):
            if suelo.get("pieza") == k and suelo.get("borde", "abajo") == borde: cotas[(k, borde)] = 0.0
            elif medidas.get((k, borde)): cotas[(k, borde)] = float(np.median(medidas[(k, borde)]))
    planta_m = {}
    for k in redondas:
        c = centro.get(k, eje); r = radio_sat.get(k) or (float(np.median(medidas[(k, "radio")])) if medidas.get((k, "radio")) else None)
        if r is None and sin_fijar.get(k): r = min(sin_fijar[k])[1]              # ninguna foto lo fija bien: el de menor margen (anillos_de_fotos lo compara)
        if r is None: raise ValueError(f"«{k}»: ni el satélite ni las fotos dan su radio")
        planta_m[k] = (c, r)
    prismas = [k for k, p in piezas.items() if p.get("forma") == "prisma"]
    for k in prismas:
        if k not in contornos: raise ValueError(f"«{k}»: el satélite no da su planta")
    # ---- 4. la altura de los prismas: sus aristas de arriba, llevadas por su rayo al plano de ese lado ----
    from .camara import al_plano
    for k in prismas:
        X = a_m(contornos[k]); x0, y0 = X.min(0); x1, y1 = X.max(0); zs = []
        lados = {"sur": ([0, y0, 0], [0, 1, 0]), "norte": ([0, y1, 0], [0, 1, 0]), "oeste": ([x0, 0, 0], [1, 0, 0]), "este": ([x1, 0, 0], [1, 0, 0])}
        for im in fotos:
            v = vistas["foto_" + im["id"]]
            try: P = camara_de_foto(v)
            except ValueError: continue
            for b in im["bordes"]:
                if b["pieza"] == k and b.get("que") == "arista_arriba" and b.get("lado") in lados:
                    zs += list(al_plano(P, b["puntos"], *lados[b["lado"]])[:, 2])
        if zs: cotas[(k, "arriba")] = float(np.median(zs))
    # el borde que nadie mide: donde acaba o empieza la pieza de debajo o de encima que se solapa en planta (se apoya en ella), o el suelo
    def solapan(a, b):
        if a in planta_m and b in planta_m: return np.hypot(*(planta_m[a][0] - planta_m[b][0])) < planta_m[a][1] + planta_m[b][1]
        return False
    for k in list(piezas):
        if (k, "abajo") not in cotas:
            arriba = cotas.get((k, "arriba"), 1e9)
            debajo = [cotas[(j, "arriba")] for j in piezas if j != k and (j, "arriba") in cotas and cotas[(j, "arriba")] < arriba - 0.05 and solapan(j, k)]
            cotas[(k, "abajo")] = max(debajo) if debajo else 0.0
        if (k, "arriba") not in cotas:
            abajo = cotas[(k, "abajo")]
            encima = [cotas[(j, "abajo")] for j in piezas if j != k and (j, "abajo") in cotas and cotas[(j, "abajo")] > abajo + 0.05 and solapan(j, k)]
            if not encima: raise ValueError(f"«{k}»: ninguna foto mide su borde de arriba ni hay nada encima en lo que acabe")
            cotas[(k, "arriba")] = min(encima)
    # ---- el documento ----
    trazos, doc_piezas = {}, []
    medido_en = sorted("foto_" + im["id"] for im in fotos)
    for k, p in piezas.items():
        if k in planta_m: c, r = planta_m[k]; pts = a_px(np.asarray(_circulo_px(c, r)))
        else: pts = np.asarray(contornos[k], float)
        trazos[k + "_planta"] = dict(vista="planta", puntos=np.round(pts, 2).tolist(), pieza=k, construido=k in planta_m and k not in contornos)
        q = dict(id=k, parte=k, modo="extrusion", trazo=k + "_planta", desde=round(cotas[(k, "abajo")], 3), hasta=round(cotas[(k, "arriba")], 3), medido_en=medido_en)
        if p.get("vuelo"): q["vuelo"] = True
        doc_piezas.append(q)
    for im in fotos:                                                                 # lo que no sitúa la cámara se compara con el volumen
        for i, b in enumerate(im["bordes"]):
            if b.get("que") == "arista_arriba": trazos[f"{im['id']}_{b['pieza']}_{b.get('lado', i)}"] = dict(vista="foto_" + im["id"], puntos=b["puntos"], pieza=b["pieza"])
    return dict(nombre=M.get("nombre", ""), formato=2, vistas=vistas, trazos=trazos, piezas=doc_piezas,
                nota="Sacado por proceso/medir.py de las marcas del lector, sin cuentas a mano.")


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit("uso: python -m proceso.medir marcas.json tres_vistas.json")
    json.dump(de_marcas(json.load(open(sys.argv[1], encoding="utf-8"))), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
