"""Agente de DOCUMENTACIÓN: dado solo el nombre de un edificio, reúne textos y documentos oficiales con medidas, cada dato con su fuente.
 1) Identidad: Nominatim + Wikidata (nombres en todos los idiomas, dirección).
 2) Textos: los artículos de Wikipedia del edificio en todos sus idiomas → frases con medidas (m, m², m³, ha, plantas, años).
 3) Licitaciones públicas (Prozorro, si el edificio está en Ucrania): busca por nombre y por dirección, se queda con las de
    proyecto, obra, restauración o levantamiento, baja pliegos y relaciones de partidas (PDF, DOC, DOCX) y extrae superficies,
    plantas y cantidades.
Los documentos descargados quedan FUERA del repositorio (SALIDA); al repo solo va el resumen con datos y enlaces.
Uso (desde producto/): python -m curador.documentos "Kyiv Crematorium" SALIDA"""
import sys, os, re, json, time, subprocess, collections
from . import fuentes as F

UNID = r"(?:(?:кубічн\w*|квадратн\w*|кубическ\w*|квадратн\w*|square|cubic)\s+(?:метр\w*|meters|metres)|кубометр\w*|м²|м2|кв\.?\s?м|м³|м3|км|м(?![а-яіїєґ])|метр\w*|m²|m2|sq\.?\s?m|m³|metres|meters|m(?![a-z])|га(?![а-я])|ha(?![a-z])|поверх\w*|этаж\w*|storeys?|floors?|stories)"
NUM = r"(\d{1,6}(?:[.,]\d+)?)"
PAT_MED = re.compile(NUM + r"(?:\s?(?:–|-|—|до|to)\s?" + NUM + r")?[\s-]?" + UNID, re.I)
PAT_CUENTA = re.compile(NUM + r"\s+(?:[\w-]+\s+){0,3}?(оболон\w*|оболоч\w*|shells?|зал\w*|hall\w*|печ\w*|піч\w*|колон\w*|columns?|поверх\w*|этаж\w*|ярус\w*|арк\w*|купол\w*)", re.I)
CLAVES_OBRA = re.compile(r"реставр|ремонт|реконструкц|проєкт|проект|обстеж|обмір|капітальн|будівництв", re.I)
CAMPOS_FICHA = ["Загальна площа", "Поверховість", "Площа ділянки", "Будівельний об'єм", "Будівельний об’єм", "Висота", "Площа забудови", "Корисна площа"]


