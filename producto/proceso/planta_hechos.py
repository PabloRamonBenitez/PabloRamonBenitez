"""Aplicar a la planta los hechos cruzados entre fotos (docs/SPEC_FUSION_FUENTES.md, paso D). Sirve para cualquier edificio.

Entrada: la planta (planta_cubiertas.json), los hechos de seleccion.json (proceso/fuentes.py) y a qué parte del edificio pertenece cada
elemento de la planta (`partes` en planta_trazados.json). Hoy aplica:

  - SIMETRÍA cerrada entre dos partes: la parte mejor vista se refleja sobre la otra. El eje no se supone: se busca el que mejor
    explica lo que SÍ se ve de la parte mal vista (sus testigos deben quedar dentro) sin invadir el suelo que se ve despejado. Si hay
    anillos concéntricos, la búsqueda parte de su centro y se anota a qué distancia de él queda el eje. Las zonas donde la copia choca
    con lo que se ve quedan marcadas como dudosas (minas de la planta).
  - Cada elemento recibe las fotos que lo sostienen: las de su parte en la tabla de cobertura y las de los hechos que lo afectan.
"""
import json, math, os
import numpy as np


def _poligono(m):
    from shapely.geometry import Polygon
    return Polygon(m).buffer(0)


def _reflejar(g, centro, th, off):
    from shapely import affinity
    n = np.array([-math.sin(math.radians(th)), math.cos(math.radians(th))]); p = np.asarray(centro) + off * n
    g = affinity.translate(g, -p[0], -p[1]); g = affinity.rotate(g, -th, origin=(0, 0)); g = affinity.scale(g, 1, -1, origin=(0, 0))
    g = affinity.rotate(g, th, origin=(0, 0)); return affinity.translate(g, p[0], p[1]), p


def _coords(g):
    g = max(getattr(g, "geoms", [g]), key=lambda x: x.area)
    return [[round(x, 2), round(y, 2)] for x, y in list(g.exterior.coords)[:-1]]


def _centro_anillos(E):
    an = [e for e in E if e["tipo"] == "grada" and e["cerrado"]]
    return tuple(np.mean([np.mean(np.array(e["m"]), 0) for e in an], 0)) if an else None


def espejo(E, partes, a, b, paso_th=2, paso_off=0.5, rango_off=15):
    """Busca el eje que refleja la parte `a` (mejor vista) sobre `b`. Devuelve el elemento nuevo, las zonas dudosas y el ajuste."""
    from shapely.ops import unary_union
    vis = lambda p: [e for e in E if partes.get(e["id"]) == p and e["tipo"] == "cubierta" and e["cerrado"]]
    fuente = unary_union([_poligono(e["m"]) for e in vis(a)]); testigo = unary_union([_poligono(e["m"]) for e in vis(b)]) if vis(b) else None
    tapado = unary_union([_poligono(e["m"]) for e in E if e["tipo"] in ("sombra", "cubierta") and e["cerrado"]])
    c = _centro_anillos(E) or tuple((np.array(fuente.centroid.coords[0]) + np.array((testigo or fuente).centroid.coords[0])) / 2)
    mejor = None
    for th in range(0, 180, paso_th):
        for off in np.arange(-rango_off, rango_off + 1e-9, paso_off):
            g, p = _reflejar(fuente, c, th, off)
            dentro = g.intersection(testigo).area / testigo.area if testigo else 0.0
            choque = g.difference(tapado).area / g.area; solape = g.intersection(fuente).area / g.area
            s = dentro - 1.5 * choque - solape
            if mejor is None or s > mejor[0]: mejor = (s, th, float(off), dentro, choque, g, p)
    s, th, off, dentro, choque, g, p = mejor
    nuevo = dict(id=f"{b}_por_simetria", nombre=f"{b.replace('_', ' ').capitalize()} (reflejo de {a.replace('_', ' ')})", tipo="cubierta",
                 cerrado=True, origen="simetria", m=_coords(g), area_m2=round(g.area, 1))
    dudas = [dict(id=f"{b}_choque{k + 1}", nombre="La copia choca con lo que se ve", tipo="dudoso", cerrado=True, origen="simetria", m=_coords(z), area_m2=round(z.area, 1))
             for k, z in enumerate(sorted(getattr(g.difference(tapado), "geoms", [g.difference(tapado)]), key=lambda z: -z.area)) if z.area > 4]
    ajuste = dict(eje_punto=[round(p[0], 2), round(p[1], 2)], eje_grados=th, testigos_dentro=round(dentro, 2), choque=round(choque, 2),
                  distancia_al_centro_de_los_anillos=round(abs(off), 1) if _centro_anillos(E) else None)
    return nuevo, dudas, ajuste


