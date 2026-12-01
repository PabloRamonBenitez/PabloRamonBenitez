# Arquitectura y roadmap del producto (propuesta, pendiente de que Pablo la apruebe)

01/12/2026. Tarea 1 de `LEEME_FABLE.md`. **No se ha movido ni borrado nada.** Lo que pone «comprobado hoy» lo he ejecutado yo; lo demás sale de los documentos y lo digo.

## Resumen en diez líneas

1. El producto es un STL que se ve, se mide y se corrige. Hoy **no existe ninguna pasada completa** de nombre a STL para un edificio que no sea el Salut.
2. Lo que bloquea no es una pieza, son dos cosas: **no hay representador** (nada convierte evidencias en modelo) y **las piezas no se hablan** (cada una guarda sus datos en un formato propio).
3. El Salut ya contiene la respuesta, y funciona: un **cuadro de cotas con procedencia** → un **modelo paramétrico** → una **revisión con dos referencias**. Comprobado hoy: el modelo se construye en 1,7 s y la revisión da 39 OK y 1 «falta 2.ª referencia» de 40.
4. Propongo que el producto sea **ese mismo método, generalizado**, y no una reconstrucción automática por fotogrametría. Con pocas fotos antiguas la fotogrametría rara vez funciona, y además aquí no hay GPU.
5. El centro del sistema pasa a ser un **expediente del edificio**: un formato único de datos que leen y escriben todas las piezas.
6. Primer hito: pasar el Salut a ese formato y obtener el mismo resultado (39/1). Es una prueba con verdad conocida y no necesita fotos nuevas ni GPU.
7. Segundo hito: crematorio de Kyiv de punta a punta, tosco y honesto: cuántas cotas quedan confirmadas, cuántas con una sola fuente y cuántas supuestas.
8. El buscador deja de ser el centro. Solo tiene que entregar 30-50 fotos, todas del edificio. Su arreglo va en paralelo.
9. El modelo entrenado de fachadas funciona, pero hoy cubre **una** de las 40 medidas del Salut (el paso entre plantas). Es una ayuda, no el camino crítico.
10. Hay cinco decisiones que son de Pablo (§7).

## 1. Qué he comprobado hoy

| Qué | Resultado |
|---|---|
| `maqueta_salut/edificio.py` construye el modelo | Sí, en 1,7 s: 32.046 m³, 94.002 triángulos, 50,8 m de alto (en una copia fuera del repositorio) |
| `maqueta_salut/revision_20.py` | Se ejecuta: 39 OK, 1 «falta 2.ª referencia» |
| `producto/medir_fachada.py` con el modelo entrenado | Se ejecuta en 8,6 s sobre una foto de CMP y escribe el JSON |
| Pruebas del curador | 7 de 7 pasan |
| Visor (`herramientas/visor_stl.html`) | Carga un STL, mide entre dos puntos, corta por altura y comprueba volumen y malla cerrada. No enseña fotos ni cotas |
| ¿`revision_20.py` usa las lecturas automáticas? | **No.** `integracion_revision20.py` escribe `lecturas_auto.json`, pero la revisión sigue leyendo números escritos a mano dentro del código |
| Ejecución del crematorio | **Atascada.** Wikimedia devuelve 429 con espera de 600 s a las fotos en tamaño original; las reducidas (1024 px) sí bajan. Parada |
| De dónde vienen las 658 candidatas del crematorio | 529 de búsqueda web, 48 de Commons, 31 de búsqueda inversa, 30 de PastVu, 20 de Flickr. El 80 % viene de la fuente con más riesgo de fotos ajenas |

No he comprobado: los scripts de `triaje/`, `sintetico/` y `volumen/` (necesitan fotos o datos que no he vuelto a generar); me fío de `INFORME.md` para sus cifras.

## 2. Qué enseña el Salut (la referencia hecha a mano)

El Salut no se hizo con reconstrucción automática. Se hizo así:

