# Informe: segmentación de fachadas entrenada → medidas (primera pasada, 29/11/2026)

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
