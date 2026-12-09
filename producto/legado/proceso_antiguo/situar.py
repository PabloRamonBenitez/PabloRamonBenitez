"""CONGELADO (06/12/2026, aprobado por Pablo): no se toca ni se enseña; sigue funcionando para no romper lo que lo usa. Ver docs/historico/AUDITORIA_5_2026-12-06.md, punto 7.

Situar una pieza respecto a otra, en UNA foto, y el reparto de trabajo entre quien mira la foto (el agente) y el algoritmo.

EL MÉTODO (sirve para cualquier edificio). Si en la foto se ve en esquina una pieza de la que el tablero ya sabe medidas y posición
(la referencia: dos de sus caras), de ella sale dónde estaba la cámara. Entonces cualquier punto de la foto es una recta en el espacio,
y si de ese punto se sabe a qué altura está (el pie de otra pieza sobre el suelo, o sobre una cubierta de cota conocida), la recta
corta ese plano en un solo sitio: esa es su posición, en metros y en las coordenadas del tablero. Es la intersección de recta y plano
de la geometría descriptiva. No hace falta una segunda foto ni que el punto esté en el plano de la referencia.

Lo que se comprueba, para no dar por bueno lo que no lo es:
  - que las dos caras señaladas encajen con las medidas que el tablero tiene de la referencia (si al volver a proyectarla no cae donde
    se señaló, o las medidas o las marcas están mal, y no se mide nada);
  - que el punto quede delante de la cámara y a una distancia razonable;
  - el margen sale de repetir el cálculo moviendo las marcas, las medidas de la referencia y la focal dentro de su error.

EL REPARTO. El algoritmo decide QUÉ hace falta (del tablero) y EN QUÉ FOTO (de la lista de fuentes), y lo pide como un encargo concreto:
«en esta foto, señala a grandes rasgos las dos caras de A y el pie de la esquina de B». El agente (una persona en la pantalla, o un
modelo que mira la foto) solo señala. El algoritmo afina lo señalado contra los bordes de la imagen, mide, comprueba y contesta a cada
encargo: aceptado, o rechazado y por qué. De cada respuesta aprende cuánto se equivoca quien señala (lo que hubo que mover sus marcas
para llevarlas al borde), y con ese error calcula los márgenes de lo que no se puede afinar. Eso queda escrito en `colaboracion`.

Archivos del proyecto: `situaciones.json` (lo que el agente ha señalado) → `situar_lecturas.json` (medidas para el tablero y
colaboración); `encargos.json` (lo que el algoritmo pide).
  {"situaciones": [{"foto": "x.jpg", "mira_desde": "delante", "epoca": "…", "senalado_por": "…", "referencia": id, "frente_px": [4], "lado_px": [4],
                    "puntos": [{"pieza": id, "punto": "pie_delante_izq", "px": [x, y], "nivel": {"pieza": id, "variable": "z" | "zt"}}]}]}
Convenio del tablero: X a lo ancho hacia la derecha mirando de frente, Y hacia atrás, Z en alto. La cara de frente es la de delante.
Uso (desde producto/): python -m legado.proceso_antiguo.situar casos/<proyecto> [carpeta de imágenes]"""
import json, math, os, sys
import numpy as np, cv2

# qué dice de la pieza cada punto que se puede señalar: (variable de posición a lo ancho, tamaño que hay que restar o None), ídem en fondo
PUNTOS = {"pie_delante_izq": (("x", None), ("y", None)), "pie_delante_der": (("x", "W"), ("y", None)),
          "pie_detras_izq": (("x", None), ("y", "D")), "pie_detras_der": (("x", "W"), ("y", "D"))}
DICHO = {"pie_delante_izq": "el pie de su esquina de delante a la izquierda", "pie_delante_der": "el pie de su esquina de delante a la derecha",
         "pie_detras_izq": "el pie de su esquina de atrás a la izquierda", "pie_detras_der": "el pie de su esquina de atrás a la derecha"}