1. **Evidencias numeradas** (F01, F09, Alamy, satélite…), cada una con lo que vale y lo que no.
2. **Lecturas en bruto**: píxeles medidos en cada foto con la escala de esa misma foto (un autobús, el radio del tambor, una planta de 3,10 m), y medidas de satélite.
3. **Cuadro de cotas único** (`cotas.py`): cada cota con su valor y su origen.
4. **Modelo paramétrico** (`edificio.py`): un programa que construye el volumen a partir del cuadro (cilindros, prismas, extrusiones, restas).
5. **Revisión** (`revision_20.py`): cada medida del modelo contra dos o más referencias independientes, con tolerancia y estado.
6. **Cinco puertas** antes de entregar (`METODO_COMPROBACION.md`) y las órdenes de Pablo (`ORDENES.md`).
7. **Pablo corrige señalando fotos**, y cada cambio se compara con todas las fotos.

Esto es el producto. Lo que falta es que no dependa de semanas de conversación ni esté escrito para un solo edificio: hoy las lecturas, las cotas y la revisión son código propio del Salut.

## 2b. Lo que enseña la conversación del Salut (añadido tras leer los mensajes que pegó Pablo)

Pablo pegó un tramo de la conversación de la semana del Salut. De ahí salen requisitos del producto que no estaban en el plan:

1. **La comparación foto ↔ modelo desde el mismo punto de vista es el corazón de la interfaz.** Lo que funcionó fue: la foto a la izquierda, el modelo desde el mismo punto a la derecha, y zonas marcadas con recuadros de color. Las dudas explicadas solo con texto no se entendían.
2. **El usuario corrige señalando en la foto**, no describiendo. Y el sistema pregunta igual: con la zona marcada sobre la foto.
3. **Antes de tocar una pieza, el sistema mira todas las fotos donde sale esa pieza.** El fallo que más enfadó a Pablo fue trabajar solo con la última foto. Por tanto el expediente tiene que saber qué fotos muestran cada pieza.
4. **El sistema no olvida.** Las decisiones tomadas, las reglas del usuario y lo ya comprobado se guardan en el expediente; no dependen de la memoria de una conversación. El usuario no repite nada.
5. **Todo sale de una sola fuente.** Volumen, planos, alzados y STL derivan del mismo cuadro de cotas; nada dibujado a mano aparte. Hubo errores justo donde un plano no salía del 3D.
6. **Comprobaciones automáticas de coherencia** tras cada cambio (en el Salut, 77 de coherencia y 18 reglas de planos) y regeneración de todo.
7. **El producto entrega más que un STL:** planos (plantas, alzados, secciones en A3 y A4) y STL listos para imprimir (versión ligera, desmontable, molde).
8. **Lo inventado se marca y no entra en el volumen.** Los interiores supuestos solo van en planos, con calidad de representación de arquitectura.
9. **Calidad de representación** como requisito, no como adorno.

Del segundo tramo de conversación que pegó Pablo salen más:

