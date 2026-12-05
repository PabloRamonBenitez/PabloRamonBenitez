# Estado y roadmap del producto (rehecho el 04/12/2026; sección 2c añadida el 05/12)

Este documento reúne, en un solo sitio, **lo que ya habíamos hablado** y dónde estamos. Se rehízo a partir de:

- **La conversación completa** (21/11 al 04/12) y las palabras de Pablo en ella.
- **El roadmap anterior (v2, 01/12)**: `ROADMAP.md`; la versión original está en git, commit `5c7f610`.
- **El diagrama anterior, el «Mapa del producto» (01/12)**: arquitectura, línea temporal de 9 pasos, servicios y reparto de modelos. Copia **sin cambios** en `docs/MAPA_PRODUCTO_01DIC.html` (ábrelo en el navegador) y publicado en https://claude.ai/artifact/LGRGJ1PLk8jDN3r1Bnszhw
- **Lo hecho y lo que Pablo fue corrigiendo desde entonces**: `PROCESO_BUSCAMINAS.md`, `SPEC_LECTURA_COMPLETA.md`, `INTERFAZ_BUSCAMINAS.md`, `../casos/PRUEBA.md`.

## 1. El producto, con las palabras de Pablo

**Qué es.** Se dice el nombre de un edificio y sale un **STL** que se ve, se compara con las fotos, se mide y se corrige señalando fotos. Vale para **cualquier** edificio: el Hotel Salut y el crematorio de Kyiv son solo ejemplos (27/11 y 02/12).

**Lo que Pablo fue precisando, en orden:**

| Cuándo | Qué dijo | Qué cambió |
|---|---|---|
| 21–22/11 | «La maqueta del proyecto construido». «Primero plantas, luego volumen». «Compruébalo todo lentamente» | El método de la semana del Salut |
| 22/11 | **La matriz es «como un buscaminas»**: lo que no se sabe es incógnita y no para el trabajo; «acaba en un método exacto por probabilidades»: rangos que se cierran | Hoy se llama **el proceso del buscaminas** |
| 27–28/11 | Dos referencias por medida; «eres el dueño de las holguras y de los planos» | La regla de las dos referencias |
| 29/11 | «El MVP no tenía la IA necesaria y el algoritmo entrenado» | Modelo entrenado de fachadas (SegFormer) |
| 01/12 | **«El producto es el STL, no el agente.»** El agente que él piensa es el de **búsqueda de imágenes** | Un solo agente (buscador). Planos y volumen son una pieza del sistema |
| 02/12 | «Que el programa **entienda de matemáticas** y reconozca formas»; la escala sale de **cualquier objeto reconocible** (personas, coches) | Catálogo de formas; escala con objetos de tamaño conocido |
| 03/12 | «Tienes que coger **TODA la información de cada foto**»; «esto tiene que ser un **proceso**, no una acción» | Lectura completa de cada fuente; el ciclo del buscaminas |
| 03/12 | «No le pidas a la persona que entienda tu nomenclatura»; lo que falta, **dibujado** | La interfaz del proceso: el modelo es el tablero, preguntas visuales |
| 03/12 | «Me da miedo que se centre en dos ejemplos»: un método **para cualquier edificio** | Edificios de prueba fijados antes de construir (`casos/PRUEBA.md`) |
| 04/12 | **Funciones básicas por proyecto**: guardar fotos y trabajos (volúmenes, etc.) para cada proyecto de distintos edificios | Cada edificio es un **proyecto** (ver §2b y etapa P) |

**Reglas que siguen vigentes:** anotar, no corregir el modelo sin permiso; no regenerar todo; lo que no se sabe es incógnita y no frena; las zonas tienen que coincidir entre ellas; «como si trabajases para mí, no al revés».

## 2. El diagrama que ya teníamos, y cómo se lee

Es el «Mapa del producto» del 01/12. Se lee de izquierda a derecha y está hecho para que cada caja diga **qué es, de qué color está y con quién habla**:

```
 TÚ ──nombre──►  AGENTE DE BÚSQUEDA (azul) ◄─responden─  FUENTES QUE CONSULTA
                 1 identifica edificio y época           Wikidata, Nominatim,
                 2 recoge fotos, planos, textos          Commons, PastVu, Flickr,
                 3 filtra y clasifica                    SerpAPI, Wikipedia,
                 4 comprueba que es del edificio         Prozorro, bandeja manual
                 5 elige 30–50                                   
                      │ evidencias                  ┌─ MEDIDOR ENTRENADO ─ ventanas y paso entre plantas
                      ▼                             │
                 ┌──────────────┐  ◄───────────────┼─ PLANOS Y VOLUMEN ─ medidas → planos → STL
                 │  EXPEDIENTE  │  (centro: todo    │
                 │ del edificio │   lee y escribe   └─ COMPROBADOR ─ dos referencias por medida
                 └──────────────┘   aquí)
                      ▲ qué zona no tiene foto (trazos: el buscador se guía por los huecos)
                      │ lo que ves / lo que corriges
                 PANTALLA ◄──── TÚ: ves el STL junto a las fotos, mides, señalas
```

**Cómo leerlo, en cuatro frases:**
1. El **agente de búsqueda** (único agente) recibe el nombre y trae fotos, planos y medidas de las fuentes.
2. Todo lo que encuentra y todo lo que se mide se guarda en el **expediente del edificio**, que es el centro: ninguna pieza habla con otra, todas leen y escriben ahí.
3. Tres piezas trabajan sobre el expediente: el **medidor entrenado** (mide en fotos), **planos y volumen** (construye el STL) y el **comprobador** (exige dos referencias).
4. La **pantalla** enseña el STL con las fotos y devuelve al expediente lo que tú señalas. La línea a trazos es el cambio clave: el buscador deja de buscar «ángulos» en abstracto y busca **la zona que aún no tiene foto**.

**Estado de cada caja: el 01/12 y hoy**

| Caja | 01/12 | Hoy (04/12) |
|---|---|---|
| Agente de búsqueda, pasos 1–3 | hecho | hecho |
| Agente, paso 4 (¿es del edificio?) y 5 (elegir 30–50) | a medias | a medias; **no recibe órdenes del tablero** |
| Fuentes | hecho | hecho; añadidas ortofoto (Esri, Bing) y la web de geometría de las conchas |
| **Expediente** (centro) | **no existía** | **hecho**: carpeta por edificio, formato v1, Salut y crematorio |
| Medidor entrenado | hecho (1 de 40 medidas) | parado; sirve para una medida del Salut |
| **Planos y volumen** | solo Salut, a mano | **parte**: el volumen se construye **desde el expediente**, con formas matemáticas. Salut: coincide 0,775 con el modelo verificado (bloque extruido: 0,355). Crematorio: tosco, no se parece aún |
| **Comprobador** | solo Salut | **hecho y genérico**: 35 de 40 con dos referencias; 12 decisiones cerradas; regresiones 10 de 12; **medidas como rangos con minas** |
| **Pantalla** | visor + medir | **a medias**: zonas, fotos, marcas, modelo 3D pintado por estado, **lectura del programa dibujada sobre la foto**, subir fotos a mano, escala con objetos. **Falta la interfaz del proceso** (parejas, minas, diario) |
| *(nuevo)* Leer entera una foto | — | **a medias**: vista desde arriba sí (anillos, rectas, ejes); desde el suelo no |
| *(nuevo)* Situar una foto | — | **a medias**: funciona en escenas sintéticas; **el único intento real falló** |
| *(nuevo)* Emparejar entre fuentes, propagar, ciclo | — | **no existe** |

### 2b. Diagrama de hoy

`docs/MAPA_PRODUCTO_04DIC.html`: el mismo diagrama con el estado de hoy. Añade arriba la barra de **PROYECTOS** (un edificio = un proyecto, con todo lo suyo dentro) y la caja del **ciclo del buscaminas**.

**Proyectos: qué hay hoy**

| Función básica | Hoy |
|---|---|
| Un proyecto por edificio, con su carpeta de datos | **Sí**: `casos/<edificio>/` (Salut, crematorio) |
| Guardar las fotos de cada proyecto | **Parcial**: las fotos de terceros **no entran en el repositorio** (reglas de licencia); viven en un almacén privado fuera de él. Las que sube la persona van al artefacto de esa página, y a mano las traigo al expediente |
| Guardar los volúmenes y planos | **Parcial**: el STL se regenera y se sobrescribe; solo hay versiones por el historial de git |
| Lista de proyectos, abrir, crear uno nuevo, duplicar, archivar | **No existe** en la pantalla (una página publicada por edificio) |
| Versiones de cada volumen con su fecha y qué medida las cambió | **No existe** |
| Guardar el trabajo de la persona (marcas, parejas confirmadas, decisiones) | **Sí** para marcas y fotos subidas (base de datos de la página); decisiones y diario, en el expediente |

