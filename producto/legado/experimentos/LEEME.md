# experimentos/

Lo que se probó y no forma parte del producto. Se conserva con sus resultados por si hay que volver a mirarlo. **No se mantiene** y, tras moverlo, solo se ha comprobado que el código se puede importar o analizar; los scripts que necesitan fotos, GPU o datos externos no se han vuelto a ejecutar.

| Carpeta | Qué fue | Resultado |
|---|---|---|
| `buscador_anterior/` | Buscador que decidía por parecido de imagen (DINOv2) | Dejaba pasar fotos de otros edificios (≈ 6 a 14 de las 40 primeras en la prueba a ciegas). Sustituido por `curador/`. Aquí siguen `RESULTADOS.md`, `resultados/` y `analisis/` (etiquetas a ojo de 4 edificios) |
| `triaje/` | Clasificar fotos con CLIP y una sonda lineal | 82,5 % de acierto en 40 miniaturas del Salut |
| `sintetico/` | Imágenes sintéticas renderizadas desde el modelo del Salut para entrenar | Resultado negativo (`docs/INFORME.md`) |
| `asistente/` | Interfaz de «dos clics» | Rechazada por Pablo |
| `bandas.py` | Contar plantas por bandas | Rechazado: 7 de 20 en desarrollo y 0 de 17 en la prueba |
