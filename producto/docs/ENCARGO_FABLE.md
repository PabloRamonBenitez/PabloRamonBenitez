# Encargo para Fable 5.2: identidad del edificio en el curador

> **Contexto importante:** el producto NO es este agente. El producto es un STL del edificio que el usuario ve, mide y corrige (`producto/docs/DEFINICION_PRODUCTO.md`). Este encargo es solo la parte del buscador: que las fotos que alimentan el modelo sean todas del edificio.

Visión general del producto, de su estado y de dónde hace falta ayuda: `producto/docs/DEFINICION_PRODUCTO.md` (léelo primero).

Escrito por la sesión «Producto» (la que mantiene `producto/curador/`) para la sesión que va a ayudar con el código.
Léelo entero antes de tocar nada. Todo lo que se cita está en este repositorio, rama `ccr-3578fcb9-cjje54`.

## 1. El producto, en una frase

El usuario escribe el nombre de un edificio (casi siempre histórico, con pocas fotos y antiguas) y un agente, **sin preguntarle nada**, reúne lo mejor que existe:
- fotos desde todos los ángulos;
- planos;
- licitaciones y textos con medidas.

Con eso se reconstruye un modelo 3D (STL) que el usuario ve, compara y mide.

El agente que reúne todo eso es el **curador** (`producto/curador/`).

## 1b. Lo que entrega el buscador al resto del producto: entre 30 y 50 fotos, no cientos

El resultado final es un **recopilatorio corto de 30 a 50 fotos muy buenas**, porque el usuario las tiene que revisar, medir y usar. Pablo lo ha dicho claro: cientos de fotos son inservibles.

Las fotos tienen que cumplir las tres condiciones a la vez:
- **todas del edificio** (cero ajenas);
- **ángulos distintos** (cubrir los 16 sectores y las tres alturas de toma, hasta donde haya fotos);
- **fuentes distintas** (Commons, PastVu, archivos, web, redes sociales, lo que haya), sin que una sola fuente llene el recopilatorio.

Las cientos de candidatas (658 en el crematorio) son solo la materia prima que el agente descarta por dentro. Nunca se le entregan al usuario. Prioridad al elegir: calidad (nitidez, resolución, sin oclusiones) y aporte de un ángulo nuevo. Un edificio con pocas fotos buenas entrega pocas, y se dice cuántas hay y qué ángulos faltan en lugar de rellenar.

Redes sociales (Instagram, Facebook, VK, Telegram): el agente **no las descarga automáticamente** (lo prohíben sus condiciones y bloquean el acceso). Encuentra cuentas y publicaciones con búsquedas indexadas, deja los enlaces en `outreach_leads.json` y las fotos que Pablo consiga entran por `manual_inbox/`.

## 2. El problema que tienes que resolver

**Se colaban fotos de otros edificios.** Pablo lo considera inaceptable, con razón: una sola foto ajena en la reconstrucción 3D lo estropea todo.

- **Por qué falla el parecido.** Primero se decidía la identidad por parecido de imagen (CLIP / DINOv2). No sirve: el brutalismo se parece entre sí, y un bloque de hormigón de Kyiv se parece a otro de Belgrado.
- **Cómo se decide ahora.** Una foto solo entra si:
  1. encaja geométricamente (SIFT + MAGSAC, matriz fundamental, al menos 30 puntos coincidentes y al menos un 25 % del total) con una **raíz**:
     - la foto P18 de Wikidata;
     - o una foto que Pablo deja en `manual_inbox/`;
  2. o encaja con otra foto ya verificada a partir de esa raíz (crecimiento por vecinos).

  Lo que no conecta va a «dudosas» y nunca se selecciona.

  Código: `curador/verificacion.py` y `verificar_identidad()` en `curador/pipeline.py`.
