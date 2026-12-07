"""M · La memoria del proyecto (specs/M_la_memoria.md).

«Es como si cada vez empezásemos de cero» (Pablo, 07/12). Hoy la intención y el conocimiento viven en la conversación (que se
resume y se pierde), en una rama de sesión (la principal solo tiene un README de 2023), en carpetas temporales (3,8 GB) y en las
subidas de Pablo (su especificación del agente, archiscan, la conversación del Salut), que una sesión nueva no ve. Estas pruebas
piden una memoria escrita, en el repositorio y en la rama principal, que se lee al empezar y que no puede quedarse atrás."""
import glob, json, os, re, subprocess, sys
import pytest

PRODUCTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAIZ = os.path.dirname(PRODUCTO)
MEMORIA = os.path.join(PRODUCTO, "memoria", "memoria.json")


def _memoria():
    assert os.path.exists(MEMORIA), "no existe la memoria del proyecto (producto/memoria/memoria.json)"
    return json.load(open(MEMORIA, encoding="utf-8"))


# ---------- M1: la memoria vive en la rama principal ----------
def test_M1_la_rama_principal_tiene_el_proyecto():
    """Se espera: la rama principal (main), de la que arranca cualquier sesión nueva, tiene las reglas (CLAUDE.md), la memoria y el
    producto. Hoy solo tiene un README de 2023 y todo lo demás (342 cambios) vive en una rama de sesión."""
    subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=RAIZ, capture_output=True, timeout=120)
    faltan = [f for f in ("CLAUDE.md", "producto/memoria/memoria.json", "producto/proceso/tres_vistas.py", "producto/specs/README.md")
              if subprocess.run(["git", "cat-file", "-e", f"origin/main:{f}"], cwd=RAIZ, capture_output=True).returncode != 0]
    assert not faltan, f"la rama principal no tiene: {', '.join(faltan)}"


# ---------- M2: una memoria con estructura, completa y coherente ----------
def test_M2_1_la_memoria_tiene_sus_seis_partes():
    """Se espera: memoria.json con la intención (en palabras de Pablo, con fecha), las decisiones (con su porqué), el conocimiento
    (lecciones con la prueba que las vigila), los componentes, lo que ha aportado Pablo y las preguntas hechas a Pablo."""
    M = _memoria()
    for parte in ("intencion", "decisiones", "conocimiento", "componentes", "aportes", "preguntas"):
        assert M.get(parte), f"la memoria no tiene «{parte}»"
    for x in M["intencion"]: assert x.get("fecha") and x.get("cita") and x.get("de"), f"intención sin fecha, cita o autor: {x}"


def test_M2_2_cada_componente_tiene_su_ficha():
    """Se espera: cada etapa del camino (A1) y cada carpeta de producto/ tiene su ficha en la memoria: qué es, en qué estado está
    (vivo, legado o archivado), dónde vive y, si está vivo, dónde está medida su calidad. Hoy el agente y el algoritmo entrenado
    no aparecen en ningún documento vivo."""
    M = _memoria(); C = M["componentes"]
    from proceso import camino
    for e in camino.ETAPAS:
        assert any(c.get("etapa") == e["nombre"] for c in C.values()), f"la etapa «{e['nombre']}» no tiene ficha en la memoria"
    carpetas = sorted(d for d in os.listdir(PRODUCTO) if os.path.isdir(os.path.join(PRODUCTO, d)) and not d.startswith((".", "__")))
    sin_ficha = [d for d in carpetas if not any(c.get("donde", "").rstrip("/").split("/")[0] == d for c in C.values())]
    assert not sin_ficha, f"carpetas sin ficha en la memoria: {sin_ficha}"
    for k, c in C.items():
        assert c.get("que") and c.get("estado") in ("vivo", "legado", "archivado"), f"ficha «{k}» incompleta"
        if c["estado"] == "vivo" and c.get("evaluacion"):
            assert os.path.exists(os.path.join(PRODUCTO, c["evaluacion"])), f"«{k}»: su evaluación «{c['evaluacion']}» no existe"


