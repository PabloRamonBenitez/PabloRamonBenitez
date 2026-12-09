# Informe: segmentación de fachadas entrenada → medidas (primera pasada, 29/11/2026)

> **Nota de 01/12/2026:** las carpetas `triaje/`, `sintetico/`, `asistente/`, `buscador/` (anterior) y `bandas.py` que cita este informe están ahora en `producto/experimentos/`; `fuentes.py` y `documentos.py` en `producto/curador/`; `modelo.py` del sintético es `producto/volumen/modelo_salut.py`. El informe no se ha reescrito.

> **Especificación del agente buscador (v2, 01/12/2026):** `docs/ESPECIFICACION_AGENTE.md` — la de Pablo ampliada con redes sociales, búsqueda inversa, archivos regionales, documentación técnica, época objetivo, escala, contaminaciones, entorno y licencias; su sección 0 dice qué fase está hecha y cuál no. Dosieres: `dosier/`.


## Qué se hizo
SegFormer-B0 ajustado en CMP Facade (606 imágenes, reparto 506/40/60) en CPU, 30 épocas, más el postproceso `medir_fachada.py` (foto → máscaras → JSON con plantas, paso entre forjados, huecos, ritmo, hueco/macizo). Código en `entrenamiento/`, pesos y tarjeta en `modelos/`. Curva: `modelos/curva.png`.

## Entorno (lo que falló y cómo se resolvió)
- `download.pytorch.org` redirige a `download-r2.pytorch.org`, **bloqueado**: PyTorch se instaló desde PyPI (torch 2.15, build CUDA, corre en CPU).
- Los pesos de Hugging Face se sirven desde `us.aws.cdn.hf.co`, **bloqueado**; añadido al entorno con aprobación de Pablo. Hace falta `HF_HUB_DISABLE_XET=1` (el cliente Xet usa `cas-server.xethub.hf.co`, no permitido).
- Las fotos originales del Salut no están en el repositorio (público, fotos de terceros): se leyeron de un artefacto privado del usuario y no se suben.

## Resultados frente a la sección 4 (fotos ORIGINALES, leídas del artefacto privado; no están en el repo)
Fecha de la segunda pasada: 29/11/2026. Detalle por foto: `TABLA_AUTO_VS_MANUAL.md`, `lecturas_auto.json`.

| Prueba | Meta | Resultado real | Estado |
|---|---|---|---|
| mIoU en prueba de CMP | informar | **0,462** (sin entrenar: 0,063 con ADE20K por tabla, 0,039 con cabeza aleatoria; validación 0,481) | Dentro de lo esperable (0,40–0,50) |
| Paso entre forjados en **F09** | ±3 % de 3,10 m | 40,17 px (manual 40,4) → **3,114 m con 12,9 px/m (+0,5 %)**; 3,093 m con la escala del tambor (−0,2 %). 6 plantas | **Cumple** |
| Paso entre forjados en **F01** | ±3 % | 38,09 px (manual 38,3) → **3,081 m (−0,6 %)** con la escala del tambor (13,55 m). 6 plantas | **Cumple** |
| Paso entre forjados en **F02** | ±3 % | 54,0 px → **2,919 m (−5,8 %)** con la escala del tambor. 6 plantas, bien situadas, pero el paso en px no es constante (47-54-54-59-53) por la perspectiva y el escaneo deformado | **NO cumple** |
| Ventanas fila alta/baja del ala larga en **F73** (11/7) | exactas | **No se logra.** El modelo segmenta bien las ventanas del barril en F73 (5 filas) pero **no detecta las del ala larga** (3 manchas sueltas): 0 de 11 y 0 de 7 utilizables | **NO cumple** |
| Integración | `medir_fachada.py foto.jpg` → JSON | Funciona (`--planta-m 3.10`). `integracion_revision20.py` genera `lecturas_auto.json` con los forjados y el paso listos para sustituir `F09["forjados"]` y `F01["forjados"]`. **No se ha editado `revision_20.py`** (es de la sesión del Salut) | Parcial |

Otras fotos con el mismo método: F14 6 plantas (paso 40,5 px); F23 4 plantas (aérea oblicua, no fiable); F18 (3 filas, 347 px) y F47 (2 filas, sin cadena): **no aplican**, el sistema da un número sin avisar de que la vista no vale.

