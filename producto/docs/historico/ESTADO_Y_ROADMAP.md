# Estado y roadmap del producto (rehecho el 04/12/2026; sección 2c añadida el 05/12)

> **Desfasado desde el 07/12/2026: no fiarse.** Cómo es el producto hoy está en `docs/ARQUITECTURA.md`, que se carga solo en cada sesión. Lo que se va a hacer está en los specs (`specs/README.md`).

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
| Proyectos (barra de arriba, etapa P) | a medias | a medias: tres carpetas, un comando por proyecto (que ya incluye la forma: `--forma`); **sin lista ni versiones en pantalla** | **Parada.** Estaba marcada «va pronto» y no se tocó |
| Fuentes | hecho | hecho; **el vídeo es ya una clase de fuente** («recorrido»); el del segundo edificio está registrado (solo su ficha) | Sí |
| Agente de búsqueda, pasos 1–3 | hecho | hecho, sin cambios | Sí |
| Agente, paso 4 (¿es del edificio?) | a medias | a medias, sin cambios | Parada |
| Agente, paso 5 (elegir) | a medias | **hecho**: elige la fuente que da cada dato antes y mejor | Sí |
| Flecha tablero → buscador (etapa F) | sin conectar | el tablero ya escribe qué pedir; **nunca se ha lanzado** (es de pago; decide Pablo) | A medias |
| Expediente → **Tablero** (el centro) | hecho | hecho y mucho más fuerte: relaciones, niveles de lo grande a lo pequeño, épocas, auditado | Sí; es donde más se ha avanzado |
| Medidor entrenado → **Lectores** (etapas B, C, D) | parado | el agente señala y el algoritmo mide. Con material real: plano acotado, caja en esquina, contorno redondo y **abatir una fachada** (entra al tablero). Solo con edificio inventado: situar, sombras, mismo punto, círculos planos | Sí, pero **demasiado ancho**: siete lectores empezados, tres sin probar en real |
| Planos y volumen (etapa H) | STL a mano | planta, sección y alzado y volumen de piezas simples salen solos del tablero | Sí |
| Comprobador | hecho | hecho; la auditoría quitó cierres falsos (Salut: de 19 a 10 cerrados) | Sí |
| Ciclo buscaminas → **Buscaminas** (etapas A, E; en el diagrama del 04/12, «CICLO BUSCAMINAS») | no existía | **un solo cerebro** (`proceso/buscaminas.py`): para cada dato que falta, la siguiente jugada. De ahí salen la pasada (`--que-toca`), las peticiones al buscador (`jugadas.json`) y los encargos al agente (`encargos.json`: qué señalar, dónde contestar y cómo); diario de cada pasada (`diario.json`). **La respuesta la da a mano** una persona o un modelo; la vuelta se lanza sola cuando llega (`--vigilar`) | Sí. Estuvo partido en tres sitios que se contradecían (auditoría 4); unido el 05/12 por la noche |
| **Motor de forma** (caja nueva) | — | **en el sistema, con pruebas**: vídeo → tomas → fotos → cámaras → superficie por pasos, comprobando cada paso; lo lanza el comando del proyecto. Con el vídeo real: ver abajo | **Caja añadida** porque Pablo pidió el volumen fiel. Se construyó primero fuera del diagrama (ese fue el fallo) y ya está dentro |
| Flecha tablero ↔ motor de forma | — | **existe en código, en los dos sentidos** (`proceso/levantar_forma.py`). Probada de punta a punta con edificio inventado: la forma cierra en el tablero un alto que solo daba un alzado. En el segundo edificio no puede contrastar todavía: sus cotas son solo supuestos | Sí |
| Pantalla (etapa G) | a medias | planos del tablero, relaciones, niveles, lo que dice la forma; **lo que toca ahora, los encargos que esperan respuesta (qué señalar y dónde contestar) y la última vuelta con lo que la lanzó**; modelo 3D antiguo; un solo edificio; sin «¿es lo mismo?» | A medias |

