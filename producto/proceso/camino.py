"""El CAMINO: del nombre de un edificio a su archivo 3D comprobado, en ocho etapas (specs/A1_un_solo_camino.md).

Cada etapa dice qué archivos lee («entra») y cuáles escribe («sale»). Ningún archivo lo escriben dos etapas. Las personas solo ponen
tres cosas (ENTRADAS_DE_PERSONAS): el encargo (Pablo), las medidas de Google (Pablo) y las marcas (el lector).

Las rutas son relativas a la carpeta del edificio (casos/<edificio>/). Una ruta que acaba en «/» es una carpeta entera."""

ETAPAS = [
    dict(nombre="buscar", que="El agente busca el edificio: fotos, planos y textos",
         entra=["encargo.json"], sale=["busqueda.json", "imagenes/"]),
    dict(nombre="clasificar", que="De cada imagen: si es el edificio, qué tipo es, desde qué lado y qué piezas se ven",
         entra=["busqueda.json"], sale=["fuentes.json"]),
    dict(nombre="leer", que="El algoritmo entrenado propone y el lector confirma las marcas",
         entra=["fuentes.json", "marcas.json"], sale=["lectura.json"]),
    dict(nombre="medir", que="Escalas de Google, cámaras y medidas con su margen",
         entra=["lectura.json", "google_earth.json"], sale=["tres_vistas.json"]),
    dict(nombre="construir", que="El volumen, pieza a pieza",
         entra=["tres_vistas.json"], sale=["volumen/"]),
    dict(nombre="comprobar", que="Las comprobaciones del volumen y la puerta",
         entra=["tres_vistas.json", "volumen/"], sale=["comprobaciones.json", "puerta.json"]),
    dict(nombre="examinar", que="Solo si hay respuesta conocida: el volumen contra ella",
         entra=["volumen/"], sale=["examen_resultado.json"]),
    dict(nombre="entregar", que="Archivo 3D, lámina y visor, solo con la puerta en verde para esa misma huella",
         entra=["puerta.json", "volumen/", "tres_vistas.json"], sale=["entrega/"]),
]

ENTRADAS_DE_PERSONAS = {"encargo.json", "google_earth.json", "marcas.json"}