### 2c. Diagrama de hoy (05/12) y auditoría de rumbo

`docs/MAPA_PRODUCTO_05DIC.html` (imagen: `docs/ARQUITECTURA.png`). **Este diagrama es la referencia principal del producto.** Todo trabajo se
sitúa en una de sus cajas o flechas; si hace falta una caja nueva se añade AL DIAGRAMA (copiando el anterior y actualizándolo, nunca
dibujando otro) y se dice por qué. Si algo no cabe en el diagrama, es una señal de que nos estamos saliendo del camino.

**Caja por caja: qué se ha hecho y cuánto nos hemos desviado**

| Caja o flecha | 04/12 | Hoy (05/12) | ¿En el camino? |
|---|---|---|---|
| Proyectos (barra de arriba, etapa P) | a medias | a medias: tres carpetas, un comando por proyecto; **sin lista ni versiones en pantalla** | **Parada.** Estaba marcada «va pronto» y no se tocó |
| Agente de búsqueda, pasos 1–3 | hecho | hecho, sin cambios | Sí |
| Agente, paso 4 (¿es del edificio?) | a medias | a medias, sin cambios | Parada |
| Agente, paso 5 (elegir) | a medias | **hecho**: elige la fuente que da cada dato antes y mejor | Sí |
| Flecha tablero → buscador (etapa F) | sin conectar | el tablero ya escribe qué pedir; **nunca se ha lanzado** (es de pago; decide Pablo) | A medias |
| Expediente → **Tablero** (el centro) | hecho | hecho y mucho más fuerte: relaciones, niveles de lo grande a lo pequeño, épocas, auditado | Sí; es donde más se ha avanzado |
| Medidor entrenado → **Lectores** (etapas B, C, D) | parado | el agente señala y el algoritmo mide. Con material real: plano acotado, caja en esquina, contorno redondo. Solo con edificio inventado: situar, sombras, mismo punto, círculos planos | Sí, pero **demasiado ancho**: seis lectores empezados, tres sin probar en real |
| Planos y volumen (etapa H) | STL a mano | planta, sección y alzado y volumen de piezas simples salen solos del tablero | Sí |
| Comprobador | hecho | hecho; la auditoría quitó cierres falsos (Salut: de 19 a 10 cerrados) | Sí |
| Ciclo buscaminas → **La pasada** (etapas A, E) | no existía | **existe**: un comando dice qué toca, con qué fuente y encargo, o dónde se para | Sí |
| **Motor de forma** (caja nueva) | — | vídeo → cámaras funciona; superficie y malla probadas fuera del repositorio | **Caja añadida** porque Pablo pidió el volumen fiel, no de piezas simples. Se construyó sin ponerla antes en el diagrama: ese fue el fallo |
| Flecha tablero ↔ motor de forma | — | no existe | Es lo siguiente |
| Pantalla (etapa G) | a medias | planos del tablero, relaciones, encargos, niveles; **modelo 3D antiguo; un solo edificio; sin «¿es lo mismo?», minas ni diario** | **Casi parada** |

**Actualización de la tarde del 05/12 (cajas «motor de forma» y su flecha con el tablero):** el motor de forma ya está en el repositorio,
`proceso/forma.py`, con 11 pruebas sobre una escena inventada (esfera sobre suelo): profundidad entre dos fotos, fusión, malla que no
inventa lo que no se vio, poner de pie, medir y escala con contraste. Probado con un plano real del vídeo del segundo edificio: 63
fotogramas → 30 mapas de profundidad, todos con error de control del 0,5 %, 7,4 millones de puntos en 32 segundos; puesta de pie, la
vertical queda a 6° de la que el auditor sacó a mano, y los alzados muestran el edificio reconocible. **Lo que falta en la flecha:**
separar el edificio de su entorno (hoy largo y ancho miden toda la escena, árboles incluidos, y no sirven para contrastar); comprobar
esos 6°; juntar varios planos del vídeo; y los planos desde la malla.