**El buscaminas sin vídeo, paso a paso.** Es el camino principal: no siempre habrá vídeo. El motor de forma es un añadido para cuando
lo hay. Estado del 05/12 por la noche, comprobado ejecutando los tres edificios:

| Paso del ciclo | Dónde | ¿Funciona? | ¿Unido al siguiente por código? | Con material real |
|---|---|---|---|---|
| 1. Fuentes y su clasificación | `fuentes.json`; encargo «clasificar» → respuesta en `clasificacion.json` | Sí | Sí: la respuesta entra sola en la vuelta siguiente, con lo que no cabe en el vocabulario rechazado y dicho | 15 fuentes del primer edificio clasificadas por un modelo; quedan 32 + 7 por clasificar |
| 2. Lectores: lo que se lee o se señala en cada fuente | leer un dibujo, medir desde arriba, caja en esquina, contorno redondo, situar, abatir | Sí | El lector, sí; **quien señala lo hace a mano** (persona o modelo) | Dibujo, vistas desde arriba, caja y abatimiento (tercer edificio); contorno (primero); situar, ninguna |
| 3. Tablero: cruzar rangos, propagar, contradicciones, épocas | `proceso/tablero.py` | Sí | Sí | Los tres edificios |
| 4. La siguiente jugada de cada dato | `proceso/buscaminas.py` | Sí: no pide lo que no hace falta y exige que la segunda fuente sea independiente | Sí | Los tres edificios |
| 5. Encargo al agente | `encargos.json` | Sí, para las seis herramientas y para clasificar; también se puede contestar «aquí no se puede», con su motivo (`no_se_puede.json`) | Se escribe solo; **se contesta a mano** | Tercer edificio: contestados todos los que tenían su imagen en esta sesión (ver abajo) |
| 6. Respuesta → tablero | el archivo de cada herramienta (`planos.json`, `abatimientos.json`, `cajas.json`, `anillos.json`…) | Sí: el algoritmo la mide y la acepta, o la rechaza con su motivo; una rechazada no se vuelve a pedir con esa foto | Sí: la vuelta siguiente la lee | Tercer edificio: el alzado, aceptado; la foto aérea de 1971, rechazada; contorno del primero, aceptado |
| 7. Otra vuelta | `python -m proceso.proyecto casos/<x> --vigilar` (o `--si-hay-cambios`) | Sí | **Sí: se lanza sola cuando llega una respuesta o una fuente nueva**, y el diario dice qué la lanzó | Los tres edificios |
| 8. Diario | `diario.json` | Sí: qué dato se sabe o se cierra, qué contradicción aparece, qué ha entrado y de qué lector | Sí, en cada vuelta | Los tres edificios |

**Encargos reales contestados (05/12, noche), tercer edificio.** Mirando cada imagen, como haría el agente:
- **El alzado** (la entrada y la banda entre plantas, señaladas en el dibujo): entran 15 medidas y **desaparece la contradicción** de
  la banda. No la causaba la obra: la causaba la lectura a mano anterior del alzado, que tomó la línea de la marquesina por el borde de
  la banda. Señalado como pide el encargo, el alzado da 5,40–5,64 m y la foto abatida 3,50–6,07 m: cuadran.
- **La foto aérea de 1971** (el bloque bajo en esquina, sobre la copia sin espejo): **el algoritmo la rechaza** («pocas líneas para
  fijar la fuga»); queda en el diario y el buscaminas pasa a otra fuente.
- **«No se puede», con su motivo**, en cuatro casos (la torre en la vista de satélite de hoy y en la huella del mapa, el bloque en una
  foto de canto, la torre en la foto aérea, cuyo pie tapa el bloque). El buscaminas pasa cada vez a la siguiente fuente.
- Queda **un encargo**: situar la torre en la foto aérea en blanco y negro de Pablo, que no está entre los archivos de esta sesión.
- Al contestar de verdad salieron **seis fallos del buscaminas** que con edificios inventados no se veían (abatir o medir en esquina
  como «segunda fuente» cuando su referencia sale del mismo alzado; medir en esquina lo que está en una fachada; no poder decir «no
  se puede»; volver a pedir lo rechazado…). Están corregidos, cada uno con su prueba.
