# Buscador de fotos: primera ejecución real (30/11/2026)

> La especificación completa y el estado por fase están en `ESPECIFICACION_AGENTE.md`.

Entorno `pabloramonbenitez-buscador` con red abierta. Salidas en `/tmp/buscador/<edificio>` (fuera del repo; **no se ha subido ninguna imagen**). Aquí solo van los `resumen.json` (`resultados/`), que contienen enlaces y metadatos, no fotos.
Los recuentos «a ojo» los hice yo mirando láminas de miniaturas; son aproximados y lo indico.

## 1. Qué falló al ejecutarlo y cómo quedó
| Fallo | Efecto | Arreglo |
|---|---|---|
| `agente.py` llamaba a `F.web`, que no existe (la función es `web_imagenes`) | Se caía en la primera consulta | Corregido; cada fuente va en `try` y el fallo se anota |
| Nominatim sin `addressdetails=1` | No había `country_code`; el país salía del texto | Añadido |
| `_get`: tres 429 seguidos → `UnboundLocalError` | Caída en Commons | Reintentos con `Retry-After`; si el servidor pide > 60 s, se desactiva ese host durante la ejecución (`hosts_bloqueados`) |
| **Commons responde HTTP 200 con `{"error": "cirrussearch-too-busy-error"}`** | Se tomaba como «0 resultados» sin avisar (la 1.ª ejecución dio 0 en todas las búsquedas por nombre) | `_api_c` reintenta y anota |
| **Openverse (`api.openverse.org`)**: cuota anónima de 1000/día agotada en la IP compartida de salida (429, «disponible en 1362 s») | 0 resultados en ambos edificios | Sin arreglo posible sin clave; queda anotado |
| **Búsqueda web (ddgs)**: el motor DuckDuckGo responde «No results» a todo; Bing, Google, Brave, Yandex y Yahoo (vía ddgs) y Bing directo devuelven fotos genéricas que no responden a la consulta («HOTEL EXTERIOR DESIGN» para «Hotel Salyut Kyiv») | Salut: 436 resultados brutos, **0 relevantes**; crematorio: 895, **0 relevantes** | Filtro de relevancia (algún término propio de la consulta en el título o la URL). La web automática **no sirve desde este servidor** |
| `width`/`height` de la web llegaban como texto | Habría roto la puntuación | `_int()` |
| `upload.wikimedia.org` 429 con `retry-after 600` (4 veces por edificio) | 1 miniatura sin descargar por edificio | Se anota |
| El snapshot local de CLIP no tenía pesos (solo `.bin` en el repo de HF) | Caída en el triaje | Descargado `pytorch_model.bin` (`HF_HUB_DISABLE_XET=1`) |
| La búsqueda tarda ~20 min | — | Caché `SALIDA/busqueda.json` y reutilización de miniaturas al relanzar |

### Cambios de criterio hechos DESPUÉS de ver resultados (no son ciegos)
1. **Pertinencia («¿es del edificio?»)**. En la 1.ª ejecución del Salut solo ~6–7 de las 40 primeras eran del hotel: el radio de 400 m de Commons trae el barrio entero (la Lavra, monumentos, un acto de Wikipedia). Las mejores fotos (PastVu: construcción de 1981, bomberos de 1986) quedaban en los puestos 161–172 de 231. Ahora: **anclas seguras** = fotos de la categoría de Commons del edificio + PastVu con el nombre en el título; el resto puntúa por el parecido CLIP con esas anclas (umbrales 0,80/0,72, o 0,72/0,62 si el título nombra el edificio). Primera versión: el título bastaba para ser ancla, y en el crematorio «memory» (de «Park of Memory») metió **18 fotos de actos de Zelenski** en las 40 primeras; por eso se endureció. Umbrales elegidos mirando estos dos edificios.
2. **Licencia de PastVu** reconocida (0,8 en vez de 0,5).
3. **Flickr añadido como fuente** a petición de Pablo (canal público `photos_public.gne` por etiquetas, sin clave; máximo 20 fotos por consulta; no da la licencia, que está en cada página). Etiquetas = cada palabra propia del nombre (todas las transliteraciones) × ciudad, y pegadas a «hotel». Se añadió a la caché sin repetir el resto de la búsqueda.

