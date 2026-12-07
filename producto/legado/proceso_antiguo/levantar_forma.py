"""CONGELADO (06/12/2026, aprobado por Pablo): no se toca ni se enseña; sigue funcionando para no romper lo que lo usa. Ver docs/historico/AUDITORIA_5_2026-12-06.md, punto 7.

La flecha entre el tablero y el motor de forma, en código y en los dos sentidos. Sirve para cualquier edificio.

Un vídeo (o una serie de fotos seguidas alrededor del edificio) es una FUENTE más del proyecto: figura en `fuentes.json` con
`vista: "recorrido"`, y `forma.json` dice cómo prepararla (qué parte del fotograma es imagen, qué rótulos tapar, dónde mirar para
cortar en tomas). Los archivos de vídeo y los fotogramas son de terceros y viven FUERA del repositorio, en una carpeta de trabajo.

  levantar(caso, trabajo, vídeos)   lo caro, una vez: cortar en tomas, preparar las fotos, colocar cámaras y crecer por pasos
                                    (proceso/forma.py), comprobando cada paso contra el tablero. Deja la nube en la carpeta de trabajo.
  medir(caso, trabajo)              poner la nube de pie, separar el edificio y medirlo, en las unidades de la forma. Lo guarda en
                                    `forma_lecturas.json`, dentro del proyecto: desde ahí ya no hace falta la carpeta de trabajo.
  al_dia(caso)                      lo barato, cada vez que cambia el tablero (lo llama el comando del proyecto en cada vuelta):
                                    contrastar lo medido con lo que el tablero sabe ahora y decidir qué entra en él.

TABLERO → MOTOR: magnitudes_del_tablero() saca del tablero, por código, lo que la forma puede medir por sí sola, definido igual en
los dos lados: el alto del conjunto sobre su suelo, y el largo y el ancho en planta de lo que levanta del suelo. Nunca se usa lo que
el propio motor aportó antes: la forma no se comprueba contra sí misma.

MOTOR → TABLERO: la forma no tiene escala; la toma de la magnitud que el tablero conoce mejor (la referencia) y con ella pasa a metros
las demás y las compara (contrastar): cuadran o no cuadran, y se dice cuál. Lo que además corresponde a UNA variable del tablero entra
como medida, con su fuente (el vídeo), su mecanismo propio y apoyada en los mecanismos de la referencia: así el tablero sabe de qué
depende y no la cuenta dos veces. Lo que no cuadra y las tomas apartadas llegan a las jugadas del proyecto.
Lo que todavía NO hace: medir cada pieza por separado dentro de la forma (habría que señalarla en ella).

Uso (desde producto/):  python -m legado.proceso_antiguo.levantar_forma casos/<proyecto> <carpeta de trabajo> [vídeos...] [--salida carpeta] [--rehacer]"""
import json, os, shutil, sys
import numpy as np

MINIMO = 0.08          # lo que levanta menos de esta fracción del alto es suelo, en la forma y en el tablero por igual
ERROR_FORMA = 0.02     # cuánto puede fallar, en proporción, una medida tomada sobre la forma levantada
VUELTA_ENTERA = 300.0  # grados alrededor del edificio a partir de los cuales se da por visto por todos sus lados
ARCHIVO = "forma_lecturas.json"


def _lee(carpeta, n):
    r = os.path.join(carpeta, n); return json.load(open(r, encoding="utf-8")) if os.path.exists(r) else None


