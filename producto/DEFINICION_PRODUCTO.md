# Producto: definición, arquitectura, estado y dónde necesito ayuda

Escrito el 01/12/2026 por la sesión «Producto». Todas las cifras salen de `INFORME.md`, `buscador/RESULTADOS.md` y de las ejecuciones guardadas; las que no están medidas se dicen así.

## 1. Definición del producto

**Qué es.** El usuario escribe el nombre de un edificio, normalmente histórico y con pocas fotos antiguas. El sistema, sin hacerle preguntas, reúne la mejor información que existe y le entrega una maqueta 3D que puede ver, comparar con las fotos y medir.

**Qué recibe el usuario:**
1. **Un recopilatorio de 30 a 50 fotos** muy buenas: todas del edificio, desde ángulos distintos y de fuentes distintas. No cientos.
2. **Planos y documentación técnica** (medidas con su fuente): licitaciones, textos de archivo, Wikipedia en varios idiomas.
3. **Un modelo 3D (STL)** reconstruido con eso, con la escala validada por dos referencias independientes.
4. **Una lista de custodios** (archivos, autores, propietarios) para pedir las fotos que no se pueden descargar, como las de Instagram.

**Para quién.** Quien necesita reconstruir o estudiar un edificio sin tener su documentación: arquitectos, restauradores, investigadores.

**Lo que NO es.** No es una herramienta en la que el usuario sube fotos y rellena datos (probamos una de «dos clics» y Pablo la rechazó). No descarga fotos automáticamente de Instagram, Facebook, Google Images ni vídeos. No envía correos ni inventa direcciones.

**Criterio de calidad que manda sobre todo lo demás:** cero fotos de otros edificios. Una sola foto ajena estropea la reconstrucción.

## 2. Arquitectura

```
nombre + ciudad
   │
   ▼
[1] Identificación          Wikidata (año, estado, demolición, foto oficial P18, arquitectos, archivos)
                            Nominatim (posición, calles de alrededor)         → curador/grounding.py
   │
   ▼
[2] Recogida de candidatas  Commons (categoría + alrededores, con posición de cámara), PastVu (con dirección),
                            Flickr público, artículos de Wikipedia, ortofotos, Europeana, búsqueda web
                            e inversa (SerpAPI, 25 búsquedas por edificio), manual_inbox/ (fotos de Pablo)
                                                                              → curador/colectores.py
   │
   ▼
[3] Filtrado                resolución, nitidez, duplicados; CLIP (exterior, foto/maqueta/plano, altura de toma)
                                                                              → curador/filtros.py
   │
   ▼
[4] VERIFICACIÓN DE IDENTIDAD   una foto solo entra si encaja geométricamente (SIFT + MAGSAC)
                            con la foto oficial de Wikidata o con una ya verificada  → curador/verificacion.py
   │
   ▼
[5] Selección por cobertura 16 sectores de acimut × 3 alturas (calle, oblicua elevada, cenital):
                            se eligen 30-50 fotos que aportan ángulos nuevos           → curador/seleccion.py
   │         ▲
   │         └── huecos: búsquedas dirigidas a los sectores vacíos (calles traseras, «aerial»)
   │                                                                              → curador/planificador.py
   ▼
[6] Documentación + custodios   Wikipedia multilingüe, licitaciones Prozorro, archivos, contactos
                                                                  → curador/investigacion.py, buscador/documentos.py
   │
   ▼
[7] Exportación             images/, manifest.json (fuente, licencia, autor), coverage_report.json,
                            outreach_leads.json, contact_sheet.jpg                    → curador/exportar.py
   │
   ▼
[8] Reconstrucción 3D       fotos → poses (VGGT/MASt3R) → malla → STL                       NO HECHO (hace falta GPU)
   │
   ▼
[9] Medición                SegFormer sobre la fachada → plantas, ventanas, paso → comparación con la regla
                            de las dos referencias (medir_fachada.py, integracion_revision20.py)
                            + maqueta por volumen (volumen/, sintetico/)
```

Entorno: una máquina con 4 núcleos y sin GPU, con un proxy que solo deja pasar una lista de sitios.

## 3. Qué está hecho, qué no y qué falla

### Agente de búsqueda (curador)
| Pieza | Estado |
|---|---|
| Identificación, fuentes, filtrado, selección por cobertura, documentación, custodios, exportación | **Hecho**, con 7 pruebas que pasan |
| Verificación de identidad por geometría | **Hecho, sin medir.** No sé aún cuántas fotos verdaderas pierde ni si deja pasar alguna ajena |
| Instagram, Facebook, VK, Telegram | **Solo enlaces** y bandeja `manual_inbox/`, por diseño |
| Poses 3D (VGGT/MASt3R) | **No**: sin GPU |
| Aceptación en edificios nuevos | **No medida.** La prueba a ciegas del método anterior (pertinencia por parecido) dejó pasar ajenas en las 40 primeras fotos: ≈ 11 en Torres Blancas, 6 en Narkomfin, 7 en Hotel Panorama, 14 en Copan |