**Google Imágenes e Instagram no se recorren** (sus normas lo prohíben; además Google degrada los resultados a esta IP e Instagram exige iniciar sesión). Páginas para revisión manual encontradas con búsqueda web: Telegraf 04/01/2025 (fotos), Apostrophe 18/12/2023, LB.ua 2016 (modernismo de Kyiv), In Your Pocket, livetheworld, galerías de reservas (Booking/Kayak). Instagram: `#готельсалют #salyuthotel #hotelsalute`.

## 2. Hotel Salut
| Cifra | Valor |
|---|---|
| Candidatas totales | **404** (Commons 205, Flickr 169, PastVu 30). Con miniatura: 400 (tope `max_miniaturas` = 400 → 3 no procesadas; 1 error de descarga) |
| Resultados brutos por fuente | PastVu 30 · Commons categoría «Salute Hotel» 6 · Commons 400 m 200 · Commons búsqueda por nombre 14 · Flickr 245 · Openverse 0 (bloqueado) · web 0 relevantes de 436 |
| **Por idioma** | 385 de 386 útiles vienen de fuentes sin idioma (geolocalización, categoría, etiquetas de Flickr); **las 22 consultas por nombre en uk/ru/en aportaron 1 candidata** (en). El criterio de idiomas, tal como está, no aporta nada en este edificio |
| Triaje (386 ordenadas) | fachada 136 · aérea 142 · detalle 77 · maqueta/render 29 · mapa 2 |
| Pertinencia | 1,0: 70 · 0,5: 69 · 0,15: 59 · 0,1: 188 |
| Sectores (0 = N, 1 = NE…) | 0: 3 · 1: 6 · 2: 29 · 3: 108 · 4: 41 · 5: 8 · 6: 27 · sin posición: 164 (Flickr y la categoría no traen coordenadas). Casi todo lo situado es del barrio, no del hotel |

**Evaluación contra las 46 reunidas a mano** (`evaluar_salut.py`, similitud CLIP de imagen):
- **Encontradas (> 0,90): 0 de 46** (0 de las 29 que son fotos reales; las otras 17 son maquetas, mapas o planos hechos aquí). Dudosas (0,85–0,90): 4 (F03, F09, F10, F14, todas con fotos de Flickr). **Revisadas a ojo: ninguna es la misma foto**; son el mismo punto de vista, pero otra toma (p. ej., F09 frente a «The Salute Hotel», dlizenko). El agente no recupera ninguna de las 46.
- **Fotos útiles nuevas** (exteriores del Salut, a ojo; el «271» automático del evaluador no vale porque cuenta fotos del barrio):
  - Flickr: ~50 exteriores del hotel, de las que ~8 son casi repetidas (series del mismo autor) → **~42 distintas**; además ~18 interiores o detalles del hotel. Las otras ~89 de Flickr no son del Salut (cámaras «Salut», fuegos artificiales —«салют»—, iglesias con la etiqueta «salute»).
  - PastVu: 4 exteriores (fachada 1983, construcción 1981, simulacro de bomberos 1986 y aficionados junto al hotel 1981, donde casi no se ve) + 3 interiores de 1985–86.
  - Commons: 4 claras (2 de la categoría, 2018; 1996 con gente delante; vista desde la plaza, 2012) + ~5 lejanas o parciales.
  - Total aproximado: **~50 exteriores distintas nuevas**, ninguna duplicada de las 46.
