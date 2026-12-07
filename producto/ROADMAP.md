# Producto, arquitectura y roadmap (versión 2, pendiente de que Pablo la apruebe)

01/12/2026. Rehecho tras leer la conversación completa del 21/11 al 01/12 (463 mensajes de Pablo). **No se ha movido ni borrado nada del repositorio.** La conversación no se guarda aquí porque contiene datos privados (correo, enlaces de Drive, proveedores); este documento recoge lo que se saca de ella.

## Resumen

1. El producto que Pablo definió el 27/11: decir el nombre de un edificio; un agente busca fotos y planos, otro representa, otro comprueba, otro orquesta; el usuario ve el STL, compara, sugiere cambios señalando fotos y mide. Vale para cualquier edificio; el Salut y el crematorio son casos de prueba.
2. La semana del Salut fue ese producto hecho a mano. De ella sale el método completo (§2) y la lista de fallos que el producto tiene que impedir (§3).
3. Ese mismo 27/11 ya se propuso un MVP: **primero el núcleo (tabla de cotas, verificador y matriz de fotos), luego el tablero con el visor**, y el buscador al final, «porque es lo más fácil de simular». Prueba de fuego: rehacer el Salut desde cero con sus 80 fotos. Medida de éxito: **cero errores ya corregidos que reaparecen**.
4. Desde el 29/11 el trabajo fue en el orden contrario: el buscador y un modelo entrenado de fachadas. El núcleo no se ha empezado. Por eso hay muchas piezas y ningún producto.
5. Propuesta: volver a ese orden. Núcleo → tablero → agente representador → buscador guiado por la matriz. La IA entrenada se coloca donde la semana demostró que hacía falta (§6).
6. Lo primero que se construye es el **expediente del edificio** y se examina con el Salut: tiene que dar las mismas 39 medidas confirmadas de 40 que da hoy la revisión hecha a mano.

## 1. Lo que pidió Pablo, con sus palabras

- 21/11: «queremos la maqueta del proyecto construido», no del proyecto antiguo.
- 22/11: «tienes que entender el juego que se crea […] y coger las proporciones de las fotos». «Primero dibujases bien las plantas y luego hicieses el volumen». «Compruébalo todo lentamente».
- 22/11, la matriz: zonas (no puntos) en filas, fotos en columnas, «y cuando funcionen todas está listo». «Las zonas también tendrían que coincidir entre ellas». «Es como un buscaminas»: lo que no se sabe se deja como incógnita y no para el trabajo.
- 22/11: «No entiendo por qué vas a corregir cosas del modelo en vez de anotarlas». «Como regeneres el modelo me voy».
- 22/11: «como si trabajases para mí, no al revés». «El mapa es orientativo, no puedes medir en él».
- 22/11: «un método distinto, no exacto, pero acaba en un método exacto por probabilidades»: rangos que se van cerrando.
- 23/11: «aísla el problema, dibújalo de tres maneras con tres hipótesis y defiende una».
- 25/11: «¿por qué no incorporas lo de hoy a lo que ya tenías en vez de cepillarte lo que ya tenías?».
- 26/11: «preguntas sin gráficos no me ayudan». «Las cámaras están mal puestas […] coge proporciones de partes conocidas».
- 27/11: «no tienes una lista real de órdenes y mandatos». «Nunca comparas lo nuevo con todo».
- 28/11: «eres el dueño de las holguras, eres el dueño de los planos»: las decisiones técnicas no se le preguntan.
- 28/11: regla de las dos referencias y los 20 + 20 puntos de revisión absoluta.
- 29/11: «el MVP no tenía la parte más interesante, que era la IA necesaria y el algoritmo entrenado».

## 2. El método que salió de la semana (válido para cualquier edificio)

