# Informe: segmentación de fachadas entrenada → medidas (primera pasada, 29/11/2026)

## Qué se hizo
SegFormer-B0 ajustado en CMP Facade (606 imágenes, reparto 506/40/60) en CPU, 30 épocas, más el postproceso `medir_fachada.py` (foto → máscaras → JSON con plantas, paso entre forjados, huecos, ritmo, hueco/macizo). Código en `entrenamiento/`, pesos y tarjeta en `modelos/`. Curva: `modelos/curva.png`.

## Entorno (lo que falló y cómo se resolvió)
- `download.pytorch.org` redirige a `download-r2.pytorch.org`, **bloqueado**: PyTorch se instaló desde PyPI (torch 2.15, build CUDA, corre en CPU).
- Los pesos de Hugging Face se sirven desde `us.aws.cdn.hf.co`, **bloqueado**; añadido al entorno con aprobación de Pablo. Hace falta `HF_HUB_DISABLE_XET=1` (el cliente Xet usa `cas-server.xethub.hf.co`, no permitido).
- Las fotos originales del Salut **no están** en el repositorio ni en Drive (solo dos fotos de 2021 sin etiquetar). Se usaron las miniaturas (≈280 px) de `maqueta_salut/fotos_F01-F24.png`.

## Resultados frente a la sección 4 del encargo
| Prueba | Meta | Resultado real | Estado |
|---|---|---|---|
| mIoU en prueba de CMP | informar | **0,462** (línea base sin entrenar: 0,063 con ADE20K por tabla, 0,039 con cabeza aleatoria; validación 0,481) | Dentro de lo esperable (0,40–0,50) |
| Paso entre forjados F09, F01, F02 a ±3 % de 3,10 m | ±3 % | Plantas del barril: **6/6** en F01, F02, F09 y F14 (verdad: 6). El paso en px de miniatura no se puede pasar a metros con ±3 %: la escala de las lecturas manuales es la de la foto original, que no tengo. Indicio: con el ancho del barril como escala, F09 da ≈ −4 % respecto a la lectura manual (incertidumbre de mi escala ±2–3 %). F02 y F14 (misma zona) dan paso/ancho de ventanas 0,1151 y 0,1156 (coinciden al 0,4 %) | **No verificado.** Plantas bien; la medida a ±3 % exige las fotos originales |
| Ventanas fila alta/baja del ala larga en F73 (11/7) | exactas | **No probado**: F73 solo existe con líneas superpuestas (`SOPORTE_F73.png`), no sirve para segmentar | **No cumplido (sin dato)** |
| Integración `medir_fachada.py foto.jpg` → JSON | sí | Funciona: `python medir_fachada.py foto.jpg --planta-m 3.10`. `integracion_revision20.py` genera `TABLA_AUTO_VS_MANUAL.md`. **No he tocado `revision_20.py`** (es de la otra sesión): sus lecturas aún están a mano | Parcial |

## Medidas automáticas en el conjunto de prueba de CMP
CMP no trae verdad de plantas. Se comparó el postproceso sobre la máscara predicha con el mismo sobre la máscara de verdad (49 de 60 imágenes tienen un ritmo medible en la verdad; 41 también en la predicción):
plantas exactas 59 %, ±1 planta 80 %, paso a ±3 % 44 %, a ±10 % 68 % (error mediano 4,3 %), error mediano del nº de huecos 18 %. Es una medida de consistencia, no de verdad humana.

## Lo que falla (sin redondear)
1. El ±3 % de la meta **no está demostrado**; en CMP solo el 44 % de las imágenes lo cumple.
2. El primer postproceso (componentes conectados) fallaba en el Salut: las bandas de ventanas continuas se funden (9 y 12 plantas en F02/F14). Se sustituyó por un perfil vertical con cadena de picos equiespaciados; con él salen 6 en las cuatro vistas del barril. Se ajustó mirando esas mismas miniaturas, así que el 6/6 está **ligeramente sesgado**; hace falta validarlo con fotos nuevas.
3. F15 (base) y F18 (panorámica oblicua): dan 3 filas sin sentido; el sistema no avisa de que la vista no es válida. Falta el triaje (2.3).
4. El contador de huecos por fila (11/7) no es fiable con ventanas continuas.
5. No se hizo sintético (2.2) ni triaje (2.3).

## Siguiente paso recomendado
Pasar las fotos originales F01, F02, F09, F14, F15 y F73 (sin dibujos encima); medir con `--planta-m 3.10`, comprobar el ±3 % y sustituir las lecturas manuales de `revision_20.py` por el JSON. Después, el sintético desde el modelo verificado (en especial para afinar ventanas/aletas) y el triaje con CLIP.