## Qué falla y qué está ajustado a posteriori (sin redondear)
1. **F02 y F73 no cumplen** (arriba). F73 exige otro enfoque: las ventanas del ala larga son huecos pequeños en un muro liso visto en escorzo, que CMP apenas contiene; haría falta sintético desde el modelo verificado (2.2) o etiquetar unas pocas fotos.
2. **La regla que descarta la fila de ojos de buey se añadió después de ver F09** (con ella daba 7 plantas): un extremo de la cadena se recorta si su intervalo es >12 % mayor que el resto. Con la versión simétrica F02 pasaba de 6 a 5 plantas, y se corrigió a la asimétrica, también mirando F02. Por tanto los 6/6 de F09, F01, F02 y F14 **no son una prueba ciega**: faltan fotos nuevas.
3. El primer postproceso (componentes conectados) fallaba: las bandas de ventanas continuas se funden (9 y 12 plantas). Se sustituyó por el perfil vertical con cadena de picos equiespaciados.
4. El contador de huecos por fila no es fiable con ventanas continuas.
5. Los picos que da el programa están en el centro de las bandas de ventana, no en el canto del forjado (≈ +9 px en F09 respecto a las lecturas manuales); el paso, que es lo que usa `revision_20.py`, coincide.
6. No hay triaje: sin él, fotos como F18 o F47 dan una cifra sin sentido.
7. No se hizo el sintético (2.2) ni el triaje (2.3).

## Asistente de dos clics (30/11/2026)
Página privada: <https://claude.ai/artifact/4i9kLYCd9ZiXFoAbZW1KRN> (fuente: `asistente/asistente_dos_clics.html`; algoritmo `asistente/dos_clics.py` y `dos_clics.js`, idénticos).
La persona hace clic en el primer y el último forjado; el programa toma una franja vertical entre los clics, saca el periodo de las bandas por autocorrelación del brillo, cuenta n = distancia / periodo, dibuja y numera cada forjado y, con la altura de planta, da la escala (cm/px) para medir con dos clics más. ±1 manual si hace falta. Las fotos no salen del navegador.

Validación con las lecturas manuales de `revision_20.py` (`asistente/validacion.json`):
| Foto | Intervalos verdad | Resultado | Robustez (clics desplazados ±4/±8 px en vertical, ±20 px en horizontal) |
|---|---|---|---|
| F09 | 5 | 5, paso 40,40 px (manual 40,4) | 75/75 |
| F01 | 5 | 5, paso 38,26 px (manual 38,26) | 72/75 |

El paso coincide con el manual por construcción (distancia entre clics / n); lo que se prueba es que n sea el correcto. Con clics desviados ±8 px el paso varía ±8 %. La versión JavaScript da los mismos números con el gris que ve la página. Todavía no se ha probado con las fotos nuevas (haría falta que alguien marque los dos clics en cada una).

## Contador de plantas por bandas (30/11/2026): NO funciona en la prueba
Reparto fijado y subido antes de desarrollar (`entrenamiento/reparto_bandas.json`, 16 desarrollo / 17 prueba). `bandas.py`: localiza el barril con un mapa de energía de bandas horizontales, saca el periodo del perfil de brillo (autocorrelación) y cuenta ciclos (demodulación) con «plantas = ciclos − 2». Variantes probadas en desarrollo: bordes (3/20), franja por periodicidad (3/20), cadena de picos (6/20), demodulación (7/20 exactas, 15/20 a ±1, elegida). Congelada y subida (commit 3fc5b44) antes de evaluar la prueba una sola vez (`entrenamiento/prueba_bandas_resultado.json`):

| Método, 17 fotos de prueba | 6 exactas | ±1 |
|---|---|---|
| Bandas (congelada) | **0** | 8 |
| Bandas, cadena de picos | 1 | 10 |
| Ventanas (v1) | **6** | 8 |

**Conclusión.** La mejora en desarrollo (7/20) era ruido y ajuste a esas fotos: en la prueba el método nuevo es peor que el de ventanas. Con las 33 fotos nuevas, el medidor de ventanas v1 acierta 9 (3 de las 16 de desarrollo y 6 de las 17 de prueba). **No se adopta el contador por bandas.**

**Lo que sí se ha aprendido:** la localización del barril por energía de bandas funciona bien a ojo (cae sobre el barril en casi todas las fotos) y el perfil de brillo es claramente periódico (el periodo, es decir el paso entre plantas en píxeles, se ve sin ambigüedad). Lo que falla es **dónde empieza y acaba** el barril dentro del perfil: confundir la banda de ojos de buey, el remate o el arranque con una planta más o menos.

