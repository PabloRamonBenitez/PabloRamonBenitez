"""Fase 5 (outreach) y sección 11 (documentación técnica). Nunca inventa correos: solo los publicados en la página oficial
consultada (email_verified=True); si no, entrega la URL y email_verified=False. Nunca envía nada."""
import os, re, sys, collections
from . import http
from .colectores import _txt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "buscador"))
MAIL = re.compile(r"mailto:([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def documentacion(b, salida):
    import documentos as D
    out = dict(textos=[], licitaciones=[])
    if b.wikidata_id:
        for lang, tit in D.wikipedias(b.wikidata_id).items():
            if lang not in b.languages + ["en"]: continue
            try: out["textos"] += D.medidas_en_texto(D.texto_wikipedia(lang, tit), f"https://{lang}.wikipedia.org/wiki/{tit.replace(' ', '_')}")
            except Exception: pass
    if b.country == "ua":
        nombres = [n for l in ("uk", "ru") for n in b.names.get(l, [])[:2]]
        try: out["licitaciones"] = D.prozorro(nombres, "", os.path.join(salida, "_documentos"))
        except Exception as e: http.FALLOS.append(("prozorro", str(e)[:120]))
    return out


def custodios(b, cands, doc, leads_redes):
    L = []
    prov = collections.Counter()
    for c in cands:
        if c.rejected: continue
        for k in filter(None, [c.data_provider, c.author if c.source in ("wikimedia_commons", "europeana") else None]):
            prov[(re.sub(r"\s+", " ", k)[:120], c.source)] += 1
    for (k, src), n in prov.most_common(10):
        L.append(dict(entidad=k, tipo="atribución de fotos ya encontradas", evidencia=f"{n} fotos ({src})", url=None, email=None, email_verified=False, prioridad=1))
    for q in b.archive_qids:
        e = http.get(f"https://www.wikidata.org/wiki/Special:EntityData/{q}.json")
        if not e: continue
        e = e["entities"][q]; web = [c["mainsnak"].get("datavalue", {}).get("value") for c in e.get("claims", {}).get("P856", [])]
        L.append(dict(entidad=(e.get("labels", {}).get("en") or next(iter(e.get("labels", {}).values()), {})).get("value", q), tipo="archivo (Wikidata P485)",
                      evidencia=f"https://www.wikidata.org/wiki/{q}", url=(web or [None])[0], email=None, email_verified=False, prioridad=2))
    for a in b.architects:
        L.append(dict(entidad="Legado del arquitecto: " + (a.get("en") or next(iter(a.values()), "")), tipo="arquitecto (Wikidata P84)",
                      evidencia="buscar fondo en colegio de arquitectos, museo o archivo nacional", url=None, email=None, email_verified=False, prioridad=2))
    for l in doc.get("licitaciones", []):
        if l.get("ficha") or l.get("partidas"):
            L.append(dict(entidad="Comprador de la licitación " + l["id"], tipo="proyecto/levantamiento no publicado (pedir por acceso a información pública)",
                          evidencia=l["enlace"], url=l["enlace"], email=None, email_verified=False, prioridad=1))
    nm = next(iter(b.names.get("en", []) or sum(b.names.values(), [])), b.name)
    oa = http.get("https://api.openalex.org/works", params=dict(search=f"{nm}", per_page=10)) or {}
    for w in oa.get("results", [])[:8]:
        auts = ", ".join(a["author"]["display_name"] for a in w.get("authorships", [])[:3])
        inst = ", ".join({i["display_name"] for a in w.get("authorships", [])[:3] for i in a.get("institutions", [])})
        L.append(dict(entidad=f"{auts} — «{w.get('title', '')[:90]}» ({w.get('publication_year')})", tipo="investigador (OpenAlex)", evidencia=w.get("id"),
                      url=(w.get("primary_location") or {}).get("landing_page_url"), institucion=inst, email=None, email_verified=False, prioridad=4))
    for r in leads_redes:
        L.append(dict(entidad=r.get("title"), tipo=r["tipo"], evidencia=r["consulta"], url=r.get("url"), email=None, email_verified=False, prioridad=3))
    for x in L:                                          # correos SOLO si están publicados en la página oficial enlazada
        if x["url"] and x["url"].startswith("http") and x["tipo"].startswith("archivo"):
            raw = http.get(x["url"], json_out=False, timeout=30, intentos=1)
            m = MAIL.search((raw or b"").decode("utf-8", "ignore"))
            if m: x["email"], x["email_verified"] = m.group(1), True
    return sorted(L, key=lambda x: x["prioridad"])


def informe_outreach(b, cobertura, leads, ruta):
    falta = []
    if cobertura["empty_sectors"]: falta.append(f"sectores sin foto con posición conocida: {cobertura['empty_sectors']} (0 = norte, cada uno 22,5°)")
    if cobertura["elevation_bands"]["top_down"] == 0: falta.append("ninguna vista cenital de la cubierta")
    if cobertura["elevation_bands"]["elevated_oblique"] < 4: falta.append("pocas vistas elevadas u oblicuas")
    L = [f"# Informe de investigación y contactos: {b.name} ({b.city})", "", f"Estado de cobertura: **{cobertura['completeness_status']}**, {cobertura['selected_count']} fotos seleccionadas.", "",
         "## Qué falta", *[f"- {f}" for f in falta or ["nada crítico detectado"]], "", "## Entidades y contactos (ordenados por probabilidad de custodia)",
         "| Prioridad | Entidad | Tipo | Evidencia | URL | Correo (solo si está publicado) |", "|---|---|---|---|---|---|"]
    for x in leads:
        L.append(f"| {x['prioridad']} | {str(x['entidad'])[:110]} | {x['tipo']} | {str(x['evidencia'])[:80]} | {x['url'] or '—'} | {x['email'] if x['email_verified'] else 'no publicado'} |")
    L += ["", "## Borrador de mensaje (revisar antes de enviar; el agente no envía nada)", "",
          f"Asunto: Consulta de documentación — {b.name}", "",
          f"Buenos días: estamos documentando el edificio «{b.name}» ({b.city}) para una reconstrucción volumétrica patrimonial. "
          f"Nos faltan {', '.join(falta) if falta else 'algunas vistas'}. ¿Conservan en su fondo fotografías, planos o alzados del edificio? "
          "Respetaremos la citación, la licencia y las tasas de reproducción que indiquen. Gracias.", ""]
    open(ruta, "w").write("\n".join(L) + "\n")