- **Puntos débiles conocidos del método actual:**
  1. Hay una sola raíz (un P18). Las vistas traseras, o cualquier lado sin una foto intermedia que lo enlace, se pierden.
  2. SIFT falla:
     - entre una foto antigua en blanco y negro y una moderna;
     - entre una vista aérea y una de calle;
     - con mucha diferencia de luz o con árboles delante.
  3. Las fachadas repetitivas (ventanas y paneles iguales) pueden dar coincidencias falsas con otro edificio del mismo tipo. Esto está sin medir.
  4. Es lento en CPU si se comparan muchos pares.

**Lo que te pido:**
- un método de verificación que mantenga **cero fotos ajenas** y recupere más vistas verdaderas (traseras, aéreas, antiguas);
- que funcione **solo con CPU** en menos de unos 30 minutos para unas 700 candidatas (el proceso interno; lo que se entrega son 30-50 fotos);
- medido con datos (§6).

Ideas que puedes evaluar (ninguna está demostrada aquí):
- Emparejadores aprendidos que funcionan en CPU: LightGlue con DISK o SuperPoint, LoFTR, RoMa reducido.
- Más de una raíz: P18, la imagen de la categoría de Commons, fotos con coordenadas de cámara a menos de 300 m que miran hacia el edificio, fotos de manual_inbox.
- Preselección de pares por GPS y acimut, o por vecinos de embedding, para no comparar todo con todo.
- Consistencia entre varias vistas: exigir que una foto encaje con dos fotos verificadas, o triangular con varias.
- MegaLoc para agrupar fotos del mismo lugar (idea de `producto/docs/INVESTIGACION_CONVERSACION.md`).
- Para fotos antiguas: CLAHE, o igualar histogramas antes de buscar puntos.

**Regla de oro:** cualquier señal de parecido (CLIP, DINOv2, MegaLoc) puede servir para **ordenar o preseleccionar**, nunca para **aceptar**. Aceptar exige evidencia geométrica.

## 3. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Especificación del agente (la investigación de Pablo, completa, más la versión 2; el §0 dice qué está hecho de verdad) | `producto/docs/ESPECIFICACION_AGENTE.md` |
| Conversación de Pablo con otro asistente sobre «building_curator». Ideas: MegaLoc, foto histórica como referencia, alineación Sim(3) con GPS, exportación COLMAP. **El código de building_curator no existe en este repositorio.** | `producto/docs/INVESTIGACION_CONVERSACION.md` |
| Curador (el agente que se mantiene) | `producto/curador/` |
| ├ resolución del edificio: Wikidata (P18, P373, P576, P625…), Nominatim, calles alrededor | `curador/grounding.py` |
| ├ fuentes: Commons (categoría y geosearch, con posición de cámara), PastVu (con dirección), Flickr público, artículos, OpenAerialMap, SerpAPI (imágenes y búsqueda inversa), Europeana, manual_inbox | `curador/colectores.py` |
| ├ descarga, prefiltro (resolución, nitidez, pHash), CLIP (exterior, tipo, altura de toma), DINOv2 (deduplicado) | `curador/filtros.py` |
| ├ **verificación geométrica (tu tarea)** | `curador/verificacion.py` |
| ├ acimut de la cámara y selección por cobertura (16 sectores × 3 alturas: calle / oblicua elevada / cenital) | `curador/seleccion.py` |
| ├ búsquedas para rellenar los huecos de cobertura | `curador/planificador.py` |
| ├ documentación técnica y custodios (archivos, arquitectos, contactos sin inventar) | `curador/investigacion.py` y `producto/curador/documentos.py` |
| ├ exportación (images/, manifest.json, coverage_report.json, contact_sheet.jpg…) | `curador/exportar.py` |
| ├ flujo completo con puntos de control en `estado.json` | `curador/pipeline.py` |
| └ pruebas (7, todas pasan) | `curador/tests/test_curador.py` |
| Datos del crematorio de Kyiv: las 658 candidatas con URL, licencia, autor, posición de cámara, clasificación y rechazos (sin imágenes) | `curador/datos/crematorio_estado.json` |
| Registro de la ejecución del crematorio | `curador/datos/crematorio_registro.txt` |
| Método anterior (pertinencia por parecido con DINOv2): banco de pruebas, **no se mantiene** | `producto/experimentos/buscador_anterior/` |
| Pruebas a ciegas del método anterior (8 edificios), etiquetas a ojo y scripts de medición | `producto/experimentos/buscador_anterior/RESULTADOS.md`, `producto/experimentos/buscador_anterior/resultados/`, `producto/experimentos/buscador_anterior/analisis/` (`lab.json`, `eval*.py`, `LEEME.md`) |
| Dosieres con medidas y su fuente (crematorio, Salut) | `producto/dosier/` |
| Informe general del producto (segmentación de fachadas, resultados honestos, lecciones de sobreajuste) | `producto/docs/INFORME.md` |
| Láminas (`*_top40.jpg`, `*_por_verificar.jpg`) y catálogos (`ciegas_<edificio>_catalogo.json`) de las pruebas a ciegas | Google Drive de Pablo, carpeta privada «buscador_laminas». Las láminas no van al repositorio porque son fotos de terceros. |
| **No tocar** | `maqueta_salut/` (solo lectura) |