def test_M2_3_cada_decision_dice_por_que_y_cada_leccion_que_prueba_la_vigila():
    """Se espera: cada decisión tiene fecha, qué se decidió, por qué, qué se descartó y si sigue vigente; cada lección del conocimiento
    nombra la prueba o la comprobación que la vigila, y esa prueba existe."""
    M = _memoria()
    for d in M["decisiones"]:
        faltan = [k for k in ("id", "fecha", "decision", "por_que", "estado") if not d.get(k)]; assert not faltan, f"decisión {d.get('id')}: faltan {faltan}"
        assert d["estado"] in ("vigente", "sustituida", "revertida")
    pruebas = set()
    for r in glob.glob(os.path.join(PRODUCTO, "**", "test_*.py"), recursive=True):
        pruebas |= set(re.findall(r"^def (test_\w+)", open(r, encoding="utf-8").read(), re.M))
    from proceso import comprobaciones
    comprobaciones_ = set(comprobaciones.CORRECCIONES)
    for c in M["conocimiento"]:
        assert c.get("leccion") and c.get("prueba"), f"lección sin prueba: {c}"
        assert any(p in pruebas or p in comprobaciones_ for p in re.split(r"[,\s]+", c["prueba"]) if p), f"la prueba de «{c['leccion'][:60]}» no existe: {c['prueba']}"
    # lo aprendido en la semana del Salut (las generatrices, lo que tapa la visera, dos referencias por medida), sin las cifras de la
    # maqueta, para que lo pueda leer un lector a ciegas
    assert any("salut" in str(c.get("de_donde", "")).lower() for c in M["conocimiento"]), "no está lo aprendido en la semana del Salut"


def test_M2_4_lo_que_ha_dado_pablo_esta_a_salvo_y_se_sabe_donde():
    """Se espera: cada cosa que ha aportado Pablo (fotos, medidas de Google, planos, vídeos, su especificación del agente, archiscan,
    la conversación de la semana del Salut…) está apuntada con su fecha y un sitio que no se borra: en el repositorio (y existe), o
    fuera (su Drive u otro sitio fijo) con su huella. Entre ellas, la especificación del agente del 01/12 y archiscan del 04/12."""
    M = _memoria()
    for a in M["aportes"]:
        assert a.get("fecha") and a.get("que"), f"aporte sin fecha o sin decir qué es: {a}"
        d = a.get("donde") or {}
        if d.get("repositorio"): assert os.path.exists(os.path.join(RAIZ, d["repositorio"])), f"«{a['que']}»: no está en {d['repositorio']}"
        else:
            assert d.get("fuera") and d.get("huella"), f"«{a['que']}» no tiene un sitio fijo con su huella"
            assert not EFIMERO.search(str(d["fuera"])), f"«{a['que']}» está apuntado en un sitio que se borra: {d['fuera']}"
    textos = " ".join(a["que"].lower() for a in M["aportes"])
    for k in ("agente", "archiscan", "salut"): assert k in textos, f"la memoria no apunta el aporte de Pablo sobre «{k}»"


def test_M2_5_cada_pregunta_a_pablo_tiene_respuesta_o_sigue_pendiente():
    """Se espera: cada pregunta hecha a Pablo está apuntada con su fecha y su respuesta, o «pendiente»; entre ellas, la de los pisos
    de la maqueta del Salut (07/12). Antes de preguntarle algo, se mira aquí (CLAUDE.md, regla 4)."""
    M = _memoria()
    for p in M["preguntas"]:
        assert p.get("fecha") and p.get("pregunta") and p.get("estado") in ("respondida", "pendiente")
        if p["estado"] == "respondida": assert p.get("respuesta")
    assert any("maqueta" in p["pregunta"].lower() for p in M["preguntas"])


def test_M2_7_en_docs_solo_quedan_los_documentos_vivos():
    """Se espera: en docs/ solo están los documentos vivos que lista la memoria («documentos_vivos»); los informes y mapas de días
    pasados van a docs/historico/. Hoy hay unos 24 documentos de estado, cuatro dicen ser «lo principal» y se contradicen."""
    M = _memoria(); vivos = set(M.get("documentos_vivos") or [])
    assert vivos, "la memoria no dice cuáles son los documentos vivos"
    sueltos = sorted(f for f in os.listdir(os.path.join(PRODUCTO, "docs")) if os.path.isfile(os.path.join(PRODUCTO, "docs", f)) and f"docs/{f}" not in vivos)
    assert not sueltos, f"documentos en docs/ que no son vivos (van a docs/historico/): {sueltos[:8]}"


