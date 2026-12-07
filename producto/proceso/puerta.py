"""La PUERTA: lo que tiene que pasar antes de enseñarle nada a Pablo (CLAUDE.md, regla 2). Sirve para cualquier edificio.

Pasa, sin que nadie mire:
  - el examen de cada edificio que tiene respuesta conocida (proceso/examen.py: el volumen del método contra la maqueta hecha a mano);
  - las comprobaciones de cada edificio (proceso/comprobaciones.py: el volumen devuelve sus alzados, no se inventa superficie, formas
    inventadas, bordes de las fotos, escala de Google y no de personas).
Dice qué se puede enseñar y qué no, con el número y el sitio. Sale con código 1 si algo no pasa.
Uso (desde producto/): python -m proceso.puerta [casos/<edificio> …]   (sin carpetas: todos los casos con tres_vistas.json)"""
import json, os, sys


def pasar(carpeta):
    """Todo lo de un edificio. Devuelve {"edificio", "examen" (o None), "comprobaciones", "se_puede_ensenar", "por_que"}."""
    from . import comprobaciones, examen
    R = dict(edificio=os.path.basename(carpeta.rstrip("/")), examen=None)
    C = comprobaciones.todas(carpeta); R["comprobaciones"] = C
    json.dump(C, open(os.path.join(carpeta, "comprobaciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(os.path.join(carpeta, "examen.json")) and os.path.exists(os.path.join(carpeta, "tres_vistas.json")):
        VB, FB, nota = examen.respuesta(carpeta); VA, FA = examen.del_metodo(carpeta); E, _ = examen.examinar(VA, FA, VB, FB); E["respuesta"] = nota
        json.dump(E, open(os.path.join(carpeta, "examen_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); R["examen"] = E
        H, R["parar"] = examen.apuntar(carpeta, E)
    por_que = [f"{h['comprobacion']}" + (f" · {h['pieza']}" if h.get("pieza") else "") + (f" · {h['vista']}" if h.get("vista") else "") + f": {h['que']}"
               for h in C["hallazgos"] if h["gravedad"] == "falla"]
    if R["examen"] and not R["examen"]["aprobado"]: por_que.insert(0, "examen: " + examen.frases(R["examen"])[0])
    if R.get("parar"): por_que.insert(0, "PARAR ESTA LÍNEA: en tres intentos el número del examen no ha mejorado (CLAUDE.md, regla 5)")
    R["se_puede_ensenar"] = not por_que; R["por_que"] = por_que
    return R


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    carpetas = sys.argv[1:] or sorted(os.path.join("casos", c) for c in os.listdir("casos") if os.path.exists(os.path.join("casos", c, "tres_vistas.json")))
    todo_bien = True
    for c in carpetas:
        R = pasar(c); todo_bien &= R["se_puede_ensenar"]
        print(f"{R['edificio']}: {'SE PUEDE ENSEÑAR' if R['se_puede_ensenar'] else 'NO SE PUEDE ENSEÑAR'}")
        for x in R["por_que"]: print(f"  - {x}")
        if R["examen"]:
            from .examen import frases
            for f in frases(R["examen"])[1:]: print(f"   {f}")
    sys.exit(0 if todo_bien else 1)