10. **La matriz zonas × fotos es el tablero del producto.** En el Salut: 35 zonas y 37 juntas (los límites entre zonas) contra 28 fotos; cada celda es OK (medido o superpuesto), ≈ (coincide en forma), NO (conflicto) o ? (se ve pero no se ha contrastado). El fallo fue que se creó y no se mantuvo: se cambió el modelo durante días sin volver a ella. En el producto la matriz se actualiza sola: **cuando cambia una pieza, sus celdas vuelven a «?»** hasta que se contrastan de nuevo.
11. **Las dudas se plantean como lámina de opciones.** Cada opción (A, B, C) proyectada sobre cada foto, con ✔ o ✘, y lo que implica elegirla. El usuario decide; el modelo no se toca hasta entonces.
12. **Hipótesis con evidencia antes de cambiar.** Una medida se cambia cuando varias fotos independientes coinciden (cinco fotos frente a una discordante en la visera), no por una sola lectura. Nunca se pisa un dato firme con una foto suelta.
13. **Medir por cocientes dentro de cada foto** (visera/tambor) permite detectar una foto con sesgo (Alamy salía un 10 % más estrecha por encima del tambor).
14. **Los elementos repetidos engañan.** Las aletas cada 18,9° escondían una dirección de vista equivocada. La dirección se fija con referencias que no se repiten (escalera, letras). Vale también para verificar la identidad de las fotos.
15. **Tres niveles de certeza, cada uno con su sitio:** el volumen solo lleva lo comprobado; los planos pueden llevar supuestos si el usuario los autoriza, marcados; del exterior no se inventa nada.
16. **Solo se entrega lo regenerado.** Los errores «que ya estaban corregidos» venían de láminas antiguas reenviadas. Lo anterior va a un histórico.
17. **El usuario también dibuja:** croquis y trazos sobre una foto o un plano (el camino en verde) son una entrada, no solo marcar una zona.
18. **Variantes del resultado según el uso:** detalle, molde (grosores mínimos según la escala), desmontable; idioma de los rótulos; normas de representación.
19. **Regenerar tiene que ser rápido y callado.** En esa semana hubo decenas de mensajes de «sigue en marcha» y se agotó el límite semanal. El producto regenera solo lo que depende de lo cambiado e informa una vez, al terminar.
20. **Las instrucciones del usuario son datos.** Hubo que releer 214 mensajes para recuperar indicaciones no aplicadas. Cada indicación se guarda al darla, con su estado (aplicada, pendiente, anulada).

Consecuencias en el plan: el expediente añade «piezas» (qué fotos muestran cada una), «decisiones» y «reglas del usuario»; la interfaz (paso 3) se centra en la comparación foto ↔ modelo con zonas marcadas; los planos pasan a ser un entregable, después del STL.

## 3. Arquitectura propuesta

```
                        ┌──────────────────────────────────────────────┐
                        │        EXPEDIENTE DEL EDIFICIO (datos)       │
                        │  evidencias · lecturas · cotas · modelo ·    │
                        │  revisión · STL · observaciones del usuario  │
                        └──────────────────────────────────────────────┘
                           ▲          ▲           ▲           ▲
   nombre ──► 1. BUSCADOR ─┘          │           │           │
              fotos verificadas,      │           │           │
              planos, textos          │           │           │
                         2. LECTOR ───┘           │           │
                         mide en fotos y          │           │
                         documentos               │           │
                                   3. REPRESENTADOR           │
                                   cotas → modelo → STL       │
                                                4. VERIFICADOR
                                                dos referencias,
                                                puertas
                         5. INTERFAZ: STL + fotos + cuadro de cotas;
                            medir; señalar una foto → observación
                         6. ORQUESTADOR: decide qué pieza repite
```

### El expediente (lo nuevo y lo más importante)
Una carpeta por edificio, con archivos de formato fijo. Fuera del repositorio cuando contiene fotos.

| Archivo | Contenido | Quién lo escribe |
|---|---|---|
| `evidencias.json` | Cada foto, plano o documento: identificador, fuente, licencia, autor, año, tipo de vista, si su identidad está verificada y cómo | Buscador, usuario |
| `lecturas.json` | Cada lectura en bruto: evidencia, qué se mide, píxeles o valor, con qué escala y de dónde sale esa escala, quién la hizo (persona, modelo entrenado, documento) | Lector |
| `cotas.json` | Cada cota: valor, tolerancia, lecturas que la apoyan, estado (**OK**, **1 referencia**, **supuesto**, **no encaja**) | Representador |
| `modelo.py` o `modelo.json` | Las piezas del edificio y de qué cotas depende cada una | Representador |
| `revision.md` | La tabla de dos referencias, generada | Verificador |
| `observaciones.json` | «En esta foto, esto no cuadra»: foto, zona marcada, texto | Usuario, desde la interfaz |
| `piezas.json` | Las partes del edificio y **todas** las evidencias donde se ve cada una | Representador, lector |
| `matriz.json` | Zonas y juntas × evidencias, con el estado de cada celda; se invalida sola al cambiar una pieza | Verificador |
| `decisiones.json` | Decisiones cerradas y reglas del usuario, con fecha; se repasan antes de cada entrega | Usuario, orquestador |
| `edificio.stl` | El resultado | Representador |

