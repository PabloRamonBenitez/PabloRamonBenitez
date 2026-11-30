"""Agente buscador de fotos de un edificio, con criterio propio en tres decisiones:
 1) IDIOMAS: se deducen del país (OSM) y de la época (Wikidata: año) + nombres oficiales en cada idioma (Wikidata/OSM) + arquitectos.
    Después se reparte el presupuesto de consultas según el rendimiento de cada idioma (fotos útiles nuevas por consulta).
 2) FUENTES: según el tipo de edificio y lo que falta: Commons (categoría y alrededores), PastVu si es ex-URSS o hay interés histórico,
    Openverse, y búsqueda web si la red lo permite. Instagram/vídeo: solo se anotan enlaces para revisión manual.
 3) PRIORIDAD: puntuación = novedad de punto de vista × utilidad para medir × época × fiabilidad × licencia.
    La «novedad» la manda la cobertura: sectores alrededor del edificio y necesidades que el verificador marca sin 2.ª referencia.
Uso: python agente.py config.json SALIDA   (SALIDA debe estar FUERA del repositorio: las fotos son de terceros)"""
import sys, os, json, math, time, hashlib, collections, io
import numpy as np, requests
from PIL import Image
import fuentes as F

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "triaje"))
IDIOMAS_PAIS = {"ua": ["uk", "ru", "en"], "ru": ["ru", "en"], "by": ["be", "ru", "en"], "es": ["es", "en"], "fr": ["fr", "en"], "de": ["de", "en"], "it": ["it", "en"], "pl": ["pl", "en"]}
EXTRA = {"uk": ["фото", "архітектура", "історія"], "ru": ["фото", "архитектура", "1980-е"], "en": ["photo", "architecture", "brutalism", "soviet modernism"],
         "es": ["foto", "arquitectura"]}
PESO_FUENTE = {"pastvu": 1.0, "commons": 0.9, "openverse": 0.8, "flickr": 0.8, "web": 0.55}
PESO_TRIAJE = {"fachada": 1.0, "aerea": 0.9, "plano_dibujo": 0.8, "detalle": 0.55, "maqueta_render": 0.5, "mapa_satelite": 0.35, "irrelevante": 0.0}


def lic_peso(l):
    l = (l or "").lower()
    if "flickr" in l: return 0.7     # Flickr: la licencia de cada foto está en su página; el canal no la da
    if "pastvu" in l: return 0.8     # PastVu: fotos de archivo con atribución; antes caía en 0,5 por no reconocer el texto
    if any(k in l for k in ("cc0", "public domain", "pd", "pdm")): return 1.0
    if "cc" in l or "by" in l: return 0.9
    return 0.5


def azimut(lat0, lon0, lat, lon):
    dx = (lon - lon0) * math.cos(math.radians(lat0)); dy = lat - lat0
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360       # 0 = cámara al norte del edificio