**Qué haría falta de verdad:**
1. Datos etiquetados: marcar a mano la línea de cada forjado en 40–60 fotos (por ejemplo, estas 33 más otras) y entrenar un detector de líneas de forjado; con 16 fotos y reglas a mano no se generaliza.
2. O, en el producto, que la persona confirme con dos clics el primer y el último forjado; el programa daría el resto (periodo, paso, plantas intermedias), que sí se ve claro.

## PRUEBA CIEGA con fotos nuevas del Salut (30/11/2026): el medidor de plantas NO generaliza
41 fotos nuevas que trajo el agente buscador (38 Flickr, 3 PastVu), elegidas solo por «se ve el barril», sin medir, ninguna de las 46 de desarrollo (artefacto privado; no están en el repo). Reglas fijadas antes de medir: válidas las marcadas «barril entero» (33); excluidas N34 (construcción) y N20 (dibujo); parciales aparte. Verdad: 6 plantas. Medida: la pasada global, como en el medidor. Detalle: `entrenamiento/prueba_ciega_salut.json`.

| Modelo | 6 exactas | ±1 | ≤ 3 plantas | Sin medida |
|---|---|---|---|---|
| v1 (publicado) | **9 / 33 (27 %)** | 13 / 33 | 17 / 33 | 4 |
| B1 | 5 / 33 (15 %) | 9 / 33 | 20 / 33 | 1 |

**Conclusión sin redondear.** El 6/6 en F09, F01, F02 y F14 estaba ajustado a esas fotos: en fotos nuevas el medidor acierta una de cada cuatro. B1 es peor que v1 también aquí, así que v1 se queda, pero ninguno sirve todavía para contar plantas en fotos cualesquiera.

**Por qué falla** (mirado en N02, N05, N15 y N27):
- Fotos lejanas: el barril es pequeño a 384 px y las bandas de ventanas se funden (sale la mitad de plantas).
- Contrapicados cercanos (la mayoría de las fotos actuales): las ventanas quedan escondidas tras los balcones profundos y el modelo apenas ve ventanas; **las plantas sí se ven claramente como bandas de forjado**. El medidor cuenta plantas por ventanas, que en este edificio es la pista equivocada.
- Cuando acierta, el paso es regular (irregularidad mediana del 3 %).

**Siguiente paso propuesto.** Contar plantas por la periodicidad de las bandas horizontales (forjados, balcones, antepechos y bordes horizontales de la imagen) dentro de la fachada, y usar el mosaico en fotos lejanas. Para no repetir el error: desarrollar con la mitad de estas fotos y medir con la otra mitad, sin tocarla antes.

## Mejora 3 (30/11/2026): SegFormer-B1 (13,7 M parámetros) con la receta de v1 — resultado MIXTO, no sustituye a v1 todavía
`BASE=segformer-b1-finetuned-ade-512-512 CKPT=ckpt_b1 python entrenar.py 20` (misma receta que v1, 20 épocas, ~190 s/época). Mejor época por validación: 15 (0,496; v1 0,481). Pesos en `entrenamiento/ckpt_b1/mejor` (55 MB, fuera de git).

| Prueba | v1 (publicado) | B1 |
|---|---|---|
| CMP prueba, foto aplastada: mIoU / ventana | 0,466 / 0,592 | **0,499 / 0,657** |
| CMP prueba, mosaico: mIoU / ventana | 0,457 / 0,619 | 0,482 / **0,701** |
| F09 plantas, paso | 6, +0,5 % | 6, +1,2 % |
| F01 | **6, −0,6 %** | **3, paso doble (falla)** |
| F02 | 6, −5,8 % (falla) | **6, −2,6 % (cumple)** |
| F14 | 6 | 6 |
| F73, filas del ala (alta, …) | 11, 3 | 11, 5, 3 (fila extra sin revisar) |

**Lectura.** B1 es claramente mejor segmentando (+3,3 puntos de mIoU en CMP, ventana 0,66–0,70) y arregla F02, pero rompe F01 (funde bandas: 3 plantas). Con solo cinco fotos del Salut, ya miradas durante el desarrollo, no se puede decidir sin sesgo entre «arregla F02» y «rompe F01». **Decisión:** v1 sigue publicado; B1 queda como candidato. Para decidir hacen falta fotos nuevas del Salut con verdad conocida (planta 3,10 m, 6 plantas): las que traiga el agente buscador servirán como prueba ciega.