| Fase | Qué se hace | De dónde sale |
|---|---|---|
| 0. Identificar | Qué edificio, qué versión (construido o proyecto) y qué época se representa | 21/11; el rótulo «ГОТЕЛЬ» posterior se dejó fuera |
| 1. Reunir evidencias | Fotos, satélite, maquetas, planos. Cada una con su rango: histórica, actual, maqueta de proyecto (orientativa), mapa (orientativo en medidas) | 22/11 |
| 2. Entender la composición | El «juego» del edificio como operaciones: una L, se achaflana la esquina, se inserta el cilindro. Se propone en un dibujo y el usuario lo confirma | 22/11, croquis de Pablo |
| 3. Zonas y juntas | Dividir el edificio en zonas con nombre y en juntas entre zonas. Ordenarlas: primero las que desbloquean a otras | 22/11 |
| 4. Planimetría antes que volumen | Plantas, secciones por los puntos significativos y alzados, coherentes entre sí, con un único cuadro de cotas. Cotas con rango | 22/11, 26/11 |
| 5. Pasadas | Comparar cada zona con **todas** las fotos donde sale. Anotar las diferencias sin corregir. Corregir en bloque. Repetir la pasada | 22/11 |
| 6. Dudas | Aislar la duda, reunir sus fotos, intentar resolverla. Si no se puede: lámina con hipótesis sobre las fotos, y decide el usuario | 23/11, 26/11 |
| 7. Medidas firmes | Triangulaciones y medidas que da el usuario: no se pisan nunca; lo nuevo las complementa | 22/11, 25/11 |
| 8. Volumen | El 3D lleva solo lo comprobado. Lo supuesto va en planos, marcado, y solo si el usuario lo autoriza | 25/11, 26/11 |
| 9. Revisión absoluta | 20 medidas y 20 proporciones, cada una con dos referencias independientes | 28/11 |
| 10. Salidas | STL (detalle, molde, desmontable, ligero), planos A3 y A4, plano de lugar, dibujos explicativos; nombres simples | 23/11–01/12 |

Técnicas de medida que funcionaron: proporciones dentro de cada foto, una foto casi frontal como «alzado de la verdad» de una parte, superposición semitransparente de foto y dibujo, líneas horizontales entre foto y alzado, objetos de tamaño conocido (un autobús, una puerta de 2 m), y sentido arquitectónico como comprobación (cabe una persona, hay vestíbulo, un coche puede girar, la escalera llega a un forjado).

## 3. Los fallos que se repitieron, y lo que el producto hace para impedirlos

| Fallo de la semana | Lo que hace el producto |
|---|---|
| **Reaparecían errores ya corregidos** (el ángulo de 90°, la distancia X) | Cada decisión cerrada se convierte en una comprobación automática que se ejecuta en cada cambio. Medida de éxito: 0 reapariciones |
| Se miraba solo la última foto | Al tocar una pieza se abren todas las fotos donde sale; el expediente sabe cuáles son |
| La matriz se creó y no se mantuvo | La matriz se actualiza sola; al cambiar una pieza sus celdas vuelven a «?» |
| Se pisaban datos firmes con una lectura suelta | Jerarquía de evidencias: una medida firme solo cambia si la contradicen varias referencias independientes, y se avisa |
| Se corregía sobre la marcha en vez de anotar | Las diferencias se anotan; el cambio se aplica en bloque y se ve el antes y el después |
| La memoria se perdió seis veces al resumirse la conversación | Órdenes, decisiones y estado viven en el expediente, no en la conversación |
| Dudas explicadas solo con texto | Toda duda lleva la zona marcada sobre la foto y las opciones dibujadas |
| Se le preguntaba lo que no podía saber o lo que no le tocaba | El sistema decide lo técnico; pregunta solo dudas del edificio que las fotos no resuelven |
| Láminas antiguas reenviadas | Solo se entrega lo generado desde el estado actual; lo anterior va a un histórico |
| Regenerar todo: lento, caro, decenas de avisos | Se rehace solo lo que depende del cambio; un aviso al terminar |
| Cámaras ajustadas a ojo; elementos repetidos que engañan | Se mide por proporciones; la dirección de una vista se fija con elementos que no se repiten |
| Cosas inventadas (interiores, mobiliario exterior, lucernarios «por regla») | Tres niveles: comprobado (va al volumen), supuesto autorizado (solo planos, marcado), inventado (prohibido) |
| Confusión entre móvil, ordenador, sesiones y Drive | Un solo sitio: la pantalla del expediente |

## 4. Arquitectura

```
                 ┌───────────────────────────────────────────────────────────┐
                 │                 EXPEDIENTE DEL EDIFICIO                   │
                 │ evidencias · zonas y juntas · matriz zonas×fotos · cotas  │
                 │ con rango y procedencia · modelo · órdenes y decisiones · │
                 │ dudas · observaciones · salidas                           │
                 └───────────────────────────────────────────────────────────┘
                     ▲            ▲             ▲             ▲
 nombre ─► BUSCADOR ─┘            │             │             │
           (guiado por los        │             │             │
            huecos de la matriz)  │             │             │
                        LECTOR ───┘             │             │
                        mide en las fotos       │             │
                                 REPRESENTADOR ─┘             │
                                 composición → planos         │
                                 → volumen → STL              │
                                              VERIFICADOR ────┘
                                              reglas, coherencia, dos referencias
                 TABLERO (lo que ve el usuario): STL + foto al lado desde el mismo punto ·
                 matriz · cuadro de cotas · cola de dudas · marcar y dibujar sobre la foto · medir
                 ORQUESTADOR: guarda las órdenes, decide qué se rehace y cuándo toca preguntar
```