- En el primer edificio, los contornos que pide en sus fotos antiguas necesitan una precisión de 2–3 píxeles que esas fotos no dejan
  señalar con seguridad: quedan para una pasada con más cuidado (o con ampliación en la pantalla).

**Segundo edificio (05/12, noche).** Clasificadas todas sus fuentes (cuatro fotos estaban dos veces, con dos nombres: quedan unidas como
una sola fuente). Medidos en las ortofotos el centro de la plataforma y el ancho de la plaza, con margen honesto. El largo de las salas y
las alturas de la plaza y la plataforma **no salen de las fotos que hay** (desde arriba la cubierta en concha vuela; en las fotos lejanas
o de maqueta los bordes no se distinguen): son justo las cotas que faltan para contrastar la forma del vídeo. **Corrección de Pablo:** no se piden
planos: se mide con lo que hay. El buscaminas tiene ya la herramienta de medir con un objeto de tamaño conocido (personas, coches,
furgonetas reconocidas por su modelo) y, cuando algo se para, pide medirlo en Google Earth, diciendo qué. Con ella, el alto de la sala
sur sale de una furgoneta de techo alto y dos personas que tiene delante: 20,2 ± 1,3 m (con la otra fuente, 18,9–19,3 m, sin cerrar). Al medir la plaza salió una **precisión falsa del tablero** (dos lecturas de la misma
imagen que apenas coincidían se cruzaban y daban un radio de ±5 cm): corregida, con su prueba.

**Los abatimientos, dónde están.** Caja LECTORES, herramienta «abatir». La pasada lo propone cuando la pieza que falta está en el plano
de una cara ya medida (sus cuatro esquinas medidas, no supuestas) y hay una foto que enseña las dos; el encargo dice qué señalar (las
cuatro esquinas de la cara, en orden, y los bordes de la pieza) y que se conteste en `abatimientos.json`; la vuelta siguiente lo mide y
lo mete en el tablero apoyado en esa cara. Con material real: la fachada del bloque bajo del tercer edificio en la foto aérea que aportó
Pablo; entran la entrada y la banda entre plantas, y destapa una contradicción (la base de la banda: 6,10–6,70 m según el alzado del
proyecto; 3,50–6,07 m según la foto; puede que se construyera distinto de como se dibujó). Hoy, en ese edificio, no toca abatir: lo que
falta de la entrada y de la banda lo da antes el alzado acotado, que es mejor fuente.

**El motor de forma, hoy (05/12, noche).** Del vídeo a la forma, dentro del sistema y por pasos: `fotogrametria.tomas` corta el vídeo
(los mismos cortes que el auditor sacó a mano en 5 de 6 clips reales), `preparar` guarda cada toma con su máscara, `colocar` coloca las
cámaras (una por toma), y `forma.crecer` levanta la superficie toma a toma: la mejor que, sola, cuadra con el tablero es el núcleo; las
demás entran solo si coinciden con lo ya levantado (en posición y en dibujo) y el conjunto sigue cuadrando; lo apartado guarda su
motivo. `levantar_forma` pone la forma de pie, separa el edificio, lo mide, toma la escala de lo que el tablero conoce mejor, contrasta
lo demás y mete en el tablero lo que corresponde a una variable, apoyado en la medida que dio la escala. La tercera auditoría encontró
14 fallos por dentro (5 graves: sitios donde se decía «fiable» sin serlo) y que todo esto era una isla; los dos bloques están corregidos
(`AUDITORIA_3_2026-12-05.md`). Con el vídeo real: por el comando del proyecto, 6 trozos y 20 tomas. Entran 2: la toma lateral larga (núcleo) y otra que coincide con ella un 95 % (dibujo, 93 %). Las dos tomas a plomo se apartan (su superficie solo coincide un 38–40 % con la ya levantada); tres tomas de otros trozos no se pueden colocar respecto al núcleo (casi no tienen puntos en común con él); las otras trece no dan superficie ni apoyadas en las fotos aceptadas (vuelos de frente y giros sin desplazarse). La forma queda de pie con una vertical fiable, pero lo que entra solo da 48° de vuelta alrededor del edificio, así que su largo y su ancho solo valen como «como mucho». Y no se puede contrastar: el tablero no sabe la cota superior de ninguna pieza (todas son supuestos, porque la cota de la plaza lo es). Para contrastarla hacen falta cotas firmes de plaza y plataforma, o medir las piezas dentro de la forma (punto 3 de «lo siguiente»).