Regla: ninguna pieza habla con otra directamente; todas leen y escriben el expediente. Así se puede sustituir una pieza (por ejemplo el lector manual por uno automático) sin tocar las demás.

### Las piezas
1. **Buscador** = el `curador` actual más `documentos.py`. Entrega 30-50 fotos verificadas y los documentos. No cambia de diseño; cambia su salida (escribe `evidencias.json`).
2. **Lector.** Convierte evidencias en lecturas. Tres orígenes, todos con el mismo formato: documentos (licitaciones, textos), lecturas asistidas (el sistema propone, una persona confirma sobre la foto) y lecturas automáticas (`medir_fachada.py`). Hoy solo existe la tercera, y para un tipo de medida.
3. **Representador.** Tres niveles, cada uno entregable:
   - **Nivel 1, masas:** huella por cuerpos y alturas. Es lo que hace `volumen.py`, pero por cuerpos y con cotas con procedencia.
   - **Nivel 2, cuerpos singulares:** torres, tambores, cilindros, conchas. Una biblioteca de piezas paramétricas sacada de `edificio.py` (cilindro, prisma, sector, barril con aletas, extrusión de perfil).
   - **Nivel 3, fachada:** huecos, bandas, aletas.
   Quién escribe el modelo: un agente (un modelo de lenguaje con herramientas), que es exactamente como se hizo el Salut. No está demostrado que funcione en un segundo edificio; es el mayor riesgo del plan (§6).
4. **Verificador.** `revision_20.py` vuelto genérico: lee `cotas.json` y `lecturas.json` en lugar de diccionarios escritos en el código. Más las puertas automáticas que ya existen en el Salut (malla cerrada, coherencia).
5. **Interfaz.** El visor actual más tres cosas: el cuadro de cotas con su estado, las fotos que apoyan cada cota, y «señalar una foto» para dejar una observación.
6. **Orquestador.** Al principio, un guion que ejecuta las piezas en orden y se para donde falta algo. Automatizar el bucle es lo último.

### Qué cambiaría respecto a `DEFINICION_PRODUCTO.md`
- Añado el **lector** como pieza propia. Estaba mezclado con el verificador, y es donde está el trabajo manual del Salut.
- Añado el **expediente**, que no estaba.
- Quito las **poses 3D por fotogrametría** del camino principal. Pasan a ser un origen más de lecturas, opcional, para edificios con muchas fotos modernas y con GPU externa.

## 4. Inventario: qué es producto, qué es experimento, qué sobra

| Carpeta o archivo | Qué es | Veredicto |
|---|---|---|
| `maqueta_salut/` | Referencia hecha a mano | **Se queda intacta.** Es además la prueba de regresión |
| `producto/curador/` | Buscador nuevo | **Producto.** Identidad sin medir |
| `producto/buscador/documentos.py`, `fuentes.py` | Documentación y fuentes | **Producto**, pero mal colocados: el curador los importa metiendo la carpeta en la ruta de Python |
| `producto/buscador/agente.py`, `zonas.py`, `evaluar_salut.py`, `salut.json`, `crematorio.json` | Buscador anterior (por parecido) | **Experimento superado** |
| `producto/buscador/analisis/`, `resultados/`, `RESULTADOS.md` | Medición del método anterior | **Se conserva como banco de pruebas** (las etiquetas valen) |
| `producto/medir_fachada.py`, `modelos/`, `entrenamiento/` (scripts y `ckpt/`) | Modelo entrenado y medidor | **Producto** (pieza del lector) |
| `entrenamiento/ckpt_v2/`, `ckpt_syn/` (15 MB cada uno en git) y `ckpt_b1/` (210 MB, no está en git) | Modelos que no sustituyen al B0 | **Experimento descartado.** Ocupan sitio; se pueden quitar del árbol dejando sus resultados en JSON |
| `producto/volumen/` | Huella × altura | **Producto**, embrión del nivel 1 |
| `producto/triaje/` | Clasificar fotos | **Producto menor**: lo usa el buscador anterior; el curador clasifica por su cuenta |
| `producto/sintetico/` | Datos sintéticos | **Resultado negativo.** Solo se usa `modelo_salut.npz` como verdad para comparar volúmenes |
| `producto/asistente/` | Interfaz de dos clics | **Rechazada por Pablo** |
| `producto/bandas.py` | Contador por bandas | **Rechazado** (0 de 17 en la prueba) |
| `producto/herramientas/visor_stl.html` | Visor | **Producto**, base de la interfaz |
| `producto/herramientas/render/`, `lectura_fotos/` | Render y reglas | Utilidades; se quedan |
| `producto/dosier/` | Dosieres | **Producto**: son un expediente a medio hacer, en texto |
| `producto/integracion_revision20.py`, `lecturas_auto.json`, `TABLA_AUTO_VS_MANUAL.md` | Puente con la revisión | Se sustituye por el verificador genérico |
| Documentos: `MVP_IA.md`, `INFORME.md`, `DEFINICION_PRODUCTO.md`, `LEEME_FABLE.md`, `ENCARGO_FABLE.md`, `ESPECIFICACION_AGENTE.md`, `INVESTIGACION_CONVERSACION.md` | Siete documentos de plan y estado | Demasiados y se pisan. Propuesta en §5 |

