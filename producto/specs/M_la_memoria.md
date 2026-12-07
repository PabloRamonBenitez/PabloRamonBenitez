# M · La memoria del proyecto

**Para qué.** «Es como si cada vez empezásemos de cero» (Pablo, 07/12). Se pierden la intención (qué quiere Pablo y por qué) y el conocimiento que se va creando: el algoritmo entrenado, el agente, el tratamiento de los planos, el método de los alzados y la planta. La auditoría (`memoria/AUDITORIA_MEMORIA.md`) explica por qué, con pruebas. En corto:

- **La rama principal está vacía.** Solo tiene un README de 2023. Todo el proyecto (342 cambios: código, reglas, documentos, specs) vive en una rama de esta sesión, y una sesión nueva arranca de la principal: de cero.
- **La memoria es la conversación,** y la conversación se resume cada vez que se llena. El resumen guarda tareas, no el porqué ni lo descartado.
- **Lo que da Pablo no se guarda.** Su especificación del agente (01/12), archiscan con el tratamiento de los planos (04/12), la conversación de la semana del Salut y los vídeos del dron están solo en las subidas de esta sesión.
- **El trabajo vive en sitios que se borran.** 3,8 GB en la carpeta temporal, y 15 archivos vivos del producto citan carpetas que ya no existen.
- **Documentos que se escriben una vez y se abandonan.** Hay 5 auditorías y 4 mapas; RELEVO dice que el camino principal es el buscaminas.
- **Lo que Pablo corrige no siempre se vigila.** De 82 correcciones, 52 no tienen comprobación.
- **Al cambiar de rumbo, se abandona lo anterior** sin decir qué se queda y por qué: el agente, el algoritmo, archiscan, lo aprendido en el Salut.

## Qué tiene que pasar

1. **La memoria vive en la rama principal.** El proyecto entero, con CLAUDE.md, la memoria y los specs, se lleva a la rama principal (necesita el visto bueno de Pablo), y cada sesión trabaja sobre ella. Una sesión nueva encuentra todo.
2. **Una memoria escrita, con estructura** (`producto/memoria/memoria.json`, y la página que se lee, `memoria/MEMORIA.md`, que sale de ella con `python -m proceso.memoria`). Seis partes:
   - **intención**: lo que quiere Pablo, en sus palabras y con fecha. Solo cambia cuando lo dice él;
   - **decisiones**: fecha, qué, por qué, qué se descartó y si sigue vigente. Cada cambio de rumbo es una decisión: qué se queda, qué se congela y por qué;
   - **conocimiento**: cada lección aprendida, con la prueba o la comprobación que la vigila (por ejemplo, la de los pisos medidos en el frente, que vigila E4);
   - **componentes**: una ficha por cada etapa del camino y cada carpeta del producto. Dice qué es, si está vivo, en legado o archivado, dónde vive y dónde está medida su calidad;
   - **aportes**: todo lo que ha dado Pablo (fotos, medidas de Google, planos, vídeos, sus especificaciones, archiscan…), con fecha y un sitio que no se borra;
   - **preguntas**: lo preguntado a Pablo y su respuesta, o «pendiente». Antes de preguntarle algo, se mira aquí.
3. **Nada que importe vive solo en sitios que se borran.**
   - Ningún archivo vivo cita carpetas temporales, cachés ni las subidas de una sesión.
   - Lo que haga falta de ahí va al repositorio. Las fotos de terceros no, porque el repositorio es público: van a un sitio fijo (el Drive de Pablo), apuntado con su huella.
4. **Al empezar, se lee la memoria.**
   - El repositorio trae su arranque (`.claude/settings.json`, «SessionStart»). En cada sesión nueva, o retomada tras un resumen, enseña la intención, las decisiones vigentes, lo que falta en cada edificio y las preguntas pendientes.
   - CLAUDE.md dice: tras un resumen, leer la memoria antes de hacer nada.
5. **Lo que corrige Pablo no se pierde.** Cada corrección tiene la comprobación que la vigila o dice por qué no se puede convertir en comprobación.
6. **Se escribe al momento, no al final.** Cada decisión, lección, aporte o respuesta de Pablo entra en la memoria en el mismo cambio que la aplica. Los encargos a otros agentes se escriben desde la memoria, y lo que encuentren vuelve a ella.
7. **Un solo sitio para cada cosa.**
   - En docs/ quedan solo los documentos vivos; los informes y mapas de días pasados van a docs/historico/.
   - Nada se congela ni se archiva sin una decisión que diga por qué y qué se queda de ello.

## Cómo se comprueba (`specs/pruebas/test_M_memoria.py`)

| Prueba | Escenario → se espera |
|---|---|
| M1 la rama principal | main tiene CLAUDE.md, la memoria, el método y los specs |
| M2.1 las seis partes | Intención con fecha, cita y autor; decisiones; conocimiento; componentes; aportes; preguntas |
| M2.2 fichas | Cada etapa del camino y cada carpeta del producto tiene ficha; los vivos, con su evaluación existente |
| M2.3 decisiones y lecciones | Cada decisión con porqué y estado; cada lección con una prueba que existe |
| M2.4 aportes a salvo | Cada aporte de Pablo en el repositorio (y existe) o fuera con huella; entre ellos el agente, archiscan y el Salut |
| M2.5 preguntas | Cada una respondida o pendiente; la de la maqueta, apuntada |
| M2.6 página al día | MEMORIA.md sale de memoria.json |
| M2.7 documentos vivos | En docs/ solo los vivos que lista la memoria; lo demás, a docs/historico/ |
| M2.8 lo congelado, con su decisión | Cada cosa en legado/ o archivo/ aparece en una decisión |
| M3 nada efímero | Ningún archivo vivo cita carpetas que se borran (hoy 16) |
| M4 arranque | Una sesión nueva enseña intención, decisiones y preguntas pendientes |
| M5 correcciones | Las 82, cada una con su comprobación o su porqué (hoy 52 sin nada) |

M2.3 pide además que esté lo aprendido en la semana del Salut (las generatrices, lo que tapa la visera, dos referencias por medida), sin las cifras de la maqueta, para que pueda leerlo un lector a ciegas.

**Hoy:** fallan las 12.

**Lo que necesita a Pablo:**
- el visto bueno para llevar todo a la rama principal;
- dónde guardar lo que no puede ir a un repositorio público (las fotos de terceros, los vídeos del dron): ¿una carpeta de su Drive?;
- si sus documentos y su código (la especificación del agente, archiscan) pueden ir al repositorio, que es público.