def test_M2_8_lo_congelado_o_archivado_tiene_su_decision():
    """Se espera: cada cosa congelada o archivada (lo que hay en legado/ o archivo/) aparece en una decisión de la memoria que dice
    por qué y qué se queda de ella. Hoy los cambios de rumbo dejan atrás piezas (el agente, el algoritmo, archiscan) sin decirlo."""
    M = _memoria(); afectados = {a for d in M["decisiones"] for a in d.get("afecta", [])}
    sin = []
    for base in ("legado", "archivo"):
        d = os.path.join(PRODUCTO, base)
        if not os.path.isdir(d): continue
        sin += [f"{base}/{x}" for x in sorted(os.listdir(d)) if not x.startswith(".") and not any(a.rstrip("/") in (f"{base}/{x}", x) for a in afectados)]
    assert not sin, f"congelado o archivado sin decisión: {sin[:8]}"
    assert any(d.get("afecta") for d in M["decisiones"]), "ninguna decisión dice a qué partes afecta"


def test_M2_6_la_pagina_de_la_memoria_esta_al_dia():
    """Se espera: memoria/MEMORIA.md (lo que se lee) sale de memoria.json con «python -m proceso.memoria» y dice lo mismo."""
    from proceso import memoria
    ruta = os.path.join(PRODUCTO, "memoria", "MEMORIA.md"); assert os.path.exists(ruta)
    assert open(ruta, encoding="utf-8").read() == memoria.pagina(_memoria()), "MEMORIA.md no está al día con memoria.json"


# ---------- M3: nada que importe vive solo en sitios que se borran ----------
EFIMERO = re.compile(r"/tmp/claude|scratchpad|/tmp/buscador|/tmp/cmp|~/\.cache|\.cache/curador|/root/\.claude/uploads")


def test_M3_nada_vivo_cita_carpetas_que_se_borran():
    """Se espera: ningún archivo vivo del producto (código, casos, documentos, specs) cita carpetas temporales, cachés o las subidas
    de una sesión (hoy 15 archivos). Lo que haga falta de ahí va al repositorio o a un sitio fijo apuntado en la memoria."""
    malos = []
    for r in glob.glob(os.path.join(PRODUCTO, "**", "*"), recursive=True):
        rel = os.path.relpath(r, PRODUCTO)
        if not os.path.isfile(r) or rel.startswith(("legado", "docs/historico", "specs/pruebas", "memoria")) or not r.endswith((".py", ".json", ".md", ".html")): continue
        try: texto = open(r, encoding="utf-8").read()
        except UnicodeDecodeError: continue
        if EFIMERO.search(texto): malos.append(rel)
    assert not malos, f"{len(malos)} archivos vivos citan carpetas que se borran: {malos[:6]}"


# ---------- M4: al empezar, se lee la memoria ----------
def test_M4_al_empezar_una_sesion_se_lee_la_memoria():
    """Se espera: el repositorio trae su propio arranque (.claude/settings.json con un «SessionStart») que enseña, en cada sesión nueva
    o retomada tras un resumen: la intención, las decisiones vigentes, lo que falta en cada edificio y las preguntas pendientes."""
    ruta = os.path.join(RAIZ, ".claude", "settings.json"); assert os.path.exists(ruta), "el repositorio no trae arranque (.claude/settings.json)"
    S = json.load(open(ruta)); H = S.get("hooks", {}).get("SessionStart")
    assert H, "no hay arranque «SessionStart»"
    cmd = H[0]["hooks"][0]["command"]
    r = subprocess.run(cmd, shell=True, cwd=RAIZ, capture_output=True, text=True, timeout=120)
    for k in ("Intención", "Decisiones", "Preguntas pendientes"): assert k in r.stdout, f"el arranque no enseña «{k}»"


# ---------- M5: lo que corrige Pablo no se pierde ----------
def test_M5_cada_correccion_de_pablo_tiene_su_comprobacion_o_dice_por_que_no():
    """Se espera: cada una de las correcciones de Pablo (proceso/correcciones.json, hoy 82) tiene la comprobación que la vigila (y
    existe) o dice por qué no se puede convertir en comprobación. Hoy 52 no tienen ninguna, entre ellas «es un método, no un
    edificio» (C05, dicha 12 veces)."""
    from proceso import comprobaciones
    L = json.load(open(os.path.join(PRODUCTO, "proceso", "correcciones.json"), encoding="utf-8"))
    nombres = set(comprobaciones.CORRECCIONES) | set(re.findall(r"def (test_\w+)", " ".join(open(r, encoding="utf-8").read() for r in glob.glob(os.path.join(PRODUCTO, "specs", "pruebas", "test_*.py")))))
    sin = []
    for c in L:
        hecha = str(c.get("comprobacion_hecha") or ""); porque = c.get("no_convertible_porque")
        if porque: continue
        if not hecha or not any(n in hecha for n in nombres): sin.append(c["id"])
    assert not sin, f"{len(sin)} correcciones sin comprobación ni porqué: {', '.join(sin[:12])}…"
