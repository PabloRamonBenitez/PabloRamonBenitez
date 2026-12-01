# Conversación de Pablo con otro asistente sobre «building_curator» (copiada tal cual)

Pegada por Pablo en la sesión Producto junto con la especificación (que está completa en ESPECIFICACION_AGENTE.md). **El código de `building_curator` (src/, selector.py, aligner.py, pose_estimator.py, aerial.py, vpr_dedup.py, vlm_classifier.py…) NO está en este repositorio**: aquí solo está la descripción.

---

mira he hecho una investigación para el agente buscador de fotos, hast terminado? esto es lo mejor que puedes hacer?
Tenías razón en preguntar: al auditar el código a fondo encontré varios fallos reales y partes incompletas respecto al spec. Los acabo de corregir y completar:
Problemas reales que detecté y corregí

1. Exportación COLMAP con rotación identidad (bug grave):
   * selector.py exportaba `1.0 0.0 0.0 0.0` como cuaternión en `sparse/0/images.txt` en vez de convertir la matriz `camera_pose_c2w`.
   * Implementado aligner.py con `c2w_to_colmap_qt` y `rot_to_quat` exactos, más alineación $\text{Sim}(3)$ RANSAC (`align_views_to_world`) para orientar al Norte geográfico y escala real en metros rechazando outliers GPS.
2. Adaptador VGGT, reescalado `518px` y CLAHE para archivo:
   * pose_estimator.py ahora prepara copias de trabajo a `518 px` (`prepare_working_copies`), aplica normalización de contraste CLAHE en modo archivo (`C_archival_demolished`), ejecuta VGGT (`facebook/VGGT-1B`) si está instalado antes de recurrir a `GLOMAP`/`COLMAP` o al fallback espacial, y alinea el resultado con `align_views_to_world`.
3. Ortofotos WMS públicas, pitch gnomónico dinámico, MegaLoc y ancla histórica `P18`:
   * aerial.py: soporte WMS `GetMap` con activación automática de IGN PNOA dentro de España para cubiertas (`top_down`).
   * mapillary.py y pipeline.py: `pitch` dinámico en proyección gnomónica según altura/distancia del edificio.
   * vlm_classifier.py: detección real de MIME (`png`/`webp`/`jpeg`) y envío de imagen ancla histórica en Régimen C para verificar identidad frente a edificios modernos.
   * vpr_dedup.py: intenta MegaLoc antes de DINOv2 y el fallback CPU.
4. Colisión de duplicados en reanudación SQLite (`state.db`):
   * Al escribir el test de reanudación descubrí que dos respuestas iguales dentro del mismo lote inicial pasaban a `fresh` con el mismo `id`, causando que en `state.db` el segundo registro (marcado como `geometric_pose_duplicate`) sobrescribiera al primero válido. Corregido en pipeline.py y wikimedia.py.
5. Fase 5 (`outreach/`) completa:
   * custodian_finder.py añade soporte SerpAPI además de Brave y cruce OpenAlex `author.ids.wikidata` $\to$ Wikidata `P485`.
   * report_generator.py genera `contact_sheet.jpg` cuando `Pillow` está disponible.

Verificación tras las últimas ediciones

* `PYTHONPATH=src python3 -m unittest discover -s tests -v`: 14/14 tests superados (`Ran 14 tests in 2.322s — OK`), añadiendo test_aligner_and_advanced.py (round-trip `c2w <-> (q,t)`, $\text{Sim}(3)$ RANSAC con outlier, preservación de bandas de elevación en el mismo acimut, PNOA WMS, reanudación SQLite y cero emails inventados).
* `PYTHONPATH=src python3 -m building_curator --help`: código de salida `0`.

Alcance honesto: Todas las pruebas anteriores se ejecutaron con transporte HTTP simulado dentro de Python 3.9 sin dependencias externas instaladas; para usar en producción `Pillow`/`numpy`/proyección gnomónica, `VGGT`/`MegaLoc`/`COLMAP` y las APIs reales hace falta instalar los extras (`pip install -e ".[standard]"` y `.[gpu]` en máquina con GPU) y ejecutarlo con conexión a internet.
sabes, muchas veces una fuente de imagenes es solcial media como facebook o instagram, sabes como se podría tener en consideración ?
Sí, es un caso muy real — sobre todo para vistas desde terrazas/azoteas (en Instagram) y fotos antiguas de edificios desaparecidos en grupos locales de historia (en Facebook).
Sin embargo, por diseño técnico y restricciones de Meta, Facebook e Instagram no se pueden integrar como un scraper directo igual que Wikimedia o Mapillary. Estas son las limitaciones reales hoy y las 4 formas prácticas de tenerlos en cuenta en el agente:
Por qué no sirven las APIs estándar de Meta como fuente masiva

