# Cola de trabajo del método

Encargo de Pablo (04/12/2026, noche): «sigue con el método, no solo con el ejemplo». Cada punto: prueba con edificio inventado →
los tres edificios de desarrollo sin tocar el código entre uno y otro → todas las pruebas pasan → subido. Si algo no sale, se dice.

| N.º | Punto | Estado | Resultado |
|---|---|---|---|
| 1 | Épocas: cada medida lleva su época; el proyecto declara la suya; una diferencia entre épocas es un «cambio», no una mina | **Hecho** | El tablero resuelve primero con las medidas de la época del proyecto; una medida de otra época se adopta (y no cierra), apoya o se anota como cambio. 4 pruebas nuevas. En el tercer edificio: 3 cambios anotados, 0 minas; el fondo del bloque queda como «solo se conoce por una fuente de hoy» |
| 2 | Relaciones comprobadas, no declaradas: el tablero confirma o desmiente una relación cuando hay datos a los dos lados | **Hecho** | Cada relación declarada queda en uno de cuatro estados: comprobada (ya puede cerrar datos), desmentida (deja de propagar; no es una mina), compatible (cabe, pero con margen ancho) o sin comprobar. 3 pruebas nuevas. En los tres edificios aún no hay ninguna relación con medidas independientes a los dos lados: ninguna cambia de estado, y es correcto |
| 3 | Qué piezas comparten plano, para proponer solo abatimientos válidos | **Hecho** | El tablero dice si la cara de una pieza está en el mismo plano que la de referencia: sí, no o no se sabe. Si no, no se propone ni se mide; si no se sabe, lo medido entra como supuesto («vale si está en el mismo plano»). Un cuerpo redondo nunca se mide así. 2 pruebas nuevas. En el tercer edificio ya no propone medir la torre sobre la fachada del bloque como si fuera seguro |
| 4 | Detectar si una foto está recortada antes de usarla para proporciones | **Hecho** | Con las tres direcciones de una caja señaladas en la foto (ancho, fondo y vertical) se calcula por dónde pasaba el eje de la cámara: si no cae en el centro, la foto está recortada, y la medida se corrige con ese punto. Con la cámara inventada: el caso que daba 17,4 m en vez de 14 ahora da 14,0 (entre 13,6 y 14,6 con 1 píxel de error; entre 13,0 y 16,1 con 3). Sin aristas verticales señaladas no se puede comprobar, y el resultado lo dice. 2 pruebas nuevas. **Sin probar con fotos reales** |
| 5 | Planos: distinguir en el dibujo lo que es convenio de lo que está confirmado | **Hecho** | Dos trazos nuevos: gris de puntos y rayas para el origen de medidas (convenio) y naranja para lo que solo se conoce por fuentes de otra época. La línea continua queda solo para lo confirmado por dos fuentes independientes de la época del proyecto. 1 prueba nueva. En el tercer edificio ya no hay ninguna línea continua (antes salía una, que era el origen) |
| 6 | (añadido) El buscador acepta las peticiones del tablero | **Hecho, sin ejecutar** | `python -m curador <nombre> <ciudad> --salida … --jugadas casos/<proyecto>/jugadas.json`: las consultas del tablero van antes que las de huecos por sectores, por turnos entre piezas, sin repetir y con tope. 1 prueba nueva. **No se ha lanzado ninguna búsqueda**: consumen cuota de pago y eso queda para cuando Pablo lo diga |

## Decisiones que quedan para Pablo

1. **¿De qué época es el alzado «propuesta» del tercer edificio?** No tiene fecha y lo he tomado como de la época del proyecto (1971). Si es una propuesta de reforma reciente, sus medidas no describen lo construido en 1971 y habría que marcarlo así. De eso depende si la diferencia de diámetro del disco (37,44 m en el alzado, 33–36 m hoy) es un cambio, un error del alzado o un error de la lectura de satélite.

