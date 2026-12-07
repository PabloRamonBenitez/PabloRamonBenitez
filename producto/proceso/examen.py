"""El EXAMEN del método: el volumen que saca el método para un edificio cuya respuesta ya se conoce (una maqueta hecha a mano), comparado
con esa respuesta y reducido a un número. Sirve para cualquier edificio que tenga respuesta.

Por qué: si quien encuentra los errores es una persona mirando, el producto no es un método. Con una respuesta conocida, un programa dice
si el método va bien o mal, y cuánto, y dónde. Cada cambio del método se juzga por ese número, no a ojo.

Qué hace:
  1. carga el volumen del método (casos/<edificio>/tres_vistas.json, construido) y la respuesta (el STL que dice examen/<edificio>/examen.json,
     pasado a metros);
  2. los ALINEA en planta (giro alrededor de la vertical y desplazamiento) buscando el mayor solape: el método no sabe dónde está el norte
     de la maqueta, y eso no es un error suyo. La altura no se toca: el suelo es el suelo;
  3. mide: el SOLAPE (volumen común / volumen de los dos juntos; 100 % = iguales), la relación de volúmenes, la DISTANCIA entre las dos
     superficies (media y la que superan solo el 10 % de los puntos) y el alto total;
  4. dice DÓNDE falla: por alturas (cada metro, la planta del método contra la de la respuesta) y por zonas (los trozos que sobran o faltan,
     con su tamaño y su sitio);
  5. aprueba o suspende con unos umbrales escritos (APROBADO), que se pueden cambiar pero no se esconden.

Escribe examen/<edificio>/examen_resultado.json y, con --salida, las imágenes (planta y alzados de los dos superpuestos).
Uso (desde producto/): python -m proceso.examen casos/<edificio> [--salida CARPETA]"""
import json, math, os, sys
import numpy as np

APROBADO = dict(solape=0.85, distancia_media=0.5, alto_relativo=0.02)     # solape ≥ 85 %, distancia media ≤ 0,5 m, alto total a ±2 %


# ---------- cargar ----------
def _manifold(V, F):
    import manifold3d as m3
    return m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32)))


def _malla(m):
    g = m.to_mesh(); return np.asarray(g.vert_properties, float)[:, :3], np.asarray(g.tri_verts, np.int64)


PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def donde(carpeta):
    """Dónde vive la respuesta de un edificio y lo que sale de ella (examen.json, el resultado y el historial): aparte de sus fuentes, en
    examen/<edificio>/, para que un lector a ciegas no la tenga al lado (E7.3). Un caso fuera de casos/ (una prueba) la lleva en su carpeta."""
    c = os.path.abspath(carpeta); aparte = os.path.join(PRODUCTO, "examen", os.path.basename(c.rstrip(os.sep)))
    return aparte if c.startswith(os.path.join(PRODUCTO, "casos") + os.sep) else c


def hay_respuesta(carpeta):
    """Si el edificio tiene respuesta conocida (examen.json)."""
    return os.path.exists(os.path.join(donde(carpeta), "examen.json"))


