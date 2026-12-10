# Auditoría de la memoria del proyecto (07/12/2026)

Pablo: «Es como si cada vez empezásemos de cero… ¿Cómo es que estamos perdiendo eso una y otra vez? Audita qué pasa y audita cómo se puede solucionar.»

**En una frase.** La única memoria del proyecto es la conversación, y la conversación se resume sola cada vez que se llena: 17 veces en 16 días. Lo que no está escrito en el repositorio, en la rama principal y con una prueba que lo vigile, se pierde.

Fuentes de la auditoría:
- tus 224 mensajes de esta sesión y la conversación de la semana del Salut;
- los 17 resúmenes de contexto;
- el historial de git;
- los documentos y las carpetas de trabajo.

## 1. Lo que se ha perdido

**Tu intención: lo que has tenido que volver a explicar**

| Qué | Veces | Una de ellas |
|---|---|---|
| Es un método, no un edificio | 12 | «en vez de hacer un método contigo lo que estoy haciendo es corregir un edificio» (06/12) |
| Usar todas las fotos | 10 | «he perdido la pista de los abatimientos, he perdido la pista de el buscaminas» (05/12) |
| La escala sale de Google, no de personas | 7 | «¿para qué vas a comprobar el tamaño con una persona si tienes cotas…?» (06/12) |
| «Léelo todo otra vez» | 7 | «hay una falta de visión de conjunto que es extraordinaria» (06/12) |
| El algoritmo entrenado | 6 | «¿me vas a hacer repetir este mensaje muchas veces, como llevamos tres?» (01/12) |
| Qué es el producto; el agente solo busca | 6 | «El producto no es un agente» (01/12) |
| Tres vistas y abatimientos | 6, y 2 reenvíos | «con un alzado lateral, un alzado frontal y una planta de cubiertas, yo no necesito más» (05/12) |
| El diagrama que ya había | 2 | «teníamos un diagrama de arquitectura que tienes que recuperar» (05/12) |

Entre las dos conversaciones hay 82 correcciones tuyas, dichas 431 veces.

**Conocimiento técnico que se supo y se olvidó**

- **La cámara por circunferencias** (tus círculos dibujados en el suelo):
  - se hizo el 01/12;
  - se quitó el 06/12 a las 21:15;
  - volvió a las 23:35, cuando dijiste «te tengo que dar una instrucción de simple que no lo tienes ya asimilado».
- **El algoritmo entrenado** está publicado desde el 30/11. Aun así:
  - el 05/12 el asistente dijo «no hay ningún modelo entrenado»;
  - el diagrama de ese día lo quitó;
  - RELEVO.md no lo nombra;
  - el puente entre el algoritmo y el método se borró el 06/12, dentro de un cambio sobre otra cosa.
- **El agente que busca las fotos** existe, pero se ejecutó una sola vez y nadie lee lo que produce. Hoy mismo, en mis specs, lo traté como legado.
- **Lo aprendido en la semana del Salut**:
  - visera y remate se ven desde abajo, así que su borde en la foto es el de delante;
  - un origen por cilindro;
  - dos referencias por medida.

  No llegó al producto. El lector a ciegas del 07/12 cayó en los mismos errores, y el examen se quedó en el 60 % tres veces. El error de los pisos de 3,10 m de la maqueta es de esa misma clase.
- **archiscan, tu tratamiento de los planos (04/12).** Entró en el tablero antiguo, no en las tres vistas. Su regla de independencia volvió a fallar el 07/12.
- **El visor.** Estaba en el repositorio desde el 29/11, y el 05/12 otro agente hizo uno nuevo desde cero, peor.

**Trabajo perdido**

- Las ventanas que leyó el algoritmo en el Crematorio duraron 39 minutos: las borró el guion al regenerar el edificio.
- El diagrama del 01/12 vivió solo como página y en una carpeta temporal. Se redibujó dos veces.
- Tus mensajes se sacaron de la transcripción 4 veces en 25 horas, y nunca se guardaron.
- Hay 18 archivos que citan carpetas temporales; 12 de ellas ya no existen.
- Hay 3,8 GB de trabajo en la carpeta temporal de esta sesión.
- Lo que subiste (148 MB) solo está en esta sesión: tu especificación del agente, la conversación del Salut, archiscan y 6 vídeos.