## 5. Estructura propuesta del repositorio (sin hacer todavía)

```
maqueta_salut/              intacta
producto/
  LEEME.md                  qué es, cómo se ejecuta, dónde está cada cosa (sustituye a LEEME_FABLE y DEFINICION_PRODUCTO)
  ROADMAP.md                este documento, vivo
  expediente/               formato de datos, lectura/escritura, validación
  buscador/                 el curador actual + documentos.py + fuentes.py (un solo paquete)
  lector/                   medir_fachada.py, modelos/, lecturas desde documentos
  representador/            biblioteca de piezas, nivel 1 (volumen), generación de STL
  verificador/              revisión genérica de dos referencias y puertas
  interfaz/                 visor
  casos/
    salut/                  expediente del Salut generado desde maqueta_salut (sin fotos)
    crematorio_kyiv/        expediente del crematorio (sin fotos)
  docs/                     MVP_IA, INFORME, ESPECIFICACION_AGENTE, INVESTIGACION_CONVERSACION, ENCARGO
  experimentos/             buscador anterior, asistente, bandas, sintético, triaje, entrenamientos descartados
```

Nada se borra en el primer paso: lo descartado se mueve a `experimentos/`. Lo único que propongo quitar del árbol son los pesos `ckpt_v2` y `ckpt_syn` (30 MB), dejando sus resultados.

## 6. Roadmap

Orden por dependencia. Todo se puede hacer sin GPU salvo el paso 7.

| # | Paso | Qué se hace | Terminado cuando | Bloquea a |
|---|---|---|---|---|
| 0 | **Orden** | Mover carpetas según §5, un `LEEME.md` único, pruebas siguen pasando | 7 pruebas pasan, `medir_fachada` y el curador se ejecutan desde la nueva estructura | — |
| 1 | **Expediente + Salut como prueba** | Definir el formato. Pasar las lecturas y cotas del Salut al formato (generadas desde `maqueta_salut/`, sin tocarla). Verificador genérico | El verificador genérico da **39 OK y 1 falta** con el expediente del Salut, igual que `revision_20.py` | 2, 3, 4 |
| 2 | **Crematorio de punta a punta, nivel 1** | Buscador → evidencias verificadas; documentos → lecturas; huella y alturas por cuerpos → STL; revisión | Existe el expediente completo y un STL. Se informa: n.º de cotas OK / 1 referencia / supuestas, y fotos ajenas en las 30-50 (debe ser 0, contado a ojo) | 5 |
| 3 | **Interfaz** | Visor + cuadro de cotas + **foto y modelo lado a lado desde el mismo punto de vista** + marcar una zona en la foto | Con el expediente del Salut: al elegir una pieza se ven todas sus fotos junto al modelo desde el mismo punto; una zona marcada queda guardada como observación | 5 |
| 4 | **Identidad de las fotos** (en paralelo con 1-3) | Arreglar descarga (usar las reducidas de Wikimedia), etiquetar el crematorio, medir el método actual y mejorarlo (`curador/ENCARGO_FABLE.md`) | 0 ajenas en edificios no usados para ajustar; se informa cuántas verdaderas se pierden | 2 (en parte) |
| 5 | **Representador nivel 2** | Biblioteca de piezas sacada de `edificio.py`. Reconstruir la torre del Salut solo desde su expediente | El modelo generado desde el expediente supera el **0,36** de IoU 3D que da hoy el mejor bloque extruido; se informa el valor | 6 |
| 6 | **Segundo edificio a ciegas** | Un edificio con medidas publicadas, que no se haya usado para ajustar nada | Error de las cotas principales frente a las publicadas, informado sin redondear | — |
| 7 | **Fotogrametría opcional** (GPU externa) | Solo si hay muchas fotos modernas solapadas | Fuera de este entorno | — |
| 7b | **Planos** | Plantas, alzados y secciones generados del mismo modelo; STL ligero y desmontable para imprimir | Los planos del Salut salen del expediente sin dibujo a mano | — |
| 8 | **Lecturas automáticas** | Más tipos de medida con el modelo entrenado; contar plantas con un método que generalice | Medido en fotos no usadas para ajustar | — |