def _escribe(carpeta, n, d): json.dump(d, open(os.path.join(carpeta, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def mecanismo(fuente): return f"forma@{fuente}"


# ---------------------------------------------------------------- tablero → motor

def _unidas(formas):
    """¿Las piezas forman en planta una sola mancha (se tocan o se solapan)?"""
    import cv2
    if len(formas) == 1: return True
    P = np.vstack([f["puntos"] for f in formas]); lo = P.min(0); ext = float(max(np.ptp(P, axis=0).max(), 1e-9)); c = ext / 200; n = int(1.1 * ext / c) + 4; G = np.zeros((n, n), np.uint8)
    for f in formas: cv2.fillPoly(G, [np.round((f["puntos"] - lo) / c).astype(np.int32) + 1], 1)
    return cv2.connectedComponents(cv2.dilate(G, np.ones((3, 3), np.uint8)))[0] - 1 == 1


def magnitudes_del_tablero(tablero, estado, suelo=None, minimo=MINIMO):
    """Lo que el tablero sabe y la forma levantada puede medir por sí sola. Solo cuentan variables acotadas o cerradas (un supuesto no
    sirve para comprobar nada) y solo los volúmenes (lo de dentro, huecos y ventanas, no cambia el alto ni la planta).
    suelo: la pieza cuya cara de arriba es el suelo que se ve en la forma (un podio, una plaza); si no se dice, el suelo es la base
    del volumen más bajo. Devuelve ({nombre: dict(min, max, estado, mecanismos, de, texto, ...)}, notas):
      alto          del suelo a lo más alto del conjunto; `variable` dice de qué pieza es la cota, si se sabe cuál es la más alta;
      largo, ancho  el rectángulo más ajustado, en planta, de los volúmenes que levantan más de `minimo` del alto. Solo si forman
                    una sola mancha (la forma mide solo lo que está unido al sitio al que miran las cámaras). `una` dice la pieza,
                    si es una sola."""
    import cv2
    V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}
    vale = lambda v: v is not None and v["min"] is not None and v["estado"] in ("acotada", "cerrada")
    nivel = {p["id"]: n["nivel"] for n in estado.get("niveles", []) for p in n["piezas"]}
    vol = [p for p in tablero["piezas"] if not p.get("solo") and nivel.get(p["id"], 1) <= 2]; nombre = {p["id"]: p.get("nombre", p["id"]) for p in tablero["piezas"]}; M, notas = {}, []
    est = lambda vs: "cerrada" if all(v["estado"] == "cerrada" for v in vs) else "acotada"
    mecs = lambda vs: sorted({m for v in vs for m in v["mecanismos"]} - {"convenio"})
    if not vol: return M, ["el tablero no tiene volúmenes"]
    sin = [nombre[p["id"]] for p in vol if not vale(V.get((p["id"], "zt")))]
    if sin: return M, [f"el tablero no sabe todavía la cota superior de {', '.join(sin)}: no se sabe el alto del conjunto"]
    if suelo: base, ps, que = V.get((suelo, "zt")), suelo, "zt"
    else:
        bs = [(V.get((p["id"], "z")), p["id"]) for p in vol]
        if not all(vale(v) for v, _ in bs): return M, ["el tablero no sabe todavía a qué cota está la base de todos los volúmenes: no se sabe dónde está el suelo"]
        base, ps = min(bs, key=lambda b: b[0]["min"]); que = "z"
    if not vale(base): return M, [f"el tablero no sabe a qué cota está lo alto de {nombre.get(suelo, suelo)}, que es el suelo de la forma"]
    zt = {p["id"]: V[(p["id"], "zt")] for p in vol}; techo = max(v["min"] for v in zt.values()); cand = [i for i, v in zt.items() if v["max"] >= techo]   # las que pueden ser la más alta
    usadas = [zt[i] for i in cand] + [base]
    M["alto"] = dict(min=techo - base["max"], max=max(zt[i]["max"] for i in cand) - base["min"], estado=est(usadas), mecanismos=mecs(usadas), base=[ps, que],
                     variable=[cand[0], "zt"] if len(cand) == 1 else None, de=[[i, "zt"] for i in cand] + [[ps, que]],
                     texto=f"alto, de {'lo alto' if que == 'zt' else 'la base'} de {nombre.get(ps, ps)} a lo más alto" + (f" de {nombre[cand[0]]}" if len(cand) == 1 else f" ({' o '.join(nombre[i] for i in cand)}: no se sabe cuál es más alta)"))
    alto = (M["alto"]["min"] + M["alto"]["max"]) / 2; z0 = (base["min"] + base["max"]) / 2; med = lambda v: (v["min"] + v["max"]) / 2; formas, dudosas = [], []
    for p in vol:
        i = p["id"]; h = (zt[i]["min"] - z0, zt[i]["max"] - z0); g = lambda k: V.get((i, k)); w = lambda k: g(k)["max"] - g(k)["min"]
        if h[1] < minimo * alto: continue                               # no levanta lo bastante: es suelo, igual que en la forma
        if h[0] < minimo * alto: dudosas.append(nombre[i]); continue
        if p.get("forma") in ("cilindro", "revolucion") and vale(g("xc")) and vale(g("yc")) and (vale(g("radio")) or vale(g("W"))):
            rk = "radio" if vale(g("radio")) else "W"; f = 1.0 if rk == "radio" else 0.5; r = med(g(rk)) * f; a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
            formas.append(dict(pieza=i, redonda=True, puntos=np.c_[med(g("xc")) + r * np.cos(a), med(g("yc")) + r * np.sin(a)], holgura=float(np.hypot(w("xc") / 2, w("yc") / 2) + f * w(rk) / 2),
                               vars=[g("xc"), g("yc"), g(rk)], tam=[g(rk)] * 2, factor=2 * f, de=[[i, rk]]))
        elif all(vale(g(k)) for k in ("x", "W", "y", "D")):
            x, W, y, D = (med(g(k)) for k in ("x", "W", "y", "D"))
            formas.append(dict(pieza=i, redonda=False, puntos=np.array([[x, y], [x + W, y], [x + W, y + D], [x, y + D]]), holgura=float(np.hypot(w("x") / 2 + w("W") / 2, w("y") / 2 + w("D") / 2)),
                               vars=[g(k) for k in ("x", "W", "y", "D")], tam=[g("W"), g("D")], factor=1.0, de=[[i, "W"], [i, "D"]]))
        else: return M, notas + [f"no se puede calcular la planta del conjunto: el tablero no sabe todavía dónde está o cuánto ocupa {nombre[i]}"]
    if dudosas: return M, notas + [f"no se puede calcular la planta del conjunto: no se sabe si {', '.join(dudosas)} levanta lo bastante para contar como edificio o como suelo"]
    if not formas: return M, notas
    if not _unidas(formas): return M, notas + ["no se puede comparar la planta: en el tablero el conjunto no es una sola mancha unida, y la forma solo mide la parte a la que miran las cámaras"]
    if len(formas) == 1:                                               # una sola pieza: largo y ancho son sus medidas, sin más holgura que la suya
        f = formas[0]; a, b = f["tam"]; k = f["factor"]
        if f["redonda"] or a["min"] > b["max"] or b["min"] > a["max"]:
            mayor, menor = (a, b) if f["redonda"] or a["min"] > b["max"] else (b, a)
            rangos = dict(largo=(mayor["min"] * k, mayor["max"] * k, [mayor], [f["de"][0] if f["redonda"] else [f["pieza"], "W" if mayor is a else "D"]]),
                          ancho=(menor["min"] * k, menor["max"] * k, [menor], [f["de"][0] if f["redonda"] else [f["pieza"], "D" if mayor is a else "W"]]))
        else:
            rangos = dict(largo=(max(a["min"], b["min"]), max(a["max"], b["max"]), [a, b], f["de"]), ancho=(min(a["min"], b["min"]), min(a["max"], b["max"]), [a, b], f["de"]))
        for nom, (lo, hi, vs, de) in rangos.items():
            M[nom] = dict(min=float(lo), max=float(hi), estado=est(vs), mecanismos=mecs(vs), de=de, una=dict(pieza=f["pieza"], redonda=f["redonda"]), texto=f"{nom} en planta de {nombre[f['pieza']]}")
        return M, notas
    (_, _), (a, b), _ = cv2.minAreaRect(np.vstack([f["puntos"] for f in formas]).astype(np.float32)); hol = 2 * max(f["holgura"] for f in formas); vs = [v for f in formas for v in f["vars"]]
    for nom, val in (("largo", max(a, b)), ("ancho", min(a, b))):
        M[nom] = dict(min=float(val - hol), max=float(val + hol), estado=est(vs), mecanismos=mecs(vs), de=[d for f in formas for d in f["de"]], una=None,
                      texto=f"{nom} en planta de lo que levanta más del {100 * minimo:.0f} % del alto ({', '.join(nombre[f['pieza']] for f in formas)})")
    return M, notas


# ---------------------------------------------------------------- motor → tablero

def contrastar(forma_u, magnitudes, lados, error=ERROR_FORMA):
    """forma_u: {alto, largo, ancho} medidos en la forma, en sus unidades; magnitudes: lo que da magnitudes_del_tablero; lados: de
    cada una, si la forma la ha visto por sus dos extremos ("los dos") o solo en parte ("como mucho": las cámaras no dan la vuelta
    entera, o no suben por encima de lo más alto). La REFERENCIA es la que el tablero conoce mejor (cerrada antes que acotada; a
    igualdad, la de margen más estrecho en proporción) entre las vistas enteras; da la escala. Las demás se pasan a metros y se
    comparan; una vista solo en parte solo puede no cuadrar por arriba (la forma no puede medir más de lo que hay).
    Devuelve dict(estado: "cuadra" | "no_cuadra" | "sin_contrastar", referencia, escala [mín, máx] en metros por unidad de la forma,
    comparaciones=[dict(nombre, texto, forma_m, tablero_m, lado, cuadra)], motivo)."""
    comunes = [k for k in ("alto", "largo", "ancho") if k in magnitudes and (forma_u or {}).get(k, 0) > 0]; enteras = [k for k in comunes if lados.get(k) == "los dos"]
    if not enteras: return dict(estado="sin_contrastar", comparaciones=[], motivo="el tablero no sabe todavía ninguna medida que la forma pueda medir" if not comunes else "la forma no ha visto entera ninguna de las medidas que el tablero sabe")
    rel = lambda k: (magnitudes[k]["max"] - magnitudes[k]["min"]) / max(abs(magnitudes[k]["max"] + magnitudes[k]["min"]) / 2, 1e-9)
    ref = min(enteras, key=lambda k: (magnitudes[k]["estado"] != "cerrada", round(rel(k), 9), k != "alto")); R = magnitudes[ref]
    if R["min"] <= 0: return dict(estado="sin_contrastar", comparaciones=[], motivo=f"el {ref} que da el tablero puede ser cero o menos: no sirve de escala")
    s = [R["min"] / (forma_u[ref] * (1 + error)), R["max"] / (forma_u[ref] * (1 - error))]; comp = []
    for k in comunes:
        if k == ref: continue
        f = [forma_u[k] * (1 - error) * s[0], forma_u[k] * (1 + error) * s[1]]; T = magnitudes[k]; lado = lados.get(k, "como mucho")
        comp.append(dict(nombre=k, texto=T["texto"], forma_m=[round(f[0], 3), round(f[1], 3)], tablero_m=[round(T["min"], 3), round(T["max"], 3)], lado=lado,
                         cuadra=bool(f[0] <= T["max"] and (lado != "los dos" or f[1] >= T["min"]))))
    estado = "sin_contrastar" if not comp else "cuadra" if all(c["cuadra"] for c in comp) else "no_cuadra"
    return dict(estado=estado, referencia=ref, referencia_texto=R["texto"], referencia_estado=R["estado"], escala=[float(s[0]), float(s[1])], comparaciones=comp,
                motivo=None if comp else "solo hay una medida común entre la forma y el tablero: da la escala, pero no queda otra con que comprobarla")


def medidas_para_el_tablero(forma_u, magnitudes, contraste, lados, estado, fuente, epoca=None, error=ERROR_FORMA):
    """Lo que la forma dice de UNA variable del tablero, pasado a metros con la escala de la referencia:
      - el alto, si se ha visto entero y se sabe cuál es la pieza más alta → su cota superior (alto + cota del suelo);
      - el largo y el ancho, si se han visto enteros y el conjunto es UNA sola pieza → su radio, si es redonda, o su ancho y su
        fondo, si es una caja y el tablero ya sabe cuál de los dos es el mayor.
    Nunca la referencia ni una variable de la que ella sale (se comprobaría a sí misma). Cada medida lleva su fuente, el mecanismo
    propio de la forma y en qué se apoya: los mecanismos de la referencia (y los del suelo, para la cota). Si la forma no cuadra con
    el tablero no entra nada: antes hay que saber cuál de los dos falla. Devuelve (medidas, lo que no entra y por qué)."""
    M, fuera = [], []
    if not contraste.get("escala"): return M, ["nada: sin escala, ninguna medida de la forma puede pasar a metros"]
    if contraste["estado"] == "no_cuadra": return M, ["nada: la forma no cuadra con el tablero, y antes hay que saber cuál de los dos falla"]
    s = contraste["escala"]; ref = contraste["referencia"]; V = {(v["pieza"], v["variable"]): v for v in estado["variables"]}; apoyo = set(magnitudes[ref]["mecanismos"])
    de_ref = {tuple(d) for d in magnitudes[ref].get("de") or []}; en_m = lambda k: (forma_u[k] * (1 - error) * s[0], forma_u[k] * (1 + error) * s[1])
    def entra(pieza, var, lo, hi, que, metodo, mas=()):
        if (pieza, var) in de_ref: fuera.append(f"{que}: de {pieza}.{var} sale la escala; no puede además comprobarse a sí mismo"); return
        M.append(dict(id=f"{fuente}:{pieza}.{var}:forma", pieza=pieza, variable=var, min=float(lo), max=float(hi), valor=float((lo + hi) / 2), fuente=fuente, metodo=metodo,
                      lector="forma", mecanismo=mecanismo(fuente), apoyada_en=sorted((apoyo | set(mas)) - {"convenio"}), epoca=epoca))
    if "alto" in magnitudes and ref != "alto":
        A = magnitudes["alto"]
        if lados.get("alto") != "los dos": fuera.append("alto: las cámaras no han subido por encima de lo más alto (sirve para comprobar que no se pasa, no como medida)")
        elif not A.get("variable"): fuera.append("alto: no se sabe cuál es la pieza más alta, así que no corresponde a una sola variable")
        else:
            b = V[tuple(A["base"])]; lo, hi = en_m("alto"); entra(A["variable"][0], "zt", lo + b["min"], hi + b["max"], "alto", "alto_en_la_forma_levantada", b["mecanismos"])
    elif ref == "alto": fuera.append("alto: es la medida que ha dado la escala")
    planta = [k for k in ("largo", "ancho") if k in magnitudes and k != ref]
    for k in list(planta):
        if lados.get(k) != "los dos": fuera.append(f"{k}: la forma no lo ha visto entero (sirve para comprobar que no se pasa, no como medida)"); planta.remove(k)
        elif not magnitudes[k].get("una"): fuera.append(f"{k} en planta: es del conjunto de varias piezas, no de una sola variable (sirve para contrastar)"); planta.remove(k)
    if planta:
        una = magnitudes[planta[0]]["una"]; p = una["pieza"]
        if una["redonda"]:                                             # largo y ancho son dos veces el radio: una sola medida, con lo que den los dos
            rk = magnitudes[planta[0]]["de"][0][1]; f = 0.5 if rk == "radio" else 1.0; lo = min(en_m(k)[0] for k in planta) * f; hi = max(en_m(k)[1] for k in planta) * f
            entra(p, rk, lo, hi, " y ".join(planta), "planta_en_la_forma_levantada")
        else:
            for k in planta:
                d = magnitudes[k]["de"]
                if len(d) == 1: entra(d[0][0], d[0][1], *en_m(k), k, "planta_en_la_forma_levantada")
                else: fuera.append(f"{k} de {p}: el tablero no sabe todavía si es su ancho o su fondo")
    return M, fuera


# ---------------------------------------------------------------- la nube, de pie y medida

def vuelta(centros, foco):
    """Cuántos grados de vuelta dan las cámaras alrededor del edificio (en la nube ya de pie): 360 menos el hueco mayor."""
    a = np.sort(np.degrees(np.arctan2(centros[:, 1] - foco[1], centros[:, 0] - foco[0])))
    return 0.0 if len(a) < 2 else float(360.0 - np.max(np.diff(np.r_[a, a[0] + 360.0])))


def _medir_nube(P, camaras):
    """Pone la nube de pie, separa el edificio y lo mide. Devuelve dict(vale, motivo) si no se puede, o dict(vale, de_pie, P de pie,
    sujeto, medida, forma_u, lados, vuelta)."""
    from legado.proceso_antiguo import forma
    Pp, info = forma.de_pie(P, camaras)
    if Pp is None: return dict(vale=False, motivo="no se puede poner de pie: " + info)
    foco = forma.donde_miran(camaras)
    if foco is None: return dict(vale=False, motivo="las cámaras miran en paralelo: no se sabe a qué parte de lo levantado apuntan")
    s = forma.sujeto(Pp, info["R"] @ foco + [0, 0, info["z0"]], minimo=MINIMO)
    if s is None: return dict(vale=False, motivo="no se distingue el edificio de lo que lo rodea (en el sitio al que miran las cámaras no hay nada que levante del suelo)")
    m = forma.medir(Pp[s], minimo=MINIMO); cen = np.array([info["R"] @ (-np.asarray(c["R"], float).T @ np.asarray(c["t"], float)) for c in camaras]) + [0, 0, info["z0"]]
    v = vuelta(cen, m["centro"]); arriba = bool((cen[:, 2] > 1.05 * m["alto"]).mean() >= 0.2); entera = v >= VUELTA_ENTERA
    lados = dict(alto="los dos" if arriba else "como mucho", largo="los dos" if entera else "como mucho", ancho="los dos" if entera else "como mucho")
    return dict(vale=True, de_pie=info, P=Pp, sujeto=s, medida=m, forma_u=dict(alto=m["alto"], largo=m["largo"], ancho=m["ancho"]), lados=lados, vuelta=v)


def _nota(md, c):
    dp = md["de_pie"]; base = f"de pie por {dp['por']}" + ("" if dp["fiable"] else " (vertical NO fiable)")
    if not c.get("escala"): return f"{base}; SIN CONTRASTAR: {c['motivo']}"
    k = sum(c["escala"]) / 2; u = md["en_unidades"]
    t = f"{base}; escala por el {c['referencia']} que da el tablero; así el edificio mide {u['alto'] * k:.1f} m de alto y {u['largo'] * k:.1f} × {u['ancho'] * k:.1f} m en planta"
    for x in c["comparaciones"]: t += f"; {x['nombre']}: {'cuadra' if x['cuadra'] else 'NO cuadra'} con el tablero ({x['tablero_m'][0]:.1f}–{x['tablero_m'][1]:.1f} m{'' if x['lado'] == 'los dos' else ', y la forma no lo ha visto entero'})"
    return t + (f"; SIN CONTRASTAR: {c['motivo']}" if c["estado"] == "sin_contrastar" else "")


def _tablero_sin_lo_propio(carpeta, fuente):
    """El tablero del proyecto y su estado, sin las medidas que este mismo motor aportó antes: la forma no se comprueba contra sí misma."""
    from legado.proceso_antiguo import al_tablero
    from legado.proceso_antiguo.tablero import resolver
    T = al_tablero.construir(carpeta); T0 = dict(T, medidas=[m for m in T["medidas"] if m.get("mecanismo") != mecanismo(fuente)]); return T0, resolver(T0).informe()


# ---------------------------------------------------------------- lo caro: del vídeo a la nube, por pasos

def levantar(carpeta, trabajo, videos=(), rehacer=False, dice=print):
    """Del vídeo a la nube, comprobando cada paso contra el tablero. videos: archivos de vídeo o listas de fotogramas. Lo que ya está
    hecho en la carpeta de trabajo (fotos preparadas, cámaras colocadas) no se repite salvo que se pida. Deja `forma_nube.npz` y
    `forma_levantada.json` en la carpeta de trabajo y devuelve el resumen (tomas dentro, apartadas con su motivo, y el diario)."""
    import pycolmap
    from legado.proceso_antiguo import forma, fotogrametria as F
    decl = _lee(carpeta, "forma.json")
    if not decl or not decl.get("fuente"): raise ValueError("el proyecto no tiene forma.json con la fuente (el vídeo) de la que levantar la forma")
    os.makedirs(trabajo, exist_ok=True); img, mk = os.path.join(trabajo, "img"), os.path.join(trabajo, "mask")
    cuadros = lambda v: F.fotogramas_de(v) if isinstance(v, (str, os.PathLike)) else v
    if videos and (rehacer or not os.path.isdir(img)):
        shutil.rmtree(img, ignore_errors=True); shutil.rmtree(mk, ignore_errors=True)
        for k, v in enumerate(videos):
            ts = F.tomas(cuadros(v), zona=decl.get("zona_cortes"))
            n = F.preparar(cuadros(v), ts, trabajo, f"v{k + 1}", cada=decl.get("cada", 9), margen=decl.get("margen", 3), util=decl.get("util"), tapar=[tuple(t) for t in decl.get("tapar", [])])
            dice(f"vídeo {k + 1}: {len(ts)} tomas, {sum(n.values())} fotos preparadas")
        rehacer = True
    if not os.path.isdir(img): raise ValueError("no hay fotos preparadas en la carpeta de trabajo y no se ha dado ningún vídeo")
    hecho = _lee(trabajo, "colocar.json")
    if rehacer or not hecho or not all(os.path.isdir(t["modelo"]) for t in hecho): hecho = F.colocar(trabajo); _escribe(trabajo, "colocar.json", hecho)
    dice("cámaras colocadas: " + ("; ".join(f"un trozo de {t['fotos']} fotos de {len(t['tomas'])} tomas" for t in hecho) or "ninguna"))
    esc = decl.get("escala_fotos", 0.5); Z, tomas, vistos = {}, [], {}
    for k, t in enumerate(hecho):                                      # cada trozo en sus propias medidas; cada toma de cada trozo, una candidata
        cams, imgs, P3, M = forma.desde_reconstruccion(t["modelo"], img, mk if os.path.isdir(mk) else None, esc); Z[k] = dict(cams=cams, imgs=imgs, P3=P3, M=M, modelo=t["modelo"])
        for g in sorted({c["grupo"] for c in cams}):
            vistos[g] = vistos.get(g, 0) + 1; tomas.append(dict(nombre=g if vistos[g] == 1 else f"{g} ({vistos[g]}.º trozo)", trozo=k, idx=[i for i, c in enumerate(cams) if c["grupo"] == g]))
    def levanta(t, apoyo):
        z = Z[t["trozo"]]; I = t["idx"] + [i for a in apoyo if a["trozo"] == t["trozo"] for i in a["idx"]]      # de pareja solo sirven fotos del mismo trozo: están en las mismas medidas
        return forma.levantar([z["cams"][i] for i in I], [z["imgs"][i] for i in I], z["P3"], None if z["M"] is None else [z["M"][i] for i in I], solo=set(range(len(t["idx"]))))
    pasos = {}
    def enlaza(t, nucleo):
        a, b = t["trozo"], nucleo["tomas"][0]["trozo"]
        if a == b: return dict(s=1.0, R=np.eye(3), t=np.zeros(3), fiable=True)
        if (a, b) not in pasos:
            XA, XB = F.puntos_comunes(os.path.join(trabajo, "base.db"), pycolmap.Reconstruction(Z[a]["modelo"]), pycolmap.Reconstruction(Z[b]["modelo"])); pasos[(a, b)] = F.paso_por_puntos(XA, XB)
        return pasos[(a, b)]
    def camaras_de(dentro):                                            # las cámaras de las tomas que ya están dentro, en las medidas del núcleo
        out = []
        for t in dentro:
            e = t.get("paso")
            for i in t["idx"]:
                c = Z[t["trozo"]]["cams"][i]
                if e is None: out.append(c); continue
                R = np.asarray(c["R"]) @ np.asarray(e["R"]).T; C = e["s"] * np.asarray(e["R"]) @ (-np.asarray(c["R"]).T @ np.asarray(c["t"])) + np.asarray(e["t"]); out.append(dict(c, R=R, t=-R @ C))
        return out
    T0, E0 = _tablero_sin_lo_propio(carpeta, decl["fuente"]); mag, notas = magnitudes_del_tablero(T0, E0, decl.get("suelo"))
    for n in notas: dice("  tablero: " + n)
    def comprueba(P, dentro):
        r = _medir_nube(P, camaras_de(dentro))
        if not r["vale"]: return False, r["motivo"]
        md = dict(de_pie=r["de_pie"], en_unidades=r["forma_u"])
        if not r["de_pie"]["fiable"]: return True, _nota(md, dict(estado="sin_contrastar", motivo="la vertical no es fiable, y sin ella no hay alto ni planta que comparar"))
        c = contrastar(r["forma_u"], mag, r["lados"]); return c["estado"] != "no_cuadra", _nota(md, c)
    r = forma.crecer(tomas, levanta, enlaza, comprueba); por = {t["nombre"]: t for t in tomas}
    for d in r["diario"]: dice("  " + d)
    cams = camaras_de([dict(por[n], paso=r["pasos"][n]) for n in r["dentro"]])
    np.savez_compressed(os.path.join(trabajo, "forma_nube.npz"), P=r["puntos"].astype(np.float32), C=r["colores"].astype(np.uint8), O=r["centros"].astype(np.float32), origen=r["origen"].astype(np.int16),
                        R=np.array([c["R"] for c in cams], float).reshape(-1, 3, 3), t=np.array([c["t"] for c in cams], float).reshape(-1, 3))
    res = dict(formato=1, fuente=decl["fuente"], dentro=r["dentro"], apartadas=r["apartadas"], diario=r["diario"], contrastado=r["contrastado"], notas_del_tablero=notas,
               trozos=[dict(fotos=t["fotos"], tomas=t["tomas"]) for t in hecho])
    _escribe(trabajo, "forma_levantada.json", res); return res


# ---------------------------------------------------------------- medir (necesita la nube) y poner al día (solo el proyecto)

def medir(carpeta, trabajo):
    """Pone de pie la nube levantada, separa el edificio y lo mide, en las unidades de la forma. Lo guarda en el proyecto (apartado
    «medido» de forma_lecturas.json): desde ahí, el comando del proyecto lo contrasta con el tablero sin necesitar ya la carpeta de
    trabajo. Devuelve (lo medido, lo que hace falta para dibujarlo), o None si no hay nada levantado."""
    decl = _lee(carpeta, "forma.json"); lev = _lee(trabajo, "forma_levantada.json") if trabajo else None; ruta = os.path.join(trabajo or "", "forma_nube.npz")
    if not decl or not lev or not os.path.exists(ruta): return None
    Z = np.load(ruta); P = Z["P"].astype(float); cams = [dict(R=R, t=t) for R, t in zip(Z["R"], Z["t"])]
    md = dict(fuente=lev["fuente"], tomas=dict(dentro=lev["dentro"], apartadas=lev["apartadas"]), diario=lev["diario"], trozos=lev.get("trozos"))
    r = _medir_nube(P, cams) if lev["dentro"] and len(P) else dict(vale=False, motivo=lev["diario"][-1] if lev["diario"] else "ninguna toma da superficie")
    if r["vale"]:
        md.update(en_unidades={k: round(float(v), 6) for k, v in r["forma_u"].items()}, lados=r["lados"], vuelta_de_las_camaras=round(r["vuelta"]), puntos=int(r["sujeto"].sum()),
                  de_pie=dict(fiable=bool(r["de_pie"]["fiable"]), por=r["de_pie"]["por"], suelo=r["de_pie"]["suelo"], desnivel_camaras=round(float(r["de_pie"]["desnivel_camaras"]), 2)))
    else: md["motivo"] = r["motivo"]
    L = _lee(carpeta, ARCHIVO) or {}; L.update(formato=1, fuente=md["fuente"], medido=md); _escribe(carpeta, ARCHIVO, L); return md, (r, Z)


def al_dia(carpeta):
    """Contrasta lo medido en la forma con lo que el tablero sabe AHORA (sin lo que la propia forma aportó) y reescribe
    forma_lecturas.json: medidas para el tablero, contraste, lo que no entra y por qué, y avisos para las jugadas. No necesita la
    carpeta de trabajo. Devuelve lo escrito, o None si la forma no se ha medido nunca."""
    L = _lee(carpeta, ARCHIVO); decl = _lee(carpeta, "forma.json") or {}
    if not L or not L.get("medido"): return None
    md = L["medido"]; fuente = md["fuente"]; ficha = next((im for im in (_lee(carpeta, "fuentes.json") or {}).get("imagenes", []) if im["id"] == fuente), {})
    out = dict(formato=1, fuente=fuente, medido=md, medidas=[], no_entra=[], avisos=[dict(tipo="toma_apartada", texto=f"Del vídeo «{fuente}», la toma {n} no se ha usado: {m}.") for n, m in md["tomas"]["apartadas"].items()])
    if "en_unidades" not in md:
        out.update(contraste=dict(estado="sin_contrastar", comparaciones=[], motivo=md.get("motivo") or "no se ha podido levantar la forma"), resumen=f"SIN FORMA: {md.get('motivo')}")
        out["avisos"].append(dict(tipo="sin_forma", texto=f"Con el vídeo «{fuente}» no se ha podido levantar y medir la forma: {out['contraste']['motivo']}.")); _escribe(carpeta, ARCHIVO, out); return out
    T0, E0 = _tablero_sin_lo_propio(carpeta, fuente); mag, notas = magnitudes_del_tablero(T0, E0, decl.get("suelo"))
    out.update(del_tablero={k: dict(min=round(v["min"], 3), max=round(v["max"], 3), estado=v["estado"], mecanismos=v["mecanismos"], texto=v["texto"]) for k, v in mag.items()}, notas_del_tablero=notas)
    if md["de_pie"]["fiable"]:
        c = contrastar(md["en_unidades"], mag, md["lados"]); out["medidas"], out["no_entra"] = medidas_para_el_tablero(md["en_unidades"], mag, c, md["lados"], E0, fuente, ficha.get("epoca") or decl.get("epoca"))
    else:
        c = dict(estado="sin_contrastar", comparaciones=[], motivo="la vertical de la forma no es fiable (" + ("las cámaras casi no giran alrededor del edificio" if md["de_pie"]["por"] != "las cámaras" else "la cámara no iba nivelada") + "): sin ella no hay alto ni planta de fiar")
        out["no_entra"].append("nada: " + c["motivo"])
    out["contraste"] = c; out["resumen"] = _nota(md, c)
    for x in c["comparaciones"]:
        if not x["cuadra"]: out["avisos"].append(dict(tipo="no_cuadra", texto=f"La forma levantada con «{fuente}» no cuadra con el tablero en el {x['nombre']} ({x['texto']}): con la escala que da el {c['referencia']} sale {x['forma_m'][0]:.1f}–{x['forma_m'][1]:.1f} m, y el tablero dice {x['tablero_m'][0]:.1f}–{x['tablero_m'][1]:.1f} m."))
    if c["estado"] == "sin_contrastar": out["avisos"].append(dict(tipo="sin_contrastar", texto=f"La forma levantada con «{fuente}» está sin contrastar: {c['motivo']}."))
    _escribe(carpeta, ARCHIVO, out); return out


def leer_proyecto(carpeta, trabajo=None, salida=None):
    """Mide la forma (si se da la carpeta de trabajo) y la pone al día con el tablero. Con `salida`, deja ahí su planta y sus alzados
    a escala y su malla en metros. Devuelve lo escrito en forma_lecturas.json (más, si se dibujó, dónde)."""
    x = medir(carpeta, trabajo) if trabajo else None; out = al_dia(carpeta)
    if out and x and salida and out["contraste"].get("escala") and x[1][0].get("vale"):
        r, Z = x[1]; os.makedirs(salida, exist_ok=True); k = sum(out["contraste"]["escala"]) / 2; nombre = os.path.basename(os.path.normpath(carpeta))
        out = dict(out, vistas=vistas(r["P"][r["sujeto"]], Z["C"][r["sujeto"]], r["medida"], k, os.path.join(salida, nombre + "_forma.jpg")),
                   malla=guardar_malla(r["P"], Z["C"], Z["O"].astype(float) @ r["de_pie"]["R"].T + [0, 0, r["de_pie"]["z0"]], r["medida"], k, os.path.join(salida, nombre + "_forma.ply")))
    return out


def vistas(P, C, m, metros_por_unidad, ruta, px=900):
    """Planta y dos alzados del edificio levantado, a escala y girados a los ejes de su planta, con una barra de 10 m."""
    import cv2
    g = np.radians(m["giro"]); c = np.array(m["centro"]); u = (P[:, :2] - c) @ [np.cos(g), np.sin(g)]; w = (P[:, :2] - c) @ [-np.sin(g), np.cos(g)]; z = P[:, 2]
    lado = 1.15 * max(m["largo"], m["ancho"], m["alto"]); s = px / lado
    def orto(a, b, prof, alto_px, b0):
        img = np.full((alto_px, px, 3), 255, np.uint8); ia = ((a + lado / 2) * s).astype(int); ib = (alto_px - 1 - (b - b0) * s).astype(int); ok = (ia >= 0) & (ia < px) & (ib >= 0) & (ib < alto_px); o = np.argsort(prof[ok])
        img[ib[ok][o], ia[ok][o]] = C[ok][o]; return img
    hz = int(1.2 * m["alto"] * s) + 20; L = int(10.0 / metros_por_unidad * s); hojas = [(orto(u, w, z, px, -lado / 2), "planta"), (orto(u, z, -w, hz, -0.05 * m["alto"]), "alzado a lo largo"), (orto(w, z, u, hz, -0.05 * m["alto"]), "alzado a lo ancho")]
    for im, t in hojas:
        cv2.putText(im, t, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 180), 2); cv2.line(im, (12, im.shape[0] - 14), (12 + L, im.shape[0] - 14), (180, 0, 0), 3)
        cv2.putText(im, "10 m", (18 + L, im.shape[0] - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 0, 0), 1)
    cv2.imwrite(ruta, np.vstack([h for h, _ in hojas])); return ruta


def guardar_malla(P, C, O, m, metros_por_unidad, ruta):
    """La malla del edificio (y un poco de suelo alrededor), en metros, de pie y con su color. Devuelve el archivo y sus triángulos."""
    import trimesh
    from legado.proceso_antiguo import forma
    cerca = (np.linalg.norm(P[:, :2] - np.array(m["centro"]), axis=1) < 0.75 * max(m["largo"], m["ancho"])) & (P[:, 2] > -0.1 * m["alto"])
    V, T, col = forma.malla(P[cerca], C[cerca], O[cerca]); trimesh.Trimesh(V * metros_por_unidad, T, vertex_colors=col[:, ::-1], process=False).export(ruta)
    return dict(archivo=ruta, triangulos=int(len(T)))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    salida = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else None; a = [x for x in sys.argv[1:] if not x.startswith("--") and x != salida]
    carpeta, trabajo, videos = a[0], a[1], a[2:]
    if videos or "--rehacer" in sys.argv or not os.path.exists(os.path.join(trabajo, "forma_nube.npz")): levantar(carpeta, trabajo, videos, rehacer="--rehacer" in sys.argv)
    r = leer_proyecto(carpeta, trabajo, salida); print(r["resumen"])
    for m in r["medidas"]: print(f"  AL TABLERO: {m['pieza']}.{m['variable']} = {m['min']:.2f}–{m['max']:.2f} m (apoyada en {', '.join(m['apoyada_en']) or 'nada'})")
    for x in r["no_entra"]: print("  no entra:", x)
    for x in r["avisos"]: print("  AVISO:", x["texto"])
    for n in r.get("notas_del_tablero", []): print("  tablero:", n)