class Agente:
    def __init__(self, cfg, salida):
        self.cfg = cfg; self.out = salida; os.makedirs(f"{salida}/min", exist_ok=True)
        self.log = []; self.cands = {}; self.rend_idioma = collections.Counter(); self.cons_idioma = collections.Counter(); self.por_consulta = collections.Counter()

    def nota(self, *a):
        s = " ".join(str(x) for x in a); print(s, flush=True); self.log.append(s)

    # ---------------- identidad y criterio 1: idiomas
    def identidad(self):
        c = self.cfg; n = F.nominatim(c["nombre"]); self.osm = n or {}
        qid = c.get("wikidata") or (n or {}).get("extratags", {}).get("wikidata")
        self.wd = F.wikidata(qid) if qid else {}
        self.lat = float(c.get("lat") or self.wd.get("lat") or n["lat"]); self.lon = float(c.get("lon") or self.wd.get("lon") or n["lon"])
        pais = ((n or {}).get("address", {}) or {}).get("country_code") or c.get("pais", "")
        if not pais and n: pais = "ua" if "Україна" in n.get("display_name", "") else ""
        idi = list(dict.fromkeys(c.get("idiomas") or IDIOMAS_PAIS.get(pais, ["en"])))
        anio = self.wd.get("anio") or c.get("anio")
        if anio and anio < 1992 and pais in ("ua", "by", "kz", "ge", "am", "az", "lt", "lv", "ee", "md") and "ru" not in idi: idi.insert(1, "ru")   # época soviética
        self.idiomas = idi
        nombres = collections.defaultdict(list)
        for l in idi:
            for v in [self.wd.get("etiquetas", {}).get(l)] + self.wd.get("alias", {}).get(l, []) + [(n or {}).get("namedetails", {}).get(f"name:{l}")]:
                if v and v not in nombres[l]: nombres[l].append(v)
            for v in c.get("nombres_extra", {}).get(l, []):
                if v not in nombres[l]: nombres[l].append(v)
        self.nombres = dict(nombres)
        self.arq = self.wd.get("arquitectos", [])
        self.nota(f"[identidad] {c['nombre']} → Wikidata {qid}, ({self.lat:.5f}, {self.lon:.5f}), país {pais}, año {anio}")
        self.nota(f"[criterio 1: idiomas] {idi} (país + época); nombres: {json.dumps(self.nombres, ensure_ascii=False)}; arquitectos: {self.arq}")

    def etiquetas_flickr(self):
        """Etiquetas de Flickr: cada palabra propia del nombre (todas las transliteraciones) con la ciudad, y pegada a «hotel»/«готель»…"""
        import re
        propias = list(dict.fromkeys(t.lower() for l in self.nombres.values() for v in l for t in re.findall(r"\w+", v) if len(t) >= 4 and t.lower() not in F.GENERICAS))
        propias += [t for t in self.cfg.get("etiquetas_flickr_extra", []) if t not in propias]
        ciudades = list(dict.fromkeys(v.lower() for v in self.cfg.get("ciudad", {}).values())) + [c for c in self.cfg.get("ciudad_alias", []) if c]
        tipo = self.cfg.get("tipo_flickr", [])
        out = [[p, c] for p in propias for c in ciudades] + [[t + p] for p in propias for t in tipo] + [[p + t] for p in propias for t in tipo]
        self.nota(f"  [flickr] {len(out)} consultas de etiquetas")
        return out

    def consultas(self, l, ronda):
        base = self.nombres.get(l, [])[:4]; ciudad = self.cfg.get("ciudad", {}).get(l, "")
        q = [f"{b} {ciudad}".strip() for b in base]
        if ronda == 2:
            q = [f"{b} {e}" for b in base[:2] for e in EXTRA.get(l, [])] + [f"{a.get(l)} {base[0] if base else ''}" for a in self.arq if a.get(l)]
            q += [f"{b} {t}" for b in base[:1] for nec in self.cfg.get("necesidades", []) for t in nec.get("terminos", {}).get(l, [])]
        return list(dict.fromkeys(q))

    # ---------------- criterio 2: fuentes
    def plan_fuentes(self):
        p = ["commons_categoria", "commons_cerca", "commons_busca", "openverse"]
        exurss = self.osm and any(k in self.osm.get("display_name", "") for k in ("Україна", "Россия", "Беларусь", "Ukraine"))
        if exurss or self.cfg.get("historico", True): p.insert(0, "pastvu")
        p.append("flickr")      # añadido tras la prueba: el canal público de Flickr sí tenía el Salyut
        if self.cfg.get("web", True): p.append("web")
        self.nota(f"[criterio 2: fuentes] {p}  (PastVu {'sí' if 'pastvu' in p else 'no'}: ex-URSS/histórico; web: {'sí' if 'web' in p else 'no'})")
        return p

    def añade(self, lst, l=""):
        nuevos = 0
        for c in lst:
            if not c.get("url_imagen"): continue
            k = hashlib.md5(c["url_imagen"].encode()).hexdigest()[:16]
            if k not in self.cands: c["id"] = k; c["idioma"] = c.get("idioma") or l; self.cands[k] = c; nuevos += 1
        return nuevos

    def buscar(self):
        plan = self.plan_fuentes(); cat = self.wd.get("categoria_commons")
        def seguro(nombre, fn, *a):
            try: lst = fn(*a)
            except Exception as e: self.nota(f"    ! {nombre} falló: {type(e).__name__}: {str(e)[:120]}"); lst = []
            self.por_consulta[nombre] += len(lst); self.nota(f"  {nombre}: {len(lst)} resultados, {self.añade(lst)} nuevas")
        if "pastvu" in plan: seguro("pastvu", F.pastvu, self.lat, self.lon)
        if cat: seguro(f"commons_categoria «{cat}»", F.commons_categoria, cat)
        seguro("commons_cerca 400 m", F.commons_cerca, self.lat, self.lon)
        if "flickr" in plan:
            for tags in self.etiquetas_flickr():
                seguro("flickr " + ",".join(tags), F.flickr_etiquetas, tags); time.sleep(1)
        for ronda in (1, 2):
            orden = self.idiomas if ronda == 1 else sorted(self.idiomas, key=lambda l: -(self.rend_idioma[l] + 1) / (self.cons_idioma[l] + 1))
            for l in orden:
                qs = self.consultas(l, ronda)
                if ronda == 2:   # presupuesto según rendimiento de la ronda 1
                    r = (self.rend_idioma[l] + 1) / (self.cons_idioma[l] + 1); qs = qs[:max(2, min(len(qs), int(2 + 6 * r)))]
                for q in qs:
                    n = 0
                    for fn in ("commons_busca", "openverse", "web"):
                        if fn not in plan: continue
                        try: lst = getattr(F, "web_imagenes" if fn == "web" else fn)(q, l)
                        except Exception as e: self.nota(f"    ! {fn} falló: {type(e).__name__}: {str(e)[:120]}"); lst = []
                        n += self.añade(lst, l); self.por_consulta[fn] += len(lst); time.sleep(0.5)
                    self.cons_idioma[l] += 1; self.rend_idioma[l] += n
                    self.nota(f"  [r{ronda} {l}] «{q}» → {n} nuevas")
        self.nota(f"[rendimiento por idioma] " + ", ".join(f"{l}: {self.rend_idioma[l]} en {self.cons_idioma[l]} consultas" for l in self.idiomas))

    # ---------------- descarga de miniaturas, duplicados, triaje
    def miniaturas(self, maxn=400):
        import triaje as T, torch
        self.T = T; ok = 0
        for k, c in list(self.cands.items())[:maxn * 2]:
            if ok >= maxn: break
            url = c.get("url_miniatura") or c["url_imagen"]
            try:
                if os.path.exists(f"{self.out}/min/{k}.jpg"): im = Image.open(f"{self.out}/min/{k}.jpg").convert("RGB")   # relanzamiento
                else: r = F._get(url, intentos=3); im = Image.open(io.BytesIO(r.content)).convert("RGB")
            except Exception as e:
                c["error"] = f"descarga: {type(e).__name__}: {str(e)[:80]}"; continue
            im.thumbnail((640, 640)); im.save(f"{self.out}/min/{k}.jpg", quality=88); c["min"] = f"min/{k}.jpg"; ok += 1
            c.setdefault("ancho", im.width) if c.get("ancho") is None else None
            M = T._modelo()
            with torch.no_grad():
                f = T._vec(M["m"].get_image_features(**M["p"](images=im, return_tensors="pt"))); f = (f / f.norm(dim=-1, keepdim=True))[0].numpy()
            c["_emb"] = f; tr = T.clasifica(im); c["triaje"] = tr["clase"]; c["triaje_prob"] = tr["prob"]
        self.nota(f"[miniaturas] {ok} descargadas de {len(self.cands)} candidatas")
        # sonda del triaje si existe (mejor en fachadas)
        try:
            import joblib; sonda = joblib.load(os.path.join(AQUI, "..", "triaje", "sonda_triaje.joblib"))
            for c in self.cands.values():
                if "_emb" in c: c["triaje"] = str(sonda.predict(c["_emb"][None])[0])
        except Exception as e: self.nota("  (sin sonda de triaje:", e, ")")
        # duplicados por similitud CLIP: se queda la de mayor resolución
        ids = [k for k, c in self.cands.items() if "_emb" in c]; E = np.stack([self.cands[k]["_emb"] for k in ids]) if ids else np.zeros((0, 512))
        S = E @ E.T if len(ids) else E; dup = 0
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if S[i, j] > 0.95:
                    a, b = self.cands[ids[i]], self.cands[ids[j]]
                    if a.get("duplicado_de") or b.get("duplicado_de"): continue
                    pa = (a.get("ancho") or 0) * (a.get("alto") or 0); pb = (b.get("ancho") or 0) * (b.get("alto") or 0)
                    (b if pa >= pb else a)["duplicado_de"] = (a if pa >= pb else b)["id"]; dup += 1
        self.nota(f"[duplicados] {dup} marcados (similitud CLIP > 0,95)")

    # ---------------- pertinencia: ¿la foto es DEL edificio?
    def pertinencia(self):
        """Añadido tras la primera ejecución del Salut: el radio de 400 m de Commons trae el barrio entero (Lavra, monumentos, actos)
        y la puntuación no lo distinguía. Anclas = título con el nombre del edificio o foto de su categoría de Commons.
        Resto: parecido CLIP con las anclas (máximo): > 0,80 → 1; 0,72–0,80 → 0,5; por debajo → 0,1."""
        claves = {t.lower() for l in self.nombres.values() for v in l for t in __import__("re").findall(r"\w+", v) if len(t) >= 5 and t.lower() not in F.GENERICAS}
        claves |= {t.lower() for t in self.cfg.get("claves_titulo", [])}
        con = [c for c in self.cands.values() if "_emb" in c]
        titulo = lambda c: any(k in (c.get("titulo") or "").lower() for k in claves)
        # anclas seguras: categoría de Commons del edificio y PastVu (situada a < 300 m) con el nombre en el título.
        # Un título con el nombre NO basta: en el crematorio «memory» metió 18 fotos de actos oficiales (2.ª iteración).
        anclas = [c for c in con if c.get("consulta", "").startswith("categoría") or (c["fuente"] == "pastvu" and titulo(c))]
        A = np.stack([c["_emb"] for c in anclas]) if anclas else None
        for c in con:
            if c in anclas: c["pertinencia"], c["sim_anclas"] = 1.0, 1.0; continue
            sim = float(max((A @ c["_emb"]).max() if A is not None else 0, 0)); c["sim_anclas"] = round(sim, 3)
            if titulo(c): c["pertinencia"] = 1.0 if sim > 0.72 else (0.5 if sim > 0.62 else 0.15)
            else: c["pertinencia"] = 1.0 if sim > 0.80 else (0.5 if sim > 0.72 else 0.1)
        self.nota(f"[pertinencia] claves de título {sorted(claves)}; {len(anclas)} anclas seguras; pertinencia: {dict(collections.Counter(c['pertinencia'] for c in con))}")

    # ---------------- criterio 3: prioridad con cobertura
    def puntua(self):
        era = self.cfg.get("epoca_objetivo")      # p. ej. [1980, 1990]
        sectores = collections.Counter(); ord_ = []
        val = [c for c in self.cands.values() if "_emb" in c and not c.get("duplicado_de") and c.get("triaje") != "irrelevante"]
        for c in val:
            if c.get("lat") and c.get("lon"):
                d = math.dist((c["lat"], c["lon"] * math.cos(math.radians(self.lat))), (self.lat, self.lon * math.cos(math.radians(self.lat)))) * 111000
                c["dist_m"] = round(d); c["sector"] = int(azimut(self.lat, self.lon, c["lat"], c["lon"]) // 45) if d > 15 else None
        # orden voraz: cada foto elegida reduce la novedad de su sector (si tiene posición) y la de las fotos que se le PARECEN.
        # Diversidad por imagen (añadida a petición de Pablo): Flickr, la categoría de Commons y casi todo PastVu no traen posición,
        # así que los sectores no actuaban y salían decenas de tomas casi iguales. Se penaliza el parecido CLIP con lo ya elegido:
        # parecido <= 0,75 → sin penalización; 0,95 → ×0,1. Solo cuentan como «ya elegidas» las fotos pertinentes (>= 0,5).
        div = self.cfg.get("diversidad_imagen", True)
        E = np.stack([c["_emb"] for c in val]) if val else np.zeros((0, 512)); maxsim = np.zeros(len(val)); idx = {id(c): i for i, c in enumerate(val)}
        def s(c):
            px = (c.get("ancho") or 600) * (c.get("alto") or 400); util = min(1.0, math.sqrt(px) / 1500) * 0.6 + 0.4
            ep = 1.0 if not era or not c.get("anio") else (1.0 if era[0] <= c["anio"] <= era[1] else max(0.4, 1 - abs(c["anio"] - (era[0] + era[1]) / 2) / 60))
            nov = 1.0 if c.get("sector") is None else 1.0 / (1 + sectores[c["sector"]])
            ms = float(maxsim[idx[id(c)]]); nvi = float(np.clip((0.95 - ms) / 0.20, 0.1, 1.0)) if div else 1.0
            nec = 1.0 + 0.5 * any(c.get("triaje") in n.get("vistas", []) for n in self.cfg.get("necesidades", []))
            fu = PESO_FUENTE.get(c["fuente"].split(":")[0], 0.6)
            per = c.get("pertinencia", 1.0)
            return per * PESO_TRIAJE.get(c.get("triaje"), 0.5) * util * ep * (0.5 + 0.5 * nov) * nvi * nec * fu * lic_peso(c.get("licencia")), dict(pertinencia=per, util=round(util, 2), epoca=round(ep, 2), novedad=round(nov, 2), novedad_imagen=round(nvi, 2), parecido_max=round(ms, 3), necesidad=nec, fuente=fu)
        pend = list(val)
        while pend:
            pend.sort(key=lambda c: -s(c)[0]); c = pend.pop(0); c["puntos"], c["desglose"] = s(c); c["puntos"] = round(c["puntos"], 4)
            if c.get("sector") is not None: sectores[c["sector"]] += 1
            if c.get("pertinencia", 1.0) >= 0.5: maxsim = np.maximum(maxsim, E @ c["_emb"])
            ord_.append(c)
        self.orden = ord_
        self.vistas = self.cuenta_vistas()
        self.nota(f"[criterio 3: prioridad] {len(ord_)} fotos útiles ordenadas (diversidad por imagen: {'sí' if div else 'no'}); sectores (0=N,1=NE…): {dict(sorted(sectores.items()))}")
        self.nota(f"[vistas] {self.vistas}")

    def cuenta_vistas(self, umbral=0.80, top=40):
        """Grupos de «vista parecida» entre las fotos pertinentes (pertinencia 1): enlace medio, parecido CLIP > umbral.
        Cuántos grupos distintos entran en las `top` primeras y cuántas fotos aporta el grupo más repetido. Es una aproximación:
        CLIP mezcla punto de vista con luz, época y encuadre."""
        from scipy.cluster.hierarchy import linkage, fcluster
        per = [c for c in self.orden if c.get("pertinencia", 1.0) >= 1.0]
        if len(per) < 2: return {}
        X = np.stack([c["_emb"] for c in per]); Z = linkage(X, "average", metric="cosine"); g = fcluster(Z, 1 - umbral, "distance")
        for c, k in zip(per, g): c["grupo_vista"] = int(k)
        topc = [c.get("grupo_vista") for c in self.orden[:top] if c.get("grupo_vista")]
        cnt = collections.Counter(topc)
        return dict(grupos_total=int(g.max()), pertinentes=len(per), grupos_en_top=len(cnt), pertinentes_en_top=len(topc), max_por_grupo_en_top=max(cnt.values()) if cnt else 0)

    def guarda(self):
        cat = [{k: v for k, v in c.items() if not k.startswith("_")} for c in self.cands.values()]
        resumen = dict(edificio=self.cfg["nombre"], wikidata=self.wd.get("qid"), idiomas=self.idiomas, nombres=self.nombres,
                       candidatas=len(self.cands), con_miniatura=sum(1 for c in self.cands.values() if "min" in c),
                       utiles_ordenadas=len(self.orden), por_fuente=dict(collections.Counter(c["fuente"].split(":")[0] for c in self.orden)),
                       por_triaje=dict(collections.Counter(c.get("triaje") for c in self.orden)),
                       vistas=getattr(self, "vistas", {}),
                       por_pertinencia=dict(collections.Counter(str(c.get("pertinencia")) for c in self.orden)),
                       por_idioma_rendimiento={l: [self.rend_idioma[l], self.cons_idioma[l]] for l in self.idiomas},
                       top20=[dict(puntos=c["puntos"], pertinencia=c.get("pertinencia"), titulo=(c.get("titulo") or "")[:80], fuente=c["fuente"], triaje=c.get("triaje"), anio=c.get("anio"), sector=c.get("sector"), pagina=c.get("pagina"), licencia=c.get("licencia")) for c in self.orden[:20]],
                       revision_manual=self.cfg.get("revision_manual", []),
                       resultados_por_fuente_brutos=dict(self.por_consulta), web=F.WEB_STATS, hosts_bloqueados=F.BLOQUEADOS,
                       fallos=collections.Counter(h for h, _ in F.FALLOS), sectores=dict(collections.Counter(c.get("sector") for c in self.orden)),
                       por_idioma_utiles=dict(collections.Counter(c.get("idioma") or "-" for c in self.orden)))
        json.dump(cat, open(f"{self.out}/catalogo.json", "w"), ensure_ascii=False, indent=1)
        json.dump(resumen, open(f"{self.out}/resumen.json", "w"), ensure_ascii=False, indent=1)
        open(f"{self.out}/registro.txt", "w").write("\n".join(self.log))
        # lámina con las 40 primeras
        ims = [Image.open(f"{self.out}/{c['min']}") for c in self.orden[:40]]
        if ims:
            W = 8; t = 200; L = Image.new("RGB", (W * t, ((len(ims) - 1) // W + 1) * t), "white")
            for i, im in enumerate(ims):
                im = im.copy(); im.thumbnail((t - 6, t - 6)); L.paste(im, ((i % W) * t + 3, (i // W) * t + 3))
            L.save(f"{self.out}/lamina_top40.jpg", quality=85)
        return resumen


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
    assert not os.path.abspath(out).startswith(os.path.abspath(os.path.join(AQUI, "..", ".."))), "SALIDA fuera del repositorio (fotos de terceros)"
    a = Agente(cfg, out); a.identidad()
    cache = f"{out}/busqueda.json"     # la búsqueda tarda ~20 min: se guarda y se reutiliza si se relanza sobre la misma SALIDA
    if os.path.exists(cache):
        d = json.load(open(cache)); a.cands = d["cands"]; a.rend_idioma.update(d["rend"]); a.cons_idioma.update(d["cons"]); a.por_consulta.update(d["por_consulta"])
        F.WEB_STATS.update(d["web"]); F.BLOQUEADOS.update(d["bloq"]); F.FALLOS.extend(map(tuple, d["fallos"])); a.nota(f"[búsqueda] reutilizada de {cache}: {len(a.cands)} candidatas")
    else:
        a.buscar()
        json.dump(dict(cands=a.cands, rend=a.rend_idioma, cons=a.cons_idioma, por_consulta=a.por_consulta, web=F.WEB_STATS, bloq=F.BLOQUEADOS, fallos=F.FALLOS),
                  open(cache, "w"), ensure_ascii=False)
    a.miniaturas(int(cfg.get("max_miniaturas", 400))); a.pertinencia(); a.puntua()
    print(json.dumps(a.guarda(), ensure_ascii=False, indent=1)[:4000])
