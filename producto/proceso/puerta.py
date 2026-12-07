"""La PUERTA: lo que tiene que pasar antes de enseñarle nada a Pablo (CLAUDE.md, regla 2). Sirve para cualquier edificio.

Pasa, sin que nadie mire:
  - las comprobaciones del volumen de cada edificio (proceso/comprobaciones.py): el volumen devuelve sus alzados, no se inventa
    superficie, cada pieza comparada con las fotos que la ven, bordes de las fotos, escala de Google y no de personas…;
  - el examen de cada edificio que tiene respuesta conocida (proceso/examen.py: el volumen del método contra la maqueta hecha a mano).
Solo mira el volumen (E1): una comprobación que no ha mirado nada o que se rompe es una falla, y lo del proceso antiguo (el tablero, la
cadena) va en un informe aparte que no bloquea. No carga ningún módulo del legado.
Deja puerta.json con la huella del tres_vistas.json que ha mirado: nada se publica sin la puerta en verde para esa misma huella.
Dice qué se puede enseñar y qué no, con el número y el sitio. Sale con código 1 si algo no pasa.
Uso (desde producto/): python -m proceso.puerta [casos/<edificio> …]   (sin carpetas: todos los casos con tres_vistas.json)"""
import hashlib, json, os, sys


# Lo que es cada comprobación, en palabras de Pablo (C14, C21): la primera línea de cada edificio no lleva nombres internos
EN_CORTO = dict(
    alzados_devueltos="vista(s) donde el volumen no coincide con lo trazado",
    lo_que_se_ve="borde(s) marcados en una foto que no caen sobre el volumen",
    piezas_comparadas_con_fotos="pieza(s) que ninguna foto o fuente compara",
    cobertura_de_fotos="pieza(s) sin comparar con todas las fotos que las ven",
    comprobaciones_del_documento="medida(s) que no cuadran con otra fuente",
    fotos_independientes="foto(s) cuyas medidas no comprueba otra foto independiente",
    supuestos_que_pesan="volumen que cuelga de supuestos",
    supuestos_sin_declarar="supuesto(s) sin su margen",
    anillos_de_fotos="anillo(s) que una foto mide distinto del volumen",
    misma_profundidad="medida(s) pasadas a metros a otra profundidad",
    partes_sin_volumen="parte(s) que se ven en las fotos y faltan en el volumen",
    cuerpos_sueltos="trozo(s) que flotan",
    trazos_en_el_borde="trazo(s) cortados por el borde de la foto",
    foto_deformada="foto(s) dadas por estiradas sin medirlo",
    esquema="dato(s) que no dicen de dónde salen",
    vistas_sin_escala="vista(s) sin escala",
    plantas_de_las_fotos="fachada(s) con otro número de plantas que el volumen",
    apoyo="pieza(s) que no apoyan en nada",
    rotulos="rótulo(s) que se pisan en la lámina")


def en_corto(R):
    """La primera línea para Pablo: si se puede enseñar y, contados, los motivos en palabras."""
    if R["se_puede_ensenar"]: return "se puede enseñar"
    from collections import Counter
    c = Counter(h["comprobacion"] for h in R["comprobaciones"]["hallazgos"] if h["gravedad"] == "falla")
    partes = (["el examen no aprueba"] if R.get("examen") and not R["examen"].get("aprobado") else [])
    partes += [f"{n} {EN_CORTO.get(k, k.replace('_', ' '))}" for k, n in c.most_common()]
    return "no se puede enseñar: " + "; ".join(partes)


def huella(carpeta):
    """La huella del volumen: los 12 primeros caracteres del sha1 de su tres_vistas.json."""
    return hashlib.sha1(open(os.path.join(carpeta, "tres_vistas.json"), "rb").read()).hexdigest()[:12]