def _comun_izq(F, L):
    F, L = np.asarray(F, float), np.asarray(L, float)
    return np.linalg.norm(F[0] - L[1]) + np.linalg.norm(F[3] - L[2]) <= np.linalg.norm(F[1] - L[0]) + np.linalg.norm(F[2] - L[3])


def esquinas_3d(c, izq, desde="delante"):
    """Las ocho esquinas señaladas (cara ancha y cara del costado) en coordenadas del tablero. c: x, W, y, D, z, zt de la referencia.
    Desde delante, la cara ancha es la de delante y lo que en la foto queda a la izquierda es lo de menor x. Desde detrás, la cara ancha
    es la trasera y la foto la enseña al revés: lo que queda a la izquierda es lo de MAYOR x. Si no se distingue, la posición sale en espejo."""
    x0, x1, y0, y1, z0, z1 = c["x"], c["x"] + c["W"], c["y"], c["y"] + c["D"], c["z"], c["zt"]
    if desde == "delante":
        F = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        L = [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)] if izq else [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]
    else:
        F = [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]
        L = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)] if izq else [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]
    return np.array(F + L, float)


def camara(F, L, caja, f, centro, desde="delante"):
    """Dónde estaba la cámara, a partir de las dos caras señaladas y las medidas de la referencia. Devuelve (K, R, t, error de encaje en px)."""
    obj = esquinas_3d(caja, _comun_izq(F, L), desde); img = np.array(list(F) + list(L), float); K = np.array([[f, 0, centro[0]], [0, f, centro[1]], [0, 0, 1.0]])
    ok, rv, tv = cv2.solvePnP(obj, img, K, None, flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok: raise ValueError("no se puede colocar la cámara con esas marcas")
    R = cv2.Rodrigues(rv)[0]; pr = (K @ (R @ obj.T + tv)).T; pr = pr[:, :2] / pr[:, 2:3]
    return K, R, tv.ravel(), float(np.sqrt(np.mean(np.sum((pr - img) ** 2, axis=1))))


def rayo_a_nivel(K, R, t, q, z0):
    """El punto del espacio que se ve en el píxel q y está a la altura z0. None si esa recta no corta ese plano delante de la cámara."""
    C = -R.T @ t; d = R.T @ np.linalg.inv(K) @ np.array([q[0], q[1], 1.0])
    if abs(d[2]) < 1e-9: return None
    lam = (z0 - C[2]) / d[2]
    return None if lam <= 0 else C + lam * d


def situar(sit, estado, tamano, f, centro, ruido_caras=0.7, ruido_punto=3.0, n=300, semilla=0, encaje_max=4.0):
    """sit: una situación (ver cabecera), con las caras ya afinadas si se pudo. estado: el informe del tablero. f, centro: la cámara sacada
    de la referencia (proceso/abatir.py). Devuelve dict(aceptado, motivo, encaje_px, puntos=[…]) y las medidas para el tablero."""
    V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}; A = sit["referencia"]
    def sabido(p, k):
        v = V.get((p, k)); return v if v and v["min"] is not None and v["estado"] in ("acotada", "cerrada") else None
    ref = {k: sabido(A, k) for k in ("x", "W", "y", "D", "z", "zt")}; faltan = [k for k, v in ref.items() if v is None]
    if faltan: return dict(aceptado=False, motivo="el tablero no sabe todavía de la referencia: " + ", ".join(faltan)), []
    desde = sit.get("mira_desde")
    if desde not in ("delante", "detras"):                          # una caja encaja igual vista desde delante que desde detrás, y si se confunde la posición sale en espejo
        return dict(aceptado=False, motivo="hay que decir desde qué lado está tomada la foto (delante o detrás): la referencia encaja igual de bien de las dos maneras, y si se confunde la posición sale en espejo"), []
    medio = lambda v: (v["min"] + v["max"]) / 2; caja0 = {k: medio(v) for k, v in ref.items()}; F0, L0 = np.asarray(sit["frente_px"], float), np.asarray(sit["lado_px"], float)
    K, R, t, encaje = camara(F0, L0, caja0, f, centro, desde)
    if encaje > encaje_max:
        return dict(aceptado=False, encaje_px=round(encaje, 1), motivo=f"las dos caras señaladas no encajan con las medidas que se tienen de la referencia (se apartan {encaje:.0f} px): o las marcas o esas medidas están mal"), []
    rng = np.random.default_rng(semilla); apoyo = sorted({m for v in ref.values() for m in v["mecanismos"]} - {"convenio"}); puntos, M = [], []
    for pt in sit.get("puntos", []):
        niv = sabido(pt["nivel"]["pieza"], pt["nivel"]["variable"])
        if pt["punto"] not in PUNTOS or not niv:
            puntos.append(dict(pieza=pt["pieza"], punto=pt["punto"], aceptado=False, motivo="no se sabe a qué altura está ese punto" if pt["punto"] in PUNTOS else "punto que el programa no conoce")); continue
        X0 = rayo_a_nivel(K, R, t, pt["px"], medio(niv)); S = []
        for _ in range(n):
            caja = {k: rng.uniform(v["min"], v["max"]) for k, v in ref.items()}
            try: Kk, Rk, tk, e = camara(F0 + rng.normal(0, ruido_caras, F0.shape), L0 + rng.normal(0, ruido_caras, L0.shape), caja, f * (1 + rng.normal(0, 0.02)), centro, desde)
            except ValueError: continue
            X = rayo_a_nivel(Kk, Rk, tk, np.asarray(pt["px"], float) + rng.normal(0, ruido_punto / 2, 2), rng.uniform(niv["min"], niv["max"]))
            if X is not None: S.append(X[:2])
        lejos = X0 is None or np.linalg.norm(X0[:2] - np.array([caja0["x"], caja0["y"]])) > 30 * max(caja0["W"], caja0["D"], caja0["zt"] - caja0["z"])
        if lejos or len(S) < n / 2:
            puntos.append(dict(pieza=pt["pieza"], punto=pt["punto"], aceptado=False, motivo="la recta de ese punto casi no corta el plano de su altura: desde esta foto no se puede situar")); continue
        S = np.array(S); lo, hi = np.percentile(S, 2.5, 0), np.percentile(S, 97.5, 0); r = dict(pieza=pt["pieza"], punto=pt["punto"], aceptado=True, donde=[round(float(X0[0]), 2), round(float(X0[1]), 2)], min=lo.round(2).tolist(), max=hi.round(2).tolist()); puntos.append(r)
        for i, (var, resta) in enumerate(PUNTOS[pt["punto"]]):
            a, b = float(lo[i]), float(hi[i])
            if resta:                                               # el punto señalado es el otro extremo de la pieza: hace falta su tamaño para saber dónde empieza
                tam = sabido(pt["pieza"], resta)
                if not tam: r.setdefault("notas", []).append(f"para saber dónde empieza hace falta su {'ancho' if resta == 'W' else 'fondo'}"); continue
                a, b = a - tam["max"], b - tam["min"]
            M.append(dict(id=f"{sit['foto']}:{pt['pieza']}.{var}:{pt['punto']}", pieza=pt["pieza"], variable=var, min=round(a, 2), max=round(b, 2), valor=round((a + b) / 2, 2), fuente=sit["foto"],
                          metodo="recta_y_plano_desde_una_referencia", lector="situar", mecanismo=f"situar@{sit['foto']}:{A}", apoyada_en=apoyo, epoca=sit.get("epoca")))
    return dict(aceptado=True, encaje_px=round(encaje, 1), puntos=puntos), M