## Fases A, B y C del camino «fotos antiguas → 3D» (30/11/2026)
Contexto: el usuario trabajará sobre todo con pocas fotos antiguas de edificios históricos. Plan: planta de mapas + alturas y fachadas de las fotos + verificación con dos referencias.

### A. Triaje de fotos (`triaje/`)
CLIP ViT-B/32. Evaluado sobre 40 miniaturas del Salut (F01–F46) con etiquetas puestas a mano ANTES de clasificar (`etiquetas_F01_F46.json`; 6 ambiguas excluidas), validación deja-uno-fuera.

| Variante | Acierto | Fachadas | Aéreas | Detalles | Maquetas/render | Mapas | Planos |
|---|---|---|---|---|---|---|---|
| CLIP sin entrenar | 65 % | 1/9 | 7/9 | 4/5 | 8/9 | 3/5 | 3/3 |
| Sonda lineal sobre CLIP | 75 % | **9/9** | 7/9 | 0/5 | 9/9 | 5/5 | 0/3 |
| Combinada (elegida a posteriori) | **82,5 %** | 6/9 | 8/9 | 4/5 | 8/9 | 5/5 | 2/3 |

Fallo de diseño mío en el modo sin entrenar: el texto de «irrelevante» hablaba de coches y personas, y se llevó las fotos de calle. Con solo 40 imágenes (miniaturas) las cifras son orientativas. Para alimentar el medidor importa sobre todo no perder fachadas: ahí la sonda acierta 9/9.

### B. Planta desde OpenStreetMap (`volumen/`)
- Nominatim encuentra el edificio **por su nombre** («Hotel Salut Kyiv» → vía 80722909, Ivana Mazepy 11-B) y devuelve su polígono (20 vértices, 2.528 m²). `overpass-api.de` está permitido pero el túnel del proxy del entorno se corta siempre (no es un rechazo de permisos); se usó Nominatim.
- Frente a la planta verificada: **IoU 0,53** tras el mejor encaje (giro y espejo); distancia de Hausdorff 22,8 m. El lado más largo de OSM mide 72 m; el ala larga verificada (dos referencias de satélite) mide 97,4 m. OSM etiqueta «2 plantas» y no incluye la torre. **Para el Salut la huella de OSM no es fiable**: hay que contrastarla con satélite antes de usarla. Que el mejor encaje pida espejo es sospechoso (posible sistema de coordenadas invertido en el modelo o en mi conversión); no lo he resuelto.

### C. Volumen automático (LOD1)
`volumen.py`: huella × altura → STL (`salut_LOD1_osm.stl`), comparado con el modelo verificado por vóxeles de 1 m.

| Variante | IoU 3D |
|---|---|
| Planta OSM, altura OSM (2 × 3,1 m, supuesto) | 0,225 |
| Planta OSM, altura real de la base (7,3 m) | 0,259 |
| Planta perfecta del modelo, solo base a 7,3 m | 0,355 |

Aunque la planta fuera perfecta, un bloque extruido no pasa de 0,36: **falta la torre**, que es la mitad del volumen y no está en ningún mapa. Para edificios con cuerpos singulares (torres, cúpulas, cilindros) hace falta reconocer el tipo de pieza en las fotos y medirla (fase E del plan). Para edificios «de bloque» (la mayoría de fachadas históricas entre medianeras) LOD1 sí puede ser útil; no lo he probado todavía.

## Mejora 2 (30/11/2026): reentrenar a escala real con pérdida ponderada (v2) — NO sustituye a v1
`entrenamiento/entrenar_v2.py`: mismo reparto, 30 épocas, ADE20K y tasas que v1; cambia (a) 70 % recortes de 512 px de la imagen nativa (escala ×0,6–1,2) y 30 % imagen entera, (b) pérdida ponderada 1/√frecuencia. Mejor época por validación: 28 (0,477; v1 0,481). Pesos en `entrenamiento/ckpt_v2/mejor`. Detalle: `entrenamiento/comparacion_v1_v2.json`.