- **Lámina top-40** (versión final): 29 exteriores del hotel + 4 interiores; 7 no son del Salut. ~6 de las 29 son casi repetidas.
- **Necesidad «altura del remate»**: las consultas específicas («вежа/дах», «башня/крыша/сверху», «tower top/aerial») dieron **0 resultados nuevos**. Sí hay entre las candidatas varias vistas frontales con el remate entero (Flickr, varias de 2016–2020; PastVu 1983; bomberos 1986), pero **no he medido si sirven como 2.ª referencia**: queda pendiente pasarlas por el medidor.

## 3. Crematorio de Kyiv (sin verdad de terreno)
| Cifra | Valor |
|---|---|
| Candidatas | **323** (Flickr 179, Commons 114, PastVu 30); con miniatura 322 |
| Brutos por fuente | PastVu 30 · Commons categoría 29 · Commons 400 m 34 · Commons búsqueda 186 · Flickr 357 · Openverse 0 (bloqueado) · web 0 relevantes de 895 |
| Por idioma (útiles) | sin idioma 258 · en 53 · uk 6 · ru 1. Aquí las consultas sí aportan (sobre todo «Kyiv Crematorium», «Park/Wall of Memory» en Commons), pero «Wall of Memory» trae actos oficiales que no son el edificio |
| Triaje (318) | fachada 98 · aérea 107 · detalle 71 · maqueta/render 36 · mapa 6 |
| Pertinencia | 1,0: 96 · 0,5: 99 · 0,15: 77 · 0,1: 46 |
| Sectores | 1 (NE): 44 · 0: 8 · 2: 8 · 4: 5 · 6: 3 · 7: 3 · 5: 2 · 3: 1 · sin posición: 244 |

**Lámina top-40, a ojo:** v1 (sin pertinencia) ≈ 13/40 útiles del edificio; v2 (título como ancla) ≈ 13/40, con 18 fotos de actos oficiales; **v3 (final) ≈ 30/40** son fotos del edificio (unas 4 lejanas o parciales; 2–3 de obra cuyo encuadre no tengo claro); el resto: Muro de la Memoria, la entrada del parque, paisaje y otro edificio del conjunto.

## 4. Conclusiones sin redondear
1. Las fuentes que funcionan de verdad desde aquí son **PastVu** (las mejores fotos históricas, fechadas y situadas), **Flickr por etiquetas** (el mayor volumen de fotos del edificio) y **Commons** (categoría; el radio de 400 m trae sobre todo ruido).
2. La búsqueda web automática y Openverse **no funcionan** en este entorno (degradación de resultados y cuota agotada). Con clave (Flickr API, Openverse) o una API de búsqueda de pago se podría mejorar; no lo he probado.
3. **0/46 en el Salut**: el agente no encuentra las fotos concretas que se reunieron a mano (que venían sobre todo de webs, Alamy y otras fuentes que aquí no se alcanzan), pero sí ~50 fotos exteriores nuevas.
4. La puntuación necesitaba saber si la foto es del edificio; la regla añadida se ajustó mirando estos dos casos y hay que validarla con un tercer edificio.
5. Fallos pendientes: el tope de 400 miniaturas corta candidatas; Flickr y la categoría de Commons no dan posición de cámara, así que la «cobertura por sectores» apenas actúa; en el Salut el criterio de idiomas no aportó nada.

## 5. Diversidad de puntos de vista (añadido tras la observación de Pablo, 30/11/2026)
**Problema:** el reparto por sectores solo actúa con fotos geolocalizadas; Flickr, la categoría de Commons y casi todo PastVu no traen posición, así que el agente podía llenar la lista con muchas tomas casi iguales (en el Salut, unas 7 de la misma toma frontal entre las 40 primeras).
**Cambio:** en el orden voraz, cada foto pertinente elegida penaliza a las que se le parecen (parecido CLIP ≤ 0,75 → sin penalización; 0,95 → ×0,1). Se mide con grupos de «vista parecida» (enlace medio, parecido > 0,80) entre las fotos con pertinencia 1.

