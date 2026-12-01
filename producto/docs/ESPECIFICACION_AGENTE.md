> [!IMPORTANT]
> **Versión 2 (01/12/2026).** Especificación original de Pablo + ampliaciones de la sesión «Producto» (secciones 0, 2.6–2.8, 11–15). Las ampliaciones vienen de lo aprendido con el Hotel Salut, el Crematorio de Kyiv y la prueba a ciegas con Torres Blancas, Narkomfin, Hotel Panorama y Copan.

## 0. Estado REAL de la implementación en este repositorio (01/12/2026)
El paquete `src/building_curator/` descrito en la sección 8 **no existe en este repositorio**; lo que hay es `producto/experimentos/buscador_anterior/` (y `producto/experimentos/triaje/`). Estado por fase, sin redondear:

| Fase | Estado | Dónde | Comentario |
|---|---|---|---|
| 1. Grounding (Wikidata, Nominatim, idiomas, año) | **Hecho** | `fuentes.py`, `agente.py` | Probado en 6 edificios. Sin SPARQL ni desambiguación por puntuación; sin P576 (demolidos) ni OpenHistoricalMap |
| 1. Huella OSM y calles por sector | Parcial | `volumen/comparar_planta.py` | Huella vía Nominatim. Overpass falla por el proxy del entorno. En el Salut la huella de OSM mide 72 m frente a 97 m reales; en el crematorio es un círculo a mano alzada → **hay que validar con ortofoto** |
| 2. Commons (categoría, alrededores, búsqueda) | **Hecho** | `fuentes.py` | Sin `heading` ni posición de cámara de los EXIF todavía |
| 2. Flickr | Parcial | `fuentes.flickr_etiquetas` | Canal público **sin clave** (la API con clave no se puede conseguir gratis): máx. 1024 px, sin licencia ni GPS. La API con clave queda como **opcional** |
| 2. Mapillary | **Fuera** | — | Pablo no puede conseguir el token gratis: fuente **opcional**, desactivada. Traseras y laterales se buscan con Commons (posición de cámara), búsqueda inversa y calles de OSM |
| 2. PastVu (archivo ex-URSS, fecha y dirección) | **Hecho** | `fuentes.pastvu` | Ha dado las mejores fotos históricas del Salut |
| 2. Artículos (enlaces de las Wikipedias → imágenes, también PDF) | **Hecho** | `fuentes.articulos` | Maquetas, obra y perspectivas que ninguna foto de calle da |
| 2. Europeana, OpenAerialMap, ortofotos WMS | **No** | — | |
| 2. Brave/SerpAPI | **No** | — | Ningún buscador responde sin clave desde el servidor (DuckDuckGo captcha, Mojeek 403…) |
| 3.1 Pre-filtro (resolución, nitidez, pHash) | Parcial | `agente.py` | Duplicados por similitud CLIP, no pHash |
| 3.2 Clasificación de vista y tipo | Parcial | `producto/experimentos/triaje/`, `agente.py` | CLIP sin entrenar + sonda lineal; tipos frontal/lateral/aérea/maqueta/plano/obra/archivo. Sin VLM |
| 3.3 Deduplicación por punto de vista (VPR) | **No** | — | Se usa CLIP, que la especificación desaconseja con razón |
| 3.4 Poses 3D (VGGT/MASt3R + GLOMAP) | **No** | — | El entorno es **solo CPU**: hace falta GPU externa (sección 15) |
| 4. Bucle de huecos | Parcial | `agente.py`, `zonas.py` | Premia tipos y zonas que faltan; sin calles de OSM ni consultas dirigidas |
| 5. Outreach | Parcial | `producto/dosier/` | Se identifican custodios (p. ej. proyecto de restauración del crematorio), sin borradores |
| Documentación técnica (sección 11) | **Hecho (Ucrania)** | `documentos.py` | Wikipedia multilingüe + Prozorro → medidas con fuente |

Resultado de la prueba a ciegas del buscador de fotos: fotos ajenas en las 40 primeras ≈ 11 (Torres Blancas), 6 (Narkomfin), 7 (Hotel Panorama), 14 (Copan); 0 en Salut y crematorio porque los umbrales se ajustaron con esos dos.

---

# Especificación Técnica: Agente de Curación Multi-Vista 3D para Edificios Históricos

> [!NOTE]
> **Objetivo del sistema:** Dado el par `(nombre_edificio, ciudad)`, construir de forma autónoma un dataset limpio de **30–50 fotografías bien espaciadas** que cubran **360° en acimut** (todas las fachadas y esquinas) y **múltiples bandas de elevación** (nivel calle, vistas elevadas/oblicuas y cubierta), eliminando el sesgo de "foto postal" y garantizando compatibilidad con algoritmos de reconstrucción volumétrica 3D.

---

## 1. Diagnóstico del Problema: Por qué fallan los scrapers convencionales

Cuando un agente busca fotos con una query genérica (`"Catedral de Burgos"`), falla en tres frentes críticos para la reconstrucción 3D (*in-the-wild reconstruction*):

1. **Sesgo de vista canónica (*postcard bias*):** El 80–90 % de los resultados en buscadores generales corresponden a los mismos 1–2 puntos de vista turísticos (plaza principal o mirador icónico).
2. **Falsos positivos de diversidad en espacio de píxeles:** Dos fotos tomadas desde exactamente el mismo metro cuadrado a distinta hora, con distinto zoom, filtros o personas delante son **visualmente distintas en píxeles/CLIP**, pero tienen **paralaje casi nulo** ($\Delta \theta \approx 0^\circ$). No aportan geometría nueva de volumen.
3. **Ausencia de lados traseros y cubiertas:** Los callejones traseros, patios exteriores y tejados rara vez aparecen en búsquedas por palabra clave a menos que el agente use **información geoespacial** (huella del edificio, calles colindantes, orientación de cámara) para ir a buscarlos explícitamente.

### Solución arquitectónica
Pasar de un **scraper basado en texto** a un **agente de planificación por cobertura 3D en bucle cerrado (*Closed-Loop Coverage Agent*)**:
- Primero **geolocaliza el edificio y su polígono** (sin descargar fotos).
- Construye una **rejilla objetivo de cobertura** (acimut $\times$ elevación).
- Consulta **fuentes con metadatos espaciales/direccionales** + búsquedas web dirigidas por calles traseras y palabras clave de elevación.
- Filtra redundancias no por píxeles, sino mediante **reconocimiento de lugar (VPR)** y **estimación de pose 3D relativa (VGGT / MASt3R-SfM / GLOMAP)**.
- Detecta qué sectores siguen vacíos y lanza rondas específicas de relleno (*Next-Best-Search*).

---

## 2. Arquitectura del Sistema

```mermaid
flowchart TD
    A["Input: nombre_edificio, ciudad"] --> B["Fase 1: Grounding (Wikidata P576/P373 + Nominatim + OSM / OpenHistoricalMap)"]
    B --> R{"Detector de Régimen"}
    R -- "Régimen A: En pie + Mapas" --> D_A["Wikimedia + Flickr CC + Mapillary + Ortofoto/OAM + Web"]
    R -- "Régimen B: En pie SIN Street-Level" --> D_B["Wikimedia + Flickr CC + OAM/Satélite + Web (queries por hitos vecinos)"]
    R -- "Régimen C: Edificio DEMOLIDO (P576)" --> D_C["SOLO Archivo: Wikimedia Histórica + Europeana + Flickr Commons + Web Archivo (SIN Mapillary/Ortofoto actual)"]
    D_A & D_B & D_C --> E["Fase 3.1: Pre-filtro Técnico (resolución, blur, pHash)"]
    E --> F["Fase 3.2: Clasificador VLM (Modo Actual vs Modo Archivo B/N + separación planos/maquetas)"]
    F --> G["Fase 3.3: Deduplicación de Punto de Vista (DINOv2 / MegaLoc)"]
    G --> H["Fase 3.4: Verificación Geométrica y Pose 3D sin depender de GPS (VGGT / MASt3R-SfM + GLOMAP)"]
    H --> I{"¿Cobertura >= umbral o agotamiento?"}
    I -- "No (faltan sectores/cubierta)" --> J["Planificador de Huecos: calles OSM/OHM o hitos visuales vecinos"]
    J --> R
    I -- "Sí (o max iteraciones)" --> K["Selección Final: Coverage-Constrained Farthest Point Sampling"]
    K --> L["Exportación: images/ + auxiliary_references/ + manifest.json + transforms.json + COLMAP"]
    L --> M{"¿Cobertura incompleta o edificio demolido?"}
    M -- "Sí" --> N["Fase 5: Agente de Investigación Archivística (Wikidata P485/P84 + OpenAlex + Europeana)"]
    N --> O["Generar outreach_report.md + borradores de email verificados (Human-in-the-Loop)"]
```