* Instagram Graph API:
   * Ya no permite buscar fotos públicas por coordenadas/ubicación.
   * Solo ofrece Hashtag Search (requiere App Review con `Instagram Public Content Access`), limitado a 30 hashtags únicos cada 7 días, `recent_media` solo devuelve las últimas 24 horas (sin histórico), `top_media` está acotado (~200 resultados) y además Instagram borra los metadatos EXIF/GPS al subir las fotos.
* Facebook Graph API:
   * No existe búsqueda pública de posts de usuarios, la Facebook Groups API fue eliminada y leer páginas públicas exige pasar App Review (`Page Public Content Access`).
* Scraping directo y entrenamiento ML:
   * Meta bloquea acceso sin sesión con login walls/CAPTCHAs, y sus condiciones prohíben la recolección automatizada y el entrenamiento de modelos sobre contenido raspado de usuarios sin permiso.

Cómo integrarlo de forma realista en `building-curator`
1. Descubrimiento indirecto vía buscadores (`web_search.py`)
En lugar de atacar el login wall de Meta, el planificador (`planner.py`) puede lanzar búsquedas indexadas en Brave/SerpAPI para detectar contenido público o páginas relevantes:

* Vistas elevadas/dron en Instagram: `site:instagram.com "{edificio}" "{ciudad}" (drone OR aerial OR rooftop OR terraza)`
* Archivos locales en Facebook: `site:facebook.com ("fotos antiguas" OR "memoria" OR "historia") "{edificio}" "{ciudad}"` — esto suele localizar páginas y grupos de patrimonio local donde vecinos comparten fotos inéditas de edificios demolidos.

2. Conector opcional `Instagram Hashtag API` (solo si tienes App aprobada)
Para edificios vivos con un hashtag muy específico (`#palaciodecristal`), un conector opcional puede consultar `top_media`, teniendo claro que:

* Todas las imágenes llegan sin GPS (como en Régimen B), así que VGGT / MASt3R-SfM se encarga al 100 % de inferir si son del mismo edificio y su ángulo real.
* Por la fuerte compresión de Instagram y el límite de 30 hashtags/semana, conviene usarlo solo como último recurso cuando faltan ángulos tras Wikimedia/Flickr/Mapillary.

3. Meta Content Library (MCL) (si el proyecto es de investigación académica)
Si trabajas desde universidad o institución de investigación sin ánimo de lucro, Meta ofrece la Meta Content Library and API (bajo solicitud y aprobación), que sí permite búsquedas por palabra clave en publicaciones públicas de páginas/cuentas con cierto volumen de seguidores.
4. Integración con la Fase 5 + carpeta `manual_inbox/` (la vía más efectiva)
Esta es la combinación más potente para redes sociales:

1. En Fase 5 (`outreach/`): cuando el agente busque fuentes para un edificio difícil o demolido, identifica también páginas/grupos locales de Facebook ("Fotos antiguas de...") y cuentas de fotógrafos/dron de Instagram que ya hayan publicado del edificio, y genera un borrador de mensaje directo/email pidiendo autorización y las fotos originales sin compresión de red social (mucho mejor para 3D).
2. Ingesta asistida (`manual_inbox/`): añadir una carpeta local `_cache/<slug>/manual_inbox/` (o subcomando `building-curator ingest`) donde tú puedas soltar imágenes conseguidas manualmente de Facebook, Instagram o de un grupo local; el agente las pasa automáticamente por Pre-filtro $\to$ VLM $\to$ VPR $\to$ VGGT/MASt3R $\to$ selector 360° y las fusiona en `transforms.json`, `sparse/0/` y `manifest.json`.

¿Quieres que implementemos la ingesta automática desde `manual_inbox/` junto con el descubrimiento de grupos/páginas de historia local y creadores en `outreach/` (y las queries `site:instagram.com` / `site:facebook.com` en el planificador)?