**Lo que se te volvió a pedir:** 6 veces en esta sesión, 14 contando el Salut. Por ejemplo:
- las fotos del Salut;
- la visera, que ya estaba medida en el satélite;
- planos, después de decir «no hace falta pedir planos»;
- las medidas de Google del Instituto: «Ya tienes las medidas en Google Maps»;
- el vídeo original del dron, 3 veces. Sigue pedido en RELEVO.md.

## 2. Por qué se pierde (de más a menos peso)

1. **La memoria es la conversación, y se resume sola.** Hubo 17 resúmenes en 16 días, todos automáticos, de 1.650 a 4.440 palabras. Guardan la tarea y el «siguiente paso», no tu intención ni lo descartado.

   De los 11 resúmenes de esta sesión:

   | Qué | En cuántos sigue |
   |---|---|
   | El modelo entrenado | 2 |
   | «Cualquier edificio» | 3 |
   | La escala de Google | 4 (ninguno de los 2 últimos) |
   | Las generatrices | 0 |

   «No pedir planos» (01/12) sobrevive a un resumen y se pierde en el siguiente; el 05/12 se piden planos. Releerlo todo, el remedio usado al menos 8 veces, no deja memoria.
2. **La rama principal está vacía.** Todo el proyecto vive en una rama de sesión: 342 cambios, subidos por 4 sesiones y 4 modelos. La principal, de la que arranca cualquier sesión nueva, solo tiene un README de 2023: una sesión nueva empieza literalmente de cero. CLAUDE.md, lo único que se carga solo, tampoco está en la principal.
3. **Cada cambio de rumbo deja atrás lo anterior sin decir por qué.** Lo aprendido vivía pegado al código y se fue con él: la cámara, el puente del algoritmo, la regla de independencia, las ventanas. Ninguna decisión escrita dice qué se queda, qué se congela y por qué.
4. **Documentos de estado que se multiplican y se contradicen.** Unos 24:
   - siete no se tocan desde el 01/12;
   - hay 4 mapas, y 4 auditorías de un mismo día;
   - cuatro documentos dicen ser «la referencia»;
   - RELEVO.md manda un mapa en un apartado y otro en el siguiente.
5. **Todo vive en sitios que se borran:** la carpeta temporal, las cachés, las subidas de una sesión. Las fotos del Salut estaban en otra sesión, cerrada a esta.
6. **Las lecciones están mezcladas con las respuestas.** Los métodos del Salut viven en la carpeta de la maqueta, y al lector a ciegas se le prohibió entera para que no viera las cifras. Con ellas se fueron las lecciones.
7. **Los encargos a otros agentes salen del resumen, no de una memoria.**
   - El del visor no nombraba el que ya existía.
   - El de Fable no nombraba el algoritmo.
   - El de Gemini medía con personas.

Aparte: 9 mensajes tuyos se quedaron en cola, en 4 ocasiones, mientras yo trabajaba. El de las tres vistas llegó 8 horas tarde.

## 3. Lo que sí ha funcionado

Sobrevive lo que cumple tres cosas a la vez: **está escrito en el repositorio, se carga solo y una prueba falla si se olvida.**

- **CLAUDE.md** se carga solo en cada turno, tras cada resumen y en cada agente. Los dos últimos resúmenes ya copian sus 6 reglas, y la regla de los tres intentos se cumplió.
- **Tus correcciones convertidas en comprobaciones.** Ya corren solas 30 de 74. Una impide pedirte lo que ya está; otra cazó nombres de edificios en el código.
- **El examen:** un número encontró lo que ninguna comprobación veía.
- **Git:** la cámara se recuperó en dos horas porque estaba en el historial.

Todo lo demás se ha perdido al menos una vez.

## 4. Cómo se soluciona

Está escrito como spec, con sus pruebas: `specs/M_la_memoria.md`, 12 pruebas que hoy fallan.

