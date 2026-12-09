"""Medir un volumen visto en esquina en fotos reales (docs/DOCUMENTACION_PRODUCTO.md, apartado 14). Para cada foto de `cajas.json`:
  1. las dos caras señaladas a grandes rasgos se afinan contra los bordes de la imagen; si el pie no se ve, se traza hacia las fugas;
  2. los puntos de fuga salen de todas las líneas de cada cara; con ellos, el eje y la focal de la cámara (dos o tres puntos de fuga);
  3. la escala entra por lo que se sepa: el ANCHO de la cara de frente (del tablero), o el MÓDULO DE PLANTA leído en otra foto de la
     misma pieza (cuando la cara de ancho conocido se ve demasiado de canto para fiarse de ella);
  4. cada cara se pone de frente y se lee su ritmo: cada cuánto se repiten las plantas y los vanos.
Lo que sale va a `cajas_lecturas.json` con el contrato de medida del tablero. Las fotos no se guardan: solo su nombre y los puntos.

cajas.json: {"cajas": [{"foto": "nombre.jpg", "epoca": "…", "pieza": id, "frente_px": [4 esquinas], "lado_px": [4 esquinas],
                        "pie_oculto": false, "escala": "ancho" | "planta"}]}       esquinas: abajo-izq, abajo-der, arriba-der, arriba-izq
Uso (desde producto/): python -m legado.proceso_antiguo.leer_cajas casos/<proyecto> <carpeta de imágenes>"""
import json, os, sys
import numpy as np, cv2


def modulo_del_plano(gris_plano, caja_px, m_px, aumento=4):
    """El despiece de una pieza tal como está dibujado en un plano a escala: cada cuánto se repite, en alto. caja_px: [x0, y0, x1, y1]."""
    from legado.proceso_antiguo.entre_fotos import ritmo
    x0, y0, x1, y1 = [int(v) for v in caja_px]; t = cv2.resize(gris_plano[y0:y1, x0:x1], None, fx=aumento, fy=aumento, interpolation=cv2.INTER_CUBIC)
    r = ritmo(t, aumento / m_px)["en_alto"]; paso = m_px / aumento
    return None if not r else (r["fino_m"] - paso, r["fino_m"] + paso)


def leer(caja, gris, ancho=None, modulo_ref=None, px_por_m=10.0, de_donde=None):
    """ancho: (mín, máx) de la cara de frente, si se usa como escala. modulo_ref: (mín, máx) de la altura de planta, si la escala es esa."""
    from proceso.abatir import ajustar_a_bordes, caras_por_fugas, medir_caja_con_lineas, medir_caja
    from legado.proceso_antiguo.entre_fotos import cara_de_frente, ritmo
    if caja.get("pie_oculto"): F, L = caras_por_fugas(gris, caja["frente_px"], caja["lado_px"])
    else: F, L = ajustar_a_bordes(gris, caja["frente_px"])[0], ajustar_a_bordes(gris, caja["lado_px"])[0]
    w = ancho or (1.0, 1.0); M = medir_caja_con_lineas(gris, F, L, sum(w) / 2, (w[1] - w[0]) / 2); H0, D0 = M["alto"]["valor"], M["fondo"]["valor"]
    minimo = 0.6 if ancho else 0.012 * H0
    if not ancho: px_por_m = 600.0 / H0                           # sin escala todavía: la cara se pone de frente a un tamaño cómodo y el ritmo se mide en proporción
    rf, rl = ritmo(cara_de_frente(gris, F, sum(w) / 2, H0, px_por_m), px_por_m, minimo), ritmo(cara_de_frente(gris, L, D0, H0, px_por_m), px_por_m, minimo)
    planta = (rl["en_alto"] or rf["en_alto"]) if caja.get("escala") == "planta" else (rf["en_alto"] or rl["en_alto"])
    # ¿aguanta la lectura si se calcula de otra manera igual de válida (solo con las esquinas, sin las líneas de dentro)? Si la proporción
    # fondo/alto cambia más de lo que dice su propio margen, la foto no da una medida: da una pista, y así se entrega
    k = M["fondo_por_alto"]
    try: otra = medir_caja(F, L, (gris.shape[1], gris.shape[0]), sum(w) / 2, n=60); k2 = otra["fondo"]["valor"] / otra["alto"]["valor"]
    except ValueError: k2 = None
    inestable = k2 is None or not (0.9 * k["min"] <= k2 <= 1.1 * k["max"])
    out = dict(foto=caja["foto"], pieza=caja["pieza"], epoca=caja.get("epoca"), tipo=M["tipo"], inestable=bool(inestable), fondo_por_alto=[round(k["valor"], 3), None if k2 is None else round(k2, 3)], focal_px=round(M["focal_px"]), eje_de_camara_px=M["eje_de_camara_px"], lineas=M["lineas"],
               frente_px=np.round(F, 1).tolist(), lado_px=np.round(L, 1).tolist())
    if caja.get("escala") == "planta":
        if not planta or not modulo_ref: return dict(out, error="no se lee el ritmo de plantas en esta foto, o no hay con qué compararlo")
        # se compara el ritmo más menudo (el despiece), que es el que no tiene la duda de la planta y su mitad
        paso = 1.0 / px_por_m; mio = planta["fino_m"]; fac = [modulo_ref[0] / (mio + paso), modulo_ref[1] / (mio - paso)]
        out.update(escala="despiece de la fachada, leído en " + (de_donde or "otra fuente"), fondo=dict(valor=k["valor"] * H0 * sum(modulo_ref) / 2 / mio, min=k["min"] * H0 * fac[0], max=k["max"] * H0 * fac[1]),
                   fondo_en_plantas=round(k["valor"] * H0 / planta["cada_m"], 2))
    else:
        out.update(escala="ancho de la cara de frente", fondo=M["fondo"], alto_visible=M["alto"], fondo_en_plantas=round(D0 / planta["cada_m"], 2) if planta else None,
                   planta=dict(ambiguo=planta.get("ambiguo", False), fino_m=planta["fino_m"], cada_m=planta["cada_m"], min=(planta["cada_m"] - 1 / px_por_m) * w[0] / (sum(w) / 2), max=(planta["cada_m"] + 1 / px_por_m) * w[1] / (sum(w) / 2), plantas_visibles=round(H0 / planta["cada_m"], 1)) if planta else None,
                   vanos=rf["a_lo_ancho"])
    return out