En paralelo se pueden hacer 1, 3 (con datos de ejemplo) y 4. El paso 2 necesita el 1.

### Riesgos, dichos tal cual
- **El representador con un agente no está demostrado fuera del Salut.** Si en el paso 5 no supera al bloque extruido, el plan cambia: el modelo lo escribe una persona con ayuda, y el producto es la interfaz y la verificación.
- **El crematorio es un mal primer caso para el nivel 2**: son láminas de hormigón curvas, sin ángulos rectos. En el paso 2 solo se le pide el nivel 1 (dos salas sobre un podio).
- **La escala sin planos.** En el Salut las medidas absolutas salieron de satélite medido por Pablo, de un autobús y de la altura de planta. Hoy no hay fuente automática de satélite: OpenStreetMap falla (72 m frente a 97 m reales en el Salut; un círculo a mano en el crematorio). Sin eso, casi todas las cotas del crematorio quedarán con una sola referencia.
- **Wikimedia limita las descargas** desde este servidor. Con las reducidas funciona, pero a 1024 px.
- **Evaluación escasa.** Solo hay etiquetas de 40 fotos en 4 edificios y un solo edificio con modelo verificado.

## 7. Decisiones que son de Pablo

1. **¿Apruebas que el núcleo sea «cotas con procedencia + modelo paramétrico», como el Salut, y no la reconstrucción automática por fotogrametría?** Es la decisión que condiciona todo lo demás.
2. **Fuente de planta y de escala.** Opciones: (a) tú mides en Google o Bing como en el Salut y lo apuntas en el expediente; (b) buscamos una fuente de ortofoto con licencia que el servidor pueda usar. Recomiendo (a) para el crematorio y estudiar (b) después.
3. **¿Apruebas la reestructura del §5?** Mueve carpetas; no borra nada salvo 30 MB de pesos descartados.
4. **Segundo edificio para la prueba a ciegas (paso 6).** Tiene que tener medidas publicadas. Candidatos entre los ya buscados: Casa del Fascio, Narkomfin, Torres Blancas.
5. **GPU externa:** ¿se descarta por ahora (mi recomendación) o quieres que se prepare?

## 8. Reparto de tareas

Ya no hay dos sesiones: Pablo cambió esta sesión a Fable, y la sesión hija que se creó se ha parado y archivado para no duplicar. Todo se hace aquí, un paso cada vez, en el orden del §6.

| Quién | Qué |
|---|---|
| Esta sesión | Pasos 0 a 5, en orden, con commit por paso y cifras al terminar cada uno |
| Pablo | Las cinco decisiones del §7; medir la planta del crematorio en satélite si eliges la opción (a); mirar la lámina de fotos del crematorio cuando esté |
