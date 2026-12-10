"""Planta de cubiertas a partir de una vista desde arriba: el primer plano del edificio, antes que cualquier volumen.

Dos orígenes de cada línea, siempre marcados:
  - «automatico»: regiones que la imagen separa sola (sombra muy oscura, superficies muy claras, regiones cerradas entre bordes) y los
    anillos del inventario (proceso/inventario_planta.py). Se vectorizan y se pasan a metros.
  - «trazado»: contornos que alguien (el agente lector o la persona, en la pantalla) dibuja sobre la imagen porque la separación automática
    no los da limpios. Se guardan como puntos en píxeles de la imagen y se pasan a metros igual.
La planta se guarda en planta_cubiertas.json (metros, x al este, y al norte) y se dibuja como plano y sobre la foto.
También compara la planta con la huella del modelo 3D: si no coinciden, es una mina del modelo.
Uso (desde producto/): python -m proceso.planta_cubiertas casos/<edificio> ID_EVIDENCIA RUTA_IMAGEN SALIDA.png"""
import json, math, os, sys
import numpy as np, cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from expediente.formato import cargar

TIPOS = {"cubierta": "#1d5fa8", "arista": "#1d5fa8", "muro": "#16211f", "sombra": "#888888", "plataforma": "#8a6d00", "grada": "#8a6d00", "sin_ver": "#d1361c"}


def regiones(img, zona_px, k=7):
    """Separa la zona en k clases de claridad (tras suavizar por color). Devuelve el mapa de rangos (0 = lo más oscuro, k−1 = lo más claro)."""
    x0, y0, x1, y1 = zona_px; c = img[y0:y1, x0:x1]; f = 3
    g = cv2.pyrMeanShiftFiltering(cv2.resize(c, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), 12, 22)
    lab = cv2.cvtColor(g, cv2.COLOR_BGR2Lab).reshape(-1, 3).astype(np.float32); cv2.setRNGSeed(0)
    _, lb, ce = cv2.kmeans(lab, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    orden = np.argsort(ce[:, 0]); rango = np.empty(k, int); rango[orden] = np.arange(k)
    return rango[lb.reshape(g.shape[:2])].astype(np.uint8), f


def contornos(mascara, f, x0, y0, area_min_px=120, eps=2.0):
    """Contornos exteriores de una máscara (en la imagen ampliada f veces), simplificados, en píxeles de la imagen original."""
    m = cv2.morphologyEx(mascara.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); out = []
    for c in cs:
        if cv2.contourArea(c) < area_min_px * f * f: continue
        p = cv2.approxPolyDP(c, eps * f, True)[:, 0, :].astype(float); out.append((p / f + [x0, y0], cv2.contourArea(c) / f / f))
    return sorted(out, key=lambda t: -t[1])


def automaticos(img, zona_px, mpx):
    """Elementos que la imagen da sola: la sombra (lo más oscuro) y las superficies más claras."""
    R, f = regiones(img, zona_px); x0, y0 = zona_px[:2]; out = []
    for i, (p, a) in enumerate(contornos(R == 0, f, x0, y0, area_min_px=20 / mpx ** 2)):
        out.append(dict(id=f"sombra{i + 1}", nombre="Sombra", tipo="sombra", cerrado=True, px=p.tolist(), origen="automatico"))
    for i, (p, a) in enumerate(contornos(R == R.max(), f, x0, y0, area_min_px=15 / mpx ** 2)):
        out.append(dict(id=f"clara{i + 1}", nombre="Superficie clara", tipo="cubierta", cerrado=True, px=p.tolist(), origen="automatico"))
    return out


def a_metros(el, mpx, origen):
    q = dict(el); q["m"] = [[round((x - origen[0]) * mpx, 2), round(-(y - origen[1]) * mpx, 2)] for x, y in el["px"]]; return q


def _area(P):
    P = np.asarray(P); x, y = P[:, 0], P[:, 1]; return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def construir(carpeta, ev_id, ruta_img, trazados=(), nombres=None, zona_m=None, descartar=()):
    """Planta = automáticos + anillos del inventario + trazados. nombres: {id automático: (nombre, tipo)} para dar nombre a lo detectado."""
    ex = cargar(carpeta); ev = next(e for e in ex.evidencias if e["id"] == ev_id); b = ev["en_bruto"]; mpx, o = b["m_px"], b["origen_modelo_px"]
    img = cv2.imread(ruta_img); H, W = img.shape[:2]; zm = zona_m or [-22, -12, 40, 52]          # x0, y0, x1, y1 en metros
    zona = [int(o[0] + zm[0] / mpx), int(o[1] - zm[3] / mpx), int(o[0] + zm[2] / mpx), int(o[1] - zm[1] / mpx)]
    E = [e for e in automaticos(img, zona, mpx) if e["id"] not in descartar]
    for e in E:
        if nombres and e["id"] in nombres: e["nombre"], e["tipo"] = nombres[e["id"]]
    ruta = os.path.join(carpeta, "elementos.json")
    if os.path.exists(ruta):
        inv = json.load(open(ruta, encoding="utf-8"))["inventarios"].get(ev_id)
        fam = next((x for x in (inv or {}).get("elementos", []) if x["clase"] == "familia_concentrica"), None)
        if fam:
            c = fam["geom_px"]["centro"]; t = np.linspace(0, 2 * math.pi, 73)
            for k, r in enumerate(fam["geom_px"]["anillos"]):
                E.append(dict(id=f"anillo{k + 1}", nombre=f"Anillo de {r * mpx:.1f} m", tipo="grada", cerrado=True, origen="automatico",
                              px=np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)].tolist()))
    E += [dict(t, origen="trazado") for t in trazados]
    E = [a_metros(e, mpx, o) for e in E]
    for e in E:
        if e["cerrado"]: e["area_m2"] = round(_area(e["m"]), 1)
    return dict(formato=1, evidencia=ev_id, m_px=mpx, origen_px=o, zona_m=zm, elementos=E)