| | Grupos distintos en top-40 | Máx. fotos de un grupo | Pertinentes en top-40 | A ojo: exteriores del edificio en top-40 |
|---|---|---|---|---|
| Salut sin diversidad | 23 | 6 | 37 | 29 (muchas repetidas) |
| Salut con diversidad | **28** | **3** | 32 | ~20 + ~5 interiores, vistas muy distintas |
| Crematorio sin diversidad | 23 | 7 | 40 | ~30 (muchas repetidas) |
| Crematorio con diversidad | **25** | **4** | 34 | ~24, vistas distintas |

**Coste:** al apartar las repetidas entran 5–6 fotos que no son del edificio (calles, la Lavra). **Límite:** CLIP mezcla punto de vista con luz, época y encuadre; no es un ángulo de cámara. Lo correcto sería estimar el azimut de cada foto (encajándola contra el modelo 3D o la huella) y repartir por ángulos reales; no está hecho. Umbrales fijados mirando estos dos edificios.

## 6. Buscar información DISTINTA, no fotos parecidas (01/12/2026, a raíz de los ejemplos de Pablo)
**Qué faltaba.** Pablo enseñó 5 imágenes que el agente no había traído: lateral con el anexo de ladrillo y la panza del barril, maqueta de cerca (remate en espiral, estanque), maqueta del conjunto (rampa, bloque bajo), vista desde el patio (ala baja y núcleo de escalera) y aérea de los años 80. Todas aportan **partes del edificio que ninguna foto de calle enseña**. No estaban en Flickr ni en Commons: están en **artículos de historia de la arquitectura**.

**Qué aprende el agente (código):**
1. **Fuente `articulos`** (`fuentes.articulos`, `enlaces_wikipedia`): parte de los enlaces externos de todas las Wikipedias del edificio (vía Wikidata) + `paginas_semilla` opcionales; abre cada página, sigue un salto a enlaces que nombran el edificio, y extrae todas sus imágenes (también de PDF). Sin clave y válido para cualquier edificio con Wikipedia. Ningún buscador web responde sin clave desde el servidor (DuckDuckGo: captcha; Mojeek 403; Startpage sin resultados; Marginalia/Yandex sin respuesta).
2. **Tipo de información** por imagen (CLIP sin entrenar): frontal de calle, lateral/trasera, aérea, cenital, maqueta, plano/dibujo, obra, detalle, interior, archivo en B/N. La clase «archivo B/N» se añadió porque sin ella 14 fotos antiguas salían como «maqueta» (comprobado a ojo en 41 imágenes: con el cambio, 5/5 maquetas bien y 0 falsas).
3. **Selección por información nueva**: cada imagen elegida resta valor a las de su mismo tipo y zona; los tipos escasos (maqueta, aérea, cenital, trasera) pesan más que la fachada frontal.
4. **Solo pertinencia alta en la lista.** Las dudosas van aparte (`dudosas_aparte`). Anclas coherentes: un ancla que no se parece a ninguna otra (< 0,78) se descarta (el autobús de 1981, panorámicas con el hotel diminuto). Un título o etiqueta con el nombre ya no basta (Flickr «salut» = cámaras, escultura, limusinas). En artículos, el umbral rebajado (0,75) solo vale para imágenes propias grandes (≥ 600 px): las miniaturas de «edificios relacionados» (416 px) no.

**Resultado (lámina top-40, revisada a ojo):**
| | Antes (v4) | Ahora |
|---|---|---|
| Salut: imágenes ajenas en top-40 | ~12 (autobús, parque, carreteras, otros edificios) → 8 en la v6 | **0** |
| Salut: maquetas del proyecto | 0 | **4** (de cerca con espiral y estanque; conjunto con rampa; emplazamiento con relieve; versión de 18 plantas) |
| Salut: obra / dibujos | 3 / 0 | **6 / 1** (perspectiva) |
| Crematorio: imágenes ajenas | ~2–6 (actos, muro) | **0** |
| Crematorio | — | estructura metálica de las conchas en obra, vistas de todos los lados, detalles |