Crematorio de Kyiv, ejecución de hoy: con el método anterior se seleccionaron 47 fotos y cubrían 10 de 16 sectores, pero su identidad no estaba comprobada. La repetición con verificación geométrica está en marcha y todavía no tiene resultado. Hoy se descubrió que la foto oficial de referencia nunca llegaba a descargarse (Wikimedia rechazaba las peticiones) y el registro lo daba por bueno; ya está corregido.

### Medición de fachadas (entrenamiento)
| Pieza | Estado |
|---|---|
| Segmentación SegFormer-B0 (CMP Facade) | **Hecho.** mIoU 0,462 en la prueba de CMP |
| Tamaño de ventana y paso entre ventanas | Funciona en el Hotel Salut, **con pocas fotos y ya miradas** |
| Contar plantas | **No generaliza.** Acertaba 6 de 6 en las fotos de desarrollo y un 27 % en fotos nuevas. El método por bandas fue rechazado (7 de 20 y luego 0 de 17) |
| SegFormer-B1 y reentrenamiento v2 | Segmentan mejor CMP pero miden peor el Salut: **no sustituyen** a B0 |
| Datos sintéticos desde el modelo del Salut | **Resultado negativo** |
| Triaje de fotos (CLIP + sonda lineal), planta desde OpenStreetMap, volumen LOD1 | Hechos, con limitaciones en el informe |
| Maqueta del Salut | `maqueta_salut/` (solo lectura) |

## 4. Dónde me atranco y cómo puede ayudar Fable

Fable puede leer y ejecutar todo el repositorio. Empezar por `curador/ENCARGO_FABLE.md`.

**1. Identidad del edificio (lo más importante).** Necesito un método que acepte más fotos verdaderas (vistas traseras, aéreas, fotos antiguas en blanco y negro) sin dejar pasar ninguna ajena, y que funcione en CPU. Aquí SIFT falla con diferencias grandes de luz, de época o de altura. Ideas a evaluar: LightGlue o LoFTR en CPU, varias fotos de referencia en lugar de una, preselección de pares por GPS y acimut, consistencia entre varias vistas.

**2. Evaluación.** Solo hay etiquetas a ojo de 40 fotos en 4 edificios. Hace falta etiquetar el crematorio (658 candidatas ya guardadas en `curador/datos/`) y los otros 4 edificios de la prueba a ciegas, y fijar el reparto entre edificios para ajustar y edificios para medir. Ya me sobreajusté una vez.

**3. Orientación de las fotos.** De 47 fotos seleccionadas, solo 14 tienen posición de cámara. Sin orientación, la cobertura de ángulos se estima mal. Hace falta inferir el acimut de las demás (por geometría con las que sí lo tienen).

**4. Contar plantas.** El punto que no generaliza. Probar métodos distintos (líneas de forjado, perspectiva) con una evaluación en fotos que no se usaron para ajustar.

**5. Poses 3D sin GPU.** VGGT y MASt3R necesitan GPU. Fable puede evaluar alternativas en CPU (COLMAP o GLOMAP con los puntos de la verificación) o preparar el trabajo para lanzarlo en una GPU externa.

**6. Clasificación de las fotos.** CLIP confunde hormigón con maquetas; hoy se arregla con una regla por título. Mejorable con un clasificador entrenado con las fotos ya etiquetadas.

**Qué sigo haciendo yo:** ejecutar el crematorio con el método actual para tener la cifra de referencia, mantener los datos, y no tocar `maqueta_salut/`.

## 5. Dónde está la documentación

| Qué | Dónde |
|---|---|
| Encargo para Fable (contexto, criterios, cómo medir) | `producto/curador/ENCARGO_FABLE.md` |
| Especificación del agente (investigación de Pablo + versión 2) | `producto/buscador/ESPECIFICACION_AGENTE.md` |
| Conversación sobre «building_curator» (el código no está aquí) | `producto/buscador/INVESTIGACION_CONVERSACION.md` |
| Resultados del método anterior y pruebas a ciegas | `producto/buscador/RESULTADOS.md`, `producto/buscador/analisis/` |
| Informe de medición con todos los resultados, también los negativos | `producto/INFORME.md` |
| Tarjeta del modelo | `producto/modelos/TARJETA_MODELO.md` |
| Dosieres con medidas y su fuente | `producto/dosier/` |
| Datos del crematorio (sin imágenes) | `producto/curador/datos/` |
| Catálogos y láminas de las pruebas a ciegas | Drive de Pablo, carpeta privada «buscador_laminas» |
