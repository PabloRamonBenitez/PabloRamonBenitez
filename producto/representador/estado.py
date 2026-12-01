"""Estado del modelo para enseñárselo a una persona: cada pieza en verde (todas sus medidas con dos referencias independientes),
ámbar (alguna medida con una sola) o rojo (depende de algo supuesto, sin medir), dibujado en planta y en perspectiva, y explicado en frases
normales, sin códigos. Lo usa pantalla/empaquetar.py.
Uso suelto (desde producto/): python -m representador.estado casos/<edificio> SALIDA.png [ORTOFOTO.png m_por_px x0 y0]"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from representador.construir import construir, a_trimesh
from expediente.verificador import revisar, OK

COLOR = {"verde": "#2e8b57", "ambar": "#e0a100", "rojo": "#d1361c"}
DICE = {"verde": "medido con dos fuentes que coinciden", "ambar": "medido con una sola fuente", "rojo": "algo sin medir (supuesto)"}


def _ev_corta(e):
    f = e.get("fuente") or e["id"]
    if e["tipo"] == "satelite": return "la vista de satélite"
    esc = (e.get("en_bruto") or {}).get("escala") if isinstance(e.get("en_bruto"), dict) else None
    if "(" in f and ")" in f: return "una foto" + (" con personas como escala" if esc == "persona_adulta" else "") + " (" + f[f.rindex("(") + 1:f.rindex(")")].split(",")[0] + ")"
    return {"documento": "un documento"}.get(e["tipo"], "una foto")


def evaluar(carpeta):
    """Devuelve (piezas con estado y explicación, expediente). Cada pieza: nombre, estado, frases, fotos usadas, malla."""
    m, piezas, cx = construir(carpeta); ex = cx.ex
    filas, _ = revisar(ex); est = {f["cota"]["id"]: f["estado"] for f in filas}
    ev = {e["id"]: e for e in ex.evidencias}; cot = {c["id"]: c for c in ex.cotas}
    out = []
    for p in piezas:
        bien = [c for c in p["cotas"] if est.get(c) == OK]; una = [c for c in p["cotas"] if est.get(c) != OK]
        estado = "rojo" if p["supuestos"] else ("ambar" if una else "verde")
        fotos = sorted({e for c in p["cotas"] for l in ex.lecturas if l["cota"] == c for e in l["evidencias"]})
        fr = []
        def medida(c):
            x = cot[c]; n = x["nombre"][0].lower() + x["nombre"][1:]
            if x["unidad"] == "cociente": return f"{n} ({round(x['valor'] * 100)} %)"
            v = f"{x['valor']:.1f}".replace(".", ",").replace(",0", "")
            return f"{n} ({v} m)" if x["unidad"] == "m" else n
        if bien: fr.append("Confirmado con dos fuentes: " + "; ".join(medida(c) for c in bien) + ".")
        grupos = {}
        for c in una:
            ls = [l for l in ex.lecturas if l["cota"] == c]
            de = " y ".join(sorted({_ev_corta(ev[e]) for l in ls for e in l["evidencias"] if e in ev})) or None
            grupos.setdefault(de, []).append(c)
        for de, cs in grupos.items():
            if de: fr.append(f"Medido solo en {de}: " + ", ".join(medida(c) for c in cs) + ". Falta otra fuente que lo confirme.")
            else: fr.append("Sin medir, puesto a ojo: " + ", ".join(medida(c) for c in cs) + ".")
        for s_ in p["supuestos"]:
            fr.append("Sin medir: " + cx.origen[s_][1] + ".")
        out.append(dict(id=p["id"], nombre=p["nombre"], estado=estado, dice=DICE[estado], frases=fr, fotos=fotos, malla=p["malla"]))
    return out, ex


def dibujar(piezas, salida, orto=None):
    """Planta (sobre la ortofoto si se da: (ruta, m_por_px, x0_px, y0_px) del origen) y perspectiva, cada pieza de su color."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from PIL import Image
    fig = plt.figure(figsize=(13, 6.2)); a1 = fig.add_subplot(1, 2, 1); a2 = fig.add_subplot(1, 2, 2, projection="3d"); a2.computed_zorder = False
    mallas = [(p, a_trimesh(p["malla"])) for p in piezas]
    lo = np.min([t.bounds[0] for _, t in mallas], 0); hi = np.max([t.bounds[1] for _, t in mallas], 0)
    if orto:
        ruta, mpx, x0, y0 = orto; im = Image.open(ruta); W, H = im.size
        a1.imshow(im, extent=[-x0 * mpx, (W - x0) * mpx, -(H - y0) * mpx, y0 * mpx], alpha=.85)
    for p, t in sorted(mallas, key=lambda q: q[1].bounds[1][2]):            # de bajo a alto: lo alto tapa en planta
        s = t.section(plane_origin=[0, 0, t.bounds[0][2] + 0.05], plane_normal=[0, 0, 1])
        if s is not None:
            alto = t.bounds[1][2] - t.bounds[0][2]
            for e in s.discrete: a1.fill(e[:, 0], e[:, 1], fc=COLOR[p["estado"]], alpha=.12 if alto < 3 else .45, lw=2.5, ec=COLOR[p["estado"]])
        c = t.bounds.mean(0); alto = t.bounds[1][2] - t.bounds[0][2]
        if alto < 3: c = np.array([c[0], t.bounds[0][1] + 3, c[2]])                 # piezas bajas y grandes: la etiqueta en el borde
        a1.text(c[0], c[1], p["nombre"], ha="center", va="center", fontsize=10, weight="bold",
                                     bbox=dict(boxstyle="round,pad=.2", fc="white", ec="none", alpha=.8))
        a2.add_collection3d(Poly3DCollection(t.vertices[t.faces], facecolor=COLOR[p["estado"]], edgecolor=(0, 0, 0, .08), linewidths=.2, alpha=.9))
    pad = 5; a1.set_xlim(lo[0] - pad, hi[0] + pad); a1.set_ylim(lo[1] - pad, hi[1] + pad); a1.set_aspect("equal")
    a1.set_title("Planta (metros; norte arriba)"); a1.tick_params(labelsize=8)
    a2.set_xlim(lo[0], hi[0]); a2.set_ylim(lo[1], hi[1]); a2.set_zlim(0, hi[2]); a2.set_box_aspect(tuple(hi - np.array([lo[0], lo[1], 0]))); a2.view_init(22, -60)
    a2.set_title("Perspectiva"); a2.tick_params(labelsize=7)
    fig.legend(handles=[Patch(color=COLOR[k], label=DICE[k][0].upper() + DICE[k][1:]) for k in ("verde", "ambar", "rojo")], loc="lower center", ncol=3, fontsize=10, frameon=False)
    plt.tight_layout(rect=(0, .06, 1, 1)); plt.savefig(salida, dpi=110); plt.close(fig)


if __name__ == "__main__":
    pz, _ = evaluar(sys.argv[1])
    orto = (sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else None
    dibujar(pz, sys.argv[2], orto)
    for p in pz: print(p["nombre"], p["estado"], "|", " ".join(p["frases"]))
