"""La calidad del agente con fotos reales etiquetadas, guardada en evaluaciones/agente.json (specs/A2, punto 5).

Las fotos: las 91 que trajo el agente para el Crematorio el 01/12 (su estado está en curador/datos/crematorio_estado.json). La verdad:
la lectura de Claude de esas 91, mirando cada una (casos/crematorio/fuentes.json, las imágenes que llevan «curador»; la escribió
expediente/fuentes_crematorio.py el 04/12 y se completó el 05 y 06/12): si es el edificio (si / entorno / no), la vista y, en algunas,
el lado. Es la misma lectura con la que se midió el 87 % / 71 % / 45 % de specs/A2.

Las fotos son de terceros y nunca entran en el repositorio: se bajan a una carpeta de fuera (--bajar) y en el repositorio queda solo su
lista con sus huellas (evaluaciones/agente_fotos.json). Las que no se pueden bajar no se miden, y agente.json dice cuántas faltan.

Cómo se mide: se monta un caso de paso con el encargo (el nombre y los nombres que sacó el agente al situar el edificio, y su centro)
y una búsqueda guardada con esas fotos (título, posición de la cámara si la trae, archivo), y se pasan las etapas «buscar» y
«clasificar» del camino (curador/para_el_metodo.py), sin red. Luego:
  - precision_si: de las que el agente da por «si», cuántas son «si» en la lectura de Claude;
  - recuperacion: de las «si» de la lectura, cuántas da el agente por «si»;
  - vista: en las fotos del edificio cuya lectura dice desde dónde se ve (suelo y detalle → calle; aerea_oblicua → aerea; interior →
    interior), cuántas acierta. Las «obra» no dicen desde dónde, y no entran;
  - lado_con_gps: en las fotos con posición de cámara y con lado en la lectura (frente / costado / detrás / esquina), cuántas acierta
    el lado sacado del rumbo. El lado depende de hacia dónde mira el frente, que el agente no sabe; se da la cota de arriba: el mejor
    frente posible (de grado en grado). Si ni con el mejor frente llega, el fallo no es del programa: el rumbo solo no basta.
Uso (desde producto/): python evaluaciones/evaluar_agente.py --fotos CARPETA [--bajar]"""
import argparse, datetime, glob, hashlib, importlib, json, math, os, shutil, sys, tempfile, time, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__)); PRODUCTO = os.path.abspath(os.path.join(AQUI, ".."))
sys.path.insert(0, PRODUCTO)
SALIDA = os.path.join(AQUI, "agente.json"); LISTA = os.path.join(AQUI, "agente_fotos.json")
ESTADO = os.path.join(PRODUCTO, "curador", "datos", "crematorio_estado.json")
VERDAD = os.path.join(PRODUCTO, "casos", "crematorio", "fuentes.json")
MINIMOS = dict(precision_si=0.97, recuperacion=0.60, vista=0.85, lado_con_gps=0.90)      # specs/A2, punto 5
VISTA_DE_LA_LECTURA = {"suelo": "calle", "detalle": "calle", "aerea_oblicua": "aerea", "interior": "interior", "cenital": "cenital"}


def huella_del_agente():
    """La misma huella que mira specs/pruebas/test_A2_agente.py: sha1 de curador/*.py, en orden."""
    h = hashlib.sha1()
    for r in sorted(glob.glob(os.path.join(PRODUCTO, "curador", "*.py"))): h.update(open(r, "rb").read())
    return h.hexdigest()[:12]


def cargar():
    est = json.load(open(ESTADO, encoding="utf-8")); cands = {c["id"]: c for c in est["candidates"]}
    verdad = [i for i in json.load(open(VERDAD, encoding="utf-8"))["imagenes"] if "curador" in i]
    return est["building"], cands, verdad


def bajar(cands, verdad, carpeta):
    """Baja cada foto (la miniatura grande; si falla, la original) a la carpeta de fuera, despacio (Wikimedia corta si se va deprisa)."""
    os.makedirs(carpeta, exist_ok=True); ua = "evaluacion-agente/1.0 (script de investigacion)"
    for v in verdad:
        c = cands[v["id"]]; ruta = os.path.join(carpeta, v["id"] + ".jpg")
        if os.path.exists(ruta) and os.path.getsize(ruta) > 1000: continue
        for url in (c.get("thumb_url"), c.get("image_url")):
            if not url: continue
            try:
                open(ruta, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=60).read()); break
            except Exception as e: print("no baja", v["id"], str(e)[:80])
        time.sleep(1.5)


def lista(cands, verdad, carpeta):
    """La lista de las fotos con su huella (lo único que entra en el repositorio)."""
    out = []
    for v in verdad:
        c = cands[v["id"]]; ruta = os.path.join(carpeta, v["id"] + ".jpg")
        out.append(dict(id=v["id"], fuente=c["source"], pagina=c.get("source_url"), imagen=c.get("thumb_url") or c.get("image_url"),
                        sha256=hashlib.sha256(open(ruta, "rb").read()).hexdigest() if os.path.exists(ruta) else None))
    return out