Cómo se ejecuta:

```
cd producto
SERPAPI_KEY=... CURADOR_BUSQUEDAS=25 HF_HUB_DISABLE_XET=1 \
  python3 -m curador "Kyiv Crematorium" "Kyiv" --salida /ruta/fuera/del/repo --epoca 1975-2026
python3 -m pytest -q curador/tests
```

- **Salida.** Se escribe fuera del repositorio. Si la carpeta ya tiene un `estado.json`, la ejecución se reanuda desde él.
- **Si cambias las reglas de filtrado,** la reanudación vuelve a filtrar desde la fase «recogido».
- **Caché HTTP** en `~/.cache/curador`: las respuestas en caché no gastan búsquedas.

## 4. Entorno

- **Máquina:** solo CPU (4 núcleos), sin GPU. VGGT y MASt3R no se pueden ejecutar; `seleccion.poses_3d` devuelve «no ejecutado: sin GPU».
- **Python instalado:** torch 2.15 (CPU), transformers 5.24, opencv 5.1, Pillow, imagehash, scikit-learn, pytest. También pdftotext y soffice.
- **Modelos:** CLIP `openai/clip-vit-base-patch32` y DINOv2-small, en la caché de Hugging Face.
- **Red:** proxy con lista de hosts permitidos. Están permitidos:
  - Wikimedia (commons, upload, thumb) y Wikidata (también query.wikidata);
  - Wikipedia en inglés, ruso y ucraniano;
  - Nominatim, PastVu, Flickr, OpenAerialMap y OpenAlex;
  - Prozorro y sus servidores de documentos;
  - SerpAPI, Brave y Hugging Face;
  - los registros de paquetes (pip y similares).

  Overpass se corta a través del proxy; por eso hay una alternativa con Nominatim reverse. Si necesitas un host nuevo (por ejemplo para descargar los pesos de LightGlue desde GitHub), pídeselo a Pablo: no se esquiva el proxy.
- **Si trabajas en otra máquina:** usa el entorno de Claude Code «pabloramonbenitez-producto-ia», que es el que tiene esa red.
- **SerpAPI:**
  - la clave solo como variable de entorno `SERPAPI_KEY`, nunca en archivos ni commits;
  - plan gratuito de 250 búsquedas al mes; presupuesto de 25 por edificio (`CURADOR_BUSQUEDAS`);
  - para trabajar en la verificación no necesitas gastar búsquedas: los datos del crematorio ya están recogidos.

## 5. Criterios obligatorios