**Los nueve pasos del usuario, hoy:** 1 nombre: sí, a mano · 2 el agente busca: a medias, igual que el 04/12 · 3 aceptas y añades: se sube, no
hay aceptar/rechazar · 4 dividir en piezas: lo escribe quien prepara el caso, no sale solo · 5 medir y dibujar planos: **sí desde el tablero** ·
6 volumen: de piezas simples sí; fiel, no · 7 comparar modelo y fotos: sin cambios · 8 corregir solo: cada vuelta recalcula todo y lo cuenta en el diario; no avisa ni se relanza sola ·
9 medir y descargar: planos en pantalla sí; descarga no.

**Etapas del roadmap:** P sin empezar · A hecha · B a medias (una lectura real buena de caja y otra de contorno; situar, solo inventado) ·
C a medias por otra vía (encargos al agente en vez de leer la foto entera; ya hay encargo para cada herramienta) · D solo con edificio
inventado · E hecha (un solo buscaminas, con diario) · F preparada, sin lanzar · G a medias · H hecha para piezas simples · I al final.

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
5. **El buscaminas se partió en tres** (la pasada, las peticiones y los encargos decidían cada uno a su manera y se contradecían) y los
   abatimientos no estaban en el ciclo. Lo encontró la cuarta auditoría (`AUDITORIA_4_2026-12-05.md`); unido y corregido el 05/12 por la
   noche.

**Lo siguiente, dicho con el diagrama** (la única lista; sustituye a la sección 8 y a las listas de las auditorías y del relevo):

1. Cajas **Lectores** y **Buscaminas**, sin vídeo y con material real: los encargos que quedan (los contornos del primer edificio con
   más cuidado; la clasificación de sus fuentes y las del segundo; la torre del tercero en la foto de Pablo, cuando esté).
2. Caja **Pantalla**: contestar los encargos desde la propia pantalla (señalar sobre la imagen y que la respuesta vaya a su archivo);
   el volumen del tablero y la malla; lista de proyectos (etapa P en su mínimo).
3. Caja **Planos y volumen**, cuando haya vídeo: planos desde la malla, con el mismo criterio que los del tablero y en metros.
4. Caja **Lectores** dentro de la forma, cuando haya vídeo: el agente señala cada pieza en la planta de la forma → medidas por pieza.
5. Flecha **tablero → buscador** (etapa F): lanzarlo con lo que pide el tablero, cuando Pablo lo autorice.
6. **Lectores** que solo tienen edificio inventado: probarlos con material real o retirarlos. Ninguno nuevo.
7. Recorrer **el circuito entero** con un edificio, y después la prueba a ciegas (etapa I).

Hecho de la lista anterior (05/12): el motor de forma en el repositorio con pruebas; la flecha tablero ↔ motor de forma; un solo
buscaminas con encargos para cada herramienta y diario; el abatimiento dentro del ciclo; encargos reales contestados en el tercer
edificio; la vuelta que se lanza sola; la pantalla con lo que toca, lo que espera respuesta y el diario.

### 2d. Noche del 5 al 6 de diciembre: el método de Pablo, el 3D por piezas y qué le queda

Diagrama: `docs/MAPA_PRODUCTO_06DIC.html` (copia del 05/12 con estas cajas al día). Pablo cambió el plan a las 23:30: «saber qué le
queda, una interfaz buena para el usuario (yo), un buen visor… podemos hacer cosas ya»; y a las 23:50: lo que hay que planear es lo
difícil de código. Después propuso su método: «con un alzado lateral, un alzado frontal y una planta de cubiertas, yo no necesito más
como arquitecto para sacar un volumen».