def comparar_con_modelo(planta, carpeta, tipos=("cubierta",)):
    """Huella del modelo 3D (lo que sobresale 3 m del suelo) frente a las cubiertas de la planta: coincidencia (IoU) en una rejilla de 0,25 m."""
    from representador.construir import construir as modelo, a_trimesh
    zm = planta["zona_m"]; paso = 0.25; nx, ny = int((zm[2] - zm[0]) / paso), int((zm[3] - zm[1]) / paso)
    def raster(polis):
        m = np.zeros((ny, nx), np.uint8)
        for P in polis:
            q = np.array([[(x - zm[0]) / paso, (zm[3] - y) / paso] for x, y in P], np.int32); cv2.fillPoly(m, [q], 1)
        return m.astype(bool)
    A = raster([e["m"] for e in planta["elementos"] if e["tipo"] in tipos and e["cerrado"]])
    _, piezas, _ = modelo(carpeta); polis = []
    for p in piezas:
        t = a_trimesh(p["malla"])
        if t.bounds[1][2] - t.bounds[0][2] < 3: continue
        s = t.section(plane_origin=[0, 0, t.bounds[0][2] + 0.05], plane_normal=[0, 0, 1])
        if s is not None: polis += [e[:, :2] for e in s.discrete]
    B = raster(polis); iou = float((A & B).sum() / max((A | B).sum(), 1))
    return dict(iou=round(iou, 3), area_planta_m2=round(float(A.sum()) * paso ** 2, 1), area_modelo_m2=round(float(B.sum()) * paso ** 2, 1),
                solo_planta_m2=round(float((A & ~B).sum()) * paso ** 2, 1), solo_modelo_m2=round(float((B & ~A).sum()) * paso ** 2, 1), huella_modelo=[np.round(p, 2).tolist() for p in polis])