**Segunda actualización del 05/12 (misma caja y misma flecha):** `proceso/forma.py` tiene ya 15 pruebas. Añadido: la vertical la fijan
las cámaras cuando rodean el edificio (un terreno en cuesta ya no la tuerce; si casi no giran se avisa de que no es fiable);
`donde_miran` y `sujeto` separan el edificio de lo que lo rodea; `corte` saca planta y sección de la malla. Con el plano real: vertical
a 3,6° de la del auditor; edificio aislado de unos 34 × 32 m con la escala sacada del alto (16–19 m), coherente con los ~27 m entre
salas del tablero pero **sin contrastar todavía con una segunda medida**; malla de 1,4 millones de triángulos; los cortes dan trozos del
perfil de las conchas, **no un plano legible**: con un solo plano de 7 s solo se ve una cara. Falta: juntar todos los planos del vídeo,
cortar vídeo y colocar cámaras dentro del repositorio, y limpiar los cortes para dibujarlos con el criterio de trazo del tablero.

**Tercera actualización del 05/12 (misma caja):** 17 pruebas en `proceso/forma.py`. La pareja de cada foto se elige ahora por
geometría (`parejas`): desplazada de lado, a distancia útil, mirando parecido; ya no por orden. Motivo, visto en el vídeo real: de cinco
tomas reconstruidas juntas, dos son vuelos de frente hacia el edificio y una es un giro sin desplazarse, y ninguna de las tres puede
medirse consigo misma. Con las cinco tomas: 29 fotos con pareja (error de control 0,3–0,5 %), 22 sin pareja, 7,1 millones de puntos;
edificio aislado de 33 × 27 m (con una sola toma salían 34 × 32); en los cortes ya se leen los arcos de las conchas. **Sigue faltando:**
las otras cuatro reconstrucciones del vídeo están sueltas (no comparten fotos con esta) y no se han unido; el corte del vídeo y la
colocación de cámaras siguen fuera del repositorio; la escala solo viene del alto.

**Cuarta actualización del 05/12 (misma caja): unir los trozos del vídeo. Hecho el método, NO conseguido con el material real.**
Dos vías, las dos en el repositorio con pruebas sobre edificio inventado (20 pruebas en `forma.py`, 4 en fotogrametría):
`forma.casar` (por la forma: las dos nubes de pie, se busca giro, tamaño y posición; avisa si es ambiguo o no fiable) y
`fotogrametria.paso_por_puntos` + `puntos_comunes` (por los puntos del espacio que las fotos de un trozo y otro ven en común, tolerando
un 40 % de emparejamientos falsos). Con las cinco reconstrucciones del vídeo real: por la forma, las dos intentadas salen «no fiable»
(encaje 0,27 y 0,06) y el sistema se niega a unirlas, que es lo correcto; la causa está antes: una nube es una vista a plomo de toda
la plaza, donde separar el edificio falla, y la otra casi no tiene edificio. Por puntos comunes: entre los diez pares de trozos solo
hay 5 emparejamientos en total; las fotos de tomas distintas apenas se casaron entre sí (lados y zoom muy distintos, y solo se probó
una de cada tres fotos). **Lo siguiente aquí:** casar las fotos entre tomas con más intención (todas con todas las de vista parecida,
no una de cada tres) y repetir; y separar el edificio en vistas a plomo usando la altura, no solo la mancha en planta. `de_pie` acepta
ya vistas a plomo de dron (avisando de que no es fiable).

**Quinta actualización del 05/12: cambio de método en el motor de forma, a propuesta de Pablo.** Hasta aquí se levantaba todo de
golpe y se comprobaba al final; los fallos salían tarde y lejos de su causa. Ahora es **descubrir un poco, comprobar, y otra vez**
(`forma.crecer`): cada toma se levanta sola; la mejor es el núcleo y se contrasta con el tablero; las demás entran de una en una solo
si se pueden colocar, si su superficie y su dibujo coinciden con lo ya levantado donde solapan (`forma.coincide`) y si el conjunto
sigue cuadrando; lo apartado guarda su motivo y se reintenta cuando el núcleo crece; todo queda en un diario en palabras. Es la flecha
tablero ↔ motor de forma usada en cada paso, igual que «la pasada» del tablero. Probado con tomas inventadas (entra lo bueno, se aparta
una toma con un 5 % de error de tamaño y otra sin enlace). **Falta probarlo con el vídeo real**, que necesita cada toma reconstruida
por separado y los enlaces entre tomas. También en el repositorio: `fotogrametria.tomas` corta un vídeo en tomas (en un clip real da
los mismos cortes que el auditor sacó a mano).