**El expediente** es una carpeta por edificio con archivos de formato fijo: `evidencias`, `zonas` (con las fotos donde sale cada una), `matriz`, `lecturas` (en bruto, con su escala), `cotas` (valor, rango, procedencia, estado), `modelo`, `ordenes` y `decisiones` (cada una con su comprobación), `dudas`, `observaciones`, y las salidas. Ninguna pieza habla con otra directamente: todas leen y escriben el expediente.

**Los agentes:**
- **Buscador.** Es el `curador` actual. Cambio importante: deja de buscar «cubrir ángulos» en abstracto y pasa a buscar **lo que le falta a la matriz** («no hay ninguna foto de la fachada del patio»). Durante la semana Pablo fue encontrando fotos nuevas a medida que aparecían zonas sin cubrir; eso es lo que tiene que hacer el agente.
- **Lector.** Convierte fotos y documentos en lecturas con su escala. Tres orígenes: documentos, lectura asistida (el sistema propone y el usuario confirma sobre la foto) y lectura automática con modelos entrenados.
- **Representador.** Sigue las fases 2 a 8 del método: composición, zonas, planos, volumen. Escribe el modelo como un programa a partir del cuadro de cotas, como `maqueta_salut/edificio.py`, con una biblioteca de piezas (prisma, cilindro, sector, barril con aletas, perfil extruido). **No está demostrado fuera del Salut.**
- **Verificador.** Las cinco puertas del Salut, generalizadas: órdenes del usuario, coherencia entre modelo y cuadro, auditoría del dibujo, fotos, y entregables al día. Más la revisión de dos referencias.
- **Orquestador.** Al principio, un guion que ejecuta las fases y se para donde hace falta el usuario.

**El tablero**, por prioridad (es la lista del 27/11, que sigue siendo válida):
1. Marcar y dibujar sobre la foto; queda ligado a una zona.
2. Visor 3D con la foto al lado o al 50 % encima, y un botón para ver la zona en todas las fotos.
3. Cuadro de cotas con fuente; al cambiar un valor se ve el antes y el después.
4. Cola de dudas con gráfico e hipótesis para elegir.
5. Libro de órdenes.
6. Medir en el modelo y en la foto, distinguiendo medido de estimado.
7. Salidas: STL y planos.

## 5. Estado comprobado hoy

| Qué | Resultado |
|---|---|
| `maqueta_salut/edificio.py` | Construye el modelo en 1,7 s: 32.046 m³, 94.002 triángulos |
| `maqueta_salut/revision_20.py` | 39 OK y 1 «falta 2.ª referencia» de 40 |
| `producto/medir_fachada.py` con el modelo entrenado | Se ejecuta (8,6 s por foto) |
| Pruebas del curador | 7 de 7 |
| Visor | Carga un STL, mide entre dos puntos, corta por altura. No enseña fotos ni cotas |
| ¿La revisión usa las lecturas automáticas? | No: lee números escritos a mano en el código |
| Buscador con el crematorio | Atascado: Wikimedia rechaza las fotos a tamaño original desde este servidor (las de 1024 px sí bajan). 529 de 658 candidatas vienen de la búsqueda web, la fuente con más riesgo de fotos ajenas |
| Núcleo del producto (expediente, matriz viva, verificador genérico, tablero) | **No existe.** Existe solo como código propio del Salut |

La estructura de `producto/` se ordenó el 01/12/2026 (paso 0): mapa completo en `producto/LEEME.md`. Se movió lo descartado a `experimentos/`, la documentación a `docs/`, `fuentes.py` y `documentos.py` al paquete `curador/`; no se borró nada. Se dejaron donde estaban, a propósito, `medir_fachada.py`, `modelos/`, `entrenamiento/` e `integracion_revision20.py` (la carpeta `lector/` se creará en el paso 1) y los pesos descartados `ckpt_v2/` y `ckpt_syn/` (30 MB), porque borrarlos es decisión de Pablo.

## 6. Dónde va la IA entrenada

Pablo pidió el 29/11 que el producto tuviera IA entrenada. Lo que se entrenó (segmentación de fachadas) automatiza **una** de las 40 medidas del Salut. La semana enseña dónde hacía falta de verdad, por orden de valor:

| Necesidad vista en la semana | Qué IA la cubre | Estado |
|---|---|---|
| Pablo veía los errores con solo abrir una foto; el agente no | Un comparador de foto contra el modelo visto desde el mismo punto, que señale dónde difieren | No existe. Es lo más valioso |
| Saber en qué fotos sale cada zona | Emparejar zonas del modelo con regiones de las fotos | No existe |
| Colocar el modelo sobre una foto sin «cámaras a ojo» | Cálculo de la vista a partir de puntos conocidos del modelo (existe para la torre en `maqueta_salut/verif_foto.py`) | Parcial, solo Salut |
| Contar ventanas, plantas, medir pasos | Segmentación de fachadas (lo entrenado) | Hecho; contar plantas no generaliza |
| Que una foto sea del edificio | Verificación geométrica del buscador | Hecho, sin medir |
| Clasificar la evidencia (foto, maqueta, plano, aérea) | Clasificador | Parcial |

Antes de entrenar nada más: comprobar con el Salut si los modelos de visión generales ya resuelven el comparador. Si no, ese es el modelo que merece entrenarse, y el Salut da los datos (fotos, modelo verificado y la lista de diferencias que Pablo fue señalando).

## 7. Roadmap

Sin GPU todo salvo el paso 8.

| # | Paso | Terminado cuando |
|---|---|---|
| 0 | **Orden del repositorio** (mover, no borrar) | **Hecho el 01/12/2026.** 7 de 7 pruebas pasan y `medir_fachada.py` da el mismo resultado que antes |
| 1 | **Expediente + verificador genérico, con el Salut** | **Hecho el 01/12/2026.** Con el expediente del Salut el comprobador genérico da 39 OK y 1 falta, y el mismo estado que `revision_20.py` en las 40 filas. **Revisión del 01/12:** 4 de esas referencias se calculan solo con otras medidas del modelo; sin contarlas quedan 35 OK y 5 con una sola referencia (medidas 34, 35, 37, 38 y 40). **Pablo decidió que no cuentan**: la regla vigente da 35 de 40. Las órdenes de `ORDENES.md` quedan registradas con su forma de control; sus comprobaciones automáticas siguen en `maqueta_salut/` hasta el paso 4 |
| 2 | **Matriz viva** | **Hecho el 01/12/2026.** Con el modelo del 27/11 reproduce las 1.015 celdas de la hoja del Salut una a una; con el de hoy, 56 de sus 224 celdas contrastadas quedan en «?» porque 10 de las 40 medidas cambiaron. Los vínculos zona → medida son un juicio mío a revisar; 13 de las 35 zonas no tienen ninguna medida vinculada |
| 3 | **Tablero mínimo** | **Hecho con límites el 01/12/2026**, en `pantalla/`. Elegir zona, ver sus fotos con su estado y por qué caducó, marcar sobre la foto (se guarda en la base de datos del artefacto), medir en la foto (estimado, con escala) y en el modelo (medido): comprobado en un Chromium real con una base de datos simulada. Límites: «desde el mismo punto» solo existe para **F01** (cámara aproximada, error 12,3 px, que no verifica nada); la base de datos real y el visor de Claude no los he podido probar |
| 4 | **Prueba de regresiones** | **Hecho el 01/12/2026: 10 de 12.** Se reintroducen en una copia del modelo 12 errores corregidos del Salut (los valores salen de git y de la conversación). No se detectan la banda 9,45 (cabe en la tolerancia de sus referencias) ni la pirámide de la visera (ninguna medida la comprueba). Las decisiones cerradas E1, E2, E3, E5 y E7 se comprueban solas; E4 (tacón) y E8 (visera 12,9) quedan en duda porque las contradicen decisiones del 28/11. La auditoría automática antigua de `maqueta_salut` daba hoy dos errores falsos (A–D y tacón) |
| 5 | **Representador, primera prueba: la torre del Salut desde su expediente** | **Hecho el 01/12/2026: IoU 3D 0,775** (línea base 0,355; solo la torre, 0,697). Piezas genéricas (prisma, cilindro) con referencias al expediente; sin números del modelo hecho a mano. Supuesto que más pesa: 6 plantas en el barril (con 5, 0,747; con 7, 0,740). La base es la planta del modelo verificado, igual que la línea base. Informe: `casos/salut/representador.md` |
| 6 | **Segundo edificio de punta a punta** (crematorio de Kyiv), con el buscador guiado por la matriz | **Primera pasada el 01/12/2026:** 6 cotas: 2 confirmadas, 3 con una referencia, 1 supuesta; 5 preguntas a Pablo; STL de bajo detalle (las conchas van como cilindros). Planta medida por Claude en ortofoto (Esri, 0,19 m/px), no por Pablo. Sin matriz todavía. Informe: `casos/crematorio/LEEME.md` |
| 7 | **Edificio a ciegas con medidas publicadas** | Error de las cotas principales frente a las publicadas |
| 8 | Opcionales: planos A3/A4 generales, GPU, fabricación (presupuestos de impresión y moldes) | — |