def aplicar(planta, seleccion, partes):
    E = [e for e in planta["elementos"] if e.get("origen") != "simetria"]; deducciones = []
    for h in seleccion["hechos"]:
        k = h["clave"]
        if h["estado"] != "cerrado" or k[0] != "relacion" or k[1] != "simetria": continue
        a, b = k[2]
        area = lambda p: sum(e.get("area_m2", 0) for e in E if partes.get(e["id"]) == p and e["tipo"] == "cubierta")
        if area(b) > area(a): a, b = b, a
        if area(a) == 0: continue
        nuevo, dudas, aj = espejo(E, partes, a, b)
        nuevo["fuentes"] = h["fotos"]; nuevo["ajuste"] = aj; partes[nuevo["id"]] = b
        for e in E:
            if partes.get(e["id"]) == b and e["tipo"] == "sin_ver": e["sustituido_por"] = nuevo["id"]
        E += [nuevo] + dudas
        txt = (f"{b.replace('_', ' ')} se dibuja reflejando {a.replace('_', ' ')} ({h['fuentes']} fuentes dicen que son simétricas); "
               f"lo que se ve de {b.replace('_', ' ')} queda {aj['testigos_dentro'] * 100:.0f} % dentro; el {aj['choque'] * 100:.0f} % de la copia cae sobre suelo despejado")
        deducciones.append(dict(texto=txt, estado="aplicado", fuentes=h["fotos"]))
        p0, t = np.array(aj["eje_punto"]), math.radians(aj["eje_grados"]); nrm = np.array([-math.sin(t), math.cos(t)])
        for q in sorted({partes.get(e["id"]) for e in E} - {a, b, None}):          # ¿alguna otra parte cae sobre el eje? (coherencia)
            cs = [np.mean(np.array(e["m"]), 0) for e in E if partes.get(e["id"]) == q and e["tipo"] == "cubierta" and e["cerrado"]]
            if cs:
                dist = abs((np.mean(cs, 0) - p0) @ nrm)
                if dist < 2.5: deducciones.append(dict(texto=f"{q.replace('_', ' ')} queda sobre el eje de simetría (a {dist:.1f} m): encaja con que esté entre las dos", estado="coherente", fuentes=[planta["evidencia"]]))
        if aj["distancia_al_centro_de_los_anillos"] and aj["distancia_al_centro_de_los_anillos"] > 2:
            deducciones.append(dict(texto=f"el eje de simetría pasa a {aj['distancia_al_centro_de_los_anillos']:.0f} m del centro de los anillos: "
                                    "las dos partes no están centradas en ellos. Sale de un cálculo sobre una sola vista: hay que comprobarlo con otra",
                                    estado="abierto", fuentes=[planta["evidencia"]]))
    tabla = {(t["parte"], t["uso"]): t["fotos"] for t in seleccion["tabla"]}
    for e in E:
        p = partes.get(e["id"])
        if p: e["parte"] = p; e["fuentes"] = sorted(set(e.get("fuentes", [])) | set(tabla.get((p, "planta"), [])))
    for h in seleccion["hechos"]:
        if h["estado"] == "cerrado" and h["clave"][0] == "existe":
            p = h["clave"][1]
            if not any(e.get("parte") == p for e in E) and p in seleccion.get("partes", [p]):
                deducciones.append(dict(texto=f"{p.replace('_', ' ')}: {h['hecho'].get('que')} — lo ven {h['fuentes']} fuentes y no está en la planta", estado="falta", fuentes=h["fotos"]))
    return dict(planta, elementos=E, deducciones=deducciones)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from proceso.planta_cubiertas import comparar_con_modelo, dibujar
    carpeta, ruta, salida = sys.argv[1:4]
    P = json.load(open(os.path.join(carpeta, "planta_cubiertas.json"), encoding="utf-8"))
    S = json.load(open(os.path.join(carpeta, "seleccion.json"), encoding="utf-8"))
    cfg = json.load(open(os.path.join(carpeta, "planta_trazados.json"), encoding="utf-8"))
    P = aplicar(P, S, dict(cfg.get("partes", {})))
    C = comparar_con_modelo(P, carpeta) if os.path.exists(os.path.join(carpeta, "representacion.json")) else None
    P["comparacion_modelo"] = {k: v for k, v in (C or {}).items() if k != "huella_modelo"} or None
    json.dump(P, open(os.path.join(carpeta, "planta_cubiertas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dibujar(P, ruta, salida, C)
    for d in P["deducciones"]: print("-", d["estado"], d["texto"])
    if C: print("modelo frente a planta:", P["comparacion_modelo"])