---

## 3. Análisis de Fuentes de Datos, APIs y Licencias

Dado que vas a **entrenar un algoritmo** con estas fotos, la procedencia y la licencia importan tanto como la calidad visual. Además, el ecosistema de APIs de búsqueda cambió recientemente: **Bing Search APIs se retiró el 11 de agosto de 2025** y **Google Custom Search JSON API se retira el 1 de enero de 2027** (cerrada a nuevos clientes).

### Matriz de fuentes recomendadas

| Fuente | Qué aporta | Ventaja clave para 360° / volumen | Licencia / Restricciones ML | Coste |
| :--- | :--- | :--- | :--- | :--- |
| **Wikidata + Wikimedia Commons** | Fotos históricas/arquitectónicas + categorías (`P373`) + geosearch | Muchas fotos incluyen `{{Location}}` (cámara), `{{Object location}}` y `heading` (0–360°); subcategorías `"Aerial views of..."` | CC0 / CC-BY / CC-BY-SA (permisiva para entrenar modelos) | Gratis |
| **OSM Overpass API + Nominatim** | Polígono exacto del edificio, altura (`height` / `building:levels`), nombres de calles alrededor | Define el centroide, orientación de fachadas y nombres de calles traseras para búsquedas | ODbL (metadatos/geometría) | Gratis |
| **OpenHistoricalMap (OHM Overpass)** | Huellas de edificios históricos y trazado urbano por fecha (`start_date` / `end_date`) | Permite recuperar el polígono y calles de **edificios ya demolidos** | ODbL / CC0 | Gratis |
| **Europeana Search API** | Millones de fotografías históricas digitalizadas de archivos y museos europeos (`qf=type:IMAGE`) | Fuente crítica para edificios desaparecidos, vistas de principios del s. XX y postales de archivo | Dominio público / CC / derechos según ficha | Gratis (API key) |
| **Mapillary Graph API v4** | Fotos a nivel de calle alrededor de todo el perímetro | `computed_geometry` + `computed_compass_angle` tras SfM; cubre fachadas traseras que ningún turista fotografía *(desactivar en demolidos)* | CC-BY-SA (permisiva con atribución) | Gratis (token) |
| **Flickr API (`flickr.photos.search`)** | Gran volumen de fotos de edificios históricos (y **Flickr Commons** institucional `license=7,9,10`) | Permite filtrar por `lat`, `lon`, `radius`, `has_geo` y licencias CC (`license=1,2,4,5,6,7,9,10` y CC 4.0) | Filtrable a Creative Commons / Dominio Público | Gratis (uso no comercial, ~3600 req/h; 1 req/s) |
| **OpenAerialMap (STAC API)** | Imágenes aéreas de dron/satélite abiertas | Útil para vistas de cubierta cuando hay cobertura | CC-BY (abierta) | Gratis |
| **Ortofotos públicas nacionales** (ej. IGN PNOA en España) | Vista cenital de cubierta y contexto urbano de alta resolución | Garantiza geometría exacta de tejados/patios interiores desde arriba | CC-BY / abierta según país | Gratis |
| **Brave Images API / SerpAPI** (Google Images, DuckDuckGo Images) | Relleno de huecos difíciles: fotos de dron, terrazas, vistas oblicuas y calles específicas | Acceso a internet abierto cuando faltan ángulos elevados o fachadas concretas | **Atención:** Imágenes web mixtas (copyright variado). Útil para evaluación o curación; revisar derechos si se redistribuye | De pago por uso / freemium |
| **Google Street View Static API / Aerial View API / 3D Tiles** *(Opcional con cautela)* | Cobertura street-level (`location` + auto-`heading` + `pitch` + `fov`) o vídeos tipo dron | Técnicamente resuelve cualquier fachada accesible por coche | **Prohibido por ToS** almacenar masivamente o entrenar modelos ML con sus imágenes sin acuerdo explícito | Pago por uso |

> [!NOTE]
> **v2:** Flickr (API con clave) y Mapillary pasan a **opcionales**: sus claves no se pueden conseguir gratis. Ver sección 0 y 15.

> [!WARNING]
> **Recomendación sobre licencias:** Para un pipeline cuyo fin es **entrenar un modelo propio**, prioriza **Wikimedia Commons + Flickr (CC) + Mapillary + OpenAerialMap/Ortofotos públicas** como núcleo de entrenamiento, y reserva **Brave/SerpAPI** como fuente secundaria de relleno (guardando siempre `source_url` y `license` en el manifiesto). No uses Google Street View para entrenar modelos.

---

## 4. Diseño Detallado por Fases

### Fase 1: Grounding Geoespacial y Rejilla de Cobertura Objetivo

Antes de buscar una sola imagen, el agente construye un **modelo geométrico 2.5D del objetivo**:

1. **Resolución y desambiguación de entidad:**
   - Consulta **Wikidata SPARQL** (`https://query.wikidata.org/sparql`) buscando el edificio por nombre + ciudad (`wdt:P31/wdt:P279* wd:Q41176` o edificios patrimoniales) para obtener su `Q-ID`, coordenadas `P625`, fecha de demolición `P576`, arquitecto `P84`, archivos `P485`, categoría de Wikimedia Commons (`P373`), imagen principal (`P18`) y nombres alternativos/idiomas.
   - Si no está en Wikidata, resuelve con **Nominatim** (`building_name, city`).
   - **Puerta de desambiguación (nombres repetidos, ej. *"Iglesia de San Juan"*):** puntúa candidatos por contención dentro del polígono administrativo de `ciudad`, presencia de etiquetas patrimoniales (`heritage`, `historic`) y relevancia en Wikidata/OSM. Si hay empate cercano (`score_gap < 0.15`), guarda los candidatos en `ambiguity_candidates` y exige confirmación o elige el de mayor rango patrimonial dejando advertencia en `manifest.json`.
2. **Huella y entorno en OpenStreetMap (Overpass API):**
   - Descarga el polígono del edificio (`way`/`relation` con `building=*` o `historic=*`), extrae `height` o `building:levels` ($\approx 3\text{ m/planta}$), calcula el **centroide** $\mathbf{p}_0 = (\text{lat}_0, \text{lon}_0)$ y el radio máximo $R_{\text{obj}}$.
   - Extrae todas las vías peatonales, plazas y calles (`highway=*`) en un radio $R_{\text{obj}} + 120\text{ m}$ alrededor de $\mathbf{p}_0$, etiquetando **en qué sector acimutal cae cada calle** (ej. `"Calle de la Paloma" -> sector 180°–225° Sur/Trasera`).