1. **Cero fotos de otros edificios** en el conjunto final, comprobado mirando la lámina de contactos foto a foto. Ante la duda, la foto va a dudosas. Preferimos perder una foto buena antes que meter una ajena.
2. **Aceptar exige geometría.** El parecido solo ordena.
3. **Cifras reales, sin redondear a favor.** Nada se da por hecho sin comprobarlo con datos.
4. **Sin sobreajuste.** Los umbrales se fijan con unos edificios y se miden en otros, con la separación decidida antes de mirar. Ya pasó una vez: 6 de 6 en desarrollo y un 27 % a ciegas.
5. **El agente no pregunta al usuario.** Elige solo el idioma, las fuentes y la prioridad, según la especificación.
6. **Ninguna foto de terceros en el repositorio** (es público). Las imágenes van fuera del repositorio o al Drive privado de Pablo.
7. **Ninguna clave ni token** en archivos, commits ni registros.
8. **Redes sociales:**
   - no se descargan fotos automáticamente de Instagram, Facebook, Google Images ni vídeos; solo se descubren enlaces;
   - las fotos que consiga Pablo entran por `manual_inbox/`, con un `.json` al lado que indique fuente, autor y permiso;
   - nunca se envían correos ni se inventan direcciones.
9. **Cada foto lleva fuente, licencia y autor.**
10. **Época y escala.** Se respeta `--epoca`, y los edificios demolidos van por el régimen C. Para la escala vale la regla de las dos referencias: una medida solo es válida si la confirman dos referencias independientes.
11. **Git:**
    - commits pequeños en `ccr-3578fcb9-cjje54`;
    - antes de subir, `git pull --rebase`, porque la sesión Producto también sube a esta rama;
    - sin PR salvo que Pablo lo pida;
    - ninguna prueba se desactiva para que pase en verde;
    - no tocar `maqueta_salut/`.
12. **Responder a Pablo en español,** directo.

## 6. Cómo medir (lo que da por terminado el encargo)

1. **Conjunto de evaluación con etiquetas a ojo:**
   - `producto/experimentos/buscador_anterior/analisis/lab.json`: etiquetas 1 (del edificio) / 0 (ajena) de las 40 primeras candidatas de **4 edificios**: Torres Blancas, Narkomfin, Panorama y Copan. Los otros 4 (Nakagin, Habitat 67, Casa del Fascio, Jugoslavija) están sin etiquetar.
   - Los IDs de `lab.json` se cruzan con los **catálogos** (URL, título, fuente de cada candidata). Los catálogos están en el Drive de Pablo, carpeta privada «buscador_laminas», archivos `ciegas_<edificio>_catalogo.json` (de 0,4 a 0,9 MB). Bájalos con el conector de Google Drive, si tu sesión lo tiene, a una carpeta fuera del repositorio. Si no puedes, pídeselos a Pablo. Contienen URLs, no imágenes; las imágenes se descargan de esas URLs.
   - `producto/experimentos/buscador_anterior/resultados/resumen_*.json` tiene un resumen por edificio con algunas URLs, pero no el catálogo completo.
   - el crematorio de Kyiv, con las 658 candidatas de `curador/datos/crematorio_estado.json`. El crematorio todavía no está etiquetado a ojo: etiquétalo tú mirando las fotos y guarda las etiquetas, sin las imágenes.
2. **Reparto:** antes de ajustar nada, elige qué edificios sirven para ajustar y cuáles para medir. Apúntalo en un commit.
3. **Qué medir en cada edificio, comparando el método actual con el tuyo:**
   - fotos ajenas aceptadas (tiene que dar 0);
   - fotos verdaderas aceptadas sobre el total de verdaderas;
   - sectores y alturas de toma cubiertos;
   - dudosas;
   - tiempo en CPU.
4. **Entrega:**
   - el código en `curador/verificacion.py`, o en un módulo nuevo que se llame desde `pipeline.py`;
   - pruebas en `curador/tests/`;
   - una tabla de resultados en `producto/curador/RESULTADOS_VERIFICACION.md`.

## 7. Lo que la sesión Producto sigue haciendo en paralelo

Ejecuta el crematorio con el método actual, para tener la cifra de referencia. No edites `curador/pipeline.py` sin hacer pull antes. Si necesitas cambiar la interfaz de `verificar()`, mantén la firma `verificar(cands, raices) -> {id: (bool, evidencia)}` o adapta tú la llamada en `pipeline.py`.