# ---------- la colaboración: lo que el algoritmo aprende de quien señala ----------
def error_de_quien_senala(movidos_px, por_defecto=3.0):
    """Cuánto se equivoca quien señala, estimado de lo que hubo que mover sus marcas para llevarlas a los bordes de la imagen. Sin historia,
    un valor prudente. Es el error que se aplica a los puntos que no se pueden afinar (el pie de una esquina no siempre tiene borde)."""
    m = [abs(x) for x in movidos_px if x is not None]
    return por_defecto if len(m) < 4 else float(max(1.0, 1.5 * np.percentile(m, 75)))


def encargos(tablero, estado, fuentes):
    """Lo que el algoritmo le pide al agente para situar piezas: en qué foto y qué señalar exactamente. Una pieza se puede situar así si
    de ella no se sabe dónde está (a lo ancho o en fondo), hay otra que sirve de referencia (una caja con posición y medidas conocidas)
    y alguna foto las enseña a las dos. Para cada pieza se elige una foto por referencia, la de la época del proyecto antes."""
    V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}; ok = lambda p, k: V.get((p, k), {}).get("estado") in ("acotada", "cerrada")
    piezas = [p for p in tablero["piezas"] if not p.get("solo")]; nombre = {p["id"]: p.get("nombre", p["id"]) for p in piezas}; marco = {p["id"]: p.get("dentro_de") for p in piezas}
    refs = [p["id"] for p in piezas if p.get("forma") in ("prisma", "caja") and all(ok(p["id"], k) for k in ("x", "W", "y", "z", "zt"))]
    from legado.proceso_antiguo.seleccion import elegir, ya_lo_da, EJE_DICHO
    epoca = estado.get("epoca_del_proyecto"); out = []; eje_de = {"x": "X", "y": "Y"}
    for p in piezas:
        falta = [k for k in ("x", "y") if not ok(p["id"], k)]
        if not falta: continue
        sabido = ya_lo_da(estado, p["id"]); eje = "XY" if len(falta) == 2 else eje_de[falta[0]]
        cand, fuera = elegir(fuentes, p["id"], eje, epoca=epoca); no_sirven = [d["motivo"] for d in fuera if "no enseña nada" in d["motivo"]]
        hecho = False
        for A in sorted([a for a in refs if a != p["id"]], key=lambda a: a != marco.get(p["id"])):          # su marco, antes que cualquier otra referencia
            ve = lambda im, q: any(q in parte.split("|") for parte in im.get("partes", []))
            con_ref = [c for c in cand if ve(c["im"], A) and c["im"].get("vista") in ("suelo", "aerea_oblicua")]      # para situar por recta y plano hace falta ver también la referencia
            if not con_ref: continue
            c = con_ref[0]; sin_fondo = not ok(A, "D")
            out.append(dict(id=f"situar:{p['id']}:{A}", pieza=p["id"], referencia=A, foto=c["fuente"], otras=[x["fuente"] for x in con_ref[1:3]], falta=falta, ya_situada=sabido, porque=c["porque"], no_sirven=no_sirven,
                            marcar=[f"las dos caras de {nombre[A]} que se ven en esquina, a grandes rasgos (cuatro esquinas cada una)", f"{DICHO['pie_delante_izq']} de {nombre[p['id']]}, o la esquina de su pie que se vea"],
                            aviso=f"antes hay que medir el fondo de {nombre[A]} (se puede en esta misma foto)" if sin_fondo else None,
                            texto=f"{nombre[p['id']]}: " + (f"ya está situada {'; '.join(sabido)}. " if sabido else "") + f"Falta situarla {' y '.join(EJE_DICHO[eje_de[k]] for k in falta)}. "
                                  + f"La fuente que mejor lo da es la {c['porque']}. " + (f"No sirve{'n' if len(no_sirven) > 1 else ''} para esto: {'; '.join(no_sirven)}. " if no_sirven else "")
                                  + f"Hay que señalar en ella las dos caras de {nombre[A]} y el pie de una esquina de {nombre[p['id']]}."))
            hecho = True; break
        if not hecho:
            out.append(dict(id=f"situar:{p['id']}", pieza=p["id"], referencia=None, foto=None, falta=falta, ya_situada=sabido, no_sirven=no_sirven, marcar=[],
                            texto=f"{nombre[p['id']]}: " + (f"ya está situada {'; '.join(sabido)}. " if sabido else "") + f"Falta situarla {' y '.join(EJE_DICHO[eje_de[k]] for k in falta)}. "
                                  + ("El proyecto no tiene lista de fuentes: no se puede elegir ninguna." if not (fuentes or {}).get("imagenes")
                                     else "Todavía no hay ninguna pieza en forma de caja, de posición y medidas conocidas, que sirva de referencia para situar por este método." if not [a for a in refs if a != p["id"]]
                                     else "Ninguna fuente del proyecto la enseña junto a una pieza de referencia: hay que buscarla.")
                                  + (f" La fuente que mejor enseña esa pieza es la {cand[0]['porque']}." if cand else "")))
    return out


