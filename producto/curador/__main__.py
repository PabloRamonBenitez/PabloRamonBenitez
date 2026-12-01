import argparse
from .pipeline import curar
ap = argparse.ArgumentParser(prog="curador", description="Curación multi-vista y documentación de un edificio histórico")
ap.add_argument("nombre"); ap.add_argument("ciudad"); ap.add_argument("--salida", required=True, help="carpeta FUERA del repositorio")
ap.add_argument("--epoca", help="estado objetivo, p. ej. 1980-1990"); ap.add_argument("--iter", type=int, default=3)
a = ap.parse_args()
ep = [int(x) for x in a.epoca.split("-")] if a.epoca else None
curar(a.nombre, a.ciudad, a.salida, ep, a.iter)