**Sexta actualización del 05/12: el crecimiento por pasos, con el vídeo real.** Casando todas las fotos con todas, la reconstrucción
junta 83 fotos de 8 tomas en un solo trozo. `forma.crecer` sobre él: 4 tomas no dan superficie solas (vuelos de frente y un giro);
el núcleo (la toma lateral larga) pasa la comprobación contra el tablero (31 × 27 m con el alto de las salas; cabe entre los 27 m que
separan las salas y los 76 m de la plaza); una segunda toma entra (solapa el 100 %, coincide el 97 %) y el conjunto sigue cuadrando
(31 × 28 m); **las dos tomas a plomo se apartan: su superficie solo coincide un 40 % con la ya levantada.** Es decir, la reconstrucción
«de golpe» las había colocado mal y las habría fundido en silencio; el método por pasos lo detecta y dice cuál y por qué. Pendiente:
recolocar las tomas apartadas contra el núcleo (no contra todo), dar pareja a las tomas de frente con fotos del núcleo, y una segunda
medida del tablero para la escala.

**Los nueve pasos del usuario, hoy:** 1 nombre: sí, a mano · 2 el agente busca: a medias, igual que el 04/12 · 3 aceptas y añades: se sube, no
hay aceptar/rechazar · 4 dividir en piezas: lo escribe quien prepara el caso, no sale solo · 5 medir y dibujar planos: **sí desde el tablero** ·
6 volumen: de piezas simples sí; fiel, no · 7 comparar modelo y fotos: sin cambios · 8 corregir solo: la pasada recalcula todo; no avisa ·
9 medir y descargar: planos en pantalla sí; descarga no.

**Etapas del roadmap:** P sin empezar · A hecha · B a medias (una lectura real buena de caja y otra de contorno; situar, solo inventado) ·
C a medias por otra vía (encargos al agente en vez de leer la foto entera) · D solo con edificio inventado · E hecha (la pasada), sin diario
propio · F preparada, sin lanzar · G a medias · H hecha para piezas simples · I al final.

**Cuánto nos hemos separado del camino, sin maquillar**

1. **Todo el trabajo se fue a la columna derecha** (tablero, lectores, comprobador). La izquierda (buscador), la de arriba (proyectos) y la
   de abajo (pantalla, que es por donde Pablo ve y corrige) están casi como el 4 de diciembre. El circuito completo del diagrama, de «Tú»
   a «Pantalla» y vuelta, **no se ha recorrido entero con ningún edificio**.
2. **Se abrieron lectores de más.** Sombras, mismo punto entre fotos, círculos planos y tallar con siluetas se quedaron en edificio
   inventado. Cada uno era razonable; juntos son dar vueltas. Regla desde hoy: no se abre un lector nuevo mientras haya uno sin probar
   con material real.
3. **El motor de forma se construyó fuera del diagrama y fuera del repositorio.** Es necesario para el volumen fiel, pero al no estar en
   el diagrama no se vio que faltaba su flecha con el tablero, y se trabajó dos días sin unirlo a nada.
4. **Se dejó de mantener el diagrama.** Del 4 al 5 de diciembre la documentación creció por su cuenta (dos auditorías, cola de 35 puntos,
   una guía de relevo) sin referirse a él. Ahí es donde se pierde el rumbo.

**Lo siguiente, dicho con el diagrama** (sustituye a la sección 8):

1. Caja **Motor de forma**: traerla al repositorio con pruebas, para que pase de ámbar a verde.
2. Flecha **tablero ↔ motor de forma**: la malla de pie y en metros, contrastada con las medidas del tablero. De ahí, **Planos y volumen** desde la malla.
3. Caja **Pantalla**: enseñar la malla y el modelo nuevo; lista de proyectos (etapa P en su mínimo).
4. Flecha **tablero → buscador** (etapa F): lanzarlo con lo que pide el tablero, cuando Pablo lo autorice.
5. **Lectores**: probar con material real los tres que solo tienen edificio inventado, o retirarlos. Ninguno nuevo.
6. Recorrer **el circuito entero** con un edificio, y después la prueba a ciegas (etapa I).

## 3. La línea temporal del usuario (9 pasos) y dónde está cada uno