def en_verde(carpeta):
    """(sí o no, por qué): la puerta está en verde para el tres_vistas.json que hay ahora en la carpeta."""
    ruta = os.path.join(carpeta, "puerta.json")
    if not os.path.exists(ruta): return False, "no se ha pasado la puerta (falta puerta.json): python -m proceso.puerta"
    P = json.load(open(ruta, encoding="utf-8"))
    if P.get("huella") != huella(carpeta): return False, "la puerta se pasó con otro volumen (su huella no es la de este tres_vistas.json): hay que volver a pasarla"
    if not P.get("se_puede_ensenar"): return False, "la puerta está en rojo: " + "; ".join(P.get("por_que", [])[:3])
    return True, "la puerta está en verde para este volumen"


def pasar(carpeta, examen=True):
    """Todo lo de un edificio. Devuelve {"edificio", "huella", "examen" (o None), "comprobaciones", "se_puede_ensenar", "por_que",
    "informe_del_proceso"} y lo deja en puerta.json (y las comprobaciones en comprobaciones.json). examen=False: sin el examen (en el
    camino, el examen es su propia etapa)."""
    from . import comprobaciones
    from . import examen as examen_mod
    examen_, examen = examen, examen_mod
    R = dict(edificio=os.path.basename(carpeta.rstrip("/")), examen=None)
    R["huella"] = huella(carpeta) if os.path.exists(os.path.join(carpeta, "tres_vistas.json")) else None
    C = comprobaciones.todas(carpeta); R["comprobaciones"] = C; R["informe_del_proceso"] = C.get("informe_del_proceso", [])
    json.dump(C, open(os.path.join(carpeta, "comprobaciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if examen_ and R["huella"] and examen.hay_respuesta(carpeta): R["examen"], R["parar"] = examen.pasar(carpeta)
    por_que = [f"{h['comprobacion']}" + (f" · {h['pieza']}" if h.get("pieza") else "") + (f" · {h['vista']}" if h.get("vista") else "") + f": {h['que']}"
               for h in C["hallazgos"] if h["gravedad"] == "falla"]
    if R["huella"] is None: por_que.insert(0, "no hay volumen: falta tres_vistas.json")
    if R["examen"] and not R["examen"]["aprobado"]: por_que.insert(0, "examen: " + examen.frases(R["examen"])[0])
    if R.get("parar"): por_que.insert(0, "PARAR ESTA LÍNEA: en tres intentos el número del examen no ha mejorado (CLAUDE.md, regla 5)")
    R["se_puede_ensenar"] = not por_que; R["por_que"] = por_que; R["en_corto"] = en_corto(R)
    json.dump(dict(huella=R["huella"], se_puede_ensenar=R["se_puede_ensenar"], en_corto=R["en_corto"], por_que=por_que, examinados=C.get("examinados", {}),
                   informe_del_proceso=len(R["informe_del_proceso"])),
              open(os.path.join(carpeta, "puerta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return R


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpetas = sys.argv[1:] or sorted(os.path.join("casos", c) for c in os.listdir("casos") if os.path.exists(os.path.join("casos", c, "tres_vistas.json")))
    todo_bien = True
    for c in carpetas:
        R = pasar(c); todo_bien &= R["se_puede_ensenar"]
        print(f"{R['edificio']}: {'SE PUEDE ENSEÑAR' if R['se_puede_ensenar'] else 'NO SE PUEDE ENSEÑAR'}"
              + (f" ({len(R['por_que'])} motivo(s))" if R["por_que"] else ""))
        print(f"  En corto: {R['en_corto']}.")
        if R["por_que"]: print("  El detalle (con los nombres de las piezas y de las fotos):")
        for x in R["por_que"]: print(f"  - {x}")
        if R["examen"]:
            from .examen import frases
            for f in frases(R["examen"])[1:]: print(f"   {f}")
        if R["informe_del_proceso"]: print(f"  (aparte, del proceso antiguo y sin bloquear: {len(R['informe_del_proceso'])} hallazgo(s) en comprobaciones.json)")
    sys.exit(0 if todo_bien else 1)