| Prueba | v1 (publicado) | v2 |
|---|---|---|
| CMP prueba, foto aplastada: mIoU / ventana | 0,466 / 0,592 | 0,467 / 0,617 |
| CMP prueba, mosaico: mIoU / ventana | 0,457 / 0,619 | **0,496 / 0,668** |
| F09 plantas, paso (pasada global) | 6, +0,5 % | **4**, +5,5 % |
| F01 | 6, −0,6 % | **5**, −1,6 % |
| F02 | 6, −5,8 % | **2**, sin paso |
| F14 | 6 | **3** |
| Plantas con mosaico (comprobación posterior) | — | F09 6 (+0,3 %), F01 6 (**−3,4 %**), F02 **5**, F14 6 |
| F73, ala larga, filas vistas (alta, baja) | **11, 3** | 4, 5, 3 (filas mal agrupadas) |

**Conclusión.** v2 segmenta mejor CMP (mosaico: +3,9 puntos de mIoU, +4,9 en ventana) pero **mide peor el Salut** en todo lo que importa: plantas, paso y conteo del ala. Mejorar el mIoU en CMP no se traduce en mejores medidas. **Se mantiene v1** en `modelos/` y en Hugging Face. Causa probable (no comprobada): v2 ve la imagen entera solo el 30 % de las veces y pierde el contexto de bandas regulares que da el perfil de plantas; con la pérdida ponderada las ventanas salen más gruesas y se fragmentan distinto, lo que descoloca el agrupamiento en filas.

**Lección para el producto.** El criterio de elección tiene que ser la medida en fotos del edificio (paso, plantas, conteo), no el mIoU de CMP. Para eso hacen falta más fotos reales con medidas conocidas, distintas de las usadas al ajustar (ahora mismo F09, F01, F02, F14 y F73 ya se han mirado durante el desarrollo).

## Mejora 1 y 4 (30/11/2026): mosaico a resolución nativa y conteo por filas inclinadas
**Diagnóstico.** El modelo recibía la foto entera aplastada a 384×384: en F73 (1816 px) cada ventana del ala quedaba en ~5 px y desaparecía. El mismo modelo, sin reentrenar, sobre un recorte del ala a resolución nativa, sí las detecta.

**Qué se cambió** (`medir_fachada.py`, sin reentrenar):
- `segmenta(..., mosaico=True)`: teselas de 512 px con solape del 25 %, cada una a 384, probabilidades promediadas.
- `contar_filas()`: centros de los huecos → rectas por RANSAC (inclinación < 35°, inliers a < 0,5·altura mediana) → huecos por fila; fragmentos del mismo hueco se funden. Umbrales fijados antes de evaluar.
- Las plantas y el paso siguen saliendo de la pasada global; el mosaico solo cuenta huecos.

**Resultados.**
| Prueba | Antes | Ahora | Meta |
|---|---|---|---|
| F73, fila alta del ala larga | 0 detectadas | **11 (exacto)**, comprobado hueco a hueco sobre la foto | 11 |
| F73, fila baja | 0 | **3 vistas**: las 3 bajo las 3 primeras altas desde el testero; las otras 4 están detrás de árboles | 7 (no medible en esta foto) |
| Paso F09 / F01 / F02 | +0,5 % / −0,6 % / −5,8 % | igual (pasada global) | ±3 % |
| CMP prueba a resolución nativa | mIoU 0,466, ventana 0,592 (foto aplastada) | mosaico: mIoU 0,457, **ventana 0,619** | — |

**Lo que no es ciego ni automático (dicho tal cual):**
1. Primero se fijó un peso 50 % global + 50 % teselas; en F73 la pasada global borraba las ventanas y se pasó a solo teselas **mirando F73**.
2. Con el mosaico, el paso de F01 empeoraba (−0,6 % → −2,8 %) y el de F02 mejoraba (−5,8 % → −4,0 %); por eso las plantas siguen con la pasada global. También decidido después de ver los números.
3. **La zona del ala en F73 se recorta a mano** (`REC_F73` en `integracion_revision20.py`). Con la foto entera salen 90 componentes y RANSAC monta 13 «filas» sin sentido. Para hacerlo solo hace falta separar antes el ala del barril (triaje o detección de regiones).
4. El mosaico baja algo el mIoU global en CMP (0,466 → 0,457) aunque sube la ventana.