La del mapa del 01/12, con su estado hoy:

| # | Quién | Paso | Hoy |
|---|---|---|---|
| 1 | Tú | Escribes el nombre del edificio (y la versión) | Sí, a mano en el expediente |
| 2 | Agente | Busca y te enseña 30–50 fotos, planos y medidas | A medias (funciona; falta medir fotos ajenas) |
| 3 | Tú | Aceptas, rechazas y añades las tuyas | **A medias: ya puedes subir fotos** a la pantalla (no hay aceptar/rechazar) |
| 4 | Sistema | Propone «el juego» del edificio y lo divide en zonas | No existe (las zonas del Salut se importaron; el crematorio tiene 3 partes) |
| 5 | Sistema | Mide en las fotos y dibuja plantas, secciones y alzados | A medias: lee la vista de satélite sola; el resto a mano |
| 6 | Sistema | Levanta el volumen y genera el STL | **A medias: lo construye desde el expediente** (representación escrita por mí) |
| 7 | Tú | Comparas el modelo con las fotos y señalas lo que no cuadra | A medias: foto y modelo, marcar y medir; **«desde el mismo punto» solo en 1 foto del Salut** |
| 8 | Sistema | Corrige, comprueba todo otra vez, te avisa una sola vez | A medias: comprueba y caduca; **no se corrige solo** |
| 9 | Tú | Mides y descargas | A medias: STL y medir sí; planos no |

**Lo que cambia con el buscaminas:** los pasos 4 a 8 dejan de ser una cadena que se recorre una vez y pasan a ser **un ciclo** que se repite solo cada vez que entra una fuente nueva (`PROCESO_BUSCAMINAS.md`).

## 4. El método de la semana del Salut (11 fases) y sus fallos, con su estado

| Fase | Qué se hace | Estado en el producto |
|---|---|---|
| 0 Identificar | Edificio, versión, época | Edificio y versión en el expediente |
| 1 Reunir evidencias | Fotos, satélite, planos, documentos | Buscador; ortofoto; documentos (Prozorro, web) |
| 2 Entender la composición | El «juego» del edificio | **Sin hacer** (lo escribo yo en `representacion.json`) |
| 3 Zonas y juntas | Zonas con nombre y juntas | Salut importado; crematorio: 3 partes |
| 4 Planimetría antes que volumen | Plantas, secciones, alzados, cuadro de cotas | Cuadro de cotas sí; planos del Salut a mano |
| 5 Pasadas | Comparar cada zona con **todas** sus fotos | Matriz viva (Salut) |
| 6 Dudas | Aislar, hipótesis dibujadas | **Parcial**: el modelo pintado; sin cola de dudas |
| 7 Medidas firmes | No se pisan | **Hecho**: regla de dos referencias, rangos, decisiones cerradas |
| 8 Volumen | Solo lo comprobado | **Hecho**: pieza con supuestos marcados en rojo |
| 9 Revisión absoluta | Dos referencias por medida | Hecho (Salut 35 de 40) |
| 10 Salidas | STL, planos | STL sí; planos no |

| Fallo de la semana | Remedio previsto | Estado |
|---|---|---|
| Reaparecían errores ya corregidos | Decisiones cerradas como comprobaciones | **Hecho** (12 decisiones; regresiones 10 de 12) |
| Se miraba solo la última foto | La zona abre todas sus fotos | **Hecho** (matriz del Salut) |
| La matriz no se mantenía | Caduca sola | **Hecho** |
| Se pisaban datos firmes | Jerarquía de evidencias | **Hecho** (regla estricta, rangos) |
| Se corregía en vez de anotar | Minas anotadas | **Hecho** en rangos; falta el «antes y después» en bloque |
| La memoria se perdía | Todo en el expediente | **Hecho** |
| Dudas solo con texto | Zona marcada y opciones dibujadas | **Parcial** |
| Se preguntaba lo que no tocaba | El sistema decide lo técnico | Regla vigente |
| Láminas antiguas reenviadas | Solo lo generado del estado actual | Sin hacer |
| Regenerar todo | Rehacer solo lo que depende | Sin hacer |
| Cámaras a ojo | Proporciones y puntos fijos | **Parcial** (situar fotos) |
| Cosas inventadas | Tres niveles: comprobado, supuesto autorizado, inventado | **Parcial** (verde, ámbar, rojo en la pantalla) |
| Confusión de sitios | Un solo sitio | **Parcial** (la pantalla) |

