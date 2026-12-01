"""Agente buscador de fotos de un edificio, con criterio propio en tres decisiones:
 1) IDIOMAS: se deducen del país (OSM) y de la época (Wikidata: año) + nombres oficiales en cada idioma (Wikidata/OSM) + arquitectos.
    Después se reparte el presupuesto de consultas según el rendimiento de cada idioma (fotos útiles nuevas por consulta).
 2) FUENTES: según el tipo de edificio y lo que falta: Commons (categoría y alrededores), PastVu si es ex-URSS o hay interés histórico,
    Openverse, y búsqueda web si la red lo permite. Instagram/vídeo: solo se anotan enlaces para revisión manual.
 3) PRIORIDAD: puntuación = novedad de punto de vista × utilidad para medir × época × fiabilidad × licencia.
    La «novedad» la manda la cobertura: sectores alrededor del edificio y necesidades que el verificador marca sin 2.ª referencia.
Uso: python agente.py config.json SALIDA   (SALIDA debe estar FUERA del repositorio: las fotos son de terceros)"""
import sys, os, json, math, time, hashlib, collections, io, re
import numpy as np, requests
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "curador"))   # fuentes.py vive ahora en curador/
import fuentes as F

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "triaje")); sys.path.insert(0, os.path.join(AQUI, "..", "..", "curador"))
IDIOMAS_PAIS = {"ua": ["uk", "ru", "en"], "ru": ["ru", "en"], "by": ["be", "ru", "en"], "es": ["es", "en"], "fr": ["fr", "en"], "de": ["de", "en"], "it": ["it", "en"], "pl": ["pl", "en"]}
EXTRA = {"uk": ["фото", "архітектура", "історія"], "ru": ["фото", "архитектура", "история"], "en": ["photo", "architecture", "history"],
         "es": ["foto", "arquitectura", "historia"], "pt": ["foto", "arquitetura", "história"], "fr": ["photo", "architecture", "histoire"],
         "de": ["Foto", "Architektur", "Geschichte"], "it": ["foto", "architettura", "storia"], "pl": ["zdjęcie", "architektura", "historia"],
         "sk": ["foto", "architektúra", "história"], "cs": ["foto", "architektura", "historie"]}
