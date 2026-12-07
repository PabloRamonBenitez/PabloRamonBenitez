# Producto: de un edificio a un modelo verificado, con IA entrenada

Encargo del usuario (Pablo), 29/11/2026. Este documento es el punto de partida de la sesión «Producto».
Léelo entero, luego `maqueta_salut/ORDENES.md`, `maqueta_salut/METODO_COMPROBACION.md` y `maqueta_salut/REVISION_20.md`.

## 1. La idea del producto (palabras del usuario, 27/11)

> Decir el nombre de un edificio y que **un agente busque fotos y planos**, **otro lo represente**, **otro algoritmo haga todas
> las comprobaciones**, **otro orqueste**; que el usuario **vea el STL**, **compare en la interfaz**, **sugiera cambios señalando
> fotos fácilmente** y pueda **medir**.

El proyecto Hotel Salut (carpeta `maqueta_salut/`, 40 medidas, ~80 fotos, STL de 15 cm para molde de silicona) es la
**implementación de referencia hecha a mano**: lo que se hizo en semanas de conversación es lo que el producto tiene que hacer solo.

## 2. Lo que falta, y es lo más interesante: la IA entrenada

El primer MVP (27/11) tenía orquestación, evidencias, modelo y verificador, **pero ningún algoritmo entrenado**: todas las
lecturas en fotos (cuántas plantas, cuántas ventanas, dónde acaba la visera, el paso entre forjados) las hacía una persona
(o yo) midiendo píxeles a ojo. Eso es lo que hay que automatizar con aprendizaje.

### 2.1 Componente principal: segmentación de fachadas → medidas

- **Qué hace:** de una foto, saca máscaras de ventana, balcón, puerta, comisa, antepecho, pilar, local comercial, fachada.
  Un postproceso convierte las máscaras en **medidas de proporción**: número de plantas, paso vertical entre forjados (en px),
  ritmo y ancho de huecos, relación hueco/macizo. Con una referencia conocida (p. ej. planta = 3,10 m) salen metros.
- **Para qué:** alimenta la **regla de las dos referencias** (M9, `maqueta_salut/revision_20.py`): cada medida del modelo debe
  encajar con dos fotos independientes. Hoy esas lecturas están escritas a mano en `revision_20.py` (F09, F01, F02, F15…).
  Con el modelo entrenado salen solas, foto a foto.
- **Algoritmo elegido:** **SegFormer-B0 o B1** (Xie et al., NVIDIA; 3,7 M / 13,7 M parámetros, entrenable en CPU a 384 px),
  ajustado (fine-tuning) desde un punto de partida preentrenado en ADE20K (`nvidia/segformer-b0-finetuned-ade-512-512`
  o `nvidia/mit-b0`), con cabeza nueva de 12–13 clases.