3. **Definición de la Rejilla Objetivo (360° $\times$ Elevación):**
   Para alcanzar **30–50 fotos** con buena cobertura y suficiente solapamiento para algoritmos 3D:
   - **16 sectores acimutales** ($\Delta \alpha = 22.5^\circ$ cada uno: 0°, 22.5°, ..., 337.5°), cubriendo las 4 fachadas, las 4 esquinas y ángulos intermedios.
   - **3 bandas de elevación:**
     - **Banda 0 — Nivel calle / peatonal ($0^\circ \text{ a } 20^\circ$):** objetivo **24–32 fotos** (1–2 por sector acimutal, garantizando solapamiento continuo de $360^\circ$).
     - **Banda 1 — Elevada / Oblicua ($20^\circ \text{ a } 55^\circ$):** objetivo **8–12 fotos** (1 cada $30^\circ\text{–}45^\circ$, mostrando aleros, torres, cúpulas y relación fachada-cubierta).
     - **Banda 2 — Cubierta / Cenital ($55^\circ \text{ a } 90^\circ$):** objetivo **4–6 fotos** (vistas aéreas/dron/ortofoto que cierren la parte superior del volumen).

---

### Fase 2: Recolección Multi-Fuente Dirigida

Cada fuente se consulta con lógica específica para evitar el efecto postal:

1. **Wikimedia Commons:**
   - `action=query&list=categorymembers&cmtitle=Category:<P373>&cmnamespace=6&cmlimit=100` (y recursión de 1–2 niveles en subcategorías cuyo nombre contenga palabras clave como `exterior`, `facade`, `aerial`, `view`, `north`, `south`, `east`, `west`, `roof`, o equivalentes en el idioma local).
   - `action=query&generator=geosearch&ggscoord=<lat>|<lon>&ggsradius=250&ggsnamespace=6&prop=imageinfo&iiprop=url|size|extmetadata`.
   - Extraer de `extmetadata` las coordenadas de cámara (`GPSLatitude`/`GPSLongitude` o `Location`) y el rumbo (`heading` / `GPSImgDirection`). Si existen, calcular el **acimut real** desde el edificio hacia la cámara:
     $$\alpha_i = \text{bearing}(\mathbf{p}_0 \to \mathbf{p}_{\text{cam}, i})$$
     Esto permite pre-clasificar el sector antes incluso de descargar la imagen a máxima resolución.

2. **Flickr (Muestreo Estratificado por Sector):**
   - Llamar a `flickr.photos.search` con `lat`, `lon`, `radius=0.25`, `has_geo=1`, `license=<ids_CC>`, `extras=geo,url_l,url_o,o_dims,tags,license`.
   - **Regla anti-postal:** En vez de quedarte con las primeras 100 fotos por relevancia, agrupa las respuestas por sector acimutal de $22.5^\circ$ (calculado con la posición GPS de la foto respecto a $\mathbf{p}_0$) y selecciona como máximo **8 candidatas por sector**, priorizando diversidad de distancia y etiquetas (por ejemplo `aerial`, `drone`, `rooftop`, `back`, o nombres de calles secundarias).

3. **Mapillary Graph API v4 (Cobertura Perimetral Completa):**
   - Consultar los *Vector Tiles* (`https://tiles.mapillary.com`) para el *bounding box* de $\mathbf{p}_0 \pm 150\text{ m}$ (evitando el límite de `0.01°` de `/images`).
   - Filtrar puntos cuya distancia al polígono del edificio esté entre **12 m y 100 m** y cuyo `computed_compass_angle` $\psi_i$ apunte hacia el centroide $\mathbf{p}_0$:
     $$|\text{angle\_diff}(\psi_i,\; \text{bearing}(\mathbf{p}_{\text{cam}, i} \to \mathbf{p}_0))| \le 45^\circ$$
   - **Panoramas equirectangulares (`is_pano=true`):** nunca pasar una imagen 2:1 equirectangular directamente al pipeline 3D (rompe el modelo pinhole). En su lugar, aplicar una **proyección gnomónica (equirectangular $\to$ perspectiva)** apuntando al centroide $\mathbf{p}_0$ con $\text{yaw} = \text{bearing}(\mathbf{p}_{\text{cam}, i} \to \mathbf{p}_0)$, $\text{pitch} \in [+10^\circ, +20^\circ]$ (ajustado según altura estimada del edificio y distancia) y $\text{FOV} = 80^\circ$.

4. **Cubiertas, Vistas Elevadas y Vídeos CC:**
   - Consultar **OpenAerialMap** (`STAC API` sobre el *bbox* del edificio) y, si aplica por país, servicios públicos de ortofoto WMS/WMTS (ej. PNOA en España) para generar 1–4 recortes cenitales/contexto alrededor del polígono.
   - Si faltan vistas en Banda 1 (elevadas/esquinas), revisar si la categoría `P373` de **Wikimedia Commons** contiene vídeos libres (`.webm`/`.mp4` de vuelos de dron o recorridos exteriores) y extraer *keyframes* espaciados por cambio angular/VPR.
   - Lanzar búsquedas en **Brave Images / SerpAPI** exclusivamente orientadas a vistas elevadas:
     - `"{nombre}" "{ciudad}" (aerial OR drone OR "vista aerea" OR rooftop OR cubierta)`
     - `"{nombre}" "{ciudad}" ("desde la torre" OR mirador OR terraza OR panoramic)`

---

### Fase 3: Pipeline de Filtrado y Deduplicación en 4 Etapas

Aquí es donde se resuelve de raíz el problema de *"fotos muy similares que no aportan volumen"*:

#### Etapa 3.1 — Pre-filtro Técnico y Hash Perceptual (CPU, ~ms/imagen)
- Descartar imágenes con lado largo $< 1024\text{ px}$ (o $< 800\text{ px}$ si es única en un sector crítico).
- Descartar desenfoque severo mediante varianza del Laplaciano.
- Calcular `pHash` / `dHash` (librería `imagehash`): eliminar duplicados exactos, re-subidas con distinto recorte/compresión o *reposts* de redes sociales.

#### Etapa 3.2 — Filtro Semántico y Etiquetado de Vista (VLM / SigLIP)
Usando un VLM ligero en local (**Qwen2.5-VL-7B**) o vía API económica (ej. **Gemini Flash**), evaluar cada imagen con salida JSON estructurada:
- `is_target_building`: ¿Muestra el edificio objetivo? (rechazar otros edificios de la plaza).
- `is_exterior`: `true` / `false` (rechazar interiores, retablos, museos).
- `shot_scale`: `full_building` | `partial_facade` | `architectural_detail` (rechazar detalles puros como picaportes, gárgolas aisladas o placas).
- `elevation_band`: `street` | `elevated_oblique` | `top_down`.
- `media_type`: `modern_photo` | `archival_photo` | `drawing_or_engraving` | `blueprint_or_plan` | `physical_scale_model` | `render_3d`.
  - **En Régimen Actual (edificio en pie):** conservar `modern_photo`; descartar grabados, planos y fotos históricas si la geometría cambió tras reformas.
  - **En Régimen Demolido (edificio desaparecido):** **conservar tanto `archival_photo` (B/N o sepia) como fotos previas a la demolición**; separar `drawing_or_engraving`, `blueprint_or_plan` y `physical_scale_model` a una carpeta auxiliar opcional (`auxiliary_references/`) en lugar de mezclarlos con fotografías reales en la reconstrucción SfM.
- `occlusion_score` (0–1): penalizar andamios masivos, árboles tapando >40 % de la fachada o multitudes delante.
- `quality_score` (0–1): nitidez, exposición e iluminación utilizable (penalizar fotos nocturnas extremas con fachadas negras).

