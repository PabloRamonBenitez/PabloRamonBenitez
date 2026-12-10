import argparse
from .pipeline import curar
ap = argparse.ArgumentParser(prog="curador", description="Curación multi-vista y documentación de un edificio histórico")
ap.add_argument("nombre"); ap.add_argument("ciudad"); ap.add_argument("--salida", required=True, help="carpeta FUERA del repositorio")
ap.add_argument("--epoca", help="estado objetivo, p. ej. 1980-1990"); ap.add_argument("--iter", type=int, default=3)
ap.add_argument("--jugadas", help="jugadas.json del proyecto (proceso/jugadas.py): lo que el tablero pide buscar")
a = ap.parse_args()
ep = [int(x) for x in a.epoca.split("-")] if a.epoca else None
pet = None
if a.jugadas:
    import json
    pet = json.load(open(a.jugadas, encoding="utf-8")).get("peticiones")
curar(a.nombre, a.ciudad, a.salida, ep, a.iter, peticiones=pet)