def pasar(carpeta):
    """El examen entero de un edificio: lo deja en examen_resultado.json, lo apunta en el historial y dice si hay que parar. (resultado, parar)."""
    VB, FB, nota = respuesta(carpeta); VA, FA = del_metodo(carpeta); E, _ = examinar(VA, FA, VB, FB); E["respuesta"] = nota
    json.dump(E, open(os.path.join(donde(carpeta), "examen_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    H, parar = apuntar(carpeta, E); return E, parar


def respuesta(carpeta):
    """La respuesta del examen en metros: (vértices, caras, nota). examen/<edificio>/examen.json: {"respuesta": ruta del STL (relativa a la
    carpeta del caso), "unidad": "mm"|"m", "escala": 300 (1:300) o 1, "nota"}."""
    import trimesh
    d = donde(carpeta); E = json.load(open(os.path.join(d, "examen.json"), encoding="utf-8")); m = trimesh.load(os.path.join(d, E["respuesta"]))
    k = (0.001 if E.get("unidad", "m") == "mm" else 1.0) * float(E.get("escala", 1))
    return np.asarray(m.vertices, float) * k, np.asarray(m.faces, np.int64), E.get("nota", "")


def del_metodo(carpeta):
    """El volumen que saca el método: tres_vistas.json del caso, construido. (vértices, caras)."""
    from .tres_vistas import construir
    from .tres_vistas import leer
    doc = leer(os.path.join(carpeta, "tres_vistas.json")); return _malla(construir(doc)["total"])


# ---------- alinear ----------
def _rejilla(V, F, paso):
    """Los centros de los vóxeles llenos de un sólido cerrado, con ese paso (m)."""
    import trimesh
    return trimesh.voxel.creation.voxelize(trimesh.Trimesh(V, F, process=False), paso).fill().points


def _gira(P, grados):
    a = math.radians(grados); c, s = math.cos(a), math.sin(a); return np.c_[P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]]


def _mejor_desplazamiento(PA, PB, paso, margen):
    """Para los vóxeles PA (método, ya girados) y PB (respuesta): el desplazamiento en planta que más vóxeles hace coincidir, por
    correlación (FFT) capa a capa. Devuelve (dx, dy, coincidentes)."""
    lo = np.minimum(PA.min(0), PB.min(0)) - [margen, margen, 0]; hi = np.maximum(PA.max(0), PB.max(0)) + [margen, margen, 0]
    n = np.ceil((hi - lo) / paso).astype(int) + 1; n[:2] = [int(2 ** math.ceil(math.log2(max(v, 8)))) for v in n[:2]]
    def raster(P):
        G = np.zeros((n[2], n[0], n[1]), np.float32); i = np.round((P - lo) / paso).astype(int)
        ok = (i >= 0).all(1) & (i < [n[0], n[1], n[2]]).all(1); G[i[ok, 2], i[ok, 0], i[ok, 1]] = 1; return G
    A, B = raster(PA), raster(PB)
    C = np.fft.irfft2(np.fft.rfft2(B) * np.conj(np.fft.rfft2(A)), s=A.shape[1:]).sum(0)
    k = np.unravel_index(int(np.argmax(C)), C.shape); dx, dy = [(k[j] if k[j] <= n[j] // 2 else k[j] - n[j]) * paso for j in (0, 1)]
    return float(dx), float(dy), float(C[k])


def alinear(VA, FA, VB, FB, grueso=1.5, fino=0.5):
    """El giro (grados, alrededor del eje z del origen) y el desplazamiento (dx, dy) que llevan el volumen A (método) a coincidir con el
    B (respuesta). Primero con vóxeles gruesos en toda la vuelta, luego finos cerca de lo mejor."""
    PA, PB = _rejilla(VA, FA, grueso), _rejilla(VB, FB, grueso); cA, cB = PA[:, :2].mean(0), PB[:, :2].mean(0)
    PA0 = PA - [cA[0], cA[1], 0]; PB0 = PB - [cB[0], cB[1], 0]; margen = 0.6 * float(np.ptp(np.r_[PA0[:, :2], PB0[:, :2]], axis=0).max())
    mejor = max(((g, *_mejor_desplazamiento(_gira(PA0, g), PB0, grueso, margen)) for g in np.arange(0, 360, 4.0)), key=lambda t: t[3])
    PA, PB = _rejilla(VA, FA, fino), _rejilla(VB, FB, fino); PA0 = PA - [cA[0], cA[1], 0]; PB0 = PB - [cB[0], cB[1], 0]
    g0 = mejor[0]
    mejor = max(((g, *_mejor_desplazamiento(_gira(PA0, g), PB0, fino, 0.25 * margen)) for g in np.arange(g0 - 8, g0 + 8.01, 0.5)), key=lambda t: t[3])
    g, dx, dy = mejor[:3]
    # A → girar alrededor de su centro cA, llevarlo al centro cB y desplazar (dx, dy)
    def transformacion(g, dx, dy):
        c = _gira(np.array([[cA[0], cA[1], 0.0]]), g)[0]; return np.array([cB[0] + dx - c[0], cB[1] + dy - c[1], 0.0])
    # último ajuste fino, con el solape exacto de los dos sólidos
    from scipy.optimize import minimize
    MB = _manifold(VB, FB)
    def menos_solape(x):
        M = _manifold(mover(VA, x[0], transformacion(*x)), FA); u = (M + MB).volume(); return -((M ^ MB).volume() / u if u > 0 else 0.0)
    r = minimize(menos_solape, [g, dx, dy], method="Nelder-Mead", options=dict(initial_simplex=[[g, dx, dy], [g + 0.6, dx, dy], [g, dx + 0.4, dy], [g, dx, dy + 0.4]], xatol=0.02, fatol=1e-5, maxiter=150))
    g, dx, dy = r.x if r.fun < menos_solape([g, dx, dy]) else (g, dx, dy)
    return float(g % 360), transformacion(g, dx, dy)


def mover(V, grados, t):
    return _gira(np.asarray(V, float), grados) + t


# ---------- medir ----------
def _muestras(V, F, n, rng=np.random.default_rng(0)):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = rng.choice(len(F), n, p=ar / ar.sum()); r1, r2 = rng.random((2, n)); s = np.sqrt(r1)
    return a[k] * (1 - s)[:, None] + b[k] * (s * (1 - r2))[:, None] + c[k] * (s * r2)[:, None]


def distancia(VA, FA, VB, FB, n=40000):
    """Distancia entre las dos superficies (m): de cada punto de una a la otra, en los dos sentidos. Devuelve (media, p90, máximo)."""
    from scipy.spatial import cKDTree
    A, B = _muestras(VA, FA, n), _muestras(VB, FB, n); dA = cKDTree(B).query(A)[0]; dB = cKDTree(A).query(B)[0]; d = np.r_[dA, dB]
    return float(d.mean()), float(np.percentile(d, 90)), float(d.max())


def por_alturas(MA, MB, paso=1.0):
    """Cada `paso` metros: la superficie en planta del método y de la respuesta, y su solape. Lista de {z, metodo, respuesta, solape}."""
    lo = max(0.0, min(MA.bounding_box()[2], MB.bounding_box()[2])); hi = max(MA.bounding_box()[5], MB.bounding_box()[5]); out = []
    for z in np.arange(lo + paso / 2, hi, paso):
        a, b = MA.slice(float(z)), MB.slice(float(z)); sa, sb = a.area(), b.area()
        i = (a ^ b).area() if sa > 0 and sb > 0 else 0.0; u = sa + sb - i
        out.append(dict(z=round(float(z), 2), metodo=round(sa, 1), respuesta=round(sb, 1), solape=round(i / u, 3) if u > 0 else 1.0))
    return out


def tramos_que_fallan(alturas, umbral=0.8, hueco=1):
    """Las alturas donde el solape de la planta baja del umbral, juntando los tramos separados por `hueco` cortes buenos o menos (un forjado
    que sí coincide no parte un fallo en dos), con lo que pasa en ellas (sobra o falta, y cuánto)."""
    malos = [k for k, h in enumerate(alturas) if h["solape"] < umbral]; grupos = []
    for k in malos:
        if grupos and k - grupos[-1][-1] <= hueco + 1: grupos[-1].append(k)
        else: grupos.append([k])
    out = []
    for g in grupos:
        cur = [alturas[k] for k in range(g[0], g[-1] + 1)]
        m, r = np.mean([x["metodo"] for x in cur]), np.mean([x["respuesta"] for x in cur]); s = np.mean([x["solape"] for x in cur])
        que = ("al método le falta planta" if m < 0.9 * r else "al método le sobra planta" if m > 1.1 * r else "la planta tiene el tamaño pero no el sitio o la forma")
        out.append(dict(de=round(cur[0]["z"] - 0.5, 1), a=round(cur[-1]["z"] + 0.5, 1), solape=round(float(s), 2), metodo_m2=round(float(m)), respuesta_m2=round(float(r)), que=que))
    return out


def trozos(VA, FA, VB, FB, paso=0.5, minimo=8.0):
    """Lo que SOBRA (está en A y no en B) y lo que FALTA (está en B y no en A), en trozos de más de `minimo` m³: volumen, caja, centro.
    Se hace con vóxeles y se quitan las láminas de menos de un metro y medio de grueso (las que deja un borde un poco movido), para que
    un trozo sea un cuerpo de verdad y no una cáscara."""
    from scipy import ndimage as ndi
    PA, PB = _rejilla(VA, FA, paso), _rejilla(VB, FB, paso); lo = np.minimum(PA.min(0), PB.min(0)) - paso; hi = np.maximum(PA.max(0), PB.max(0)) + paso
    n = np.ceil((hi - lo) / paso).astype(int) + 1
    def raster(P):
        G = np.zeros(n, bool); i = np.round((P - lo) / paso).astype(int); G[i[:, 0], i[:, 1], i[:, 2]] = True; return G
    A, B = raster(PA), raster(PB); out = {}
    for nombre, D in (("sobra", A & ~B), ("falta", B & ~A)):
        D = ndi.binary_opening(D, structure=np.ones((3, 3, 3), bool)); L, k = ndi.label(D); lista = []
        for j, sl in enumerate(ndi.find_objects(L), 1):
            v = float((L[sl] == j).sum()) * paso ** 3
            if v < minimo: continue
            a = lo + np.array([s_.start for s_ in sl]) * paso; b = lo + np.array([s_.stop for s_ in sl]) * paso
            lista.append(dict(volumen=round(v, 1), medidas=[round(float(x), 1) for x in b - a], centro=[round(float(x), 1) for x in (a + b) / 2],
                              de_z=round(float(a[2]), 1), a_z=round(float(b[2]), 1)))
        out[nombre] = sorted(lista, key=lambda t: -t["volumen"])
    return out["sobra"], out["falta"]


def huella_de_volumen(V, F):
    """La huella del volumen construido (la malla, redondeada al milímetro), no la del archivo: cambiar una nota no cambia el volumen (E7.2)."""
    import hashlib
    return hashlib.sha1(np.round(np.asarray(V, float), 3).tobytes() + np.asarray(F, np.int64).tobytes()).hexdigest()[:12]


def hay_que_parar(solapes):
    """La regla de los tres intentos (CLAUDE.md, regla 5), escrita igual en todas partes: se para cuando tres intentos seguidos no
    mejoran al mejor de los anteriores. El primero marca el número; hacen falta tres más sin mejorarlo (E7.4)."""
    s = [float(x) for x in solapes]
    return len(s) > 3 and max(s[-3:]) <= max(s[:-3])


def examinar(VA, FA, VB, FB):
    """El examen entero de un volumen (A, el del método) contra la respuesta (B). Devuelve el resultado como diccionario."""
    huella_volumen = huella_de_volumen(VA, FA)
    g, t = alinear(VA, FA, VB, FB); VA = mover(VA, g, t); MA, MB = _manifold(VA, FA), _manifold(VB, FB)
    comun, union = (MA ^ MB).volume(), (MA + MB).volume(); solape = comun / union if union > 0 else 0.0
    dm, d90, dmax = distancia(VA, FA, VB, FB); altoA, altoB = float(VA[:, 2].max()), float(VB[:, 2].max())
    al = por_alturas(MA, MB)
    R = dict(solape=round(solape, 3), volumen_metodo=round(MA.volume()), volumen_respuesta=round(MB.volume()), relacion_volumen=round(MA.volume() / MB.volume(), 3),
             distancia_media=round(dm, 2), distancia_p90=round(d90, 2), distancia_max=round(dmax, 2), alto_metodo=round(altoA, 2), alto_respuesta=round(altoB, 2),
             alineacion=dict(giro=round(g, 1), desplazamiento=[round(float(t[0]), 2), round(float(t[1]), 2)]),
             por_alturas=al, tramos_que_fallan=tramos_que_fallan(al))
    R["sobra"], R["falta"] = trozos(VA, FA, VB, FB)
    R["aprobado"] = bool(solape >= APROBADO["solape"] and dm <= APROBADO["distancia_media"] and abs(altoA - altoB) <= APROBADO["alto_relativo"] * altoB)
    R["umbrales"] = APROBADO; R["huella_volumen"] = huella_volumen
    return R, VA


def apuntar(carpeta, R):
    """Guarda el resultado en examen/<edificio>/examen_historial.json (fecha, versión del código, números) y dice si hay que parar: si en
    los tres últimos intentos el solape no ha mejorado respecto al mejor anterior (hay_que_parar; CLAUDE.md, regla 5). Un intento solo cuenta
    si cambia el volumen construido («huella_volumen» del resultado). Devuelve (historial, parar)."""
    import datetime, subprocess
    ruta = os.path.join(donde(carpeta), "examen_historial.json"); H = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else []
    try:
        version = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=carpeta).stdout.strip()
        if subprocess.run(["git", "status", "--porcelain", "--", "."], capture_output=True, text=True, cwd=carpeta).stdout.strip():
            version += "+sin_commit"                              # lo examinado no es aún lo de esa versión: que el historial no engañe
    except Exception: version = ""
    import hashlib
    r = os.path.join(carpeta, "tres_vistas.json"); archivo = hashlib.sha1(open(r, "rb").read()).hexdigest()[:12] if os.path.exists(r) else ""
    huella = R.get("huella_volumen") or archivo                 # cuenta el volumen construido; sin él, la lectura examinada
    nuevo = dict(fecha=datetime.datetime.now().isoformat(timespec="minutes"), version=version, solape=R["solape"], distancia_media=R["distancia_media"],
                 alto_metodo=R["alto_metodo"], aprobado=R["aprobado"], huella=huella, huella_archivo=archivo)
    mismo = bool(H) and bool(huella) and (H[-1].get("huella") == huella or (not H[-1].get("huella_archivo") and archivo and H[-1].get("huella") == archivo))   # apuntes de antes: huella del archivo
    if mismo:                                                     # el mismo volumen no es otro intento, aunque cambie el archivo
        H[-1] = {**H[-1], **{k: v for k, v in nuevo.items() if k not in ("fecha", "version")}, "repasado": nuevo["fecha"]}
    else: H.append(nuevo)
    json.dump(H, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    parar = hay_que_parar([h["solape"] for h in H])
    return H, parar


def frases(R):
    """El resultado en palabras: el número, y dónde falla."""
    out = [f"{'APROBADO' if R['aprobado'] else 'SUSPENSO'}: solape {R['solape'] * 100:.0f} % (aprueba con {R['umbrales']['solape'] * 100:.0f} %), "
           f"distancia media entre superficies {R['distancia_media']:.2f} m (el 10 % peor, más de {R['distancia_p90']:.2f} m), "
           f"alto {R['alto_metodo']:.1f} m contra {R['alto_respuesta']:.1f} m, volumen {R['relacion_volumen'] * 100:.0f} % del de la respuesta."]
    for f in R["tramos_que_fallan"]:
        out.append(f"  Entre {f['de']:.0f} y {f['a']:.0f} m de altura: solape de la planta {f['solape'] * 100:.0f} %; {f['que']} ({f['metodo_m2']} m² contra {f['respuesta_m2']} m²).")
    for nombre, L in (("Sobra", R["sobra"]), ("Falta", R["falta"])):
        for x in L[:5]:
            out.append(f"  {nombre} un trozo de {x['volumen']:.0f} m³ ({x['medidas'][0]} × {x['medidas'][1]} × {x['medidas'][2]} m) entre {x['de_z']} y {x['a_z']} m de altura, "
                       f"con el centro en ({x['centro'][0]}, {x['centro'][1]}) en los ejes de la respuesta.")
    return out


def dibujar(VA, FA, VB, FB, ruta, R=None):
    """Planta y dos alzados con la respuesta en gris y el método encima en rojo (solo contornos), y, con el resultado R, la superficie de
    la planta a cada altura de los dos (con los tramos que fallan sombreados): para ver dónde falla."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    import cv2
    fig, ax = plt.subplots(1, 4 if R else 3, figsize=(20 if R else 15, 5.6))
    for a, (i, j, tit) in zip(ax, ((0, 1, "Planta"), (0, 2, "Alzado (X–Z)"), (1, 2, "Alzado (Y–Z)"))):
        for V, F, col, fill in ((VB, FB, "0.55", True), (VA, FA, "red", False)):
            P = V[:, [i, j]]; lo, hi = P.min(0) - 2, P.max(0) + 2; s = 0.1; n = np.ceil((hi - lo) / s).astype(int) + 1
            from .comparar_foto import pintar_triangulos
            M = pintar_triangulos(np.zeros((n[1], n[0]), np.uint8), (P[F] - lo) / s)
            cs, _ = cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in cs:
                q = c[:, 0, :] * s + lo
                if fill: a.fill(q[:, 0], q[:, 1], color=col, alpha=0.45, lw=0)
                else: a.plot(np.r_[q[:, 0], q[:1, 0]], np.r_[q[:, 1], q[:1, 1]], color=col, lw=1.2)
        a.set_aspect("equal"); a.set_title(tit); a.grid(alpha=0.3)
    if R:
        a = ax[3]; z = [h["z"] for h in R["por_alturas"]]
        a.plot([h["respuesta"] for h in R["por_alturas"]], z, color="0.4", lw=2, label="respuesta"); a.plot([h["metodo"] for h in R["por_alturas"]], z, color="red", lw=1.5, label="método")
        for f in R["tramos_que_fallan"]: a.axhspan(f["de"], f["a"], color="red", alpha=0.08)
        a.set_xlabel("superficie de la planta (m²)"); a.set_ylabel("altura (m)"); a.set_title(f"Planta a cada altura · solape {R['solape'] * 100:.0f} %"); a.legend(); a.grid(alpha=0.3)
    fig.suptitle("Gris: la respuesta (maqueta a mano). Rojo: el método."); fig.tight_layout(); fig.savefig(ruta, dpi=110); plt.close(fig)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpeta = a[0]; VB, FB, nota = respuesta(carpeta); VA, FA = del_metodo(carpeta)
    R, VA2 = examinar(VA, FA, VB, FB); R["respuesta"] = nota
    json.dump(R, open(os.path.join(carpeta, "examen_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in frases(R): print(f)
    H, parar = apuntar(carpeta, R)
    if parar: print(f"PARAR ESTA LÍNEA: en los tres últimos intentos el solape no ha mejorado (mejor anterior {max(h['solape'] for h in H[:-3]) * 100:.0f} %).")
    if "--salida" in a:
        sal = a[a.index("--salida") + 1]; os.makedirs(sal, exist_ok=True); dibujar(VA2, FA, VB, FB, os.path.join(sal, "examen.png"), R); print(os.path.join(sal, "examen.png"))