Tipos en top-40 del Salut: frontal 13, archivo B/N 8, obra 6, maqueta 4, interior 3, cenital 2, detalle 2, dibujo 1, lateral/trasera 1. Útiles 79, dudosas aparte 80.

**Lo que sigue fallando (sin redondear):**
- La **aérea de los años 80** (como la 5.ª de Pablo) queda en *dudosas*: una aérea se parece poco a las fotos de calle (0,70). Las **traseras y laterales** (1.ª y 4.ª de Pablo) siguen casi sin aparecer: 1 en top-40. Hace falta una fuente para ellas (Mapillary con token gratuito, o fotos geolocalizadas por zonas: `zonas.py`).
- Las páginas semilla del Salut salieron bien porque sus Wikipedias enlazan fuentes especializadas; las del crematorio enlazan sobre todo noticias (25 imágenes).
- Los umbrales y las clases se ajustaron mirando estos dos edificios: hay que comprobarlo con un tercero antes de fiarse.

**Para el medidor (qué sacar de cada tipo):** maqueta → proporciones relativas y geometría del remate (sin escala; ojo: puede ser una versión no construida, como la de 18 plantas); aérea/cenital → planta, cubierta y relación con calles (escala con la ortofoto); lateral/trasera → núcleo vertical, alas y alturas de los cuerpos bajos; obra → estructura y número de forjados sin cerramientos; frontal → paso entre forjados del barril.

## 7. Prueba a ciegas: 4 edificios nuevos, solo con el nombre (01/12/2026)

Configuración idéntica para los cuatro: `{"nombre": "...", "max_miniaturas": 600}`. No hay coordenadas, idiomas ni palabras clave escritas a mano. No se tocó nada entre un edificio y otro. Edificios: Torres Blancas (Madrid, 1969), Edificio Narkomfin (Moscú, 1930), Hotel Panorama (Štrbské Pleso, 1970), Edifício Copan (São Paulo, 1966).

**La identidad salió sola en los cuatro:** Wikidata, ciudad, idiomas (es/eu/en, ru/en, sk/en, pt/en), año y arquitecto.

**Fallo encontrado en la 1.ª pasada y corregido** (no es un ajuste de umbrales; es estructural):
- En Torres Blancas la fuente «artículos» trajo 618 imágenes y llenó el cupo de 600 miniaturas, que iba por orden de fuente. La categoría de Commons no llegó a descargarse: 0 anclas, **0 fotos útiles**.
- Ahora las anclas posibles (categoría de Commons y PastVu) entran primero, y el resto de fuentes se alternan por turnos.
- Se repitieron los cuatro con el mismo código. La búsqueda estaba en caché, así que las candidatas son las mismas; solo cambian las miniaturas y la puntuación.

**Recuento a ojo de las 40 primeras** (`lamina_top40.jpg`, fuera del repositorio):

| Edificio | Candidatas | Útiles | Del edificio | Claramente ajenas | Dudosas | Tipos reales vistos a ojo |
|---|---|---|---|---|---|---|
| Torres Blancas | 907 | 200 | ~24 | **~11** (otros edificios de Madrid, uno rojo y azul, oficinas, bloque blanco) | ~5 | 2 aéreas (una en obra), 3 de archivo B/N, jardín de la base, vista bajo los voladizos; **ninguna maqueta ni plano** |
| Narkomfin | 428 | 188 | ~28 | **~6** (edificio de ladrillo rojo, dos pinturas de otros proyectos, calles con autobús o trolebús) | ~6 | 3 de obra, 1 axonometría, 1 plano de emplazamiento, 1 maqueta de la célula, cubierta (3), pasillo, archivo |
| Hotel Panorama | 647 | 92 | ~28 | **~7** (estación, villa, torre curva, hotel antiguo, edificio de madera) | ~5 | 3 aéreas del conjunto, 5 de archivo, 1 hoja de revista con alzados, laterales y traseras |
| Copan | 544 | 225 | ~20 | **~14** (panorámicas de São Paulo, otras torres, paso de cebra, cielo) | ~6 | 1 de obra, ~4 aéreas con el edificio, 2 de archivo |