def leer_proyecto(carpeta, dir_imagenes):
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")); C = lee("cajas.json")["cajas"]; V = {(v["pieza"], v["variable"]): v for v in lee("tablero_estado.json")["variables"]}
    L, M, ref = [], [], {}
    try: planos = lee("planos.json")["planos"]
    except FileNotFoundError: planos = []
    for pl in planos:                                               # un dibujo a escala manda: su despiece vale de referencia para todas las fotos de esa pieza
        gp = cv2.imread(os.path.join(dir_imagenes, pl.get("imagen", pl["id"] + ".png")), 0); lec = lee(pl["lectura"])
        if gp is None: continue
        ys = sorted(n["y"] for n in lec.get("niveles", []) if n.get("estado") == "cuadra")
        for pieza, (x0, y0, x1, y1) in pl["piezas"].items():
            y1 = y1 if y1 is not None else next((y for y in ys if y > y0 + 20), None)      # si su pie no se ve en el dibujo, hasta el primer nivel acotado
            mod = modulo_del_plano(gp, [x0, y0, x1, y1], lec["escala"]["m_px"]) if y1 else None
            if mod: ref[pieza] = (mod, ("proyecto:" if pl.get("proyecto") else "") + f"plano@{pl['id']}", "el plano «" + pl["id"].replace("_", " ") + "»")
    for c in sorted(C, key=lambda c: c.get("escala") == "planta"):                 # primero las que traen escala propia; las que la toman de otra foto, después
        g = cv2.imread(os.path.join(dir_imagenes, c["foto"]), 0)
        if g is None: L.append(dict(foto=c["foto"], pieza=c["pieza"], error="no está la imagen")); continue
        w = V.get((c["pieza"], "W")); sabe = w and w["min"] is not None and w["estado"] in ("acotada", "cerrada")
        try:
            if c.get("escala") == "planta": r = leer(c, g, (w["min"], w["max"]) if sabe else None, ref.get(c["pieza"], (None,))[0], de_donde=ref.get(c["pieza"], (0, 0, None))[2])
            elif not sabe: r = dict(foto=c["foto"], pieza=c["pieza"], error="el tablero no sabe todavía el ancho de esa cara")
            else: r = leer(c, g, (w["min"], w["max"]))
        except ValueError as e: r = dict(foto=c["foto"], pieza=c["pieza"], error=str(e))
        L.append(r)
        if r.get("error"): continue
        apoyo = sorted(set(w["mecanismos"]) - {"convenio"}) if sabe else []
        if r.get("planta"): ref.setdefault(c["pieza"], ((r["planta"]["fino_m"] - 0.1, r["planta"]["fino_m"] + 0.1), f"caja@{c['foto']}", "la foto " + c["foto"]))
        if c.get("escala") == "planta": apoyo = sorted(set(apoyo) | {ref[c["pieza"]][1]})
        if r.get("alto_visible") and not c.get("pie_oculto"):       # el alto de lo que se ve de la pieza, del pie que asoma a su coronación
            h = r["alto_visible"]; M.append(dict(id=f"{c['foto']}:{c['pieza']}.H", pieza=c["pieza"], variable="H", min=round(h["min"], 2), max=round(h["max"], 2), valor=round(h["valor"], 2), fuente=os.path.splitext(c["foto"])[0],
                                                 metodo="caja_en_esquina", lector="leer_cajas", mecanismo=f"caja@{c['foto']}", apoyada_en=apoyo, epoca=c.get("epoca"), supuesto=bool(r.get("inestable"))))
        f = r["fondo"]; M.append(dict(id=f"{c['foto']}:{c['pieza']}.D", pieza=c["pieza"], variable="D", min=round(f["min"], 2), max=round(f["max"], 2), valor=round(f["valor"], 2), fuente=os.path.splitext(c["foto"])[0],
                                      metodo="caja_en_esquina", lector="leer_cajas", mecanismo=f"caja@{c['foto']}", apoyada_en=apoyo, epoca=c.get("epoca"), supuesto=bool(r.get("inestable"))))
    json.dump(dict(formato=1, lecturas=L, medidas=M), open(os.path.join(carpeta, "cajas_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    return L, M


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    L, M = leer_proyecto(sys.argv[1], sys.argv[2])
    for r in L:
        if r.get("error"): print(f"  {r['foto']}: NO — {r['error']}"); continue
        f = r["fondo"]; print(f"  {r['foto']} ({r['tipo']}; escala: {r['escala']}){' — NO FIABLE (' + r.get('motivo', 'cambia al calcularla de otra forma') + '); entra como supuesto' if r['inestable'] else ''}: fondo {f['valor']:.1f} m ({f['min']:.1f} a {f['max']:.1f}); {r['fondo_en_plantas']} plantas de fondo"
                              + (f"; planta cada {r['planta']['cada_m']} m, {r['planta']['plantas_visibles']} visibles; alto visible {r['alto_visible']['valor']:.1f} m ({r['alto_visible']['min']:.1f} a {r['alto_visible']['max']:.1f})" if r.get("planta") else ""))