def montar_caso(b, cands, verdad, fotos, caso):
    os.makedirs(os.path.join(caso, "imagenes"), exist_ok=True)
    encargo = dict(nombre=b["name"], nombres=b.get("names") or {}, lat=b["centroid_lat"], lon=b["centroid_lon"])
    resultados = []
    for v in verdad:
        c = cands[v["id"]]; origen = os.path.join(fotos, v["id"] + ".jpg")
        if not os.path.exists(origen): continue
        shutil.copy(origen, os.path.join(caso, "imagenes", v["id"] + ".jpg"))
        r = dict(id=v["id"], url=c.get("source_url"), titulo=c.get("title") or "", archivo=f"imagenes/{v['id']}.jpg")
        if c.get("cam_lat") is not None: r.update(cam_lat=c["cam_lat"], cam_lon=c["cam_lon"])
        resultados.append(r)
    json.dump(encargo, open(os.path.join(caso, "encargo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    busqueda = os.path.join(caso, "busqueda_guardada.json")
    json.dump(dict(consulta=b["name"], resultados=resultados), open(busqueda, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return busqueda


def _lado(rumbo_camara, frente):
    """frente / esquina / costado / detras, según el ángulo entre el rumbo de la cámara y hacia dónde mira el frente (grados)."""
    a = abs((rumbo_camara - frente + 180) % 360 - 180)
    return "frente" if a < 30 else "esquina" if a < 60 else "costado" if a <= 120 else "esquina" if a <= 150 else "detras"


def medir(F, verdad):
    V = {v["id"]: v for v in verdad}; ims = [im for im in F["imagenes"] if im["id"] in V]
    si_agente = [im for im in ims if im["es_el_edificio"] == "si"]; si_verdad = [im for im in ims if V[im["id"]]["es_el_edificio"] == "si"]
    tp = [im for im in si_agente if V[im["id"]]["es_el_edificio"] == "si"]
    con_vista = [im for im in si_verdad if V[im["id"]]["vista"] in VISTA_DE_LA_LECTURA]
    bien_vista = [im for im in con_vista if im["vista"] == VISTA_DE_LA_LECTURA[V[im["id"]]["vista"]]]
    con_lado = [im for im in ims if im.get("rumbo") is not None and V[im["id"]].get("lado")]
    mejor, frente = 0, None
    for f in range(360):
        n = sum(_lado(im["rumbo"], f) == V[im["id"]]["lado"] for im in con_lado)
        if n > mejor: mejor, frente = n, f
    r = lambda a, b: round(a / b, 3) if b else 0.0
    return dict(precision_si=r(len(tp), len(si_agente)), recuperacion=r(len(tp), len(si_verdad)), vista=r(len(bien_vista), len(con_vista)),
                lado_con_gps=r(mejor, len(con_lado)), fotos=len(ims),
                cuentas=dict(si_del_agente=len(si_agente), si_bien=len(tp), si_de_la_lectura=len(si_verdad), vista_medidas=len(con_vista),
                             vista_bien=len(bien_vista), lado_medidas=len(con_lado), lado_bien_con_el_mejor_frente=mejor,
                             el_mejor_frente=frente),
                ajenas_dadas_por_buenas=[dict(id=im["id"], titulo=im.get("titulo"), lectura=V[im["id"]]["es_el_edificio"], prueba=im["prueba"])
                                         for im in si_agente if V[im["id"]]["es_el_edificio"] != "si"],
                vistas_falladas=[dict(id=im["id"], agente=im["vista"], lectura=V[im["id"]]["vista"]) for im in con_vista if im not in bien_vista])


def evaluar(fotos, agente="curador.para_el_metodo"):
    b, cands, verdad = cargar(); A = importlib.import_module(agente)
    with tempfile.TemporaryDirectory() as caso:
        busqueda = montar_caso(b, cands, verdad, fotos, caso); A.buscar(caso, busqueda); F = A.clasificar(caso)
    M = medir(F, verdad)
    no_llega = {k: dict(vale=M[k], minimo=m) for k, m in MINIMOS.items() if M[k] < m}
    if "lado_con_gps" in no_llega:
        no_llega["lado_con_gps"]["por_que"] = (f"ni con el mejor frente posible ({M['cuentas']['el_mejor_frente']}°) sale el lado de la lectura en más de "
                                               f"{M['cuentas']['lado_bien_con_el_mejor_frente']} de {M['cuentas']['lado_medidas']}: fotos con casi el mismo rumbo "
                                               "tienen lados distintos en la lectura (depende de qué pieza se ve y de hacia dónde apunta la cámara, que no "
                                               "se sabe). Con la posición de la cámara sola no se puede sacar el lado")
    return dict(M, no_llega=no_llega,fotos_de_la_prueba=len(verdad), faltan=len(verdad) - M["fotos"], huella_del_codigo=huella_del_agente(),
                agente=getattr(A, "VERSION", agente), fecha=datetime.date.today().isoformat(),
                etiquetas="lectura de Claude de las 91 fotos del Crematorio (casos/crematorio/fuentes.json, las que llevan «curador»)",
                como="evaluaciones/evaluar_agente.py: precisión y recuperación de «si»; vista en las del edificio que dicen desde dónde se ven; "
                     "lado con posición de cámara, con el mejor frente posible (cota de arriba)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--fotos", required=True, help="carpeta FUERA del repositorio con las fotos (<id>.jpg)")
    ap.add_argument("--bajar", action="store_true", help="bajar antes las que falten"); ap.add_argument("--salida", default=SALIDA)
    a = ap.parse_args()
    if os.path.abspath(a.fotos).startswith(os.path.abspath(os.path.join(PRODUCTO, ".."))): sys.exit("las fotos son de terceros: van fuera del repositorio")
    b, cands, verdad = cargar()
    if a.bajar: bajar(cands, verdad, a.fotos)
    json.dump(dict(nota="Las 91 fotos de la prueba del agente: dónde están y su huella. Las fotos no se guardan aquí (son de terceros).",
                   fotos=lista(cands, verdad, a.fotos)), open(LISTA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    E = evaluar(a.fotos); json.dump(E, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: E[k] for k in ("precision_si", "recuperacion", "vista", "lado_con_gps", "fotos", "faltan", "huella_del_codigo")})