| Caja | Qué cambió esta noche | Cómo se comprueba |
|---|---|---|
| **Lectores** | Nuevo lector de alzados (`proceso/alzado.py`), el método de Pablo: en una foto casi de frente o de lado, dos pies (su medida en planta es la escala) y lo más alto; comprueba que la foto está de frente y lo que no lo está entra en el margen; la escala sale solo de fuentes que no dan ya el dato | 3 pruebas con fotos fabricadas (de frente, girada, lateral). Con fotos reales, **todavía nada en el tablero**: en el Crematorio el alto depende de qué borde del arco son los 21 m de la planta, y los altos medidos desde arriba (furgoneta) parecen salir de más (`COLA_DE_TRABAJO.md`, punto 62). Lo decide una medida de Google Earth en 3D, pedida |
| **Buscaminas** | Propone el alzado solo, cuando hay foto de frente o de lado y una medida de planta para la escala: Crematorio, alto de las salas y cuánto bajan hacia atrás; Salut, altos de los cilindros. Google Earth: cada medida pedida dice cómo tomarla, y una medida que sirve a varias piezas se pide una vez | Encargos de los tres edificios |
| **Planos y volumen** | El 3D sale pieza a pieza (`proceso/modelo3d.py`), cada una con su estado y sus medidas en palabras; las salas del Crematorio, como conchas giradas (antes, cajas rectas) | 5 pruebas |
| **Pantalla** | Qué le queda a cada edificio (`proceso/que_le_queda.py`). El visor es **el del Salut**, incorporado tal cual (`pantalla/visor_stl.html`, `pantalla/empaquetar_stl.py`); el que se hizo esa noche se retiró el 06/12 porque el bueno ya existía | Prueba en el navegador (`pantalla/prueba_visor_stl.js`): los cuatro modelos cargan con su unidad y malla cerrada; publicado |
| **Tablero** (diseño, sin tocar) | `docs/DISENO_PIEZAS_GIRADAS.md`: el giro como variable y un catálogo de plantas, para decidir con Pablo | — |

**Qué le queda al producto** para ir de «digo un nombre» a «planos y 3D medibles», sin adornos:
1. **Quien señala en las fotos soy yo, a mano.** El algoritmo mide solo, pero no hay un lector automático (necesita una clave de la API
   con coste: decisión de Pablo).
2. **Las alturas son lo más flojo** de los tres edificios. El alzado (método de Pablo) es la herramienta para ellas; falta su primera
   lectura real que cuadre con otra fuente.
3. **Formas:** cajas alineadas, cuerpos redondos, lente y concha entre arcos. Faltan piezas giradas en general y plantas de polígono
   (diseño escrito), y los huecos (ventanas, puertas) en los alzados.
4. **«Digo un nombre» de punta a punta:** las piezas existen (búsqueda en Wikimedia, clasificación, buscaminas, encargos, vuelta que se
   lanza sola, 3D y planos), pero no hay un comando que las encadene desde un nombre, y la búsqueda de pago está apagada.
5. **El vídeo** saca una superficie sin escala que no se puede contrastar hasta que las alturas se sepan.
6. **Pantalla:** el visor STL enseña el volumen, lo corta y lo mide; señalar sobre la imagen desde la pantalla y la lista de proyectos, sin hacer.

### 2e. Mañana del 6 de diciembre: tres vistas → volumen

La operación principal del producto ya existe (`proceso/tres_vistas.py`) y se ha probado con un pabellón del Crematorio: planta de
cubiertas (captura de Google Earth de Pablo), alzado frontal (foto de frente) y alzado lateral (foto de lado, de lejos). Sale la lámina
con las tres vistas acotadas, el volumen en STL por piezas y las comprobaciones con otras fuentes. Medidas: 24,5 × 20,2 × 18,5 m; coincide
con las medidas de Pablo en el ancho (21,0 frente a 21,1) y queda a medio metro de las otras dos lecturas de altura.