#### Etapa 3.3 — Deduplicación por Punto de Vista con VPR (DINOv2 / MegaLoc)
**Por qué NO usar CLIP aquí:** CLIP agrupa por *semántica* (dos lados opuestos de una catedral gótica tienen embedding parecido, mientras que la misma fachada de día y de noche se separan).
En su lugar, extraer embeddings de **Visual Place Recognition (VPR)** como **MegaLoc** o **DINOv2 (SALAD)**:
- Estos modelos son sensibles a la **composición espacial relativa y geometría de cámara**, e invariantes a cambios moderados de luz/estación.
- Aplicar clustering aglomerativo o *Non-Maximum Suppression* por similitud coseno ($\cos > 0.88$): de cada micro-grupo de "turistas parados en el mismo sitio", conservar solo las **top-2** de mayor `quality_score` y menor `occlusion_score` antes de pasar a la fase 3D (reduciendo el pool de ~300–500 candidatas a ~90–140).

#### Etapa 3.4 — Verificación Geométrica y Selección en Espacio de Poses 3D (El Núcleo)
Ejecutar **VGGT** (`facebook/VGGT` / *RobustVGGT*) o **MASt3R-SfM** (`naver/mast3r`) + optimización global (**GLOMAP**) sobre el pool filtrado (~90–140 imágenes):

- **Regla de cómputo y VRAM (16–24 GB):**
  - Ejecutar la inferencia geométrica sobre copias redimensionadas a resolución de trabajo (~`512–518 px` en el lado largo) manteniendo intactos los originales de alta resolución para la exportación final.
  - Con **MASt3R-SfM**, construir un **grafo disperso de pares** usando los top-$k$ vecinos más cercanos de MegaLoc/DINOv2 ($k = 12\text{–}15$, complejidad $O(N \cdot k)$ en vez de $O(N^2)$) para evitar cuellos de botella de memoria.
  - Con **VGGT**, si $N > 64$, procesar en lotes solapados con anclas compartidas o usar su salida como inicialización/verificación antes de **GLOMAP**.
- **Intrínsecos individuales por imagen:** Como las fotos de internet combinan desde grandes angulares (14 mm) hasta teleobjetivos (200 mm) y recortes, configurar **una cámara independiente por imagen** (`SIMPLE_RADIAL` / `PINHOLE` por foto, nunca compartir intrínsecos globales) y descartar extremos con $\text{FOV}_{\text{est}} < 18^\circ$ (teleobjetivo plano sin paralaje útil) o $> 120^\circ$.

1. **Verificación de pertenencia al mismo objeto 3D:**
   - Cualquier imagen que no forme parte de la componente conexa principal del grafo de emparejamiento (ej. un edificio distinto de la misma ciudad) queda **automáticamente descartada**.
2. **Alineación al mundo real:**
   - Anclar la reconstrucción 3D al norte geográfico y escala aproximada usando las fotos que sí tienen GPS/heading de Wikimedia, Flickr o Mapillary (mediante transformación de similitud $\text{Sim}(3)$ / RANSAC sobre las posiciones conocidas).
3. **Medición real de redundancia entre cámaras:**
   - Para cada cámara registrada $i$, obtenemos su centro $\mathbf{c}_i \in \mathbb{R}^3$ y su vector de dirección de vista $\mathbf{v}_i \in \mathbb{S}^2$ apuntando al centro del edificio $\mathbf{o}$.
   - La distancia de punto de vista entre dos fotos $i, j$ es:
     $$d_{\text{view}}(i, j) = \arccos(\text{clip}(\mathbf{v}_i \cdot \mathbf{v}_j, -1, 1)) + \lambda \cdot \frac{\|\mathbf{c}_i - \mathbf{c}_j\|_2}{R_{\text{obj}}}$$
   - **Regla anti-duplicado geométrico:** Si dos imágenes tienen ángulo relativo $\Delta \theta_{ij} < 7^\circ$ y traslación normalizada $< 0.08$, son **geométricamente redundantes** independientemente de su color o iluminación: se elimina la de menor calidad/resolución.
4. **Selección Final (*Coverage-Constrained Farthest Point Sampling*):**
   - Seleccionar $N \in [30, 50]$ imágenes mediante el siguiente algoritmo voraz ponderado:

```python
def select_diverse_views(
    candidates: list[RegisteredView],
    target_min: int = 30,
    target_max: int = 50,
    min_angle_deg: float = 7.0,
) -> list[RegisteredView]:
    # 1. Inicializar con la vista de mayor calidad en el sector frontal/ancla
    selected = [max(candidates, key=lambda v: v.quality_score - 0.5 * v.occlusion_score)]
    remaining = [c for c in candidates if c.id != selected[0].id]

    while len(selected) < target_max and remaining:
        best_candidate = None
        best_score = -1e9

        for c in remaining:
            min_view_dist = min(view_distance_deg(c, s) for s in selected)
            if min_view_dist < min_angle_deg:
                continue  # descarta redundantes en el mismo ángulo

            # Ganancia por cubrir un bin (acimut x banda_elevacion) todavía vacío
            bin_gain = 1.5 if is_bin_underrepresented(c.bin_id, selected) else 0.2
            # Bono de conectividad SfM: comparte >= 30 puntos 3D con >= 2 ya elegidas
            covis_bonus = 0.6 if covisible_neighbors_count(c, selected, min_pts=30) >= 2 else -0.4
            quality_term = 0.8 * c.quality_score - 0.6 * c.occlusion_score

            score = bin_gain + 0.04 * min(min_view_dist, 45.0) + covis_bonus + quality_term
            if score > best_score:
                best_score = score
                best_candidate = c

        if best_candidate is None:
            break
        selected.append(best_candidate)
        remaining.remove(best_candidate)

    return selected
```

---

### Fase 4: Bucle Cerrado "Next-Best-Search" (Planificador Agéntico)

Si tras la Fase 3.4 el mapa de cobertura detecta huecos (por ejemplo: falta el sector `225°–270°` y faltan vistas en `Banda 1: Elevada`):

1. El agente consulta el grafo de OSM obtenido en la Fase 1 y busca los **nombres de las calles o plazas ubicadas exactamente en el acimut `225°–270°`** respecto al edificio.
2. Genera queries quirúrgicas en **Brave Images / SerpAPI** y **Wikimedia/Flickr**:
   - `"{nombre_edificio}" "{nombre_calle_trasera}"`
   - `"{nombre_edificio}" "{ciudad}" (fachada trasera OR lateral OR posterior)`
   - En Mapillary, amplía el radio de búsqueda solo en ese cono angular ($225^\circ\text{–}270^\circ$) de 100 m a 200 m.
3. Re-inyecta las nuevas candidatas en el pipeline (Etapas 3.1–3.4).
4. **Criterio de parada:** Cobertura $\ge 85\%$ de los bins objetivo y $N \in [30, 50]$, o máximo **3 iteraciones** de búsqueda.

---

### Fase 4.5: Casos Límite Críticos — Zonas sin Mapas y Edificios Demolidos

El diseño **no debe depender de Google Maps ni de que el edificio siga en pie hoy**. Para lograrlo, el agente implementa dos mecanismos de degradación elegante y conmutación de régimen:

#### Caso 1: Zona sin cobertura de Google Maps / Street View / Mapillary
Ocurre en recintos privados, zonas rurales, países sin cobertura o áreas arqueológicas donde ni Mapillary ni las calles de OSM tienen fotos a pie de calle:

1. **Independencia total de GPS para reconstrucción 3D:**
   - **VGGT** y **MASt3R-SfM** calculan las poses relativas $(R_i, t_i)$ y el mapa de puntos 3D **únicamente a partir de píxeles**, sin requerir coordenadas EXIF ni brújula. El GPS pasa de ser *obligatorio* a ser una simple ayuda opcional de orientación al Norte.
   - Si no hay ninguna foto geolocalizada para alinear el eje $Z$/Norte, el sistema usa la **estimación de gravedad** de la escena (planos verticales/horizontales dominantes o dirección de cámara vertical en VGGT) para orientar el modelo respecto al suelo y calcula la cobertura angular en **acimut relativo** $[0^\circ, 360^\circ)$ respecto a la foto ancla principal.
