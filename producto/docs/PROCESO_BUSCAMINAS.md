# El buscaminas: el proceso que construye el modelo

Estado: propuesta para aprobar (01/12/2026). Sustituye a la idea de «matriz que se rellena una vez» y engloba la lectura completa de cada foto (`SPEC_LECTURA_COMPLETA.md`).

## 0. De dónde sale (Pablo, 22/11)

- «Zonas en filas, fotos en columnas, y cuando funcionen todas está listo.»
- «Las zonas también tendrían que coincidir entre ellas.»
- «Es como un buscaminas: lo que no se sabe se deja como incógnita y no para el trabajo.»
- «Un método distinto, no exacto, pero acaba en un método exacto por probabilidades»: rangos que se van cerrando.
- «No entiendo por qué vas a corregir cosas del modelo en vez de anotarlas.»

Hasta hoy la matriz era una **acción**: se rellenaba a mano una vez y caducaba. Aquí pasa a ser un **proceso**: un ciclo que no para mientras quede algo por saber. Cada información nueva abre casillas, cada casilla abierta cierra rangos, y cada rango cerrado puede abrir otras casillas.

## 1. El tablero

- **Filas: los elementos físicos y las zonas del edificio.** Un elemento físico es una cosa real (la primera grada, el arco de la fachada sur, la arista del alero). Una zona agrupa elementos (la sala sur, el podio).
- **Columnas: las fuentes.** Fotos, vistas de satélite, dibujos, planos, documentos. Entran y salen columnas en cualquier momento.
- **Las juntas entre zonas también son casillas:** dos zonas que se tocan tienen que coincidir en su borde (misma altura, mismo plano, misma arista).

**Estados de una casilla (zona × fuente):**

| Estado | Qué significa |
|---|---|
| No se ve | La fuente no enseña esa zona, comprobado con la fuente ya situada |
| Sin leer | Se ve, pero aún no se ha hecho el inventario de esa fuente |
| Leída | Hay elementos de esa zona en el inventario de la fuente |
| Encaja | Los elementos de esa fuente caen dentro de los rangos del modelo |
| No encaja (mina) | Contradicen el modelo más allá de la incertidumbre |
| Caducada | Cambió algo de lo que dependía; hay que volver a contrastar |

## 2. Las incógnitas son rangos, no números

- **Cada medida del modelo es un rango** (mínimo y máximo, o una distribución) con su origen, nunca un número suelto.
- **Un supuesto es un rango ancho declarado.** Por ejemplo, la altura del podio entre 0 y 1,5 m porque no hay fuente.
- **Cada lectura de una fuente es otro rango**, por su incertidumbre en píxeles, su escala y su objeto de escala.
- **Abrir una casilla = cruzar rangos:** el rango nuevo es la parte común. Si la parte común está vacía, es una **mina**: se marca y se anota, **no se corrige el modelo sin permiso**.
- **Una incógnita está cerrada** cuando su rango cabe en la tolerancia de la medida y viene de al menos dos fuentes independientes (la regla de las dos referencias de siempre).
- **El modelo 3D se dibuja con el valor central de cada rango**, y en la pantalla se ve cuánto falta para cerrarlo.

## 3. Las «cifras» del buscaminas: reglas que propagan

En el buscaminas, cada casilla abierta dice algo de sus vecinas. Aquí las reglas que propagan información de una medida a otras son:

1. **Mismo elemento en dos fuentes** (lo de `SPEC_LECTURA_COMPLETA.md`): la circunferencia en planta y la elipse en la foto son el mismo anillo.
2. **Juntas entre zonas:** si dos zonas comparten una arista, lo que se sabe de una acota la otra.
3. **Geometría del edificio:** simetrías, módulos repetidos, paralelismo, perpendicularidad, tangencias, centros comunes (los anillos del podio tienen el mismo centro) y la ley de generación de las superficies (los paños de cono de las conchas).
4. **Oficio y normas de la época:** alturas de planta, escalones, petos, ladrillo y series prefabricadas, como rangos de partida.
5. **Proyecciones:** una altura en un alzado y su sombra en la planta son la misma medida vista de dos maneras.

Cuando una incógnita se cierra, el proceso revisa todas las reglas en las que aparece. Así una medida cerrada en una zona puede cerrar otras sin abrir ninguna fuente nueva.

## 4. El ciclo

Se dispara con cualquier novedad:
- entra una fuente;
- la persona marca o corrige algo;
- cambia una medida;
- se aprueba o se deshace una pareja.

Los pasos de cada vuelta:

1. **Leer entera** cada fuente nueva: inventario completo, sin saber qué se busca.
2. **Situarla** respecto al edificio: escala, cámara por puntos de fuga, tipo de vista. Si no se puede todavía, queda leída y sin situar.
3. **Emparejar** sus elementos con los elementos físicos ya conocidos, o crear elementos físicos nuevos.
4. **Abrir casillas:** cruzar rangos, marcar encaja / no encaja / mina.
5. **Propagar** por las reglas del apartado 3 hasta que nada cambie.
6. **Caducar** lo que dependía de lo que cambió.
7. **Elegir la siguiente jugada** (apartado 5) y hacerla, o, si no hay ninguna que aporte, pedirla a la persona.
8. **Anotar en el diario** qué se abrió, qué se cerró, de dónde salió y qué mina apareció.

El ciclo se repite sin que nadie lo pida, hasta que todas las incógnitas del modelo estén cerradas o no quede jugada útil. Una incógnita abierta nunca detiene el resto: se trabaja alrededor de ella.

## 5. La siguiente jugada: la que más información da por menos coste