## 5. El roadmap anterior (v2, 01/12) y cómo acabó cada paso

| # | Paso | Terminó con |
|---|---|---|
| 0 | Orden del repositorio | **Hecho** (`producto/` ordenado, sin borrar) |
| 1 | Expediente + comprobador genérico | **Hecho**: 39 de 40 con la regla anterior; con la **regla estricta que Pablo aprobó, 35 de 40** |
| 2 | Matriz viva | **Hecho**: reproduce las 1.015 celdas; con el modelo de hoy caducan 56 |
| 3 | Tablero mínimo | **Hecho con límites** |
| 4 | Prueba de regresiones | **Hecho: 10 de 12** (no detecta la banda 9,45 ni la pirámide de la visera) |
| 5 | Representador: torre del Salut desde su expediente | **Hecho: 0,775** (objetivo: más de 0,36). Con la planta del modelo verificado; la torre sola: 0,697 |
| 6 | Segundo edificio de punta a punta (crematorio) | **Primera pasada, no terminada**: 13 medidas (1 con dos referencias, 10 con una, 2 supuestas); el 3D no se parece; planta medida en ortofoto, no por Pablo |
| 7 | Edificio a ciegas con medidas publicadas | **Pendiente**: ahora son **cuatro** (Instituto de Kyiv, Torres Blancas, Narkomfin, Casa de las Flores), fijados |
| 8 | Opcionales (planos, GPU, fabricación) | Pendiente |

Además, desde el 01/12: la **visera del Salut se midió y se cambió a 12,23 m** en `maqueta_salut/cotas.py` y se regeneraron todos los STL; en el Salut el proceso de rangos encontró **una mina nueva** (radio del tambor).

## 6. Lo que se añadió después: el proceso del buscaminas

El roadmap v2 llegaba hasta «un segundo edificio». Lo que Pablo pidió después lo convierte en un **proceso que no para**, y es lo que falta para que el paso 6 sea un producto y no un caso hecho a mano. Hoy lo que el programa lee solo llega al modelo si lo paso yo a mano.

**El ciclo** (`PROCESO_BUSCAMINAS.md`): leer entera cada fuente → situarla → emparejar sus elementos con los del edificio → cruzar rangos (abrir casillas) → propagar por las reglas (mismo elemento, centros comunes, juntas, simetrías, normas de la época) → caducar lo que cambió → elegir la siguiente jugada → anotar en el diario. Se dispara con cada fuente nueva.

**La siguiente jugada**, de barata a cara: usar lo ya leído → leer una fuente que se tiene → el buscador trae la foto que falta → pedírsela a Pablo, **dibujada**, solo si lo demás no da nada.

### Roadmap actual (etapas A–I)

Cada etapa termina con una prueba, no con una opinión.

| | Etapa | Terminada cuando | Estado |
|---|---|---|---|
| P | **Proyectos** (función básica): lista de proyectos, crear uno desde un nombre, guardar fotos y trabajos de cada uno, versiones de los volúmenes | Se abre un edificio nuevo desde la pantalla, se suben fotos, y el volumen queda guardado con su fecha y versión anterior | **Sin empezar; va pronto, porque sin ella no hay producto con varios edificios** |
| — | **Paso 0 del proceso**: edificios de desarrollo y de prueba fijados; prueba contra nombres de edificios en el código | Fijado; la prueba pasa | **Hecho** |
| — | **Medidas como rangos** | Salut: 34 cerradas, 5 abiertas, 1 mina | **Hecho** (falta el margen propio de cada lectura) |
| — | **Leer entera la vista de satélite** (primera parte) | Anillos, rectas, ejes en el expediente y en la pantalla | **Hecho** (faltan sombras, coches, simetrías, quitar ruido) |
| A | **Cerrar el lazo en pequeño**: emparejar un elemento entre dos fuentes y que su medida pase **sola** a dos referencias | En escena sintética y en un caso real, sin intervención | **Hecho en versión mínima (04/12)**: `proceso/ciclo.py`. Solo empareja anillos de vistas desde arriba. En el crematorio, el radio de la plataforma pasó solo de una a dos fuentes (Esri y Bing) |
| B | **Situar fotos reales** (elegir el método de cada foto; descartar pronto las que no valen) | Tres fotos reales situadas con error conocido | A medias (falló el primer intento; sintético sí) |
| C | **Leer entera una foto desde el suelo** (personas y coches incluidos) | Inventario de los dos edificios, con su tasa de falsos | Sin empezar |
| D | **Completar la lectura desde arriba** (sombras, coches, simetrías, ruido) | La carretera deja de salir como anillo; una altura por sombra | Sin empezar |
| E | **Propagar y ciclo con diario** | Añado una foto y el diario cuenta solo qué cambió | Sin empezar |
| F | **Buscador dirigido por el tablero** | Trae una foto pedida y esa foto cierra una medida | Sin empezar |
| G | **La interfaz del proceso** («¿es lo mismo?», decidir una mina, diario, corregir el inventario, petición dibujada) | Pablo cierra una mina y confirma una pareja sin leer un código | Especificada; parte construida |
| H | **Del rango al modelo sin manos** (hoy la representación la escribo yo) | El modelo se regenera solo al cerrarse una medida | Sin empezar |
| I | **Prueba a ciegas** (= el paso 7 de antes): código congelado, los cuatro edificios una sola vez | Informe con aciertos, errores frente a medidas publicadas y preguntas hechas | Al final |