2. **Búsqueda guiada por contexto visual (*Landmark-Relative Search*):**
   - Cuando no hay Mapillary ni nombres de calles alrededor, el VLM inspecciona las primeras imágenes válidas y extrae **pistas visuales del entorno** (ej. *"torre colindante a la derecha"*, *"muralla"*, *"río detrás"*, *"plaza con pórticos"*).
   - El Planificador usa esas pistas para generar queries relativas en Wikimedia, Flickr y Brave/SerpAPI: por ejemplo `"{nombre_edificio}" "desde el río"`, `"{nombre_edificio}" "muralla"`, `"{nombre_edificio}" "parte trasera"` o búsquedas por barrios/miradores cercanos.

#### Caso 2: Edificio histórico ya demolido o destruido
Es un caso especialmente delicado: si usas la misma lógica que para un edificio actual, **contaminarás el dataset** descargando fotos del edificio moderno o solar vacío que ocupa hoy esas coordenadas.

1. **Detección automática del régimen (`building_status = "demolished"`):**
   - En la Fase 1, consultar en Wikidata la propiedad **`P576`** (*dissolved, abolished or demolished date*) o instancias de *destroyed building / former structure*, así como etiquetas OSM `demolished:building=*`, `razed:building=*` o `historic=ruins`. Si existen (o si el VLM detecta en los resúmenes web que el edificio fue demolido), el agente conmuta al **Régimen C (Archivo Histórico)**.
2. **Reglas de bloqueo de fuentes modernas (Seguridad anti-contaminación):**
   - **Desactivar obligatoriamente** Mapillary, Google Street View, ortofotos modernas y `geosearch` ciego sin filtro textual/temporal, ya que solo devolverán el edificio actual construido encima.
   - Sustituir OSM por **OpenHistoricalMap (OHM)** (`https://overpass-api.openhistoricalmap.org/api/interpreter`) consultando el polígono vigente entre `start_date` y `end_date` (año de demolición `- 1`). Si no está mapeado en OHM, usar el centroide `P625` de Wikidata con una esfera genérica de cobertura.
3. **Fuentes específicas de archivo:**
   - **Wikimedia Commons:** consultar `P373` y subcategorías históricas (`"Historical photographs of..."`, `"Demolished buildings in..."`, `"Postcards of..."`).
   - **Europeana Search API:** `GET https://api.europeana.eu/record/v2/search.json?wskey=...&query="{nombre}" "{ciudad}"&qf=type:IMAGE&qf=THUMBNAIL:true` (y archivos equivalentes según región, p. ej. Library of Congress / DPLA / BNE / Gallica).
   - **Flickr Commons:** `flickr.photos.search` filtrando por `license=7,9,10` (sin restricciones conocidas / dominio público) y texto `"{nombre}" "{ciudad}"`.
   - **Brave / SerpAPI con vocabulario de archivo:** queries en idioma local e inglés combinando el nombre con `"antigua"`, `"desaparecido"`, `"demolido"`, `"demolished"`, `"vintage photo"`, `"postcard"`, `"postal antigua"`, `"derribo"`, `"1900"`, `"1920"`, `"archivo"`.
4. **Adaptación del pipeline de visión y geometría para fotos de archivo:**
   - **Permitir B/N y sepia:** el VLM activa el *Modo Archivo* para aceptar fotografías antiguas reales y descartar grabados, dibujos o planos (que pueden guardarse aparte en `auxiliary_references/`).
   - **Verificación estricta de identidad histórica:** comparar cada candidata mediante VLM + **MASt3R** frente a las imágenes de referencia confirmadas (`P18` de Wikidata o archivo verificado) para rechazar homónimos o edificios posteriores en la misma calle.
   - **Normalización previa al emparejamiento:** las fotos históricas escaneadas sufren grano, viñeteado y bajo contraste; aplicar normalización local (CLAHE) en copias temporales para **MASt3R / VGGT** (sin alterar los escaneos originales guardados en `images/`).
   - **Objetivo adaptativo (*Graceful Target*):** para un edificio demolido hace un siglo pueden existir en internet solo **10–25 fotografías reales únicas**. En lugar de rellenar hasta 30 con duplicados o dibujos, el agente exporta todas las vistas únicas verificadas y marca en `coverage_report.json` el estado `completeness_status: "partial_archival"` junto con los sectores acimutales sin registro histórico.

---

### Fase 5: Agente de Investigación Archivística y *Outreach* (*Human-in-the-Loop*)

Cuando el agente agota las fuentes públicas abiertas y detecta que el dataset sigue incompleto (`completeness_status != "complete"`, o faltan fachadas clave/cubiertas en edificios demolidos o zonas restringidas), **escala de scraper a investigador documental**: localiza qué fundaciones, archivos o académicos custodian material no digitalizado y prepara un **informe accionable con borradores de correo listos para enviar por un humano**.

#### 5.1 Disparadores de activación
- `selected_count < 30` tras el máximo de iteraciones del bucle de búsqueda.
- `elevation_bands.top_down == 0` o más de `25%` de sectores acimutales consecutivos vacíos (por ejemplo, toda la fachada trasera ausente).
- El edificio está en `building_status == "demolished"` y faltan alzados o vistas previas a la demolición.

#### 5.2 Cómo descubre el agente quién puede tener los archivos (4 señales)
1. **Procedencia de las fotos ya encontradas (*Attribution Mining*):**
   - Leer los campos `dataProvider` / `provider` de **Europeana**, `institution` / `credit` / `source` de **Wikimedia Commons** y propietarios de **Flickr Commons**. Si una fundación o archivo municipal subió 3 fotos sueltas, es muy probable que conserve el álbum o fondo fotográfico completo sin digitalizar en alta resolución.
2. **Grafo de conocimiento patrimonial (Wikidata `P84` + `P485`):**
   - Consultar en Wikidata quién fue el **arquitecto (`P84`)** y dónde se conservan los **archivos (`P485`, *archives at*)** tanto del propio edificio como del arquitecto (frecuentemente legados en fundaciones, colegios de arquitectos, museos o archivos históricos provinciales).
   - Extraer registros patrimoniales (ej. código BIC, Patrimonio Nacional, archivos municipales o catálogos de archivos como PARES / ArchiveGrid).
3. **Literatura académica y especialistas (OpenAlex API):**
   - Consultar `GET https://api.openalex.org/works?search="{nombre_edificio}" "{ciudad}"` para localizar artículos, tesis doctorales o monografías históricas sobre ese edificio.
   - Extraer los autores principales (`authorships`), sus afiliaciones universitarias (departamentos de Historia del Arte o Arquitectura) y `ids.wikidata`, cruzando de nuevo con `P485` si existe legado documental.
4. **Búsqueda web de fondos y contactos institucionales (con verificación estricta):**
   - Lanzar queries en Brave/SerpAPI: `"{nombre_edificio}" "{ciudad}" ("archivo" OR "fondo fotográfico" OR "legado" OR "fundación" OR "planos" OR "reprografía")`.
   - Rastrear únicamente la **página oficial de contacto / archivo / reprografía** de cada institución candidata para extraer correos institucionales publicados explícitamente (ej. `archivo@...`, `documentacion@...`, formularios web o teléfonos).
   - **Regla anti-alucinación:** El agente **nunca** adivina ni fabrica direcciones de correo por patrón (`nombre.apellido@...`). Si no encuentra un email publicado explícitamente en la web oficial, entrega la URL del formulario de contacto o de la página institucional y marca `email_verified: false`.

#### 5.3 Salidas generadas: `outreach_report.md` y `outreach_leads.json`
El agente **nunca envía correos automáticamente** (evita spam, bloqueos y errores de contexto), sino que genera un paquete de investigación humana compuesto por:

1. **Diagnóstico visual de huecos:** Resumen de lo ya reconstruido frente a lo que falta (ej. *"Cobertura actual: 16 fotos válidas de fachadas Norte y Este; faltan vistas de la fachada Sur (patio trasero) y cubierta previa al incendio de 1936"*), acompañado de una hoja de contactos (*contact sheet*) con las imágenes ya conseguidas para adjuntar si procede.
2. **Ranking de entidades y contactos recomendados:** Ordenados por probabilidad de custodia (1. Institución ya citada en metadatos de Europeana/Wikimedia, 2. Archivo del arquitecto `P485` / Colegio de Arquitectos, 3. Archivo Municipal / Fundación local, 4. Investigadores autores en OpenAlex), indicando siempre la **evidencia y URL de respaldo**.
3. **Borrador de correo personalizado por cada contacto:** Redactado en el idioma de la institución, especificando:
   - Nombre exacto del edificio, fechas relevantes y propósito del proyecto (reconstrucción volumétrica/patrimonial 3D).
   - Petición concreta ligada al hueco detectado (p. ej. consulta de fotografías de la fachada trasera, vistas elevadas o alzados/planos de su fondo `X`).
   - Compromiso explícito de respetar citación, tasas de reprografía y licencia del archivo.
   - Enlace `mailto:` listo para abrir y revisar antes de pulsar *Enviar*.

---

## 5. Stack Tecnológico e Infraestructura Recomendada

Para mantener un equilibrio realista entre coste, velocidad y calidad de reconstrucción 3D:

### Software / Librerías (Python 3.11+)
- **Orquestación del agente:** Python `asyncio` + `pydantic` + máquina de estados explícita (o `LangGraph` si quieres trazabilidad paso a paso de herramientas y reintentos).
- **Geoespacial y APIs:** `httpx`, `shapely`, `pyproj`, `osmnx` / consultas directas Overpass, `vt2geojson` / `mapbox-vector-tile` (para vector tiles de Mapillary).
- **Pre-filtro:** `Pillow`, `opencv-python-headless`, `imagehash`.
- **VLM & VPR:** `transformers`, `timm` (para **DINOv2** / **MegaLoc**), o cliente API para **Qwen2.5-VL** / **Gemini Flash**.
- **Geometría 3D:** `vggt` o `mast3r` (PyTorch) + `pycolmap` / **GLOMAP** (opcional para refinamiento global de poses y exportación estándar `COLMAP`).

### Infraestructura de Cómputo (Hardware)
- **Nodo de Descarga + Planificación:** CPU estándar (2–4 vCPU, 8 GB RAM) + red asíncrona.
- **Nodo GPU (recomendado):** **1× GPU con 16–24 GB VRAM** (ej. RTX 4090 en local o L4/A10G serverless en Modal / RunPod).
  - Un lote de ~120 imágenes tarda segundos con **VGGT** y ~1–2 minutos con **MASt3R-SfM** + **GLOMAP**.
  - Coste estimado por edificio en cloud GPU bajo demanda + Brave/SerpAPI: **< \$0.10–\$0.30 USD por edificio** (si la mayoría de fuentes son Wikimedia/Flickr/Mapillary gratuitas).
- **Alternativa sin GPU local:** Ejecutar DINOv2/LightGlue/VGGT en GPU serverless (Modal/Replicate) bajo demanda para cada lote de candidatas, manteniendo el orquestador ligero en CPU.

---

## 6. Estructura del Dataset de Salida y Compatibilidad 3D

Como todavía no has cerrado el algoritmo 3D final, el agente debe exportar un paquete **agnóstico al modelo** válido tanto para **fotogrametría/3DGS/NeRF** como para **modelos fundacionales/volumétricos propios**:

```text
datasets/
└── catedral_de_burgos__burgos/
    ├── images/                         # 30-50 fotos (o todas las únicas en modo archivo)
    │   ├── 001_street_az000_el08.jpg
    │   ├── 002_street_az022_el10.jpg
    │   └── ...
    ├── auxiliary_references/           # (Opcional en demolidos) Planos, grabados y maquetas separados
    ├── sparse/0/                       # Modelo COLMAP (cameras.bin, images.bin, points3D.bin)
    ├── transforms.json                 # Formato estándar Nerfstudio / 3DGS (intrínsecos + c2w)
    ├── coverage_report.json            # % cobertura, régimen usado y huecos residuales
    ├── footprint.geojson               # Polígono 2D (OSM o OpenHistoricalMap) + altura estimada
    ├── manifest.json                   # Metadatos ricos por imagen y estado de completitud
    ├── outreach_report.md              # (Si incompleto) Informe para investigador humano + borradores de email
    └── outreach_leads.json             # Lista estructurada de archivos/fundaciones, evidencias y contactos verificados
```

### Esquema mínimo de `manifest.json` (Pydantic)

```json
{
  "building": {
    "name": "Catedral de Burgos",
    "city": "Burgos",
    "wikidata_id": "Q744420",
    "building_status": "extant",
    "regime_used": "A_full_geospatial",
    "demolition_date": null,
    "centroid": {"lat": 42.3408, "lon": -3.7045},
    "estimated_radius_m": 62.0,
    "estimated_height_m": 84.0
  },
  "coverage_summary": {
    "selected_count": 44,
    "completeness_status": "complete",
    "azimuth_bins_covered": "15/16",
    "elevation_bands": {"street": 28, "elevated": 11, "top_down": 5},
    "mean_nearest_neighbor_angle_deg": 14.2
  },
  "images": [
    {
      "id": "img_001",
      "filename": "001_street_az000_el08.jpg",
      "source": "wikimedia_commons",
      "source_url": "https://commons.wikimedia.org/wiki/File:...",
      "license": "CC-BY-SA-4.0",
      "resolution": [2400, 1600],
      "estimated_azimuth_deg": 4.5,
      "estimated_elevation_deg": 8.2,
      "elevation_band": "street",
      "camera_pose_c2w": [[...], [...], [...], [...]],
      "intrinsics": {"fl_x": 2150.4, "fl_y": 2150.4, "cx": 1200.0, "cy": 800.0},
      "quality_score": 0.91,
      "occlusion_score": 0.08,
      "covisible_neighbors": ["img_002", "img_044", "img_031"]
    }
  ]
}
```

---

## 7. Compatibilidad con tu Futuro Algoritmo 3D

La elección de **30–50 fotos bien espaciadas** con solapamiento controlado sirve para las tres familias principales de algoritmos volumétricos:

1. **Modelos *Feed-Forward* modernos (VGGT, MASt3R, DUSt3R):** Funcionan de forma nativa con 10–50 fotos no calibradas y son tolerantes a saltos de $15^\circ\text{–}30^\circ$.
2. **NeRF / 3D Gaussian Splatting *In-the-Wild* (WildGaussians, Nerfacto + appearance embeddings):** Requieren entre 30 y 60+ fotos **con poses exactas** (`transforms.json` / `COLMAP`) y **solapamiento continuo** entre vistas vecinas. Por eso en la Fase 3.4 el selector exige conectividad de covisibilidad, no solo vistas sueltas aisladas.
3. **Reconstrucción volumétrica / CAD / LoD2:** Las bandas de elevación (`street` + `elevated` + `top_down`) junto con `footprint.geojson` te permiten entrenar modelos que predigan volúmenes, cubiertas inclinadas o mallas limpias a partir de multi-vista + planta.

---

## 8. Arquitectura de Código, Resiliencia y Contratos (`src/building_curator/`)

Para pasar directamente del diseño a la programación, esta es la estructura de paquetes y contratos recomendada:

```text
src/building_curator/
├── cli.py                     # CLI Typer: `curate "Catedral de Burgos" "Burgos"`
├── config.py                  # Límites de rate, umbrales, API keys, rutas de caché
├── state.py                   # Persistencia SQLite/JSON por fase (checkpoints reanudables)
├── models.py                  # Esquemas Pydantic (BuildingTarget, CandidateImage, etc.)
├── grounding/
│   ├── wikidata.py            # SPARQL (P625, P576, P373, P18, P84, P485) + desambiguación
│   ├── osm_overpass.py        # Huella 2D, altura y calles por sector acimutal
│   └── ohm_overpass.py        # Huellas históricas (start_date/end_date) para demolidos
├── collectors/
│   ├── base.py                # Conector asíncrono con backoff exponencial y caché HTTP
│   ├── wikimedia.py           # categorymembers + geosearch + EXIF heading + vídeo
│   ├── flickr.py              # Muestreo estratificado por sector + filtro licencias CC
│   ├── mapillary.py           # Vector tiles + computed_compass_angle + proyección gnomónica
│   ├── europeana.py           # Archivos históricos + extracción de dataProvider
│   ├── aerial.py              # OpenAerialMap STAC + WMS/WMTS ortofotos públicas
│   └── web_search.py          # Brave Images / SerpAPI (queries por calles/hitos/archivo)
├── filtering/
│   ├── prefilter.py           # Resolución mínima, Laplaciano, pHash/dHash
│   ├── vlm_classifier.py      # Qwen2.5-VL / Gemini Flash (Modo Actual vs Modo Archivo)
│   └── vpr_dedup.py           # MegaLoc / DINOv2 NMS por punto de vista
├── geometry/
│   ├── pose_estimator.py      # VGGT / MASt3R-SfM (518px) + GLOMAP (intrínsecos por foto)
│   ├── aligner.py             # Sim(3) RANSAC con anclas GPS o alineación por gravedad
│   ├── selector.py            # Coverage-Constrained FPS + exportación COLMAP/transforms.json
│   └── planner.py             # Next-Best-Search (identifica huecos y genera queries)
└── outreach/
    ├── custodian_finder.py    # Attribution mining + Wikidata P485 + OpenAlex + scraping ético
    └── report_generator.py    # Generador de outreach_report.md + mailto drafts
```

### Contratos Pydantic principales (`models.py`)

```python
from typing import Literal, Optional
from pydantic import BaseModel, HttpUrl

class BuildingTarget(BaseModel):
    name: str
    city: str
    wikidata_id: Optional[str] = None
    building_status: Literal["extant", "demolished", "ruins"]
    regime: Literal["A_full_geospatial", "B_no_street_level", "C_archival_demolished"]
    demolition_year: Optional[int] = None
    centroid_lat: float
    centroid_lon: float
    radius_m: float
    height_m: Optional[float] = None
    commons_category: Optional[str] = None
    architect_qid: Optional[str] = None
    archive_qids: list[str] = []
    streets_by_sector: dict[int, list[str]] = {}  # sector 0..15 -> nombres de calles

class CandidateImage(BaseModel):
    id: str
    source: str
    source_url: HttpUrl
    local_path: str
    license: str
    data_provider: Optional[str] = None  # clave para Fase 5 (attribution mining)
    width: int
    height: int
    cam_lat: Optional[float] = None
    cam_lon: Optional[float] = None
    heading_deg: Optional[float] = None
    media_type: Literal[
        "modern_photo", "archival_photo", "drawing_or_engraving",
        "blueprint_or_plan", "physical_scale_model", "render_3d"
    ]
    elevation_band: Literal["street", "elevated_oblique", "top_down"]
    quality_score: float
    occlusion_score: float
```

### Resiliencia operativa, caché y control de *Rate Limits*
- **Caché direccionada por contenido (SHA-256) y SQLite:** Cada paso (búsqueda, pre-filtro, JSON del VLM, embeddings VPR, pares MASt3R) se guarda en una base local por edificio. Si falla una llamada de red o se corta la ejecución en la iteración 2, el agente reanuda sin repetir descargas ni inferencia GPU.
- **Respeto estricto de límites de API:** Semáforos `asyncio` + *token bucket* por proveedor (p. ej. `1 req/s` en Flickr, *timeouts* y reintentos con *jitter* en Overpass/Wikidata, y `User-Agent` identificativo obligatorio en APIs de Wikimedia/Nominatim).

---

## 9. Suite de Evaluación y Métricas de Éxito

Antes de escalar la recolección a cientos de edificios, valida el agente sobre un **benchmark dorado de 6 edificios** (2 por régimen):
1. **Régimen A (En pie + mapas):** p. ej. *Catedral de Burgos* (plaza compleja) + *Casa Batlló* (calle estrecha entre medianeras).
2. **Régimen B (En pie sin Street View / rural):** p. ej. un castillo aislado o monasterio rural sin cobertura Mapillary.
3. **Régimen C (Demolido):** p. ej. *Palais du Trocadéro* (París) o *Real Alcázar de Madrid* / *Teatro Novedades*.

### KPIs técnicos a medir en cada ejecución
- **Tasa de registro 3D (*SfM Registration Rate*):** $\ge 90\%$ de las 30–50 fotos finales deben registrarse correctamente en la misma componente conexa de `GLOMAP`/`COLMAP`.
- **Cobertura angular efectiva:** $\ge 13/16$ sectores acimutales cubiertos en Régimen A/B, y distancia angular mínima al vecino más cercano $\ge 7^\circ$ en el $100\%$ de los pares seleccionados (cero duplicados postales).
- **Cobertura vertical:** $\ge 20\%$ de las imágenes en bandas `elevated_oblique` + `top_down` (en Régimen A/B).
- **Calidad de reconstrucción de prueba:** Entrenar un **3DGS / Nerfacto** rápido (10 min) sobre el dataset exportado y verificar que no haya caras fantasma ni agujeros masivos en fachadas visibles.
- **Precisión de *Outreach* (Fase 5):** $100\%$ de correos/formularios sugeridos verificados en URL oficial (cero direcciones inventadas).

---

## 10. Plan de Implementación Sugerido (Roadmap en 5 Hitos)

1. **Hito 1 — Grounding + Recolección Geoespacial + Caché (MVP sin GPU):**
   - Implementar `wikidata.py`, `osm_overpass.py`, `ohm_overpass.py`, conectores a Wikimedia Commons, Flickr CC y Mapillary (con proyección gnomónica) sobre `SQLite` reanudable.
2. **Hito 2 — Pre-filtro + VLM Dual + VPR:**
   - Añadir `pHash`, filtro de nitidez, clasificador VLM (Modo Actual vs. Modo Archivo) y deduplicación por **DINOv2 / MegaLoc**.
   - Validar manualmente en los 6 edificios del benchmark dorado.
3. **Hito 3 — Motor Geométrico 3D + Selector FPS:**
   - Integrar **VGGT** o **MASt3R-SfM** (518 px + grafo disperso + intrínsecos individuales) + exportación a `COLMAP`/`transforms.json`.
   - Implementar la eliminación de duplicados por ángulo de cámara ($\Delta \theta < 7^\circ$) y el `select_diverse_views`.
4. **Hito 4 — Bucle Cerrado (*Next-Best-Search*) + Cubiertas + Vídeo:**
   - Activar el planificador por calles traseras / pistas visuales en Brave/SerpAPI + OpenAerialMap / ortofotos públicas + extracción puntual de *keyframes* de vídeo en Wikimedia.
5. **Hito 5 — Agente de Investigación Archivística y *Outreach*:**
   - Añadir minería de procedencia (Europeana/Wikimedia), consultas `P84`/`P485` en Wikidata, búsqueda bibliográfica en **OpenAlex** y extracción verificada de contactos para generar `outreach_report.md` con borradores de email listos para revisión humana.


---

## 2.6 Redes sociales (Instagram, Facebook y equivalentes regionales)
**Por qué importan.** Vistas desde azoteas y terrazas (Instagram) y fotos antiguas inéditas de vecinos en grupos de historia local (Facebook, VK, Telegram).