En paralelo desde el paso 1: arreglar la identidad de las fotos del buscador (`docs/historico/ENCARGO_FABLE.md`) y probar el comparador foto-modelo (§6).

**Riesgos:**
- El representador con un agente solo está demostrado en el Salut, con semanas de ayuda de Pablo. Si en el paso 5 no supera al bloque extruido, el producto pasa a ser tablero más verificación, con el modelo escrito con ayuda de una persona.
- La escala sin planos depende de medidas de satélite que hoy toma el usuario a mano.
- El coste: la semana del Salut agotó el límite semanal. Hay que medir cuánto cuesta cada pasada desde el paso 1.
- Solo hay un edificio con modelo verificado para examinar.

## 8. Decisiones de Pablo

1. ¿Apruebas el orden: núcleo → tablero → representador → buscador guiado por la matriz?
2. ¿Apruebas la reestructura del repositorio (mover, sin borrar)?
3. Planta y escala del segundo edificio: ¿la mides tú en Google o Bing como en el Salut?
4. Edificio a ciegas del paso 7: Casa del Fascio, Narkomfin o Torres Blancas.
5. IA entrenada: ¿de acuerdo en probar primero el comparador foto-modelo antes de entrenar nada más?

## 9. Qué modelo usar en cada paso (para no gastar de más)

Precios de la API por millón de tokens, entrada / salida (tabla del 03/11/2026): Haiku 5.5 0,10 $ / 0,50 $ · Sonnet 5.5 2 $ / 10 $ · Opus 5.5 4 $ / 20 $ · Fable 5.2 8 $ / 40 $. Fable cuesta el doble que Opus, cuatro veces Sonnet y ochenta veces Haiku. No hay medido todavía el gasto real de ningún paso: se mide desde el paso 1.

Reglas:
1. **Comprobar con código, no con un modelo.** Cada paso termina con una prueba automática (un número). Eso cuesta cero.
2. **Empezar por el modelo barato y subir solo si la prueba falla** dos veces seguidas.
3. **Fable solo para decidir y para desatascar**, nunca para picar código ni para tareas repetidas.
4. **Haiku para todo lo que se repite por foto o por documento.**
5. Sin mensajes de «sigue en marcha»: un aviso al terminar.

### Construir el producto (sesiones de trabajo)

| Paso | Crear con | Comprobar con | Subir a |
|---|---|---|---|
| 0. Ordenar el repositorio | Sonnet | Las pruebas existentes | — |
| 1. Formato del expediente (diseño, una vez) | Opus | Revisión de Pablo | Fable si hay duda de fondo |
| 1. Expediente y verificador genérico (código) | Sonnet | Prueba: 39 OK y 1 falta con el Salut | Opus |
| 2. Matriz viva | Sonnet | Prueba: cambiar una cota pone sus celdas en «?» | Opus |
| 3. Pantalla | Sonnet | Captura de pantalla y ojo de Pablo | Opus |
| 4. Prueba de regresiones | Sonnet | Detecta 10 de 10 errores reintroducidos | — |
| 5. Representador: torre del Salut | Opus | Número: coincidencia 3D frente al modelo verificado (> 0,36) | Fable si Opus no lo supera |
| 6. Segundo edificio de punta a punta | Opus dirige; Haiku y Sonnet ejecutan | Recuento de cotas por estado; lámina de fotos a ojo | Fable para los atascos |
| Replantear arquitectura o roadmap | Fable | Pablo | — |

### El producto funcionando (por cada edificio)

| Tarea | Modelo | Por qué |
|---|---|---|
| Elegir idiomas y escribir las búsquedas | Haiku | Corta y repetida |
| Clasificar fotos, leer pies de foto, sacar medidas de textos y licitaciones | Haiku, en lote | Cientos de piezas pequeñas; en lote cuesta la mitad |
| ¿Es del edificio? | Código (geometría); Sonnet con visión solo para las dudosas | La mayoría se resuelve sin modelo |
| Medir ventanas y pasos | El modelo entrenado propio (SegFormer) | Corre en la máquina, sin coste por uso |
| Comparar foto con modelo y señalar diferencias | Sonnet con visión; Opus si no basta | Hay que medirlo con el Salut |
| Escribir o cambiar el modelo 3D | Opus | Lo más difícil del producto |
| Redactar una duda con sus opciones | Sonnet | |
| Coherencia, dos referencias, regresiones | Código | Cero coste |
| Desatascar cuando Opus falla dos veces | Fable | Poco frecuente |
