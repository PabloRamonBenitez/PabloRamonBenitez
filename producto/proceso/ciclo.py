"""El ciclo del buscaminas, versión mínima de punta a punta (docs/PROCESO_BUSCAMINAS.md, apartado 4).

Una vuelta del ciclo:
  1. LEER las fuentes que tienen imagen y lector, con memoria: una imagen ya leída (misma huella) no se vuelve a leer.
  2. EMPAREJAR: el mismo elemento visto en dos fuentes (misma clase y geometría compatible en coordenadas del edificio) es un
     ELEMENTO FÍSICO. Lo que la geometría comprueba sola se empareja solo; lo demás queda como PREGUNTA para la persona
     («¿es lo mismo?»), y el ciclo sigue sin esperar la respuesta.
  3. LECTURAS: cada elemento físico ligado a una medida le da una lectura por cada fuente donde se ve, con su margen propio.
  4. RANGOS: se recalculan; se anota qué medida se cerró, cuál se abrió y qué minas hay. El modelo no se toca.
  5. SIGUIENTE JUGADA: de barata a cara (preguntas por responder, fuentes sin leer, medidas con una sola fuente).
  6. DIARIO: qué pasó en esta vuelta, en frases normales.

Archivos que escribe en la carpeta del proyecto: elementos.json (inventarios, con huella), fisicos.json, preguntas.json,
lecturas_proceso.json (las lee expediente.formato.cargar), rangos.json, diario.json.
Hoy solo hay lector para vistas desde arriba (proceso/inventario_planta.py); las demás fuentes quedan como «sin lector».
Uso (desde producto/): python -m proceso.ciclo casos/<edificio> DIR_FOTOS  |  python -m proceso.ciclo casos/<edificio> responder ID si|no"""
import datetime, hashlib, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from expediente.formato import cargar
from expediente.rangos import rangos, resumen, CERRADA, MINA

EXT = (".png", ".jpg", ".jpeg", ".webp")
TOL_CENTRO_M, TOL_RADIO_M = 2.5, 0.8          # dos anillos son el mismo si coinciden centro y radio dentro de esto
DOBLE_BORDE_M = 1.2
TOL_LECTURA_M = 0.6                         # un anillo leído es una lectura ya apuntada si difiere menos que esto


def _leer(carpeta, nombre, defecto):
    ruta = os.path.join(carpeta, nombre); return json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else defecto


