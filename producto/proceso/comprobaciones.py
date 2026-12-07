"""Las COMPROBACIONES que tienen que pasar solas, sin que nadie mire, antes de enseñar un volumen. Sirve para cualquier edificio.

Cada comprobación nace de un error que Pablo tuvo que encontrar a ojo (proceso/correcciones.json dice de cuál). La regla del proyecto
(CLAUDE.md): un error que señala Pablo no se arregla en el edificio, se convierte en una comprobación que corre en todos los edificios.

Las que hay:
  alzados_devueltos   el volumen, mirado desde cada vista, tiene que dar lo trazado en esa vista (lo que sale de las fotos). Si se sale o
                      no llega, el fallo está en el paso de las vistas al volumen, no en los datos.
  barrido_entre_formas  un barrido que pasa de una sección a otra distinta se inventa la superficie de en medio y dobla las rectas.
  formas_inventadas   trazos «construidos» o «supuestos» que ninguna foto ha visto (la cadena de mando también lo dice).
  bordes_de_fotos     cada borde marcado en una foto con cámara, contra la arista del volumen en esa cámara (recto con recto).
  escala_con_objetos  una medida sacada de personas o coches cuando hay medidas de Google Earth que ya la dan.
Cada una devuelve hallazgos {comprobacion, pieza, vista, que, numero, donde, gravedad: "falla" | "aviso"}.
Uso (desde producto/): python -m proceso.comprobaciones [casos/<edificio> …]   (sin carpetas: todos los casos con tres_vistas.json)"""
import json, os, sys
import numpy as np

RES = 0.05                                  # metros por píxel al comparar una vista con lo trazado
TOLERANCIA = 0.30                           # metros: lo que puede salirse o quedarse corto un volumen de su trazo (además del 1,5 %)


def _lee(carpeta, nombre):
    r = os.path.join(carpeta, nombre); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else None


def _hallazgo(comprobacion, que, gravedad="falla", **k): return dict(comprobacion=comprobacion, que=que, gravedad=gravedad, **k)


# ---------- el volumen devuelve sus propios alzados ----------
def _trazos_de_pieza(p):
    """Los contornos que la vista de la pieza tiene que dar: los que la construyen (recortes, guías, sección, el trazo de una extrusión) y
    los que declara para comprobarse ("contornos": lo que las fotos dicen de ella aunque no se use para construirla). Las bases de un cono
    no cuentan: son el borde de la pieza en un plano, no su contorno visto."""
    n = list(p.get("recortes", [])) + list(p.get("guias", [])) + [p.get("trazo")]
    s = p.get("seccion"); n += [s] if isinstance(s, str) else [x["trazo"] for x in s or []]
    return [x for x in dict.fromkeys(n) if x]


def _malla_de(m):
    g = m.to_mesh(); return np.asarray(g.vert_properties, float)[:, :3], np.asarray(g.tri_verts, np.int64)


def _mascara(P, lo, n):
    import cv2
    M = np.zeros((n[1], n[0]), np.uint8); cv2.fillPoly(M, [np.round((np.asarray(P) - lo) / RES).astype(np.int32)], 1); return M.astype(bool)


def alzados_devueltos(doc, tolerancia=TOLERANCIA):
    """Para cada pieza y cada vista en la que tiene contornos sacados de fotos (no construidos, no líneas sueltas): la vista del volumen
    de la pieza contra la intersección de sus contornos en esa vista. Devuelve los hallazgos (uno por pieza y vista que no cuadra) y la
    lista completa de lo medido."""
    import cv2
    from .tres_vistas import trazo, solido_de_pieza, marco_de_pieza, marco_de_vista, paso_de_marco, EJES, _tipo
    T = doc.get("trazos", {}); lineas = set(doc.get("lineas", [])); hallazgos, medido = [], []
    for p in doc.get("piezas", []):
        if p.get("copia_de"): continue
        por_vista = {}                                                           # (vista, grupo): los que construyen se cruzan; cada contorno va solo
        for n in _trazos_de_pieza(p):
            t = T.get(n)
            if not t or t.get("construido") or n in lineas or len(t.get("puntos", [])) < 3: continue
            por_vista.setdefault((t["vista"], "construyen"), []).append(n)
        for n in p.get("contornos", []):
            t = T.get(n)
            if t and len(t.get("puntos", [])) >= 3: por_vista[(t["vista"], n)] = [n]
        if not por_vista: continue
        try: solido = solido_de_pieza(doc, p)
        except Exception as e:
            hallazgos.append(_hallazgo("alzados_devueltos", f"la pieza no se puede construir: {e}", pieza=p["id"])); continue
        for (vista, _), nombres in por_vista.items():
            tipo = _tipo(doc, vista); i, j = EJES[tipo]
            M = solido.transform(paso_de_marco(doc, marco_de_pieza(doc, p), marco_de_vista(doc, vista))); V, F = _malla_de(M)
            Q = [trazo(doc, n)[0] for n in nombres]; P2 = V[:, [i, j]]
            lo = np.minimum(P2.min(0), np.vstack(Q).min(0)) - 1.0; hi = np.maximum(P2.max(0), np.vstack(Q).max(0)) + 1.0
            n = np.ceil((hi - lo) / RES).astype(int) + 1
            if n[0] * n[1] > 4e7: continue
            from .comparar_foto import pintar_triangulos
            proy = pintar_triangulos(np.zeros((n[1], n[0]), np.uint8), (P2[F] - lo) / RES).astype(bool)
            traz = np.ones_like(proy)
            for q in Q: traz &= _mascara(q, lo, n)
            dentro_t = cv2.distanceTransform((~traz).astype(np.uint8), cv2.DIST_L2, 5) * RES        # distancia a lo trazado
            dentro_p = cv2.distanceTransform((~proy).astype(np.uint8), cv2.DIST_L2, 5) * RES        # distancia al volumen
            sale = float(dentro_t[proy & ~traz].max()) if (proy & ~traz).any() else 0.0
            falta = float(dentro_p[traz & ~proy].max()) if (traz & ~proy).any() else 0.0
            u = (proy | traz).sum(); iou = float((proy & traz).sum() / u) if u else 1.0
            tam = float(np.ptp(np.vstack(Q), axis=0).max()); tope = max(tolerancia, 0.015 * tam)
            r = dict(pieza=p["id"], vista=vista, trazos=nombres, solape=round(iou, 3), se_sale_m=round(sale, 2), no_llega_m=round(falta, 2)); medido.append(r)
            if sale > tope or falta > tope:
                def donde(mascara, dist):
                    ys, xs = np.nonzero(mascara); k = int(np.argmax(dist[ys, xs])); return [round(float(lo[0] + xs[k] * RES), 2), round(float(lo[1] + ys[k] * RES), 2)]
                partes = []
                if sale > tope: partes.append(f"el volumen se sale de lo trazado hasta {sale:.2f} m (en {donde(proy & ~traz, dentro_t)})")
                if falta > tope: partes.append(f"no llega a lo trazado por {falta:.2f} m (en {donde(traz & ~proy, dentro_p)})")
                hallazgos.append(_hallazgo("alzados_devueltos", "; ".join(partes) + f"; solape {iou * 100:.0f} %", pieza=p["id"], vista=vista, numero=round(max(sale, falta), 2),
                                           trazos=nombres))
    return hallazgos, medido