PESO_FUENTE = {"articulo": 0.9, "pastvu": 1.0, "commons": 0.9, "openverse": 0.8, "flickr": 0.8, "web": 0.55}
PESO_TIPO = {"archivo_bn": 0.8, "maqueta": 1.0, "aerea": 1.0, "cenital": 1.0, "lateral_trasera": 1.0, "obra": 0.9, "plano_dibujo": 0.9, "frontal_calle": 0.8, "detalle": 0.5, "interior": 0.3}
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
        """Solo hace falta `nombre` en la configuración (y, opcional, lat/lon o wikidata). Todo lo demás se deduce:
        Wikidata (por OSM o por búsqueda) → país → lenguas oficiales + inglés; nombres y alias en esas lenguas; ciudad (P131);
        época (inauguración/construcción); ruso si es ex-URSS y anterior a 1992."""
        c = self.cfg; n = F.nominatim(c["nombre"]); self.osm = n or {}
        la0 = float(c["lat"]) if c.get("lat") else (float(n["lat"]) if n else None); lo0 = float(c["lon"]) if c.get("lon") else (float(n["lon"]) if n else None)
        qid = c.get("wikidata") or (n or {}).get("extratags", {}).get("wikidata") or F.wikidata_buscar(c["nombre"], la0, lo0)
        self.wd = F.wikidata(qid) if qid else {}
        self.lat = float(c.get("lat") or self.wd.get("lat") or la0); self.lon = float(c.get("lon") or self.wd.get("lon") or lo0)
        pais = ((n or {}).get("address", {}) or {}).get("country_code") or c.get("pais", "")
        idi = list(c.get("idiomas") or [])
        if not idi and self.wd.get("pais_qid"):
            try:   # como mucho 2 lenguas del país: las que tienen artículo sobre el edificio; códigos de 2 letras primero
                lp = sorted(F.lenguas_pais(self.wd["pais_qid"]), key=lambda x: len(x) != 2)
                art = set(F.articulos_por_lengua(self.wd["qid"])); con = [x for x in lp if x in art]
                idi = (con or lp[:1])[:2]
            except Exception as e: self.nota("  (lenguas del país:", e, ")")
        if not idi: idi = IDIOMAS_PAIS.get(pais, [])
        idi = list(dict.fromkeys(idi + ["en"]))
        anio = self.wd.get("anio") or c.get("anio")
        if (not anio or anio < 1992) and pais in ("ua", "by", "kz", "ge", "am", "az", "lt", "lv", "ee", "md", "uz", "kg", "tj", "tm") and "ru" not in idi: idi.insert(1, "ru")
        self.idiomas = idi
        if not c.get("epoca_objetivo") and anio: c["epoca_objetivo"] = [anio - 5, anio + 10]
        if not c.get("ciudad") and self.wd.get("lugar_qid"):
            try: c["ciudad"] = F.etiquetas(F.ciudad_qid(self.wd["lugar_qid"]), idi)
            except Exception: pass
        if not c.get("ciudad") and n: c["ciudad"] = {l: (n.get("address", {}) or {}).get("city", "") for l in idi}
        nombres = collections.defaultdict(list)
        for l in idi:
            for v in [self.wd.get("etiquetas", {}).get(l)] + self.wd.get("alias", {}).get(l, []) + [(n or {}).get("namedetails", {}).get(f"name:{l}")]:
                if v and v not in nombres[l]: nombres[l].append(v)
            for v in c.get("nombres_extra", {}).get(l, []):
                if v not in nombres[l]: nombres[l].append(v)
        if not any(nombres.values()): nombres["en"].append(c["nombre"])
        self.nombres = dict(nombres)
        self.arq = [{l: a[l] for l in idi if l in a} for a in self.wd.get("arquitectos", [])]
        self.nota(f"[identidad] {c['nombre']} → Wikidata {qid}, ({self.lat:.5f}, {self.lon:.5f}), país {pais}, año {anio}, ciudad {c.get('ciudad')}")
        self.nota(f"[criterio 1: idiomas] {idi} (lenguas oficiales del país + inglés); nombres: {json.dumps(self.nombres, ensure_ascii=False)}; arquitectos: {self.arq}")

    def nombres_propios(self):
        """Nombre propio de cada nombre: sin puntuación ni palabras de tipo (hotel, edificio, дом…) ni la ciudad. Frases, no palabras sueltas."""
        import re
        tipo = F.TIPOS_EDIFICIO | {re.sub(r"\W+", " ", v.lower()).strip() for v in self.cfg.get("ciudad", {}).values() if v}
        out = []
        for l in self.nombres.values():
            for v in l:
                t = [w for w in re.findall(r"\w+", v.lower()) if w not in tipo and len(w) >= 3]
                f = " ".join(t)
                if len(f) >= 4 and f not in out: out.append(f)
                # lenguas que declinan (ru, uk, pl, sk, cs…): raíz sin la vocal final («наркомфина» → «наркомфин»); se compara como prefijo
                if t and re.search(r"[а-яіїєґ]", f) or any(ch in f for ch in "ąęłńśźżčšžťďľĺŕ"):
                    r_ = re.sub(r"[аяыиуюеоьйaeiouy]$", "", f)
                    if len(r_) >= 4 and r_ not in out: out.append(r_)
        return out

    def claves(self):
        """Claves para reconocer el edificio en títulos y páginas: el nombre propio completo como frase (antes: palabras sueltas,
        y en «Torres Blancas» o «Hotel Panorama» la palabra sola coincide con cualquier cosa)."""
        return sorted(set(self.nombres_propios()) | {t.lower() for t in self.cfg.get("claves_titulo", [])})

    def etiquetas_flickr(self):
        """Etiquetas de Flickr: cada palabra propia del nombre (todas las transliteraciones) con la ciudad, y pegada a «hotel»/«готель»…"""
        import re
        np_ = self.nombres_propios()
        propias = list(dict.fromkeys([f.replace(" ", "") for f in np_]))     # etiqueta de Flickr = nombre propio pegado («torresblancas»)
        propias += [t for t in self.cfg.get("etiquetas_flickr_extra", []) if t not in propias]
        import unicodedata
        asc = lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()
        ciudades = [re.sub(r"\W+", "", v.lower()) for v in self.cfg.get("ciudad", {}).values() if v] + list(self.cfg.get("ciudad_alias", []))
        ciudades = list(dict.fromkeys([x for x in ciudades if x] + [asc(x) for x in ciudades if x and asc(x)]))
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
        p.append("articulos")   # añadido 30/11: fuente de las imágenes con información distinta
        p.append("flickr")      # añadido tras la prueba: el canal público de Flickr sí tenía el Salyut
        if self.cfg.get("web", False): p.append("web")     # por defecto NO: desde un servidor los motores devuelven resultados ajenos (ver RESULTADOS §1)
        self.nota(f"[criterio 2: fuentes] {p}  (PastVu {'sí' if 'pastvu' in p else 'no'}: ex-URSS/histórico; web: {'sí' if 'web' in p else 'no'})")
        return p

    def añade(self, lst, l=""):
        nuevos = 0
        for c in lst:
            if not c.get("url_imagen"): continue
            k = hashlib.md5(c["url_imagen"].encode()).hexdigest()[:16]
            if k not in self.cands:
                if c.get("_bytes"):   # artículos: la imagen ya viene descargada; se guarda ya la miniatura (la caché es JSON)
                    try: im = Image.open(io.BytesIO(c.pop("_bytes"))).convert("RGB"); assert min(im.size) >= 180
                    except Exception: continue
                    c["ancho"], c["alto"] = im.size; im.thumbnail((640, 640)); im.save(f"{self.out}/min/{k}.jpg", quality=90)
                c["id"] = k; c["idioma"] = c.get("idioma") or l; self.cands[k] = c; nuevos += 1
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
        if "articulos" in plan:   # imágenes de artículos que hablan del edificio (maquetas, perspectivas, aéreas, traseras)
            semillas = list(self.cfg.get("paginas_semilla", []))
            try: semillas += F.enlaces_wikipedia(self.wd["qid"]) if self.wd.get("qid") else []
            except Exception as e: self.nota(f"    ! enlaces de Wikipedia: {e}")
            self.nota(f"  [articulos] {len(semillas)} páginas semilla (Wikipedias del edificio + config)")
            seguro("articulos", F.articulos, list(dict.fromkeys(semillas)), self.claves(), 1, int(self.cfg.get("max_paginas", 40)))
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
        # Prueba a ciegas (Torres Blancas): con el orden fijo por fuente, «artículos» trajo 618 imágenes, llenó el cupo de 600
        # y la categoría de Commons no llegó a descargarse → 0 anclas → 0 fotos útiles. Ahora: primero las anclas posibles
        # (categoría de Commons y PastVu), después las fuentes por turnos, para que ninguna se coma el cupo.
        prio = {"articulo": 0, "pastvu": 1, "commons": 2, "flickr": 3}
        fuente = lambda c: "categoria" if c.get("consulta", "").startswith("categoría") or c["fuente"] == "pastvu" else c["fuente"].split(":")[0]
        grupos = collections.defaultdict(list)
        for kv in self.cands.items(): grupos[fuente(kv[1])].append(kv)
        orden = grupos.pop("categoria", []); colas = [grupos[g] for g in sorted(grupos, key=lambda g: prio.get(g, 4))]
        while any(colas):
            for q in colas:
                if q: orden.append(q.pop(0))
        for k, c in orden:
            if ok >= maxn: break
            url = c.get("url_miniatura") or c["url_imagen"]
            try:
                if os.path.exists(f"{self.out}/min/{k}.jpg"): im = Image.open(f"{self.out}/min/{k}.jpg").convert("RGB")   # relanzamiento
                elif c.get("_bytes"): im = Image.open(io.BytesIO(c["_bytes"])).convert("RGB")
                else: r = F._get(url, intentos=3); im = Image.open(io.BytesIO(r.content)).convert("RGB")
                if min(im.size) < 180: c["error"] = "imagen pequeña"; continue
            except Exception as e:
                c["error"] = f"descarga: {type(e).__name__}: {str(e)[:80]}"; continue
            im.thumbnail((640, 640)); im.save(f"{self.out}/min/{k}.jpg", quality=88); c["min"] = f"min/{k}.jpg"; ok += 1
            c.setdefault("ancho", im.width) if c.get("ancho") is None else None
            M = T._modelo()
            with torch.no_grad():
                f = T._vec(M["m"].get_image_features(**M["p"](images=im, return_tensors="pt"))); f = (f / f.norm(dim=-1, keepdim=True))[0].numpy()
            c["_emb"] = f; tr = T.clasifica(im); c["triaje"] = tr["clase"]; c["triaje_prob"] = tr["prob"]
        self.nota(f"[miniaturas] {ok} descargadas de {len(self.cands)} candidatas")
        self.dino()
        self.tipo_informacion()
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

    # ---------------- tipo de información que aporta cada imagen
    TIPOS = {"frontal_calle": ["a street-level photo of the main facade of a building", "a photo of a building taken from the street in front of it"],
             "lateral_trasera": ["a photo of the back or side of a building with a service yard, annex or courtyard", "a photo of the rear of a building with low annex buildings"],
             "aerea": ["an aerial photo looking down at a building and its roof from a high viewpoint", "a drone photo of a building roof and its surroundings"],
             "cenital": ["a satellite or top-down view of a building roof", "an orthophoto of a city block seen from directly above"],
             "maqueta": ["a photo of a small architectural scale model made of cardboard or plaster, seen from above on a table",
                         "a miniature architectural model of a building complex with tiny trees and cars"],
             # sin esta clase, las fotos antiguas en blanco y negro salían como «maqueta» (14 falsas de 41 en la lámina del Salut)
             "archivo_bn": ["an old black and white archival photograph of a real building in a city street", "a vintage monochrome photo of a real building with cars and people"],
             "plano_dibujo": ["an architectural drawing, perspective sketch, plan or section", "a technical drawing of a building"],
             "obra": ["a building under construction with scaffolding or a bare concrete frame", "a construction site of a building"],
             "detalle": ["a close-up detail of part of a facade", "a close-up of windows, balconies or concrete elements"],
             "interior": ["an interior photo of a room, hall or staircase", "a hotel lobby or restaurant interior"]}

    def dino(self):
        """Huella DINOv2 (facebook/dinov2-small; CLS + media de parches) de cada miniatura, para la PERTINENCIA.
        Prueba a ciegas (4 edificios): CLIP mide «escena parecida» y una calle de la misma ciudad pasaba por el edificio
        (AUC propias/ajenas 0,62–0,86); DINOv2 reconoce mejor el MISMO objeto (AUC 0,80–0,89)."""
        import torch
        from transformers import AutoModel, AutoImageProcessor
        m = AutoModel.from_pretrained("facebook/dinov2-small").eval(); p = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
        for c in self.cands.values():
            if "_emb" not in c: continue
            with torch.no_grad(): o = m(**p(images=Image.open(f"{self.out}/{c['min']}").convert("RGB"), return_tensors="pt"))
            v = torch.cat([o.last_hidden_state[:, 0], o.last_hidden_state[:, 1:].mean(1)], 1)[0].numpy(); c["_dino"] = v / np.linalg.norm(v)

    def tipo_informacion(self):
        """Clasificación sin entrenar (CLIP) del TIPO de información: lo que el medidor puede sacar de cada imagen es distinto
        (maqueta → proporciones y remate; aérea/cenital → planta y cubierta; lateral/trasera → núcleo y alas; obra → estructura y plantas)."""
        import torch
        M = self.T._modelo(); txt = [t for v in self.TIPOS.values() for t in v]
        with torch.no_grad():
            e = self.T._vec(M["m"].get_text_features(**M["p"](text=txt, return_tensors="pt", padding=True))); e = (e / e.norm(dim=-1, keepdim=True)).numpy()
        for c in self.cands.values():
            if "_emb" not in c: continue
            s = 100 * e @ c["_emb"]; k = 0; por = {}
            for t, v in self.TIPOS.items(): por[t] = float(s[k:k + len(v)].max()); k += len(v)
            c["tipo_info"] = max(por, key=por.get)
        self.nota(f"[tipo de información] {dict(collections.Counter(c.get('tipo_info') for c in self.cands.values() if '_emb' in c))}")

    # ---------------- pertinencia: ¿la foto es DEL edificio?
    DESDE = re.compile(r"\b(desde|view from|views from|seen from|vista desde|вид с|вид із|pohľad z|pohled z|widok z|blick vom|vue depuis)\b", re.I)
    TIPOS_PROYECTO = ("maqueta", "plano_dibujo", "obra", "archivo_bn", "aerea", "cenital")

    CIUDAD = ["a wide panoramic view over a city skyline with many buildings, seen from a high rooftop or window",
              "a view of a city from above, with dozens of buildings and no single main building", "a cloudy sky over a distant city"]
    EDIF = ["a photo of one building, the building fills most of the picture", "an aerial photo of a single building and its surroundings",
            "a close-up of a building facade", "an old black and white photo of a building"]

    def panoramicas(self, con):
        """P(panorámica de ciudad sin edificio principal), CLIP sin entrenar. Solo se usa para QUITAR ANCLAS: la categoría del Copan
        tiene decenas de vistas desde la azotea que se parecen entre sí y hacían pasar cualquier panorámica (AUC 0,70 → 0,80 sin ellas).
        No se usa para descartar candidatas: tiraría también aéreas buenas (12–16 % de las propias en Torres Blancas y Copan)."""
        import torch
        M = self.T._modelo()
        with torch.no_grad():
            t = self.T._vec(M["m"].get_text_features(**M["p"](text=self.CIUDAD + self.EDIF, return_tensors="pt", padding=True))); t = (t / t.norm(dim=-1, keepdim=True)).numpy()
        for c in con:
            s = 100 * t @ c["_emb"]; p = np.exp(s - s.max()); p /= p.sum(); c["p_panoramica"] = round(float(p[:len(self.CIUDAD)].sum()), 3)

    def pertinencia(self):
        """¿La foto es DEL edificio?  (reescrita tras la prueba a ciegas en 4 edificios, 01/12/2026)
        Anclas = categoría de Commons del edificio + PastVu con el nombre en el título, MENOS las vistas «desde» el edificio
        (la categoría del Copan tiene «São Paulo desde Copan»: no se ve el edificio).
        Parecido = media de los 3 mayores parecidos DINOv2 con las anclas (una calle se parece a UNA foto; el edificio, a varias).
        Umbral RELATIVO a cada edificio: percentil 20 del parecido de las propias anclas entre sí (sin contarse a sí mismas).
        Las anclas también pasan la prueba: la categoría trae la estación de Štrbské Pleso, nubes del Tatra…
          >= umbral → 1;  umbral−0,10 … umbral → 0,5 (dudosa, aparte);  por debajo → 0,1.
        Información de proyecto (maqueta, plano, obra, archivo, aérea) de una página que nombra el edificio y >= 600 px que no alcanza
        el umbral (una maqueta o un plano no se parece a las fotos): lista aparte POR VERIFICAR; no entra en la lista principal."""
        claves = set(self.claves())
        con = [c for c in self.cands.values() if "_dino" in c]
        titulo = lambda c: F.nombra(c.get("titulo") or "", claves)
        self.panoramicas(con)
        anclas = [c for c in con if (c.get("consulta", "").startswith("categoría") or (c["fuente"] == "pastvu" and titulo(c)))
                  and not self.DESDE.search(c.get("titulo") or "") and c["p_panoramica"] <= 0.5]
        self.por_verificar = []
        if len(anclas) < 4:
            self.nota(f"[pertinencia] solo {len(anclas)} anclas: no se puede verificar por imagen; todo queda como dudoso")
            for c in con: c["pertinencia"], c["sim_anclas"] = 0.5, None
            return
        A = np.stack([c["_dino"] for c in anclas]); pos = {id(c): n for n, c in enumerate(anclas)}
        def top3(c):
            s = A @ c["_dino"]
            if id(c) in pos: s[pos[id(c)]] = -1
            return float(np.sort(s)[::-1][:3].mean())
        for c in con: c["sim_anclas"] = round(top3(c), 3)
        u = float(np.percentile([c["sim_anclas"] for c in anclas], 20)); self.umbral = round(u, 3)
        for c in con:
            s = c["sim_anclas"]; c["pertinencia"] = 1.0 if s >= u else (0.5 if s >= u - 0.10 else 0.1)
            grande = max(c.get("ancho") or 0, c.get("alto") or 0) >= 600
            if c["pertinencia"] < 1 and c["fuente"] == "articulo" and titulo(c) and grande and c.get("tipo_info") in self.TIPOS_PROYECTO and s >= u - 0.30:
                c["por_verificar"] = True; self.por_verificar.append(c)
        fuera = [c for c in anclas if c["pertinencia"] < 1]
        self.nota(f"[pertinencia] claves {sorted(claves)}; {len(anclas)} anclas (sin vistas «desde»); umbral DINOv2 {u:.3f} (p20 de las anclas); "
                  f"{len(fuera)} anclas no lo pasan: {[(c.get('titulo') or '')[:40] for c in fuera][:12]}")
        self.nota(f"[pertinencia] {dict(collections.Counter(c['pertinencia'] for c in con))}; por verificar (proyecto en páginas dedicadas): {len(self.por_verificar)}")

    # ---------------- criterio 3: prioridad con cobertura
    def puntua(self):
        era = self.cfg.get("epoca_objetivo")      # p. ej. [1980, 1990]
        sectores = collections.Counter(); ord_ = []
        todas = [c for c in self.cands.values() if "_emb" in c and not c.get("duplicado_de") and c.get("triaje") != "irrelevante"]
        # SOLO pertinencia alta entra en la lista (antes competían todas y se colaban fotos ajenas: autobús, parque, otros edificios)
        val = [c for c in todas if c.get("pertinencia", 1.0) >= 1.0]
        self.dudosas = [c for c in todas if 0.5 <= c.get("pertinencia", 1.0) < 1.0]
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
        tipos_elegidos = collections.Counter()
        def s(c):
            px = (c.get("ancho") or 600) * (c.get("alto") or 400); util = min(1.0, math.sqrt(px) / 1500) * 0.6 + 0.4
            ep = 1.0 if not era or not c.get("anio") else (1.0 if era[0] <= c["anio"] <= era[1] else max(0.4, 1 - abs(c["anio"] - (era[0] + era[1]) / 2) / 60))
            nov = 1.0 if c.get("sector") is None else 1.0 / (1 + sectores[c["sector"]])
            ms = float(maxsim[idx[id(c)]]); nvi = float(np.clip((0.95 - ms) / 0.20, 0.1, 1.0)) if div else 1.0
            # información nueva: cada imagen ya elegida del mismo TIPO (y zona, si se sabe) resta valor; los tipos escasos pesan más
            ti = c.get("tipo_info"); nti = 1.0 / (1 + tipos_elegidos[(ti, c.get("sector"))] + 0.5 * tipos_elegidos[ti]) if div else 1.0
            nvi *= PESO_TIPO.get(ti, 0.7) * (0.3 + 0.7 * nti)
            nec = 1.0 + 0.5 * any(c.get("triaje") in n.get("vistas", []) for n in self.cfg.get("necesidades", []))
            fu = PESO_FUENTE.get(c["fuente"].split(":")[0], 0.6)
            per = c.get("pertinencia", 1.0)
            pt = 1.0 if c.get("tipo_info") in ("maqueta", "plano_dibujo", "aerea", "cenital", "obra") else PESO_TRIAJE.get(c.get("triaje"), 0.5)
            return per * pt * util * ep * (0.5 + 0.5 * nov) * nvi * nec * fu * lic_peso(c.get("licencia")), dict(pertinencia=per, util=round(util, 2), epoca=round(ep, 2), novedad=round(nov, 2), novedad_imagen=round(nvi, 2), parecido_max=round(ms, 3), necesidad=nec, fuente=fu)
        pend = list(val)
        while pend:
            pend.sort(key=lambda c: -s(c)[0]); c = pend.pop(0); c["puntos"], c["desglose"] = s(c); c["puntos"] = round(c["puntos"], 4)
            if c.get("sector") is not None: sectores[c["sector"]] += 1
            if c.get("pertinencia", 1.0) >= 0.5:
                maxsim = np.maximum(maxsim, E @ c["_emb"]); tipos_elegidos[(c.get("tipo_info"), c.get("sector"))] += 1; tipos_elegidos[c.get("tipo_info")] += 1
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
                       tipo_info_top40=dict(collections.Counter(c.get("tipo_info") for c in self.orden[:40])),
                       tipo_info_pertinentes=dict(collections.Counter(c.get("tipo_info") for c in self.orden if c.get("pertinencia", 0) >= 1)),
                       vistas=getattr(self, "vistas", {}),
                       por_pertinencia=dict(collections.Counter(str(c.get("pertinencia")) for c in self.orden)),
                       por_idioma_rendimiento={l: [self.rend_idioma[l], self.cons_idioma[l]] for l in self.idiomas},
                       top20=[dict(puntos=c["puntos"], pertinencia=c.get("pertinencia"), tipo_info=c.get("tipo_info"), titulo=(c.get("titulo") or "")[:80], fuente=c["fuente"], triaje=c.get("triaje"), anio=c.get("anio"), sector=c.get("sector"), pagina=c.get("pagina"), licencia=c.get("licencia")) for c in self.orden[:20]],
                       dudosas_aparte=len(getattr(self, "dudosas", [])), umbral_dino=getattr(self, "umbral", None),
                       por_verificar=[dict(tipo_info=c.get("tipo_info"), sim=c.get("sim_anclas"), titulo=(c.get("titulo") or "")[:80], pagina=c.get("pagina"), min=c.get("min")) for c in getattr(self, "por_verificar", [])],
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
        pv = [Image.open(f"{self.out}/{c['min']}") for c in getattr(self, "por_verificar", [])[:40]]
        if pv:
            W = 8; t = 200; L = Image.new("RGB", (W * t, ((len(pv) - 1) // W + 1) * t), "white")
            for i, im in enumerate(pv):
                im = im.copy(); im.thumbnail((t - 6, t - 6)); L.paste(im, ((i % W) * t + 3, (i // W) * t + 3))
            L.save(f"{self.out}/lamina_por_verificar.jpg", quality=85)
        return resumen


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
    assert not os.path.abspath(out).startswith(os.path.abspath(os.path.join(AQUI, "..", "..", ".."))), "SALIDA fuera del repositorio (fotos de terceros)"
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