def _escribir(carpeta, nombre, d):
    json.dump(d, open(os.path.join(carpeta, nombre), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _imagen(dir_fotos, ev_id):
    if not dir_fotos or not os.path.isdir(dir_fotos): return None
    for f in sorted(os.listdir(dir_fotos)):
        b, e = os.path.splitext(f)
        if e.lower() in EXT and b.lower() == ev_id.lower(): return os.path.join(dir_fotos, f)
    return None


def _huella(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ 1. leer
def leer_fuentes(carpeta, ex, dir_fotos):
    """Lee cada fuente con imagen y lector. Devuelve (leídas ahora, ya leídas, sin imagen, sin lector)."""
    from proceso.inventario_planta import inventariar
    E = _leer(carpeta, "elementos.json", dict(formato=1, inventarios={})); nuevas, sabidas, sin_img, sin_lector = [], [], [], []
    for ev in ex.evidencias:
        if ev["tipo"] not in ("foto", "satelite", "plano", "maqueta"): continue
        ruta = _imagen(dir_fotos, ev["id"])
        if not ruta: sin_img.append(ev["id"]); continue
        if not (ev["tipo"] == "satelite" and (ev.get("en_bruto") or {}).get("m_px")): sin_lector.append(ev["id"]); continue
        h = _huella(ruta)
        if E["inventarios"].get(ev["id"], {}).get("huella") == h: sabidas.append(ev["id"]); continue
        inv = inventariar(carpeta, ev["id"], ruta); inv["huella"] = h; E["inventarios"][ev["id"]] = inv; nuevas.append(ev["id"])
    _escribir(carpeta, "elementos.json", E)
    return E, nuevas, sabidas, sin_img, sin_lector


# ------------------------------------------------------------------------------------------------ 2. emparejar
def _anillos(E):
    """Cada anillo de cada inventario como observación suelta: fuente, centro y radio en metros, margen propio."""
    out = []
    for ev, inv in E["inventarios"].items():
        for e in inv["elementos"]:
            if e["clase"] != "familia_concentrica" or not e.get("geom_m"): continue
            mpx = e["geom_m"]["anillos"][0] / e["geom_px"]["anillos"][0]
            grupos = []                                   # los dos bordes de una misma línea (bordillo, grada) cuentan como un anillo
            for r in sorted(e["geom_m"]["anillos"]):
                if grupos and r - grupos[-1][-1] <= DOBLE_BORDE_M: grupos[-1].append(r)
                else: grupos.append([r])
            for k, g in enumerate(grupos):
                out.append(dict(obs=f"{e['id']}-a{k}", evidencia=ev, centro=e["geom_m"]["centro"], radio=sum(g) / len(g),
                                margen=round(0.25 + e.get("incert_px", 2.0) * mpx + (g[-1] - g[0]) / 2, 2)))   # paso del histograma + centro + medio ancho de la línea
    return out


def emparejar(ex, E, F, Q):
    """Actualiza los elementos físicos F y las preguntas Q. Devuelve frases de lo que pasó."""
    frases = []; A = _anillos(E); cot = {c["id"]: c for c in ex.cotas}
    de_obs = {o["obs"]: f for f in F["fisicos"] for o in f["observaciones"]}
    def igual(a, b):
        return ((a["centro"][0] - b["centro"][0]) ** 2 + (a["centro"][1] - b["centro"][1]) ** 2) ** 0.5 <= TOL_CENTRO_M and abs(a["radio"] - b["radio"]) <= TOL_RADIO_M
    # a) anillo que es, literalmente, una lectura ya apuntada de una medida (misma fuente, mismo valor): nace el elemento físico
    k = lambda l: {"radio": 1, "diametro": 2}.get(cot[l["cota"]].get("magnitud"))       # solo medidas que declaran ser radio o diámetro
    cand = sorted(((abs(l["valor"] - k(l) * a["radio"]), a, l) for a in A for l in ex.lecturas
                   if l.get("origen") != "proceso" and a["evidencia"] in l["evidencias"] and k(l)
                   and abs(l["valor"] - k(l) * a["radio"]) <= min(a["margen"], TOL_LECTURA_M) * k(l)), key=lambda t: t[0])
    for _, a, l in cand:                                  # del más parecido al menos: cada anillo es de una sola medida, y cada medida de un anillo
        if a["obs"] in de_obs or any(f["cota"] == l["cota"] for f in F["fisicos"]): continue
        f = dict(id=f"FIS{len(F['fisicos']) + 1}", clase="anillo", nombre=cot[l["cota"]]["nombre"], cota=l["cota"], como=cot[l["cota"]]["magnitud"],
                 centro=a["centro"], radio=a["radio"], observaciones=[dict(a, ya_apuntada=l["id"])])
        F["fisicos"].append(f); de_obs[a["obs"]] = f
        frases.append(f"He reconocido en {a['evidencia']} el anillo de la medida «{cot[l['cota']]['nombre']}» ({a['radio']:.1f} m).")
    # b) el mismo anillo en OTRA fuente: la geometría lo comprueba sola (centro y radio en coordenadas del edificio)
    for f in F["fisicos"]:
        for a in A:
            if a["obs"] in de_obs or a["evidencia"] in {o["evidencia"] for o in f["observaciones"]}: continue
            if igual(a, f):
                f["observaciones"].append(a); de_obs[a["obs"]] = f
                frases.append(f"El anillo «{f['nombre']}» aparece también en {a['evidencia']}: radio {a['radio']:.1f} m, centro a "
                              f"{((a['centro'][0]-f['centro'][0])**2+(a['centro'][1]-f['centro'][1])**2)**0.5:.1f} m del de la otra fuente. Emparejado solo.")
    # c) anillos que coinciden entre dos fuentes pero no se sabe de qué medida son: elemento físico sin medida, y pregunta
    libres = [a for a in A if a["obs"] not in de_obs]
    for i, a in enumerate(libres):
        if a["obs"] in de_obs: continue
        iguales = [b for b in libres[i + 1:] if b["evidencia"] != a["evidencia"] and b["obs"] not in de_obs and igual(a, b)]
        if not iguales: continue
        f = dict(id=f"FIS{len(F['fisicos']) + 1}", clase="anillo", nombre=f"anillo de {a['radio']:.1f} m", cota=None, como=None,
                 centro=a["centro"], radio=a["radio"], observaciones=[a, iguales[0]])
        F["fisicos"].append(f); de_obs[a["obs"]] = f; de_obs[iguales[0]["obs"]] = f
        cand = [(c, como) for c in ex.cotas if c["unidad"] == "m" for como, v in (("radio", a["radio"]), ("diametro", 2 * a["radio"]))
                if abs(c["valor"] - v) <= c["tolerancia"] + a["margen"] and not any(g["cota"] == c["id"] for g in F["fisicos"])]
        for c, como in cand:
            qid = f"Q-{f['id']}-{c['id']}"
            if not any(q["id"] == qid for q in Q["preguntas"]):
                Q["preguntas"].append(dict(id=qid, tipo="es_lo_mismo", fisico=f["id"], cota=c["id"], como=como, estado="pendiente",
                                           texto=f"Hay un anillo de {a['radio']:.1f} m de radio que se ve en {a['evidencia']} y en {iguales[0]['evidencia']}. "
                                                 f"¿Es «{c['nombre']}»?"))
        frases.append(f"Un anillo de {a['radio']:.1f} m se ve en {a['evidencia']} y en {iguales[0]['evidencia']}" +
                      (f"; pregunto si es alguna de {len(cand)} medidas." if cand else "; no corresponde a ninguna medida del expediente."))
    # respuestas de la persona
    for q in Q["preguntas"]:
        if q["estado"] == "si" and not q.get("aplicada"):
            f = next(f for f in F["fisicos"] if f["id"] == q["fisico"]); f["cota"], f["como"], f["nombre"] = q["cota"], q["como"], cot[q["cota"]]["nombre"]
            q["aplicada"] = True; frases.append(f"Confirmado por la persona: el anillo de {f['radio']:.1f} m es «{f['nombre']}».")
    return frases


# ------------------------------------------------------------------------------------------------ 3. lecturas
def lecturas_del_proceso(F):
    """Una lectura por cada fuente donde se ve un elemento físico ligado a una medida (salvo la que ya estaba apuntada a mano)."""
    out = []
    for f in F["fisicos"]:
        if not f["cota"]: continue
        for o in f["observaciones"]:
            if o.get("ya_apuntada"): continue
            v = o["radio"] * (2 if f["como"] == "diametro" else 1); m = o["margen"] * (2 if f["como"] == "diametro" else 1)
            out.append(dict(id=f"{f['cota']}-P-{o['evidencia']}", cota=f["cota"], valor=round(v, 3), margen=round(m, 2), evidencias=[o["evidencia"]],
                            etiqueta=f"{o['evidencia']} (leído por el proceso)", metodo="anillo emparejado entre fuentes", base="literal",
                            origen="proceso", fisico=f["id"]))
    return out


# ------------------------------------------------------------------------------------------------ 5. siguiente jugada
def jugadas(ex, rs, Q, sin_img, sin_lector):
    J = [dict(coste=1, que="Responder", detalle=q["texto"], id=q["id"]) for q in Q["preguntas"] if q["estado"] == "pendiente"]
    if sin_lector: J.append(dict(coste=2, que="Leer fuentes que ya se tienen", detalle=f"{len(sin_lector)} fotos tienen imagen pero aún no hay lector para fotos desde el suelo"))
    if sin_img: J.append(dict(coste=2, que="Traer la imagen", detalle=f"{len(sin_img)} fuentes del expediente no tienen su imagen en la carpeta de fotos"))
    una = [r for r in rs if r["estado"] not in (CERRADA,) and r["fuentes"] == 1]
    if una: J.append(dict(coste=3, que="Buscar una segunda fuente", detalle=f"{len(una)} medidas tienen una sola fuente: " + "; ".join(r["nombre"] for r in una[:4]) + ("…" if len(una) > 4 else "")))
    sup = [r for r in rs if r["fuentes"] == 0]
    if sup: J.append(dict(coste=3, que="Medir lo supuesto", detalle="; ".join(r["nombre"] for r in sup)))
    return sorted(J, key=lambda j: j["coste"])


# ------------------------------------------------------------------------------------------------ la vuelta
def vuelta(carpeta, dir_fotos=None, disparador="manual", ahora=None):
    ex = cargar(carpeta); antes = {r["cota"]: r for r in _leer(carpeta, "rangos.json", dict(rangos=[]))["rangos"]}
    F = _leer(carpeta, "fisicos.json", dict(formato=1, fisicos=[])); Q = _leer(carpeta, "preguntas.json", dict(formato=1, preguntas=[]))
    E, nuevas, sabidas, sin_img, sin_lector = leer_fuentes(carpeta, ex, dir_fotos)
    frases = []
    if nuevas: frases.append("He leído entera: " + ", ".join(nuevas) + ".")
    if sabidas: frases.append("Ya leídas (sin cambios, no las repito): " + ", ".join(sabidas) + ".")
    frases += emparejar(ex, E, F, Q)
    _escribir(carpeta, "fisicos.json", F); _escribir(carpeta, "preguntas.json", Q)
    _escribir(carpeta, "lecturas_proceso.json", dict(formato=1, lecturas=lecturas_del_proceso(F)))
    ex = cargar(carpeta); rs = rangos(ex); _escribir(carpeta, "rangos.json", dict(formato=1, rangos=rs))
    cambios = []
    for r in rs:
        a = antes.get(r["cota"])
        if a and a["estado"] != r["estado"]:
            cambios.append(dict(cota=r["cota"], nombre=r["nombre"], de=a["estado"], a=r["estado"]))
            frases.append(f"«{r['nombre']}» pasa de {a['estado']} a {r['estado']}" + (f" ({r['fuentes']} fuentes independientes, entre {r['min']:.2f} y {r['max']:.2f})." if r["estado"] == CERRADA else f": {r['motivo']}."))
    minas = [r for r in rs if r["estado"] == MINA]
    for r in minas:
        if antes.get(r["cota"], {}).get("estado") != MINA: frases.append(f"MINA en «{r['nombre']}»: {r['motivo']}. Anotada; el modelo no se toca.")
    J = jugadas(ex, rs, Q, sin_img, sin_lector)
    if not any([nuevas, cambios]) and len(frases) <= 1: frases.append("Nada nuevo en esta vuelta.")
    entrada = dict(fecha=ahora or datetime.datetime.now().isoformat(timespec="seconds"), disparador=disparador, frases=frases, cambios=cambios,
                   resumen=resumen(rs), minas=[r["cota"] for r in minas], siguiente=J[0] if J else None)
    D = _leer(carpeta, "diario.json", dict(formato=1, vueltas=[])); D["vueltas"].append(entrada); _escribir(carpeta, "diario.json", D)
    return entrada, J


def responder(carpeta, qid, respuesta):
    """La persona contesta una pregunta («si», «no», «no_se»). La respuesta se aplica en la siguiente vuelta."""
    Q = _leer(carpeta, "preguntas.json", dict(formato=1, preguntas=[])); q = next(q for q in Q["preguntas"] if q["id"] == qid)
    q["estado"] = respuesta; _escribir(carpeta, "preguntas.json", Q); return q


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "responder":
        q = responder(sys.argv[1], sys.argv[3], sys.argv[4]); e, J = vuelta(sys.argv[1], sys.argv[5] if len(sys.argv) > 5 else None, f"respuesta a {q['id']}")
    else:
        e, J = vuelta(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    for f in e["frases"]: print("·", f)
    print("Medidas:", e["resumen"]); print("Siguientes jugadas:")
    for j in J: print(f"  {j['coste']}. {j['que']}: {j['detalle']}")