**Lo que muestra (sin redondear):**
- El resultado **no se sostiene** fuera de los dos edificios con los que se ajustó: 0 ajenas en Salut y crematorio, frente a 6–14 de 40 aquí.
- **Causa principal, en Copan:** la categoría de Commons incluye las **vistas DESDE el edificio** (desde la azotea del Copan). Entran como anclas, y la expansión (> 0,84) arrastra más panorámicas de la ciudad. Además el clasificador de tipos las cuenta como «aérea» o «cenital», así que la puntuación las premia. Las cifras de `tipo_info_top40` del resumen están infladas por esto: no son tipos reales.
- **En Torres Blancas,** los artículos sobre Sáenz de Oiza traen **otras obras del mismo arquitecto** y de Madrid. La coherencia de anclas no basta con una sola palabra clave genérica.
- **En Panorama,** la clave del título es solo «panorama» (palabra común). Entran la estación y otros edificios de Štrbské Pleso.
- **Lo que sí funciona en los cuatro:** salen tipos distintos a la foto de calle (obra, archivo, aéreas, dibujos y, en Narkomfin, una maqueta). Las fuentes se reparten bien (Commons, artículos, PastVu, Flickr).
- **Hosts que fallaron en las cuatro ejecuciones:** api.openverse.org (cupo anónimo agotado, 429 con espera de hasta 32 717 s) y upload.wikimedia.org (429, espera de 600 s, 4 descargas perdidas por edificio). También fallaron webs sueltas de artículos (theguardian.com, g1.globo.com, docomomoiberico.com…; lista en cada `resumen_ciegas_*.json`).

**Siguiente paso propuesto** (no hecho):
1. Excluir de las anclas las vistas desde el edificio: título con «view from», «vista desde», «вид с» o subcategorías «Views from».
2. Exigir que un ancla expandida se parezca a ≥ 2 anclas, no a una sola.
3. No dar puntos de «aérea» a una foto en la que el edificio no domina.
4. Probar después con otros 4 edificios distintos, también a ciegas.

## 8. Pertinencia con DINOv2 y 2.ª prueba a ciegas (01/12/2026)

**Correcciones a la sección 7** (al revisar las fotos con su título delante):
- Mis cuentas a ojo tenían errores en los dos sentidos. En Panorama di por buenos el «Hotel Panorama» de Oberhof, el de Teplice y un sanatorio de Štrbské Pleso: son otros edificios.
- En Copan, «Escadaria do Copan», «Copan em reforma» y una vista de la iglesia de la Consolação sí muestran el Copan.
- Desde aquí cuento siempre con la lámina numerada **y el título** de cada foto.

**Qué se cambió** (desarrollado sobre Torres Blancas, Narkomfin, Panorama y Copan; medido contra las etiquetas corregidas):
- **Antes:** la pertinencia usaba el parecido CLIP. CLIP mide «escena parecida»: una calle de São Paulo pasaba por el Copan (AUC propias/ajenas 0,62–0,86).
- **Ahora:** DINOv2 (facebook/dinov2-small), media de los 3 mayores parecidos con las anclas (AUC 0,80–0,96).
- **Umbral relativo a cada edificio:** percentil 20 del parecido de las propias anclas entre sí. Las anclas también pasan la prueba.
- **Se quitan de las anclas** las vistas «desde» el edificio (por título) y las panorámicas de ciudad (CLIP sin entrenar). En Copan, el AUC sube de 0,70 a 0,80.
- **Lista aparte `por_verificar`:** maquetas, planos, obra y archivo de páginas que nombran el edificio que no pasan por imagen, con su lámina `lamina_por_verificar.jpg`.
- **Probado y descartado** (salía peor):
  - texto «una foto de <nombre>» (AUC 0,29–0,68);
  - SIFT con verificación geométrica;
  - semillas de Wikipedia/Wikidata;
  - coincidencia de parches DINOv2;
  - descartar todas las panorámicas (tiraba el 12–16 % de las aéreas buenas).

