"""Un solo comando por proyecto: lleva las fuentes al tablero, lee lo que dependa de él (volúmenes en esquina, piezas situadas), vuelve a
resolver hasta que nada cambie, y escribe planos, peticiones y encargos. Sustituye a ejecutar los pasos a mano y en orden.
Uso (desde producto/): python -m proceso.proyecto casos/<proyecto> [carpeta de imágenes] [carpeta de salida para lámina y volumen]"""
import json, os, sys


def ejecutar(carpeta, dir_imagenes=None, salida=None, vueltas=4):
    from proceso import al_tablero, leer_cajas, situar, jugadas, planos_tablero
    from proceso.tablero import resolver
    lee = lambda n: json.load(open(os.path.join(carpeta, n), encoding="utf-8")) if os.path.exists(os.path.join(carpeta, n)) else None
    escribe = lambda n, d: json.dump(d, open(os.path.join(carpeta, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    antes = None
    for vuelta in range(vueltas):                                   # lo leído en fotos depende del tablero, y el tablero de lo leído: se repite hasta que no cambie
        T = al_tablero.construir(carpeta); E = resolver(T).informe(); escribe("tablero.json", T); escribe("tablero_estado.json", E)
        huella = json.dumps([(v["pieza"], v["variable"], v["min"], v["max"], v["estado"]) for v in E["variables"]])
        if huella == antes: break
        antes = huella
        if dir_imagenes and lee("cajas.json"): leer_cajas.leer_proyecto(carpeta, dir_imagenes)
        situar.leer_proyecto(carpeta, dir_imagenes)
    P = planos_tablero.dibujables(T, E); escribe("planos_tablero.json", P)
    ed = lee("edificio.json") or {}; J = jugadas.peticiones(T, E, lee("fuentes.json"), nombres=[ed["nombre"]] if ed.get("nombre") else [])
    from proceso.entre_fotos import orden_de_puntos
    escribe("jugadas.json", dict(formato=1, resumen=jugadas.resumen(J), caras_para_abatir=jugadas.caras_listas(E, T["piezas"]), peticiones=J, en_espera=jugadas.en_espera(E), orden_de_puntos=orden_de_puntos(E)))
    if salida:
        os.makedirs(salida, exist_ok=True); nombre = os.path.basename(os.path.normpath(carpeta)); planos_tablero.dibujar(P, os.path.join(salida, nombre + ".png"))
        m, _ = planos_tablero.volumen(T, E)
        if m is not None: m.export(os.path.join(salida, nombre + ".stl"))
    return dict(vueltas=vuelta + 1, resumen=E["resumen"], peticiones=jugadas.resumen(J), minas=len(E["minas"]), encargos=len((lee("encargos.json") or {}).get("encargos", [])))


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    print(ejecutar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3] if len(sys.argv) > 3 else None))