- **Datos:** **CMP Facade Database** (606 imágenes con anotación por píxel; 12 clases + fondo; <https://cmp.felk.cvut.cz/~tylecr1/facade/>).
  Secundario: ECP (104 imágenes) para validar. Existe un punto de partida de la comunidad,
  `Xpitfire/segformer-finetuned-segments-cmp-facade`, como referencia de qué mIoU esperar (la bibliografía da ~0,52 mIoU
  con SegFormer-B5 en CMP: **no esperes más con B0**, y no hace falta más para contar plantas y huecos).
- **Aviso conocido:** ADE20K solo etiqueta ventanas interiores; por eso hay que ajustar con CMP/ECP y no usar ADE20K tal cual.

### 2.2 Componente de apoyo: sintético desde el modelo verificado

El proyecto tiene algo que casi nadie tiene: un **modelo 3D paramétrico verificado** (`maqueta_salut/edificio.py`, cotas en
`cotas.py`). Se pueden **renderizar miles de vistas con etiquetas perfectas** (plantas, ventanas, balcones, aletas) y
ajustar el segmentador al edificio concreto. Cierra un círculo: *el modelo enseña al detector; el detector verifica el modelo.*
El render ya existe: `producto/herramientas/render/` (three.js + Playwright en Chromium, sin GPU).
Riesgo: salto sintético→real. Se mide en las fotos reales de Salut (sección 4).

### 2.3 Triaje de fotos (sin entrenar al principio)

Clasificar cada foto encontrada: frontal / oblicua / aérea / detalle / plano / mapa / irrelevante, y con qué punto de vista.
Empezar con CLIP *zero-shot*; si no basta, una sonda lineal entrenada con las ~80 fotos de Salut (etiquetas en el código y
en `maqueta_salut/CADENA_PUNTOS.md`).

### 2.4 Preentrenados que NO se entrenan aquí (futuro)

Profundidad monocular (Depth Anything V2) y geometría multivista de pocas fotos (VGGT, MASt3R/DUSt3R: la literatura los
da prometedores con fotos escasas, pero con deriva si son muchas y de alta resolución). Medición en una sola foto con puntos
de fuga + segmentación (ISPRS 2022). Se anotan como siguiente fase; no los metas en el MVP.

## 3. Restricciones del entorno

- **CPU, 4 núcleos, 15 GB de RAM, sin GPU.** Entrenar con imágenes de 256–384 px, lotes de 4–8, pocas épocas, en segundo plano
  con registro a fichero (`nohup`/`setsid`) y puntos de control cada época: la sesión puede reiniciarse.
- **Red del entorno `pabloramonbenitez-producto-ia`:** `huggingface.co`, `cdn-lfs.huggingface.co`, `cdn-lfs-us-1.hf.co`,
  `cas-bridge.xethub.hf.co`, `cmp.felk.cvut.cz`, `download.pytorch.org` + gestores de paquetes (PyPI). **GitHub y arXiv están
  bloqueados**: instala PyTorch CPU con `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`.
  Si un host falla, dilo con el nombre del host (no lo disimules) y propón la alternativa; `update_environment` pide aprobación al usuario.
- **Plan B si no hay red** (hecho por si acaso): entrenar solo con sintético de Salut (2.2), que solo necesita PyPI.

## 4. Criterios de éxito (medibles, contra las fotos de Salut)

Verdad de terreno ya verificada del Hotel Salut: planta del barril = **3,10 m**, **19 aletas**, ala larga **11 + 7 ventanas**
(F73, F01, F47), 6 plantas del barril, bloque alto 11,5 m. Fotos en `/tmp/.../images/` de la sesión original (no están en el
repositorio; si faltan, pídelas al usuario o usa las que se encuentren con licencia clara).

| Prueba | Meta del MVP |
|---|---|
| mIoU en el conjunto de prueba de CMP | informar el valor real (esperable 0,40–0,50 con B0) |
| Paso entre forjados en F09, F01, F02 | dentro de **±3 %** de 3,10 m |
| Nº de ventanas fila alta/baja del ala larga en F73 | **11 / 7 exactos** o error explicado |
| Integración | `medir_fachada.py foto.jpg` → JSON que consume `revision_20.py` |

Si una meta no se cumple, **se dice**, con el número, y se propone qué hacer. No se redondea a favor.

## 5. Reglas del usuario que no se discuten (de `ORDENES.md`)

- **Dos referencias (M9):** nada se da por bueno con una sola foto o fuente.
- **Nada inventado sin datos (M2).** Lo que se supone se marca como supuesto.
- **Las cámaras ajustadas no valen (M5):** proporciones y geometría descriptiva, no cámaras estimadas a ojo.
- **Preguntas con gráfico (M3)**, no solo con texto. Responder en español, directo, sin rodeos.
- El usuario está **cansado de repetir lo mismo**: comprueba contra las fotos **antes** de decir que algo está hecho, y deja
  constancia (render, tabla, número). Informa de lo que falló tal cual.

## 6. Entregables en `producto/`

1. `producto/entrenamiento/`: scripts de datos, entrenamiento y evaluación reproducibles; configuración; curvas y métricas.
2. `producto/modelos/`: pesos (si pesan < 25 MB, en el repositorio; si no, enlace y huella) + tarjeta del modelo (datos, métricas, límites).
3. `producto/medir_fachada.py`: foto → máscaras → medidas (plantas, paso, huecos) en JSON.
4. `producto/docs/INFORME.md`: qué se entrenó, con qué datos, resultados **reales** frente a los criterios de la sección 4, y qué falla.
5. Una **demostración**: tabla foto a foto de las medidas automáticas frente a las manuales de `REVISION_20.md`.

Hacer commit y push de lo que vayas teniendo en tu rama; no abrir pull request salvo que el usuario lo pida.

## 7. Primeros pasos sugeridos

1. Comprobar la red (curl a `huggingface.co`, `cmp.felk.cvut.cz`) y la instalación de PyTorch CPU.
2. Descargar CMP Facade y SegFormer-B0; evaluar el punto de partida **sin entrenar** (línea base honesta).
3. Entrenar en segundo plano (≈ 20–60 épocas según el tiempo por época); evaluar en el conjunto de prueba.
4. Probar sobre las fotos de Salut; comparar con `REVISION_20.md`; escribir el informe.
5. Solo entonces: sintético (2.2) y triaje (2.3).

## Fuentes de la búsqueda (29/11)

- Facade parsing con transformers: <https://arxiv.org/pdf/2309.15523v2>, <https://ar5iv.labs.arxiv.org/html/2309.15523>
- SegFormer ajustado en CMP (B5, ADE20K→CMP): <https://arxiv.org/html/2511.18882v1>
- Punto de partida de la comunidad: <https://huggingface.co/Xpitfire/segformer-finetuned-segments-cmp-facade>
- Altura desde una foto con puntos de fuga: <https://isprs-annals.copernicus.org/articles/V-2-2020/321/2020/isprs-annals-V-2-2020-321-2020.pdf>
- Sistema abierto de altura de edificios con fotos de calle: <https://www150.statcan.gc.ca/n1/en/catalogue/18-001-X2020002>
- DUSt3R/MASt3R/VGGT en fotogrametría: <https://arxiv.org/pdf/2507.14798>