**Resultado: fotos ajenas en las 40 primeras** (lámina numerada con título; «dudosas» = el edificio sale pequeño o no es seguro)

| Edificio | Uso | Antes (sección 7) | Ahora | Notas |
|---|---|---|---|---|
| Torres Blancas | desarrollo | ~11 | **1** | queda una página de un libro en PDF; menos aéreas que antes |
| Narkomfin | desarrollo | ~6 | **8** (+2 dudosas) | **empeora**: calles, autobuses y edificios vecinos de PastVu y Commons; el umbral sale bajo (0,49) porque las anclas mezclan archivo y color |
| Hotel Panorama | desarrollo | ~10 (corregido) | **3** (+2) | hotel Panorama de Praga, otro de Novosibirsk, edificio Bata |
| Copan | desarrollo | ~12 | **9** (+4) | siguen colándose vistas desde el edificio y desde el Edifício Itália |
| Nakagin Capsule Tower | **a ciegas** | — | **3** (+5) | autopista de noche, edificio Shochiku, una calle; muchas fotos de interiores de cápsulas (son del edificio, aportan poco para medir) |
| Habitat 67 | **a ciegas** | — | **9** | olas y surfistas del río: la ola se llama «Habitat 67» y está en su categoría; la clave del nombre quedó en «habitat» (se perdió el «67») |
| Casa del Fascio (Como) | **a ciegas** | — | **1** | una vista del Duomo desde dentro del edificio |
| Hotel Jugoslavija | **a ciegas** | — | **2** + 6 renders | los 6 renders son del proyecto que lo sustituye: no sirven para medir el edificio actual; solo 33 útiles (16 anclas) |

**Tipos de información reales vistos a ojo (a ciegas):**
- **Nakagin:** 2 de archivo, 2 planos de la disposición de cápsulas, 1 maqueta en realidad aumentada, cubierta, base y laterales.
- **Habitat 67:** muchas vistas desde el río (alzado completo), 2 de archivo, patios; **sin maquetas, aéreas ni planos** en las 40 primeras.
- **Casa del Fascio:** 8 de archivo, 3 interiores, laterales y trasera; sin planos ni aéreas.
- **Jugoslavija:** 2 aéreas de archivo, postales antiguas, varios lados.
- Las láminas `por_verificar` **no se han revisado todavía**.

**Fallos de identidad vistos en la 2.ª tanda:**
- Habitat 67: clave «habitat» sin el número; ciudad «Ville-Marie», que es el distrito, no Montreal.
- Casa del Fascio: claves genéricas sacadas de los alias («vetro», «fascio»).

**Hosts:** upload.wikimedia.org volvió a dar 429 (espera de 600 s) durante las descargas; api.openverse.org con el cupo agotado.

**Conclusión sin redondear:**
- **Mejora clara:** Torres Blancas, Panorama y Casa del Fascio quedan con 1–3 ajenas de 40.
- **Siguen mal:** Copan (9) y Habitat 67 (9), por lo que trae la categoría de Commons, que no está curada. Narkomfin (8) ha empeorado.
- **A ciegas, en total:** 15 ajenas de 160 (≈ 9 %), más 6 renders de otro proyecto.
- **Siguiente fallo a atacar:** saber si el edificio *está* en la foto, no si la foto se parece a otras de su categoría. El parecido de imagen completa no basta.
