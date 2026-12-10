"""Lo que se carga solo al empezar cada sesión: CLAUDE.md y los archivos que importa con «@ruta» (07/12/2026).

Dos cosas tienen que cumplirse siempre:
  - cada archivo importado existe; si no, no se carga nada y nadie se entera (la memoria se pierde en silencio);
  - no lleva el número del examen: CLAUDE.md llega también a los lectores a ciegas, que no pueden saber cuánto se parece su
    volumen a la maqueta."""
import glob, json, os, re

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CLAUDE = os.path.join(RAIZ, "CLAUDE.md")


def _importados(ruta):
    """Las rutas que importa un archivo: «@ruta» fuera de las comillas invertidas, relativas al propio archivo."""
    texto = re.sub(r"`[^`]*`", "", open(ruta, encoding="utf-8").read())
    for m in re.finditer(r"(?<![\w`])@([\w./-]+\.\w+)", texto):
        yield os.path.normpath(os.path.join(os.path.dirname(ruta), m.group(1)))


def _cargado():
    """El texto que se carga solo: CLAUDE.md y lo que importa, hasta cuatro saltos."""
    vistos, pendientes, textos = set(), [(CLAUDE, 0)], []
    while pendientes:
        ruta, salto = pendientes.pop()
        if ruta in vistos or not os.path.exists(ruta): continue
        vistos.add(ruta); textos.append(open(ruta, encoding="utf-8").read())
        if salto < 4: pendientes += [(r, salto + 1) for r in _importados(ruta)]
    return "\n".join(textos)


def test_cada_archivo_importado_existe():
    assert os.path.exists(CLAUDE), "no existe CLAUDE.md en la raíz del repositorio"
    rotos = [os.path.relpath(r, RAIZ) for r in _importados(CLAUDE) if not os.path.exists(r)]
    assert not rotos, f"CLAUDE.md importa archivos que no existen, así que no se cargan: {rotos}"


def test_la_arquitectura_se_carga_sola():
    assert os.path.join(RAIZ, "producto", "docs", "ARQUITECTURA.md") in set(_importados(CLAUDE)), \
        "CLAUDE.md no importa producto/docs/ARQUITECTURA.md: una sesión nueva no sabría cómo es el producto"


def _formas(x):
    """Las maneras de escribir un solape: 0,599 → «59,9 %», «59.9», «0,599», «0.599», «60 %»."""
    p, s = f"{100 * x:.1f}", f"{x:.3f}"
    return {p, p.replace(".", ","), s, s.replace(".", ","), f"{round(100 * x)} %", f"{round(100 * x)}%"}


def test_lo_que_se_carga_solo_no_lleva_el_numero_del_examen():
    texto = _cargado(); dichos = []
    for ruta in glob.glob(os.path.join(RAIZ, "producto", "casos", "*", "examen_*.json")) + glob.glob(os.path.join(RAIZ, "producto", "examen", "*", "examen_*.json")):
        d = json.load(open(ruta, encoding="utf-8"))
        intentos = d if isinstance(d, list) else d.get("intentos", [d])
        for e in intentos:
            s = e.get("solape") if isinstance(e, dict) else None
            if isinstance(s, (int, float)) and 0 < s < 1:
                dichos += [f for f in _formas(s) if re.search(r"(?<![\d.,])" + re.escape(f) + r"(?![\d])", texto)]
    assert not dichos, f"lo que se carga solo dice el número del examen ({sorted(set(dichos))}), y lo leen los lectores a ciegas"


def test_la_memoria_que_se_ensena_al_empezar_no_lleva_el_numero_del_examen():
    """El arranque (.claude/settings.json → python -m proceso.memoria --arranque) y memoria/MEMORIA.md también llegan a cualquiera:
    tampoco pueden decir el número del examen."""
    import sys; sys.path.insert(0, os.path.join(RAIZ, "producto"))
    from proceso import memoria
    texto = memoria.arranque() + "\n" + open(os.path.join(RAIZ, "producto", "memoria", "MEMORIA.md"), encoding="utf-8").read(); dichos = []
    for ruta in glob.glob(os.path.join(RAIZ, "producto", "casos", "*", "examen_*.json")) + glob.glob(os.path.join(RAIZ, "producto", "examen", "*", "examen_*.json")):
        d = json.load(open(ruta, encoding="utf-8"))
        for e in (d if isinstance(d, list) else d.get("intentos", [d])):
            s = e.get("solape") if isinstance(e, dict) else None
            if isinstance(s, (int, float)) and 0 < s < 1:
                dichos += [f for f in _formas(s) if re.search(r"(?<![\d.,])" + re.escape(f) + r"(?![\d])", texto)]
    assert not dichos, f"la memoria que se enseña dice el número del examen ({sorted(set(dichos))})"
