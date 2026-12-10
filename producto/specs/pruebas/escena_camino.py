"""El caso de punta a punta de specs/A1: lo que hay en la carpeta de un edificio ANTES de que trabaje el programa.

Solo cuatro cosas, las que ponen las personas o el mundo:
  encargo.json            el nombre del edificio y dónde está (lo que escribe Pablo)
  busqueda_guardada.json  lo que devolvería internet al buscarlo, guardado para probar sin red (con sus imágenes en imagenes/;
                          entre ellas, una de OTRO edificio, que el agente tiene que descartar)
  google_earth.json       la medida que da Pablo desde Google Earth (la visera: 24 m)
  marcas.json             lo que confirma el lector en cada imagen (escena_e8.marcas: píxeles, pieza y borde; ninguna cuenta)
Todo lo demás lo tiene que hacer el programa."""
import json, os
import escena_e8 as E8
import escena_render as R
from escena import camara_hacia

NOMBRE = "Torre y cuerpo bajo (inventados)"
LUGAR = dict(lat=50.4300, lon=30.5400)
ENTRADAS_DE_PERSONAS = {"encargo.json", "google_earth.json", "marcas.json"}


def a_grados(x, y):
    """Metros al este (x) y al norte (y) del edificio → latitud y longitud."""
    import math
    return (round(LUGAR["lat"] + y / 111320.0, 7), round(LUGAR["lon"] + x / (111320.0 * math.cos(math.radians(LUGAR["lat"]))), 7))


GPS = {k: a_grados(*E8.camaras()[k].C[:2]) for k in ("F1", "F2")}
RUMBOS = {"F1": 270.0, "F2": 315.0}                       # desde el edificio hacia la cámara (grados desde el este hacia el norte)


def piezas_de_verdad():
    P = {k: ("cilindro", c, r, z0, z1) for k, (c, r, z0, z1) in E8.REDONDAS.items()}
    (x0, x1), (y0, y1), (z0, z1) = E8.CUERPO_BAJO["x"], E8.CUERPO_BAJO["y"], E8.CUERPO_BAJO["z"]
    P["cuerpo_bajo"] = ("caja", x0, y0, z0, x1, y1, z1); return P


def preparar(carpeta, con_marcas=True):
    """Escribe en `carpeta` lo que hay antes de empezar. Devuelve la lista de archivos que había."""
    os.makedirs(os.path.join(carpeta, "imagenes"), exist_ok=True); P = piezas_de_verdad()
    for nombre, cam in E8.camaras().items(): R.guardar(R.foto(cam, P), os.path.join(carpeta, "imagenes", nombre + ".png"))
    R.guardar(R.satelite(P, E8.SAT_TAM, E8.SAT_M, E8.SAT_ORIGEN), os.path.join(carpeta, "imagenes", "SAT.png"))
    otro = {"otro": ("caja", -10.0, -10.0, 0.0, 10.0, 10.0, 60.0)}                    # otro edificio: una torre cuadrada
    R.guardar(R.foto(camara_hacia(270.0, 150.0, 1.6, (0.0, 0.0, 25.0), 1800.0, (1600, 1200)), otro), os.path.join(carpeta, "imagenes", "OTRO.png"))
    titulos = {"F1": "desde el sur", "F2": "desde el sureste", "F3": "vista aérea desde el suroeste"}
    resultados = [dict(id=k, url=f"https://ejemplo.invalid/{k.lower()}.png", titulo=f"{NOMBRE}, {t}", texto=f"Foto de {NOMBRE} {t}.",
                       archivo=f"imagenes/{k}.png", **LUGAR) for k, t in titulos.items()]
    for r in resultados:                                   # F1 y F2 traen la posición de la cámara (GPS); F3 no
        if r["id"] in GPS: r.update(cam_lat=GPS[r["id"]][0], cam_lon=GPS[r["id"]][1])
    resultados.append(dict(id="SAT", url="https://ejemplo.invalid/sat.png", titulo=f"Vista de satélite de {NOMBRE}", tipo="satelite",
                           archivo="imagenes/SAT.png", **LUGAR))
    resultados.append(dict(id="OTRO", url="https://ejemplo.invalid/otro.png", titulo="Otra torre, en otra ciudad", texto="Un edificio que no es este.",
                           archivo="imagenes/OTRO.png", lat=40.4168, lon=-3.7038))
    escribir = lambda n, x: json.dump(x, open(os.path.join(carpeta, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    escribir("encargo.json", dict(nombre=NOMBRE, **LUGAR))
    escribir("busqueda_guardada.json", dict(consulta=NOMBRE, resultados=resultados))
    escribir("google_earth.json", dict(medidas=E8.GOOGLE))
    if con_marcas: escribir("marcas.json", E8.marcas())
    return sorted(_archivos(carpeta))


def _archivos(carpeta):
    for raiz, _, nombres in os.walk(carpeta):
        for n in nombres: yield os.path.relpath(os.path.join(raiz, n), carpeta)