2. **El abatimiento y la detección de recortes necesitan puntos señalados en la foto** (esquinas de una cara, aristas verticales). Hoy los señalo yo. ¿Quieres que el siguiente paso sea que los señale el usuario en la pantalla, o intentar que el sistema los encuentre solo? Lo primero es más corto y seguro; lo segundo es lo que quita trabajo de verdad.
3. **La mina del diámetro del disco del tercer edificio** (37,44 m en el alzado; 33–36 m en el satélite de hoy) sigue abierta. Hace falta una tercera fuente o tu criterio.
4. **¿Lanzo el buscador con las peticiones del tablero?** Ya está conectado (punto 6), pero cada búsqueda en la web consume cuota de pago. Dime para qué edificio y con qué tope.

## Lo que no se ha hecho esta noche

- Nada de esto se ha probado con fotos reales, salvo el abatimiento de una fachada (resultado en `DOCUMENTACION_PRODUCTO.md`, 14.4).
- La torre del tercer edificio sigue sin fondo: su cubierta se ve en el satélite y no está medida.
- La pantalla no enseña todavía el tablero, los planos ni las peticiones (paso 5).

---

# Segunda tanda (madrugada del 05/12/2026)

Encargo de Pablo: «revisa la documentación antes y después».

| N.º | Punto | Estado | Resultado |
|---|---|---|---|
| 0 | Revisar la documentación antes de seguir | **Hecho** | `DOCUMENTACION_PRODUCTO.md` rehecha como versión 1.1: tenía secciones descolocadas, tablas con números viejos y un resumen que decía que el tablero no existía. Requisitos: 11 hechos, 21 parciales, 7 sin empezar, de 39 |
| 7 | La pantalla deja de enseñar la planta sin comprobar y enseña los planos del tablero, sus dudas y sus peticiones | **Hecho** | Sección nueva «Planos del edificio, según lo que se sabe», para cualquier proyecto con tablero: los tres planos, cuántas líneas están confirmadas, lo que se contradice, lo que ha cambiado, lo que no se puede dibujar y lo siguiente que hace falta, con las peticiones iguales juntas en una frase (24 → 5 en el caso publicado). La planta trazada sobre una sola vista ya no se enseña. Publicada la pantalla del segundo edificio (versión 7). 1 prueba nueva. Falta: los otros dos edificios no tienen pantalla con el formato nuevo |
| 8 | Los hechos cruzados entre fotos («son simétricas», «apoya sobre») entran en el tablero como relaciones declaradas | **Hecho** | Lo que dos fuentes independientes ven entre dos piezas entra en el tablero como relación: son simétricas, son iguales, tienen el mismo centro, una apoya sobre otra, está por encima, está detrás o delante, llega más alto, sobresale por los dos lados. Las de «detrás», «más alto» y «sobresale» no dan un número sino un límite por un lado: el tablero ya sabe trabajar con eso. Una relación vista no es una medida: pasa lo medido de una pieza a la otra sin darlo por cerrado; cuando hay medidas a los dos lados queda comprobada o desmentida, y se dice en qué. Lo que no se sabe pasar a números (paralelas, piezas de forma no conocida, un solo testigo) se lista y no se inventa. **Fallo de fondo encontrado y corregido:** un supuesto podía estrechar un dato medido; ahora lo más débil nunca corrige a lo más fuerte (un supuesto no toca una medida, una medida sustituye al supuesto, una relación sin comprobar no toca un dato cerrado). 14 pruebas nuevas con un edificio inventado. En los tres edificios: el primero no tiene lista de fuentes (nada que cruzar); en el segundo la simetría de las dos salas (9 fuentes) pasa alto y ancho de una a otra, sin comprobar aún; en el tercero «el disco apoya sobre el bloque bajo» queda desmentida por el alzado (la base del disco está 3 m por debajo de la cubierta del bloque: está encajado, no apoyado) y «sobresale en fondo» también, pero esto último por un dato mal declarado, que destapa el punto 8b |
| 8b | Una sola manera de decir dónde está una pieza: hoy unas se sitúan por su centro y otras por su esquina, y un dato del tercer edificio estaba dado por el centro en una pieza que el tablero sitúa por la esquina | En curso | |
| 9 | La sombra como dato: altura de una pieza a partir de la sombra de otra de altura conocida, en la misma vista | Pendiente | |
| 10 | Revisar la documentación después | Pendiente | |
