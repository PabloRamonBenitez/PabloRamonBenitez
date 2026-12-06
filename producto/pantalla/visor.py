"""Prepara el visor de edificios (pantalla/visor.html): una sola pantalla para varios edificios con tablero.

Por cada edificio junta dos cosas que ya calcula el proceso, sin decidir nada por su cuenta:
  - las piezas del 3D sacado del tablero (proceso/modelo3d.py), cada una con su malla, su estado y sus medidas en palabras;
  - lo que le queda (proceso/que_le_queda.py): la frase, las cuentas, lo siguiente que toca en cada pieza y quién puede hacerlo, los
    pasos que solo se pueden medir a mano en Google Earth y lo que está parado.
Escribe en SALIDA: datos.json (todos los edificios, en el orden dado), <carpeta>.stl por edificio (el modelo entero, en metros) y una
copia de visor.html. SALIDA va FUERA del repositorio: son datos generados, no se guardan en git.
Uso (desde producto/): python -m pantalla.visor SALIDA casos/<edificio> [casos/<otro> ...]"""
import datetime, json, os, shutil, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
DE_LO_QUE_QUEDA = ("siguiente", "quien", "quien_dicho")        # lo que se añade a cada pieza del 3D, sacado de que_le_queda


def dentro_del_repositorio(ruta):
    r, raiz = os.path.realpath(ruta), os.path.realpath(RAIZ)
    return r == raiz or r.startswith(raiz + os.sep)


def edificio(carpeta):
    """Un edificio tal como lo lee el visor, y su malla entera (None si no hay ninguna pieza que dibujar)."""
    from proceso.tablero import resolver
    from proceso.modelo3d import piezas, malla_total
    from proceso.que_le_queda import que_le_queda
    with open(os.path.join(carpeta, "tablero.json"), encoding="utf-8") as f: T = json.load(f)
    M = piezas(T, resolver(T).informe(), carpeta); Q = que_le_queda(carpeta)
    queda = {p["id"]: p for p in Q["piezas"]}
    junta = lambda p: dict(p, **{k: (queda.get(p["id"]) or {}).get(k) for k in DE_LO_QUE_QUEDA})
    ed = dict(id=os.path.basename(os.path.normpath(carpeta)), nombre=Q["edificio"], frase=Q["frase"], resumen=Q["resumen"],
              ultima_vuelta=Q["ultima_vuelta"], piezas=[junta(p) for p in M["piezas"]], fuera=[junta(p) for p in M["fuera"]],
              para_ti=Q["para_ti"], yo=Q["yo"], bloqueos=Q["bloqueos"])
    return ed, (malla_total(M) if M["piezas"] else None)


def empaquetar(salida, carpetas):
    if dentro_del_repositorio(salida):
        raise SystemExit("La salida tiene que estar FUERA del repositorio: son datos generados, no se guardan en git.")
    if not carpetas: raise SystemExit("Falta al menos un edificio: python -m pantalla.visor SALIDA casos/<edificio> ...")
    ids = [os.path.basename(os.path.normpath(c)) for c in carpetas]
    for c in carpetas:
        if not os.path.exists(os.path.join(c, "tablero.json")): raise SystemExit(f"{c}: no tiene tablero.json, no se puede enseñar en el visor.")
    if len(set(ids)) != len(ids): raise SystemExit("Hay dos edificios en carpetas con el mismo nombre: el visor los distingue por el nombre de su carpeta.")
    os.makedirs(salida, exist_ok=True); edificios = []
    for c in carpetas:
        ed, malla = edificio(c); edificios.append(ed)
        if malla is not None: malla.export(os.path.join(salida, ed["id"] + ".stl"))
    D = dict(formato=1, generado=datetime.datetime.now().isoformat(timespec="seconds"), edificios=edificios)
    with open(os.path.join(salida, "datos.json"), "w", encoding="utf-8") as f: json.dump(D, f, ensure_ascii=False, separators=(",", ":"))
    shutil.copy(os.path.join(AQUI, "visor.html"), os.path.join(salida, "visor.html"))
    return D


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    sys.path.insert(0, os.path.join(AQUI, ".."))
    D = empaquetar(sys.argv[1], sys.argv[2:])
    for e in D["edificios"]:
        print(f"{e['nombre']}: {len(e['piezas'])} piezas en 3D, {sum(len(p['malla']['f']) // 3 for p in e['piezas'])} triángulos"
              + (f"; sin dibujar: {', '.join(p['nombre'] for p in e['fuera'])}" if e["fuera"] else "") + f"; {len(e['para_ti'])} pasos para Google Earth")
    print(f"Escrito en {os.path.abspath(sys.argv[1])}: datos.json, visor.html y un .stl por edificio.")