## Sintético desde el modelo verificado (sección 2.2): resultado NEGATIVO (29-30/11/2026)
**Qué se hizo.** `sintetico/`: 1.000 vistas renderizadas (lanzado de rayos con Embree sobre la malla de `maqueta_salut/edificio.py`, sin tocarla) con etiquetas por píxel sacadas del catálogo de huecos `ventanas.py` y de las cotas. Grupos: A barril desde la plaza (405), B ala larga oblicua tipo F73 (371), C aéreas (224). Ajuste fino mixto desde el modelo CMP (8 épocas, 506 CMP + 400 sintéticas por época, aumentos de color, desenfoque, ruido y baja resolución). Selección por validación CMP + sintética; las fotos reales no se usaron para entrenar ni elegir. Supuestos de etiquetado (míos, no verdad de terreno): aletas = pilar, canto de forjado = balcón, poyete = antepecho.

| Modelo | mIoU CMP prueba | mIoU sintético prueba | F09 | F01 | F02 | F14 | F73: ventanas del ala larga (11/7) |
|---|---|---|---|---|---|---|---|
| **CMP solo (el publicado)** | 0,462 | 0,154 | 6 plantas, +0,5 % | 6, −0,6 % | 6, −5,8 % | 6 | 0 detectadas |
| Mixto CMP + sintético | 0,466 | 0,503 | **4 plantas, paso 85,6 px (el doble)** | **4, 79,6 px** | **4, 106,5 px** | **2, sin paso** | 0 detectadas |

**Lectura sin maquillar.**
- El sintético hace lo que se esperaba en su propio terreno (0,154 → 0,503 en prueba sintética) y no daña CMP (0,466).
- **En fotos reales empeora lo que ya funcionaba**: el modelo mixto funde las bandas de ventanas del barril, así que el perfil vertical encuentra una de cada dos filas (4 plantas y paso doble en F09, F01 y F02; 2 en F14). Por eso **no se sustituye** el modelo publicado ni se publica el mixto.
- **F73 sigue sin funcionar**: ni el modelo CMP ni el mixto detectan las ventanas del ala larga (0 de 18), aunque 371 vistas sintéticas las contienen. Incluso en sintético la IoU de ventana es solo 0,31: son huecos pequeños.
- Hipótesis (**no comprobada**): el catálogo marca como «ventana» todo el vano suelo-techo entre forjados, mientras que en las fotos el vidrio visible es una banda más baja; el modelo aprende bandas anchas y las funde. Se podría comprobar etiquetando solo el vidrio visible (el modelo 3D no lo separa del vano).
- Salto sintético→real: los renders son grises, sin entorno ni texturas; los aumentos no lo cubren.

**Qué haría falta para F73:** etiquetar a mano unas 10–20 fotos reales del ala larga, o enriquecer los renders (texturas, entorno, vidrio visible distinto del vano) y volver a medir. Con menos mezcla sintética (10–20 %) tampoco hay garantía; no se ha probado.

## Medidas automáticas en el conjunto de prueba de CMP
CMP no trae verdad de plantas. Se comparó el postproceso sobre la máscara predicha con el mismo sobre la máscara de verdad (49 de 60 imágenes tienen un ritmo medible en la verdad; 41 también en la predicción):
plantas exactas 56 %, ±1 planta 80 %, paso a ±3 % 44 %, a ±10 % 68 % (error mediano 4,3 %), error mediano del nº de huecos 18 %. Es una medida de consistencia, no de verdad humana.

## Lo que falla (sin redondear)
1. El ±3 % de la meta **no está demostrado**; en CMP solo el 44 % de las imágenes lo cumple.
2. El primer postproceso (componentes conectados) fallaba en el Salut: las bandas de ventanas continuas se funden (9 y 12 plantas en F02/F14). Se sustituyó por un perfil vertical con cadena de picos equiespaciados; con él salen 6 en las cuatro vistas del barril. Se ajustó mirando esas mismas miniaturas, así que el 6/6 está **ligeramente sesgado**; hace falta validarlo con fotos nuevas.
3. F15 (base) y F18 (panorámica oblicua): dan 3 filas sin sentido; el sistema no avisa de que la vista no es válida. Falta el triaje (2.3).
4. El contador de huecos por fila (11/7) no es fiable con ventanas continuas.
5. No se hizo sintético (2.2) ni triaje (2.3).

## Siguiente paso recomendado
Pasar las fotos originales F01, F02, F09, F14, F15 y F73 (sin dibujos encima); medir con `--planta-m 3.10`, comprobar el ±3 % y sustituir las lecturas manuales de `revision_20.py` por el JSON. Después, el sintético desde el modelo verificado (en especial para afinar ventanas/aletas) y el triaje con CLIP.
