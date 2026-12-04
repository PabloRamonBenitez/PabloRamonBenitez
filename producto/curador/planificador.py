"""Fase 4: Next-Best-Search. Para cada sector vacío, consultas con las calles de ese lado y palabras de orientación y
elevación en cada idioma; Commons (sin clave) y web (con clave). Máx. 3 iteraciones (lo controla pipeline.py)."""
from . import colectores as C, http
ORIENT = {"uk": ["фасад", "вид ззаду", "з висоти", "аерофото", "дах"], "ru": ["фасад", "вид сзади", "с высоты", "аэрофото", "крыша"],
          "en": ["facade", "rear view", "aerial", "drone", "rooftop"], "es": ["fachada", "trasera", "vista aérea", "dron", "cubierta"],
          "fr": ["façade", "arrière", "vue aérienne"], "de": ["Fassade", "Rückseite", "Luftbild"]}
SOCIAL = ["site:instagram.com", "site:facebook.com", "site:vk.com", "site:t.me", "site:youtube.com"]


def consultas_huecos(b, cobertura, nombres):
    qs = []
    base = nombres[:3]
    for s in cobertura["empty_sectors"][:8]:
        for calle in b.streets_by_sector.get(s, [])[:2]:
            qs += [f'"{n}" "{calle}"' for n in base[:2]]
    for l in b.languages:
        for w in ORIENT.get(l, [])[:5]:
            qs.append(f'"{(b.names.get(l) or base)[0]}" {w}')
    if cobertura["elevation_bands"].get("top_down", 0) == 0 or cobertura["elevation_bands"].get("elevated_oblique", 0) < 4:
        qs.append(f'"{base[0]}" "{b.city}" (aerial OR drone OR rooftop OR "vista aerea")')
    return list(dict.fromkeys(qs))


def consultas_del_tablero(peticiones, max_consultas=12):
    """Consultas que pide el tablero del proyecto (proceso/jugadas.py): de cada petición de tipo «buscar» se toman sus consultas, primero
    las de lo que no se sabe nada, sin repetir y con un tope, para no gastar el presupuesto de búsquedas en una sola pieza.
    `peticiones`: la lista de jugadas.json. No busca nada: solo ordena lo que hay que buscar."""
    orden = {"niebla": 0, "otra_epoca": 1, "supuesta": 2, "acotada": 3}
    P = sorted([p for p in peticiones if p.get("tipo") == "buscar" and p.get("para_el_buscador")], key=lambda p: orden.get(p.get("estado"), 9))
    qs, i = [], 0
    while len(qs) < max_consultas and any(i < len(p["para_el_buscador"].get("consultas", [])) for p in P):        # una de cada petición, por turnos
        for p in P:
            c = p["para_el_buscador"].get("consultas", [])
            if i < len(c) and c[i] not in qs and len(qs) < max_consultas: qs.append(c[i])
        i += 1
    return qs


def rellenar(b, cobertura, nombres, peticiones=None):
    """`peticiones`: las del tablero del proyecto, si las hay; sus consultas van antes que las de huecos por sectores."""
    nuevas = []
    for q in consultas_del_tablero(peticiones or []) + consultas_huecos(b, cobertura, nombres):
        d = http.get(C.API_C, params=dict(action="query", format="json", list="search", srsearch=q.replace('"', ""), srnamespace=6, srlimit=20))
        tit = [x["title"] for x in ((d or {}).get("query") or {}).get("search", [])]
        if tit: nuevas += C._commons_info(tit, f"hueco: {q}")
        if C.PRESUPUESTO["usadas"] < C.PRESUPUESTO["max"] - 6: nuevas += C.web_images(q)   # reserva 6 búsquedas para redes
    return nuevas


def descubrir_redes(b, nombres):
    """Sección 2.6: solo enlaces (publicaciones, cuentas, grupos), nunca descargas. Requiere SERPAPI_KEY o BRAVE_API_KEY."""
    leads = []
    if not (C.KEYS["serpapi"] or C.KEYS["brave"]): return leads, "sin clave de búsqueda: descubrimiento en redes no ejecutado"
    n = nombres[0]
    plantillas = [f'site:instagram.com "{n}" (drone OR aerial OR rooftop OR terraza)', f'site:facebook.com "{n}" ("fotos antiguas" OR historia OR memoria OR "старі фото" OR "старые фото")',
                  f'site:vk.com "{n}"', f'site:t.me "{n}"', f'site:youtube.com "{n}" (drone OR documentary OR документальний)']
    for q in plantillas:
        for r in C.web_links(q): leads.append(dict(r, consulta=q, tipo="red social"))
    return leads, f"{len(leads)} enlaces"
