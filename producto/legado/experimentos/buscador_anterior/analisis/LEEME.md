# Análisis de la prueba a ciegas (sin imágenes)

Contiene scripts de medición y las etiquetas a ojo de cada foto de las 40 primeras.

- `lab.json`: por edificio, id de candidata → 1 (del edificio) / 0 (ajena). Las etiquetas ya están corregidas con el título delante.
- `*_ids.json`: orden de las candidatas en el catálogo de cada prueba (para cruzar con `lab.json`).
- `emb.py`: calcula los embeddings CLIP de las miniaturas (necesita las miniaturas, que están fuera del repositorio).
- `eval*.py`: reglas de pertinencia comparadas con las etiquetas. `eval.py` genera `res.pkl`, que usan el resto.
- `semillas.py`, `etiquetas.py`, `lamina.py`: semillas de Wikipedia, construcción de etiquetas y láminas numeradas con título.

Las rutas apuntan a `/tmp/buscador/ciegas/<edificio>/` (catálogos y miniaturas, fuera del repositorio). Los catálogos están en la carpeta privada de Drive «buscador_laminas».