def wikipedias(qid):
    e = F._get(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json").json()["entities"][qid].get("sitelinks", {})
    return {k[:-4]: v["title"] for k, v in e.items() if k.endswith("wiki") and k not in ("commonswiki", "specieswiki")}


def texto_wikipedia(lang, titulo):
    api = f"https://{lang.replace('_', '-')}.wikipedia.org/w/api.php"
    r = F._get(api, params=dict(action="query", format="json", titles=titulo, prop="extracts", explaintext=1)).json()
    return " ".join(p.get("extract", "") for p in r.get("query", {}).get("pages", {}).values())


def medidas_en_texto(texto, fuente):
    out = []
    for m in list(PAT_MED.finditer(texto)) + list(PAT_CUENTA.finditer(texto)):
        a, b = max(0, m.start() - 140), min(len(texto), m.end() + 80)
        frase = re.sub(r"\s+", " ", texto[a:b]).strip()
        if re.fullmatch(r"(1[89]|20)\d\d", m.group(1)) and not m.group(2): continue          # años sueltos no son medidas
        out.append(dict(valor=m.group(0), frase=frase, fuente=fuente))
    return out


# ------------------------------------------------------------------ Prozorro
def prozorro_busca(texto, paginas=30):
    res = []
    for p in range(1, paginas + 1):
        try:
            r = F.S.post("https://prozorro.gov.ua/api/search/tenders", data=dict(text=texto, page=p), timeout=60).json()
        except Exception as e:
            F.FALLOS.append(("prozorro.gov.ua", str(e)[:120])); break
        if not r.get("data"): break
        res += r["data"]; time.sleep(0.3)
    return res


def prozorro_documentos(tid):
    d = F._get(f"https://prozorro.gov.ua/api/tenders/{tid}/details").json(); docs = {}
    def walk(o, en_oferta=False):
        if isinstance(o, dict):
            if "url" in o and "title" in o and not en_oferta: docs[o["title"]] = dict(url=o["url"], formato=o.get("format"), fecha=o.get("datePublished"))
            for k, v in o.items(): walk(v, en_oferta or k in ("bids", "awards", "qualifications", "complaints"))
        elif isinstance(o, list):
            for v in o: walk(v, en_oferta)
    walk(d)
    return d, docs        # solo documentos del COMPRADOR (pliegos, anexos); las ofertas de los licitadores se descartan


def a_texto(ruta, carpeta_txt):
    base = os.path.splitext(os.path.basename(ruta))[0]; ext = ruta.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        out = os.path.join(carpeta_txt, base + ".txt"); subprocess.run(["pdftotext", "-layout", ruta, out], capture_output=True)
    elif ext in ("doc", "docx", "rtf", "odt"):
        subprocess.run(["soffice", "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", carpeta_txt, ruta], capture_output=True, timeout=200)
        out = os.path.join(carpeta_txt, base + ".txt")
    else: return ""
    return open(out, encoding="utf-8", errors="ignore").read() if os.path.exists(out) else ""


PAT_PARTIDA = re.compile(r"^\s*(\d{1,4})?\s*(.{6,90}?)\s{2,}(100\s?м2|100\s?м 2|м2|м3|100\s?м3|м\.п\.|10\s?м|100\s?м|шт|т)\s{2,}(-?[\d ]+[,.]?\d*)\s*$", re.M)


def partidas(texto):
    out = []
    for m in PAT_PARTIDA.finditer(texto):
        u = m.group(3).replace(" ", ""); v = float(m.group(4).replace(" ", "").replace(",", "."))
        mult = 100 if u.startswith("100") else (10 if u.startswith("10") else 1); ub = u[3:] if mult == 100 else (u[2:] if mult == 10 else u)
        out.append(dict(partida=re.sub(r"\s+", " ", m.group(2)).strip(), cantidad=round(v * mult, 2), unidad=ub))
    return out


def ficha(texto):
    t = re.sub(r"\s+", " ", texto); out = {}
    for c in CAMPOS_FICHA:
        m = re.search(re.escape(c) + r"[^\d]{0,45}?([\d][\d.,]*\s*(?:м2|м²|м3|м³|Га|га|м|поверх\w*)?)", t)
        if m: out[c] = m.group(1).strip()
    return out


def prozorro(nombres, direccion, salida, max_licit=12, max_mb=40):
    vistos, cand = set(), []
    for q in list(dict.fromkeys([n for n in nombres if n] + ([direccion] if direccion else []))):
        for t in prozorro_busca(q):
            if t["tenderID"] in vistos: continue
            vistos.add(t["tenderID"])
            if CLAVES_OBRA.search(t.get("title", "")): cand.append(t)
    claves = {w.lower() for n in nombres for w in re.findall(r"\w{5,}", n or "")}
    def relev(t):
        ti = (t.get("title", "") + " " + json.dumps(t.get("procuringEntity", {}), ensure_ascii=False)).lower()
        return (sum(k in ti for k in claves), bool(re.search(r"реставр|обмір|обстеж", ti)), t["tenderID"])
    cand = [t for t in cand if relev(t)[0] > 0]; cand.sort(key=relev, reverse=True)
    os.makedirs(f"{salida}/docs", exist_ok=True); os.makedirs(f"{salida}/txt", exist_ok=True); res = []
    for t in cand[:max_licit]:
        tid = t["tenderID"]
        try: det, docs = prozorro_documentos(tid)
        except Exception as e: res.append(dict(id=tid, error=str(e)[:120])); continue
        r = dict(id=tid, titulo=t.get("title", "")[:300], enlace=f"https://prozorro.gov.ua/tender/{tid}", documentos=[], ficha={}, partidas=[])
        for ti, d in docs.items():
            if not re.search(r"\.(pdf|docx?|rtf|odt)$", ti, re.I): continue
            ruta = f"{salida}/docs/{tid}__{re.sub(r'[^\w.-]+', '_', ti)}"
            try:
                rr = F.S.get(d["url"], timeout=180, stream=True); n = 0
                with open(ruta, "wb") as fh:
                    for ch in rr.iter_content(1 << 16):
                        n += len(ch); fh.write(ch)
                        if n > max_mb << 20: break
            except Exception as e: F.FALLOS.append((d["url"][:60], str(e)[:100])); continue
            tx = a_texto(ruta, f"{salida}/txt"); fi = ficha(tx); pa = partidas(tx)
            r["documentos"].append(dict(nombre=ti, caracteres=len(tx), partidas=len(pa), ficha=fi))
            r["ficha"].update(fi); r["partidas"] += [dict(p, documento=ti) for p in pa]
        res.append(r)
    return res



def escribe_dosier(R, ruta):
    L = [f"# Dosier automático: {R['edificio']}", "", f"Generado por `producto/curador/documentos.py` solo con el nombre. Wikidata {R['wikidata']}, país {R['pais']}, dirección «{R['direccion']}».", "",
         "## Medidas en textos (Wikipedia, todos los idiomas)", "| Valor | Contexto | Fuente |", "|---|---|---|"]
    vistos = set()
    for t in R["textos"]:
        k = re.sub(r"\D", "", t["valor"])[:6] + t["valor"][-6:]
        if k in vistos: continue
        vistos.add(k); L.append(f"| {t['valor']} | …{t['frase'][-170:].replace('|', '/')}… | {t['fuente']} |")
    L += ["", "## Licitaciones públicas con documentos del comprador"]
    for l in R["licitaciones"]:
        if not (l.get("ficha") or l.get("partidas")): continue
        L += ["", f"### [{l['id']}]({l['enlace']}) {l['titulo'][:160]}"]
        if l.get("ficha"): L.append("Ficha del objeto: " + "; ".join(f"**{k}: {v}**" for k, v in l["ficha"].items()))
        sup = [p for p in l["partidas"] if p["unidad"] in ("м2", "м3", "м.п.", "м")]
        sup.sort(key=lambda p: (-p["cantidad"], not p["partida"]))
        uniq, vis = [], set()
        for p in sup:
            k = (p["cantidad"], p["unidad"])
            if k in vis or not p["partida"]: continue
            vis.add(k); uniq.append(p)
        sup = uniq
        if sup:
            L += ["", "| Partida | Cantidad | Unidad |", "|---|---|---|"] + [f"| {p['partida'][:90]} | {p['cantidad']:g} | {p['unidad']} |" for p in sup[:15]]
    L += ["", f"Fallos de red: {len(R['fallos'])}" + (f" ({R['fallos'][:3]})" if R["fallos"] else "")]
    open(ruta, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    nombre, salida = sys.argv[1], sys.argv[2]; os.makedirs(salida, exist_ok=True)
    assert not os.path.abspath(salida).startswith(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))), "SALIDA fuera del repo"
    n = F.nominatim(nombre) or {}; qid = (n.get("extratags") or {}).get("wikidata"); wd = F.wikidata(qid) if qid else {}
    pais = (n.get("address") or {}).get("country_code", "")
    nombres = list(dict.fromkeys([wd.get("etiquetas", {}).get(l) for l in ("uk", "ru", "en")] + sum([wd.get("alias", {}).get(l, []) for l in ("uk", "ru")], [])))
    ad = n.get("address") or {}; direccion = " ".join(x for x in (ad.get("road"), ad.get("house_number")) if x)
    print(f"[identidad] {nombre} → {qid}, país {pais}, dirección «{direccion}», nombres {nombres}", flush=True)
    textos = []
    for lang, tit in (wikipedias(qid).items() if qid else []):
        try: tx = texto_wikipedia(lang, tit)
        except Exception: continue
        textos += medidas_en_texto(tx, f"https://{lang}.wikipedia.org/wiki/{tit.replace(' ', '_')}")
    print(f"[textos] {len(textos)} frases con medidas en {len(set(t['fuente'] for t in textos))} Wikipedias", flush=True)
    lic = prozorro([x for x in nombres if x], direccion, salida) if pais == "ua" else []
    print(f"[licitaciones] {len(lic)} revisadas; con ficha: {sum(1 for l in lic if l.get('ficha'))}; partidas: {sum(len(l.get('partidas', [])) for l in lic)}", flush=True)
    R = dict(edificio=nombre, wikidata=qid, pais=pais, direccion=direccion, nombres=nombres, textos=textos, licitaciones=lic, fallos=F.FALLOS)
    json.dump(R, open(f"{salida}/documentacion.json", "w"), ensure_ascii=False, indent=1)
    for l in lic:
        if l.get("ficha") or l.get("partidas"):
            print(" ", l["id"], l["titulo"][:90], "| ficha:", l["ficha"], "| partidas:", len(l["partidas"]))
    print("fallos:", F.FALLOS[:6])
    escribe_dosier(R, f"{salida}/dosier.md")