1. **Todo a la rama principal.** El proyecto entero, con CLAUDE.md, la memoria y los specs, para que una sesión nueva lo encuentre (necesita tu visto bueno).
2. **Una memoria escrita, con estructura** (`producto/memoria/`), que no es la conversación:
   - **intención:** tus frases, con fecha. Solo cambia si lo dices tú;
   - **decisiones:** qué, por qué, qué se descartó, qué se queda y qué se congela;
   - **conocimiento:** cada lección con la prueba que la vigila. Aquí van los métodos del Salut, sin las cifras de la maqueta, para que un lector a ciegas pueda leerlos;
   - **componentes:** una ficha por pieza (agente, algoritmo, método, planos, puerta, examen, visor): viva, congelada o archivada, y dónde se mide su calidad;
   - **aportes:** todo lo que has dado, con fecha y un sitio que no se borra;
   - **preguntas:** lo que se te ha preguntado y tu respuesta, o «pendiente». Antes de preguntarte, se mira aquí.

   El estado de cada edificio no se escribe a mano: lo da el camino (`--estado`, spec A5).
3. **Nada que importe en sitios que se borran.** Lo que no puede ir a un repositorio público va a un sitio fijo, apuntado con su huella:
   - las fotos de terceros;
   - los vídeos;
   - tus mensajes enteros, que contienen claves.
4. **Al empezar, la memoria se enseña sola.** El repositorio trae un arranque que, en cada sesión nueva o tras un resumen, enseña la intención, las decisiones vigentes, lo que falta en cada edificio y las preguntas pendientes. El resumen deja de ser la memoria.
5. **Se escribe al momento:** en el mismo cambio que aplica una decisión, una lección o un aporte, no al final. Los encargos a otros agentes salen de la memoria.
6. **Cada corrección tuya, vigilada.** Cada una tiene la comprobación que la vigila o dice por qué no puede tenerla. Hoy 52 de 82 no tienen nada, entre ellas «es un método, no un edificio».
7. **Un sitio para cada cosa.** En docs/ solo los documentos vivos; lo demás, a docs/historico/. Nada se congela sin su decisión.

**Qué cambia en la próxima sesión.** Abre la rama principal, y CLAUDE.md la manda a la memoria. El arranque le enseña, entre otras cosas:
- «es un método, no un edificio»;
- «el algoritmo y el agente están vivos y esto es lo que les falta»;
- «la escala sale de Google»;
- «la pregunta de los pisos de la maqueta sigue pendiente».

Antes de pedirte nada mira los aportes, y antes de retirar algo escribe la decisión. Si una de estas cosas se olvida, falla una prueba antes de que lo notes tú.

## 5. Lo que necesito de ti

1. **El visto bueno para llevar todo a la rama principal.** Lo haría con una petición de cambios que puedes revisar.
2. **Dónde guardar lo que no puede ir a un repositorio público:** las fotos de terceros, los vídeos del dron y tus mensajes enteros. ¿Una carpeta de tu Drive?
3. **Si tus documentos y tu código pueden ir al repositorio**, que es público: la especificación del agente y archiscan.

Siguen pendientes las dos preguntas de antes: los pisos de la maqueta y cómo contar los tres intentos.

**Respuestas de Pablo (07/12):**
1. «Tienes mi visto bueno»: todo a la rama principal, con una petición de cambios que él revisa.
2. Su Drive, en carpetas. Está hecho: «Producto edificios 3D», con specs, documentación, aportes, fotos y datos de evaluación. Lo que hay fuera del repositorio está apuntado con su huella en `memoria/aportes/huellas.txt`.
3. «Sí»: su especificación del agente y archiscan van al repositorio, en `memoria/aportes/`.

Los pisos de la maqueta y los tres intentos quedan para después («lo vemos después»), igual que su revisión de los specs.

**Más respuestas de Pablo (07/12):**
- **Las láminas de `maqueta_salut/` hechas con fotos de terceros:** «me da un poco igual». Se quedan en el repositorio.
- **Los 6 vídeos del dron:** le da igual cómo. Se subieron a su Drive, partidos en 35 trozos sin pérdida.
- **La petición de cambios a la rama principal:** «vigílala». Se vigila, y se le avisa de comentarios y revisiones.