# ---------- reglas sobre cómo se construye ----------
def barrido_entre_formas(doc):
    out = []
    for p in doc.get("piezas", []):
        s = p.get("seccion")
        if p.get("modo") == "barrido" and isinstance(s, list) and len({x["trazo"] for x in s}) > 1:
            out.append(_hallazgo("barrido_entre_formas", "barrido que pasa de una sección a otra distinta: se inventa la superficie de en medio y dobla las rectas; "
                                 "si la pieza tiene bordes rectos, usar «cono» (del vértice a la base, rectas) o una sola sección", pieza=p["id"], gravedad="aviso"))
    return out


def formas_inventadas(doc):
    from .cadena import formas_inventadas as fi
    return [_hallazgo("formas_inventadas", f"usa formas que ninguna foto ha visto: {', '.join(f['trazos'])}", pieza=f["pieza"], gravedad="aviso") for f in fi(doc)]


def bordes_de_fotos(carpeta, doc):
    from .cadena import revisar_bordes
    return [_hallazgo("bordes_de_fotos", f"borde «{b['borde']}» de {b['foto']}: " + "; ".join(b["diferencias"]), vista=b["foto"]) for b in revisar_bordes(carpeta, doc) if b["diferencias"]]


def escala_con_objetos(carpeta):
    """Medidas sacadas de personas, coches o puertas cuando el edificio ya tiene medidas de Google Earth: la escala tiene que salir de ahí."""
    T = _lee(carpeta, "tablero.json") or {}; G = _lee(carpeta, "google_earth.json")
    if not G: return []
    m = [x for x in T.get("medidas", []) if "objeto" in str(x.get("metodo", "")) or "objetos" in str(x.get("fuente", ""))]
    return [_hallazgo("escala_con_objetos", f"{len(m)} medidas sacadas de objetos (personas, coches) habiendo medidas de Google Earth: la escala tiene que salir de Google",
                      numero=len(m))] if m else []


def todas(carpeta):
    """Todas las comprobaciones de un caso. Devuelve {"hallazgos": [...], "alzados": [lo medido por pieza y vista], "resumen"}."""
    doc = _lee(carpeta, "tres_vistas.json"); H, A = [], []
    if doc:
        h, A = alzados_devueltos(doc); H += h + barrido_entre_formas(doc) + formas_inventadas(doc)
        try: H += bordes_de_fotos(carpeta, doc)
        except Exception as e: H.append(_hallazgo("bordes_de_fotos", f"no se han podido revisar: {e}", gravedad="aviso"))
    H += escala_con_objetos(carpeta)
    return dict(hallazgos=H, alzados=A, resumen=dict(fallan=sum(h["gravedad"] == "falla" for h in H), avisos=sum(h["gravedad"] == "aviso" for h in H)))


def frases(nombre, R):
    out = [f"{nombre}: {R['resumen']['fallan']} fallan, {R['resumen']['avisos']} avisos."]
    for h in R["hallazgos"]:
        out.append(f"  [{h['gravedad']}] {h['comprobacion']}" + (f" · {h['pieza']}" if h.get("pieza") else "") + (f" · {h['vista']}" if h.get("vista") else "") + f": {h['que']}")
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpetas = sys.argv[1:] or sorted(os.path.join("casos", c) for c in os.listdir("casos") if os.path.exists(os.path.join("casos", c, "tres_vistas.json")))
    for c in carpetas:
        R = todas(c); json.dump(R, open(os.path.join(c, "comprobaciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for f in frases(os.path.basename(c.rstrip("/")), R): print(f)