def dibujar(planta, ruta_img, salida, comparacion=None):
    """Lámina: a la izquierda la planta sobre la foto; a la derecha la planta sola, como plano (línea continua = automático, discontinua = trazado)."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from PIL import Image
    zm, mpx, o = planta["zona_m"], planta["m_px"], planta["origen_px"]; im = Image.open(ruta_img); W, H = im.size
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 7.6))
    a1.imshow(im, extent=[-o[0] * mpx, (W - o[0]) * mpx, -(H - o[1]) * mpx, o[1] * mpx])
    for ax, sobre_foto in ((a1, True), (a2, False)):
        for e in planta["elementos"]:
            if e.get("sustituido_por"): continue
            P = np.array(e["m"] + ([e["m"][0]] if e["cerrado"] else [])); col = TIPOS.get(e["tipo"], "#000")
            ls = {"automatico": "-", "simetria": "-."}.get(e["origen"], "--")
            if e["origen"] == "simetria" and e["tipo"] != "dudoso": col = "#2e8b57"
            if e["tipo"] == "dudoso":
                ax.fill(P[:, 0], P[:, 1], fill=False, hatch="////", edgecolor="#d1361c", lw=0.8)
                continue
            if e["tipo"] == "sombra":
                if not sobre_foto: ax.fill(P[:, 0], P[:, 1], color="#bbbbbb", alpha=.35, lw=0)
                continue
            if not sobre_foto and e["tipo"] == "cubierta": ax.fill(P[:, 0], P[:, 1], color=col, alpha=.07, lw=0)
            ax.plot(P[:, 0], P[:, 1], ls, color="#ffe600" if sobre_foto and e["tipo"] != "sin_ver" and e["origen"] != "simetria" else col, lw=2.2 if e["tipo"] in ("cubierta", "muro", "sin_ver") else 1.1)
            if not sobre_foto and e["tipo"] in ("cubierta", "sin_ver") and e["cerrado"]:
                c = P[:-1].mean(0); arriba = e["tipo"] == "sin_ver"
                ax.text(c[0], P[:, 1].max() + 1.2 if arriba else c[1], e["nombre"] + ("" if arriba else f"\n{e['area_m2']:.0f} m²"), ha="center", va="center", fontsize=8.5, color=col,
                        bbox=dict(boxstyle="round,pad=.15", fc="white", ec="none", alpha=.75))
        if comparacion and not sobre_foto:
            for P in comparacion["huella_modelo"]:
                P = np.array(P + [P[0]]); ax.plot(P[:, 0], P[:, 1], ":", color="#d1361c", lw=2)
        ax.set_xlim(zm[0], zm[2]); ax.set_ylim(zm[1], zm[3]); ax.set_aspect("equal"); ax.tick_params(labelsize=8)
    a1.set_title("Planta de cubiertas sobre la vista de satélite"); t2 = "Planta de cubiertas (metros, norte arriba)"
    if comparacion: t2 += f"\nRojo punteado: huella del modelo 3D actual. Coincide un {comparacion['iou'] * 100:.0f} % con las cubiertas"
    a2.set_title(t2, fontsize=10.5); plt.subplots_adjust(top=.9); a2.grid(color="#dddddd", lw=.5)
    fig.text(0.5, 0.015, "Continua: lo ha sacado el programa solo.   Discontinua: trazado leyendo la imagen.   Verde de puntos y rayas: deducido de varias fotos (simetría).   Rayado rojo: la deducción choca con lo que se ve.   Gris: sombra.",
             ha="center", fontsize=9.5)
    plt.tight_layout(rect=(0, .035, 1, .97)); plt.savefig(salida, dpi=105); plt.close(fig)


if __name__ == "__main__":
    carpeta, ev, ruta, salida = sys.argv[1:5]
    cfg = json.load(open(os.path.join(carpeta, "planta_trazados.json"), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, "planta_trazados.json")) else {}
    P = construir(carpeta, ev, ruta, cfg.get("trazados", ()), {k: tuple(v) for k, v in cfg.get("nombres", {}).items()}, cfg.get("zona_m"), cfg.get("descartar", ()))
    C = comparar_con_modelo(P, carpeta) if os.path.exists(os.path.join(carpeta, "representacion.json")) else None
    P["comparacion_modelo"] = {k: v for k, v in (C or {}).items() if k != "huella_modelo"} or None
    json.dump(P, open(os.path.join(carpeta, "planta_cubiertas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dibujar(P, ruta, salida, C)
    print(len(P["elementos"]), "elementos:", sum(e["origen"] == "automatico" for e in P["elementos"]), "automáticos,", sum(e["origen"] == "trazado" for e in P["elementos"]), "trazados")
    if C: print("modelo frente a planta:", P["comparacion_modelo"])