Orden: A → B → C → D → E → F; la G en paralelo desde la A (cada capacidad entra en la pantalla en cuanto existe); la H tras la E; la I la última.

## 7. Por dónde vamos, sin maquillar

**Funciona:** el expediente y su comprobador; las medidas como rangos; el volumen del Salut desde su expediente (0,775); la lectura de una vista de satélite; el catálogo de formas matemáticas (8 formas reconocidas con ruido); la pantalla con el modelo pintado, la lectura sobre la foto y la subida de fotos; 62 pruebas automáticas.

**No funciona todavía:**
- **El lazo está sin cerrar:** emparejar, propagar y el ciclo no existen.
- **Situar una foto real falló** (gran angular sin verticales): la altura de las salas salía entre 9 y 18 m.
- **El crematorio no se parece:** las salas son conchas de cono y el modelo son troncos macizos; faltan aletas, marco y portón.
- **El modelo entrenado** (fachadas) está parado y solo mide una medida del Salut; no sirve en el crematorio (no hay ventanas ni plantas).
- **El buscador** no recibe órdenes del tablero.
- **Nada se ha probado con un edificio que no se haya mirado.**

## 8. Lo siguiente

0. **Etapa P (proyectos)**, al menos su mínimo: una carpeta de proyecto con fotos propias y volúmenes versionados, y la lista en la pantalla.
1. **Etapa A**: guardar los elementos reales del edificio (`fisicos.json`) y la regla «mismo elemento en dos fuentes»; **margen propio de cada lectura** (píxeles, escala, objeto de escala).
2. **Caso real**: situar las fotos del crematorio de lente normal (la frontal con personas y la lateral de 2013, con las verticales del portón) y emparejar el anillo de la vista de satélite con ellas.
3. **Pantalla**: la primera pregunta «¿es lo mismo?».
4. Solo después, rehacer las salas con sus arcos y aletas reales.

## 9. Qué modelo usar (sin cambios, del `ROADMAP.md` §9)

Comprobar con código; empezar por el barato y subir solo si la prueba falla dos veces; Fable solo para decidir y desatascar; Haiku para lo que se repite por foto. Código y pruebas: Sonnet. Diseño del formato y del proceso: Opus. El gasto real de cada paso sigue **sin medirse**.

## 10. Riesgos y decisiones de Pablo pendientes

- **Situar fotos reales** es lo más frágil: si la etapa B no sale, el proceso dependerá de que Pablo marque verticales o parejas a mano, y habría que decirlo así.
- **Afinar para dos edificios**: lo controla la etapa I; Pablo puede cambiar los edificios de prueba **antes** de congelar el código.
- **Formas complejas**: la etapa H decide si el modelo sale solo o con ayuda de una persona.
- **Dos sesiones en la misma rama** (esta y la de la maqueta del Salut): traer los cambios antes de subir.
- **Pendiente de aprobar por Pablo**: `SPEC_LECTURA_COMPLETA.md`, `PROCESO_BUSCAMINAS.md`, `INTERFAZ_BUSCAMINAS.md` y la lista de edificios de prueba (`casos/PRUEBA.md`).