Cómo se trabaja ahora: una foto → un trazo → una vista; tres vistas → un volumen; el volumen, puesto encima de las fotos, para comprobar.
El tablero sigue debajo: recibe lo que mide el volumen como una fuente más.

Lo siguiente, por orden: (1) los detalles del pabellón por referencia (portón, vidrios); (2) las aletas y la otra sala, con el mismo
camino; (3) que el buscador elija solo «la foto más de frente» y «la más de lado» de cada pieza; (4) el Instituto, que tiene un alzado
acotado.

### 2f. Tarde del 6 de diciembre: el producto, alrededor de las tres vistas

Con el permiso de Pablo («cambia el código para tener un producto mejor»):

- **Tres vistas → volumen** tiene ya todo lo que pidió Pablo: abatimiento (un rectángulo de fachada visto en perspectiva, con su ancho,
  se lleva a verdadera magnitud y su alto sale de la perspectiva), huecos (el portón), extrusión («un alzado y unas medidas → volumen»),
  varias piezas situadas en el mismo lugar (cada una con su frente, sobre la misma vista de arriba), copias (dos salas iguales), sección
  por el eje con lo cortado grueso y relleno, y órdenes simples: `volumen`, `vista` (foto → alzado, foto → lateral, arriba → planta),
  `extruir` y `contorno` (propone el contorno para trazar).
- **Crematorio**: las dos salas y la plataforma. La segunda sala es la primera girada y puesta en su sitio: cae encima de su vela y de su
  cubierta en la captura de Google Earth. 46,9 × 46,9 × 18,8 m. Plataforma: radio 23,5 m trazado; el tablero, 22,9.
- **Instituto**: del alzado acotado del proyecto y los fondos de Google Earth. Torre 65,7 m (tablero 66,3), disco 14,9 m de alto
  (tablero 14,6–14,9). Fondo del bloque 11,44 m frente a 13,41 m en su extremo noroeste: el bloque no tiene el mismo fondo en todo su largo.
- **Retirado** lo que no servía al método (unas 700 líneas) y **congelado** el vídeo, la pantalla antigua, situar por una caja y las sombras.
- El visor publicado enseña los dos edificios sacados de tres vistas y las dos maquetas del Salut.

Lo que falta, en orden: las aletas del Crematorio y su plaza; el retranqueo de la planta baja del Instituto y dónde está su torre en planta;
el Salut por el mismo método, comparado con la maqueta; que el buscador elija solo la foto más de frente y la más de lado de cada pieza.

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


### 2g. Madrugada del 7 de diciembre: ver bordes (recto o curvo) y comparar en la misma cámara

Pablo marcó en un fotograma del dron un borde curvo (azul) y uno recto (rojo) de la vela; en el volumen el recto salía curvo. Diagnóstico
completo en AUDITORIA_5 §10: fallaban tres partes distintas (construir, mirar, comparar). Lo nuevo:

- `proceso/bordes.py`: lee un borde (recto, curvo y hacia dónde, esquinas) y los trazos pintados encima de una captura; compara un borde
  de la foto con la arista del volumen que va a su lado.
- `proceso/camara.py`: la cámara de una foto por circunferencias del suelo (recuperada) y abatir con cámara sobre cualquier plano.
- `proceso/comparar_foto.py` y `vista3d.render`: el volumen en la cámara de la foto, con sus aristas, y la comparación borde a borde.
- `tres_vistas`: pieza `cono` y `arista` de dos vistas. La vela del Crematorio es un cono (planta, lateral y dron dicen que su borde es recto).
- La cadena de mando dice las formas inventadas y revisa los bordes de todas las fotos con cámara cada vez (`bordes_fotos.json`).
- Pendiente: el arco de la vela (inventado); situar la cámara de un fotograma con más plataforma a la vista y abatir el arco.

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

## 8. Lo siguiente (histórico: sustituido por la sección 2c)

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
