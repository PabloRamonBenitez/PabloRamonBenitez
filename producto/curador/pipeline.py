"""Orquestador: fase 1 → 2 → 3 → (4: hasta 3 rondas de huecos) → selección → 5 → exportación. Puntos de control en estado.json
(se reanuda sin repetir descargas: la caché HTTP está en <salida>/_cache_http, junto a lo demás, o donde diga CURADOR_CACHE)."""
import os, json, time
from dataclasses import asdict
from . import grounding as G, colectores as C, filtros as Fi, seleccion as S, planificador as P, investigacion as I, exportar as X, http
from .modelos import Candidata, Edificio


def _log(salida, *a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(s, flush=True)
    open(os.path.join(salida, "registro.txt"), "a").write(s + "\n")


def _guardar(salida, b, cands, fase):
    json.dump(dict(fase=fase, building=asdict(b), candidates=[c.as_dict() for c in cands]), open(os.path.join(salida, "estado.json"), "w"), ensure_ascii=False, default=str)


def _cargar(salida):
    p = os.path.join(salida, "estado.json")
    if not os.path.exists(p): return None
    d = json.load(open(p)); return d["fase"], Edificio(**d["building"]), [Candidata(**c) for c in d["candidates"]]


def verificar_identidad(cands, b, salida):
    """Fase 3.4 sin GPU: solo entra lo que encaja geométricamente (SIFT + RANSAC) con la raíz (P18 / manual_inbox) o con algo ya verificado."""
    from . import verificacion as V
    raices = [c.id for c in cands if c.query == "wikidata:P18" or c.source.startswith("manual_inbox")]
    if not raices:
        _log(salida, "   AVISO: sin raíz (ni P18 ni manual_inbox): no se puede verificar la identidad; NO se selecciona nada"); 
        for c in cands:
            if not c.auxiliary: c.rejected = c.rejected or "sin raíz para verificar identidad"
        return
    vivos = [c for c in cands if c.local_path and not c.auxiliary and (not c.rejected or c.rejected.startswith(("no parece", "interior", "detalle")))]
    for c in vivos:
        if c.rejected and c.rejected.startswith(("no parece", "interior", "detalle")): c.rejected = None      # la geometría decide, no el parecido
    res = V.verificar([c for c in vivos], raices)
    n = 0
    for c in vivos:
        ok, ev = res.get(c.id, (False, None))
        if ok: c.is_target = 1.0; n += 1
        else: c.rejected = c.rejected or "dudosa: sin encaje geométrico con fotos verificadas"
    _log(salida, f"   verificación geométrica: {n} de {len(vivos)} encajan con la raíz ({len(raices)} raíces)")


def curar(nombre, ciudad, salida, epoca=None, max_iter=3, objetivo=(30, 50), peticiones=None):
    os.makedirs(salida, exist_ok=True); st = _cargar(salida)
    if not os.environ.get("CURADOR_CACHE"): http.CACHE = os.path.join(salida, "_cache_http")
    if st:
        fase, b, cands = st; _log(salida, f"reanudo desde la fase «{fase}» con {len(cands)} candidatas")
        if fase.startswith("hueco") or fase in ("filtrado", "seleccionado"): fase = "recogido"     # se refiltra todo con las reglas actuales
        for c in cands:
            c.rejected = None if not (c.rejected or "").startswith(("descarga", "imagen ilegible")) else c.rejected; c.selected = False
        if not b.p18 and b.wikidata_id:
            e = G._wd(b.wikidata_id); b.p18 = [v for v in G._claims(e, "P18") if isinstance(v, str)]
        if b.p18 and not any(c.query == "wikidata:P18" for c in cands):
            raiz = C._commons_info(["File:" + f for f in b.p18], "wikidata:P18"); cands = raiz + cands
            _log(salida, f"   raíz P18 añadida: {b.p18}" if raiz else f"   AVISO: la raíz P18 {b.p18} no se pudo descargar ({http.FALLOS[-1:]}); sin raíz no hay verificación")
    else:
        fase = "inicio"; b = G.resolve(nombre, ciudad, epoca)
        _log(salida, f"[1] {b.name} → {b.wikidata_id}, {b.country}, régimen {b.regime}, estado {b.building_status}, idiomas {b.languages}, radio {b.radius_m:.0f} m, calles en {len(b.streets_by_sector)} sectores")
        for w in b.warnings: _log(salida, "   aviso:", w)
        cands = []
    nombres = G.all_names(b)
    if fase == "inicio":
        lotes = []
        if b.p18: lotes.append(("wikidata P18 (raíz)", lambda: C._commons_info(["File:" + f for f in b.p18], "wikidata:P18")))
        if b.commons_category: lotes.append(("commons categoría", lambda: C.commons_category(b.commons_category)))
        if b.regime != "C_archival_demolished": lotes.append(("commons alrededores", lambda: C.commons_geosearch(b.centroid_lat, b.centroid_lon, 250)))
        if b.country in G.EXURSS or b.country == "ru": lotes.append(("pastvu", lambda: C.pastvu(b.centroid_lat, b.centroid_lon)))
        lotes += [("flickr público", lambda: C.flickr_public(nombres, b.city)), ("artículos", lambda: C.articles(b.wikidata_id, nombres) if b.wikidata_id else []),
                  ("europeana", lambda: C.europeana(nombres[0] if nombres else b.name, b.city)), ("manual_inbox", lambda: C.manual_inbox(os.path.join(salida, "manual_inbox")))]
        if b.regime != "C_archival_demolished": lotes.append(("openaerialmap", lambda: C.openaerialmap(b.centroid_lat, b.centroid_lon)))
        for q in nombres[:3]: lotes.append((f"web «{q}»", lambda q=q: C.web_images(f'"{q}" {b.city}')))
        vistos = set()
        for nom, f in lotes:
            try: r = f()
            except Exception as e: r = []; http.FALLOS.append((nom, str(e)[:120]))
            r = [c for c in r if c.id not in vistos]; vistos |= {c.id for c in r}; cands += r
            _log(salida, f"[2] {nom}: {len(r)}")
        fase = "recogido"; _guardar(salida, b, cands, fase)
    if fase == "recogido" and (C.KEYS["serpapi"]) and not any(c.source.startswith("reverse:") for c in cands):
        # 2.7 bola de nieve: búsqueda inversa sobre las 4 mejores fotos verificadas (anclas de la categoría o del inbox)
        Fi.descargar(cands, os.path.join(salida, "_trabajo")); Fi.prefiltro(cands); Fi.clasificar(cands, b)
        semillas = sorted([c for c in cands if not c.rejected and (c.is_target or 0) >= 1.0 and c.image_url.startswith("http")], key=lambda c: -c.quality_score)[:4]
        vistos = {c.id for c in cands}; nuevas = []
        for c in semillas:
            for r in C.reverse_search(c.image_url):
                if r.id not in vistos: vistos.add(r.id); nuevas.append(r)
        for c in cands: c.rejected = None if (c.rejected or "").startswith(("no parece", "interior", "detalle")) else c.rejected
        cands += nuevas; _log(salida, f"[2.7] búsqueda inversa sobre {len(semillas)} fotos: {len(nuevas)} candidatas nuevas"); _guardar(salida, b, cands, fase)
    for it in range(max_iter):
        if fase in ("recogido", f"hueco{it}"):
            Fi.descargar(cands, os.path.join(salida, "_trabajo")); Fi.prefiltro(cands); Fi.clasificar(cands, b)
            verificar_identidad(cands, b, salida)
            Fi.vpr_dedup(cands); S.acimutes(cands, b)
            elegidos = S.seleccionar([c for c in cands], objetivo); cob = S.cobertura(elegidos, b, objetivo)
            _log(salida, f"[3/4] ronda {it}: {sum(1 for c in cands if not c.rejected)} válidas de {len(cands)}; seleccionadas {len(elegidos)}; sectores {cob['azimuth_bins_covered']}; bandas {cob['elevation_bands']}; estado {cob['completeness_status']}")
            fase = "filtrado"
            if cob["completeness_status"] == "complete" or it == max_iter - 1: break
            nuevas = [c for c in P.rellenar(b, cob, nombres, peticiones) if c.id not in {x.id for x in cands}]   # web limitada por el presupuesto
            _log(salida, f"[4] huecos {cob['empty_sectors']}: {len(nuevas)} candidatas nuevas")
            if not nuevas: break          # la selección de esta ronda se conserva (antes se borraba aquí y estado.json salía sin elegidas)
            for c in cands: c.selected = False
            cands += nuevas; fase = f"hueco{it + 1}"; _guardar(salida, b, cands, fase)
    cob["poses_3d"] = S.poses_3d(cands, b)
    _guardar(salida, b, cands, "seleccionado")
    doc = I.documentacion(b, salida); _log(salida, f"[docs] {len(doc['textos'])} frases con medidas; {len(doc['licitaciones'])} licitaciones revisadas")
    leads_redes, nota = P.descubrir_redes(b, nombres); _log(salida, "[redes]", nota)
    leads = I.custodios(b, cands, doc, leads_redes)
    if cob["completeness_status"] != "complete": I.informe_outreach(b, cob, leads, os.path.join(salida, "outreach_report.md"))
    X.exportar(b, cands, elegidos, cob, doc, leads, salida)
    cob["busquedas_de_pago"] = dict(C.PRESUPUESTO)
    _log(salida, f"[fin] búsquedas de pago usadas {C.PRESUPUESTO['usadas']}/{C.PRESUPUESTO['max']} (omitidas por presupuesto {C.PRESUPUESTO['omitidas']}); {cob['selected_count']} fotos, {cob['azimuth_bins_covered']}, bandas {cob['elevation_bands']}, {cob['completeness_status']}; fallos de red: {len(http.FALLOS)}")
    return b, cands, elegidos, cob