**Por qué no son una fuente automática.** La API de Instagram ya no busca por ubicación; la búsqueda por hashtag exige revisión de la app, admite 30 hashtags por semana, solo devuelve lo reciente o ~200 resultados y llega sin EXIF/GPS. La API de grupos de Facebook desapareció y leer páginas públicas exige revisión. Meta prohíbe el raspado y entrenar modelos con contenido de usuarios sin permiso.

**Cómo se incorporan:**
1. **Descubrimiento indirecto con buscadores** (requiere Brave o SerpAPI): `site:instagram.com "{edificio}" "{ciudad}" (drone OR aerial OR rooftop OR terraza)`; `site:facebook.com ("fotos antiguas" OR "memoria" OR "historia") "{edificio}" "{ciudad}"`. Resultado: **enlaces** a publicaciones, cuentas y grupos, no descargas.
2. **Conector opcional de hashtags de Instagram**, solo con app aprobada y como último recurso; las imágenes entran sin GPS y la pertenencia y el ángulo los decide la fase 3.4.
3. **Meta Content Library**, solo si el proyecto es de investigación en una institución aprobada.
4. **Outreach + bandeja manual (la vía más eficaz).** La fase 5 identifica grupos de historia local y fotógrafos de dron que ya publicaron el edificio y redacta el mensaje pidiendo permiso y **los originales sin compresión**. Lo conseguido se deja en `manual_inbox/` (o `curate ingest`) y entra por pre-filtro → clasificación → VPR → poses → selector, con `source`, autor y permiso en el manifiesto.

**Equivalentes regionales que hay que tratar igual (no recorrer, sí descubrir):** VK y Odnoklassniki (antigua URSS: muy usados para fotos antiguas de Kyiv), canales y grupos de Telegram de historia urbana, Weibo/Xiaohongshu (China), Naver (Corea). **YouTube** (documentales, vuelos de dron): localizar vídeo y minuto; descargar fotogramas solo con permiso o licencia libre.

## 2.7 Búsqueda inversa de imágenes («bola de nieve»)
Falta en la especificación original y es probablemente lo que más fotos distintas trae. Con las 3–5 mejores fotos ya verificadas (una por fachada), lanzar búsqueda inversa en **Google Lens, Yandex Imágenes** (muy superior para edificios de la antigua URSS), Bing Visual Search y TinEye, vía SerpAPI o equivalente. Devuelve copias de mayor resolución, el **origen** de cada foto (fotógrafo, archivo, artículo) y fotos parecidas desde otros ángulos. El origen alimenta la fase 5 (minería de atribución).

## 2.8 Archivos regionales con fecha y dirección
Además de Europeana: **PastVu** (fotos antiguas georreferenciadas con año y dirección de la toma; ya integrado), Retromap y Etomesto (mapas y fotos históricas de la antigua URSS), archivos municipales con API, bibliotecas digitales nacionales (Gallica, BNE, Library of Congress, DPLA) e **archive.org** (revistas de arquitectura escaneadas, p. ej. «Архитектура СССР», «Строительство и архитектура»).

## 11. Documentación técnica: planos, medidas y fichas (no solo fotos)
Un modelo 3D necesita **medidas**, no solo vistas. El agente reúne, con fuente:
- **Licitaciones públicas** de obras, restauración o levantamiento: pliegos, fichas del objeto y relaciones de partidas con superficies. Ucrania: Prozorro (`/api/search/tenders` + `/api/tenders/<UA-…>/details`; implementado). España: Plataforma de Contratación del Sector Público. UE: TED. En el crematorio dio **444,2 m², 1 planta, parcela 0,419 ha, fachadas de hormigón de 2.872,8 y 2.813,4 m²**.
- **Registros de patrimonio** (fichas de protección con descripción y a veces planos), catálogos municipales, BIC.
- **Textos con medidas** en Wikipedia de todos los idiomas, artículos y tesis (OpenAlex): «túnel de 75 m», «15 láminas», «7 plantas».
- **Revistas y libros escaneados** con planos publicados en la época.
- **Peticiones de información pública** cuando los planos existen pero no están publicados (proyecto de restauración, levantamiento): la fase 5 redacta la petición.

## 12. Estado objetivo del edificio (época) y versiones no construidas
No basta con «en pie / demolido». El modelo representa un **estado concreto** (el Salut, el de 1984): reformas, cerramientos, toldos y añadidos posteriores contaminan igual que un edificio vecino. Parámetro `estado_objetivo = año o intervalo`: puntúa las fotos por fecha, separa las posteriores a reformas conocidas y avisa de discrepancias. Las **maquetas y perspectivas** pueden mostrar versiones no construidas (maqueta de 18 plantas del Salut): van a `auxiliary_references/` marcadas como «proyecto», nunca como verdad.

## 13. Escala, medidas y regla de las dos referencias
Las poses de la fase 3.4 dan forma pero no metros fiables. Fuentes de escala, en orden: medidas oficiales (sección 11) → ortofoto con escala → referencias en las fotos (personas, puertas, coches, altura de planta) → GPS de cámaras. **Toda medida del modelo debe encajar con dos referencias independientes**; si una tercera discrepa, se señala (como «7 plantas» de Wikipedia frente a 6 plantas de barril en el Salut). La huella de OSM se **valida contra ortofoto** antes de usarla.

## 14. Contaminaciones conocidas y protocolo de evaluación
Contaminaciones vistas en la práctica, cada una con su regla:
- **Vistas desde el edificio** dentro de su categoría de Commons (Copan) → descartar fotos cuyo encuadre no contiene el edificio (VLM o anclas).
- **Otras obras del mismo arquitecto** (Torres Blancas) → el arquitecto sirve para buscar documentos, no como ancla de imagen.
- **Nombres genéricos** («Panorama», «Salut» = cámaras, fuegos artificiales) → exigir ciudad y coincidencia visual, nunca solo el título.
- **Actos y eventos** en el lugar (crematorio) → exterior y escala de edificio entero.
- **Panorámicas con el edificio diminuto**, fotos nocturnas y muy procesadas → puntuación de calidad.

**Protocolo:** fijar umbrales y reglas **antes** de mirar el conjunto de prueba; benchmark con edificios no vistos y reparto fijo; contar a ojo en láminas y publicar el número aunque sea malo. (El contador de plantas por bandas dio 7/20 en desarrollo y 0/17 en prueba: sin reparto previo nunca lo habríamos sabido.)

## 15. Entorno real, coste y licencias
- **Cómputo:** el entorno actual es solo CPU (4 núcleos). VGGT/MASt3R/DINOv2 grandes necesitan GPU: usar GPU bajo demanda (Modal, RunPod, Replicate) llamada desde el orquestador, o dejar la fase 3.4 desactivada y avisarlo.
- **Red:** la salida está filtrada por lista de dominios; cada fuente nueva necesita su dominio aprobado (Prozorro usa tres: `prozorro.gov.ua`, `public-docs.prozorro.gov.ua`, `swift-prod.prozorro.gov.ua`). Overpass falla por el túnel; Openverse y `upload.wikimedia.org` devuelven 429 a la IP compartida.
- **Claves:** la única que se considera necesaria es **una** de SerpAPI o Brave (planes gratuitos limitados; comprobar condiciones al crear la cuenta). Europeana: clave gratuita, opcional. **Flickr y Mapillary son opcionales**: no se pueden conseguir gratis, y el agente debe funcionar sin ellas (Flickr por su canal público; Mapillary desactivado). Las claves se guardan en el entorno, nunca en el chat.
- **Licencias:** las fotos de terceros se guardan fuera del repositorio público (artefacto privado o almacenamiento propio); en el repositorio solo van enlaces, metadatos y medidas. Para entrenar, solo CC/dominio público o permiso escrito.
- **Producto:** la salida no es solo un dataset; la persona tiene que **ver, comparar y señalar** en las fotos (interfaz) para corregir, como pedía la idea original.