def leer_proyecto(carpeta, dir_imagenes=None):
    lee = lambda nm: json.load(open(os.path.join(carpeta, nm), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, nm)) else None
    T, E = lee("tablero.json"), lee("tablero_estado.json"); enc = encargos(T, E, lee("fuentes.json"))   # los encargos los reúne y los escribe el comando del proyecto (proceso/proyecto.encargos)
    S = (lee("situaciones.json") or {}).get("situaciones", []); L, M, movidos = [], [], []
    if S and dir_imagenes:
        from proceso.abatir import ajustar_a_bordes, medir_caja_con_lineas, camara_de_caja
        for s in S:
            g = cv2.imread(os.path.join(dir_imagenes, s["foto"]), 0)
            if g is None: L.append(dict(foto=s["foto"], aceptado=False, motivo="no está la imagen")); continue
            (F, iF), (Lc, iL) = ajustar_a_bordes(g, s["frente_px"]), ajustar_a_bordes(g, s["lado_px"]); mov = [i["movido_px"] for i in iF + iL if i["fiable"]]; movidos += mov
            tam = (g.shape[1], g.shape[0])
            try:
                try: c = medir_caja_con_lineas(g, F, Lc, 1.0, n=20); f, centro = c["focal_px"], c["eje_de_camara_px"]
                except ValueError: c = camara_de_caja(F, Lc, tam); f, centro = c["focal"], c["centro"]
                r, m = situar(dict(s, frente_px=F, lado_px=Lc), E, tam, f, centro, ruido_punto=error_de_quien_senala(movidos))
            except ValueError as e: r, m = dict(aceptado=False, motivo=str(e)), []
            L.append(dict(r, foto=s["foto"], referencia=s["referencia"], senalado_por=s.get("senalado_por"), marcas_movidas_px=[round(x, 1) for x in mov])); M += m
    if S:
        ac = sum(bool(r.get("aceptado")) for r in L); col = dict(respuestas=len(L), aceptadas=ac, rechazadas=[dict(foto=r["foto"], motivo=r.get("motivo")) for r in L if not r.get("aceptado")],
                                                                 error_estimado_de_quien_senala_px=round(error_de_quien_senala(movidos), 1), marcas_con_que_se_ha_estimado=len(movidos))
        json.dump(dict(formato=1, lecturas=L, medidas=M, colaboracion=col), open(os.path.join(carpeta, "situar_lecturas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    return enc, L, M


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    enc, L, M = leer_proyecto(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"{len(enc)} encargos para el agente, {len(L)} respuestas leídas, {len(M)} medidas para el tablero")
    for e in enc: print("  ENCARGO:", e["texto"] + (f" Aviso: {e['aviso']}." if e.get("aviso") else ""))
    for r in L: print("  RESPUESTA", r["foto"] + ":", "aceptada" if r.get("aceptado") else "rechazada — " + str(r.get("motivo")))