De más barata a más cara:

1. **Usar lo ya leído:** elementos sin pareja que, con la última novedad, ya se pueden emparejar.
2. **Leer una fuente que se tiene y no se ha leído entera.**
3. **Buscar fuentes nuevas, dirigido:** el buscador recibe del tablero qué zona falta, desde dónde se vería y qué tipo de foto sirve (aérea, de frente, con escala). Es el «buscador guiado por la matriz» del roadmap.
4. **Pedírselo a la persona**, solo si 1 a 3 no dan nada, y siempre dibujado: la zona marcada en el plano o en el modelo y una flecha desde dónde haría falta mirarla. Nunca códigos.

Cada jugada se valora por **cuánto estrecharía los rangos abiertos** (las incógnitas que toca, por lo anchas que están, por su peso en el volumen) dividido por su coste.

## 6. Lo que ve la persona

- **El tablero es el propio modelo pintado:** verde cerrado, ámbar con una sola fuente, rojo supuesto, y una marca de mina donde algo no encaja.
- **Al tocar una pieza:** sus rangos, de qué fuentes y elementos vienen, y la historia de cómo se fueron cerrando (el diario).
- **Sobre cada foto, su inventario por capas:** con pareja o sin ella.
- **Lo que el proceso va a hacer después** (su siguiente jugada), y lo que necesita de ella, si algo.

## 7. Reglas de Pablo que el proceso respeta siempre

- Anotar, no corregir: una mina se señala; el modelo solo cambia con su visto bueno.
- No regenerar el modelo entero; se cambia lo que cambia.
- Dos referencias independientes para dar algo por cerrado.
- Lo que no se sabe es incógnita y no para el trabajo.
- Las zonas tienen que coincidir entre ellas.
- Medir en la foto, no en el mapa: el mapa orienta.

## 8. Datos (en el expediente)

| Archivo | Qué guarda |
|---|---|
| `elementos.json`, `fisicos.json` | Inventario y elementos físicos (ver `SPEC_LECTURA_COMPLETA.md`) |
| `rangos.json` | Cada incógnita con su rango actual, su origen y si está cerrada |
| `reglas.json` | Las reglas que propagan, de los tipos del apartado 3, con las incógnitas que unen |
| `tablero.json` | El estado de cada casilla zona × fuente y de cada junta (lo que hoy es `matriz.json`) |
| `diario.json` | Cada vuelta del ciclo: disparador, casillas abiertas, rangos cerrados, minas, jugada elegida |

## 9. Cómo se da por bueno: un método para cualquier edificio, no para dos

**Riesgo:** afinar el proceso para el Salut y el crematorio hasta que funcione con ellos y no con otro. Ya pasó con el contador de plantas, que acertaba en las fotos de desarrollo y en las nuevas acertó 9 de 33.

**Reglas:**

1. **Edificios de desarrollo y edificios de prueba, separados y fijados antes de construir.**
   - **Desarrollo** (se puede mirar todo): Hotel Salut, crematorio de Kyiv.
   - **Prueba** (no se mira nada hasta el final): varios edificios de tipos distintos, elegidos y escritos en `casos/PRUEBA.md` antes de empezar, con un commit que lo demuestre: un bloque de viviendas, una torre con muro cortina, uno con cúpula o láminas curvas, uno de ladrillo con huecos repetidos, uno con planta irregular. En cada uno tiene que haber medidas publicadas: alturas, largos, número de plantas, diámetros.
   - Las medidas publicadas de los edificios de prueba no las ve el proceso. Solo se usan para puntuar.
2. **El código se congela** (un commit con fecha) antes de pasar los edificios de prueba, y se pasan **una sola vez**. Si después se cambia algo, hace falta otro edificio de prueba nuevo.
3. **Ningún código lleva el nombre de un edificio** ni números propios de uno. Lo de cada edificio va solo en sus datos (expediente, fuentes). Una prueba automática busca nombres de edificios en el código del proceso y falla si encuentra alguno.
4. **Las mismas medidas para todos:**
   - qué parte de las medidas del modelo se cierra sola con dos fuentes;
   - error frente a las medidas publicadas;
   - emparejamientos falsos;
   - minas falsas (algo marcado como que no encaja que luego sí encajaba);
   - cuántas cosas hubo que pedir a la persona;
   - tiempo y coste.
5. **Se informa todo, también lo que sale mal**, sin elegir el mejor de varios intentos.

**Comprobaciones durante el desarrollo** (no valen como prueba): el Salut, repitiendo sus fuentes en el orden en que llegaron sin las lecturas escritas a mano, y viendo si encuentra los 12 errores que Pablo encontró a ojo; el crematorio, contando cuántas piezas pasan a verde sin pedir nada.

## 10. Orden de construcción

0. Elegir y fijar los edificios de prueba (`casos/PRUEBA.md`) y la prueba automática contra nombres de edificios en el código. Antes de escribir nada del proceso.
1. `rangos.json` y el cruce de rangos sobre las medidas que ya existen. Sustituye al «valor + tolerancia» sin perder nada.
2. Lectura completa en vistas de satélite y emparejamiento (pasos 1 a 5 de `SPEC_LECTURA_COMPLETA.md`).
3. Reglas de propagación: mismo elemento, centros comunes, juntas, simetrías.
4. El ciclo con su diario, disparado por fuente nueva.
5. Elección de jugada y buscador dirigido.
6. Pantalla: tablero sobre el modelo, diario y petición dibujada.
7. Antes de este punto, `casos/PRUEBA.md` fijado y el código congelado. Después, la prueba del apartado 9, una vez, con números.
