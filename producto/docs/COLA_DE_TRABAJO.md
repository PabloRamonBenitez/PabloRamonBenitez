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
| 8b | Una sola manera de decir dónde está una pieza: hoy unas se sitúan por su centro y otras por su esquina, y un dato del tercer edificio estaba dado por el centro en una pieza que el tablero sitúa por la esquina | **Hecho** | Toda pieza, sea cual sea su forma, tiene a lo ancho y en fondo lo mismo que ya tenía en alto: dónde empieza, cuánto mide y dónde está su centro, atados por definición. El radio de un cuerpo redondo fija su ancho y su fondo. Se acaban los apaños por forma en el dibujo y en el volumen. Las relaciones se comprueban ahora con lo medido y lo que sale de ello por definición (antes solo con medidas directas), y una relación no segura que las medidas incumplen deja de culpar a las medidas: queda como «no cuadra» y se pide decidir. 3 pruebas nuevas, 151 en total. En los tres edificios los planos salen iguales que antes (comprobado a la vista); en el primero y el segundo desaparecen 22 datos que figuraban como «no se sabe» y sí se sabían (el ancho de un cilindro de radio conocido); en el tercero «el disco sobresale del bloque en fondo» pasa a comprobada y «apoya sobre» sigue sin cuadrar con el alzado (3 m) |
| 9 | La sombra como dato: altura de una pieza a partir de la sombra de otra de altura conocida, en la misma vista | **Hecho, sin dato real todavía** | Pieza nueva (`proceso/sombras.py`): en una vista de satélite, el vector de lo alto de una pieza a su sombra, y el del pie de una arista a lo alto (desplome), son paralelos en toda la imagen y proporcionales a la altura. Con una pieza de altura conocida salen las demás, sin escala, fecha ni hora. Comprueba que los vectores sean paralelos (aparta el que no), que dos referencias den la misma constante (si no, avisa y lo deja como supuesto) y da el margen por el error de señalar. La sombra que cae sobre otra cubierta da la altura sobre ella. **Regla nueva del tablero:** una medida sacada con ayuda de otra (altura por sombra, ancho abatido) declara en qué se apoya, y junto a eso no cuenta como fuente independiente. 7 pruebas con un edificio y un satélite inventados (con ruido al señalar, 600 lecturas, la verdad siempre dentro del margen). **En los tres edificios no hay todavía ninguna altura leída así:** el primero y el segundo no tienen vista desde arriba en su carpeta; en el tercero he ampliado las dos vistas que hay y no he sabido casar con seguridad el pie y lo alto de la torre (vistas muy inclinadas, el pie tapado por la obra nueva): no he puesto números que serían inventados. Es el mismo punto abierto de siempre: quién señala los puntos |
| 10 | Revisar la documentación después | **Hecho** | `DOCUMENTACION_PRODUCTO.md` pasa a la versión 1.2: resumen, recorrido, componentes, tablero (posición única, límites por un lado, fuerza de lo que se sabe, medida apoyada en otra, relaciones vistas), datos, requisitos (42: 13 hechos, 23 parciales, 6 sin empezar), calidad (la planta sin comprobar ya no se enseña), tabla de los tres edificios, geometría (sombra y desplome), método, orden de trabajo y riesgos. Comprobada contra el repositorio: 158 pruebas, las 158 pasan |

## Decisiones que quedan para Pablo tras la segunda tanda

Siguen abiertas las cuatro de arriba. Se añade una y cambia el peso de otra:

5. **En el tercer edificio, ¿la sala en forma de disco apoya sobre el bloque o está encajada en él?** Dos fuentes de fotos dicen «apoya sobre»; el alzado dice que su base está 3 m por debajo de la cubierta del bloque. El tablero lo enseña como «no cuadra» y no elige.
6. **La decisión 2 (quién señala los puntos) es ya la que frena todo:** el abatimiento, las alturas por sombra y la detección de recortes funcionan con imágenes inventadas y esperan lo mismo, puntos señalados en imágenes reales. En la vista de satélite del tercer edificio yo no he sabido señalarlos con seguridad.

## Lo que no se ha hecho en la segunda tanda

- Ninguna altura real leída por sombra o desplome (solo con imágenes inventadas).
- Las pantallas del primer y del tercer edificio no están publicadas con el formato nuevo; solo la del segundo.
- El modelo 3D que enseña la pantalla sigue siendo el anterior, no el que sale del tablero.
- La simetría entra sin eje: iguala tamaños, no coloca una pieza frente a la otra.
- No se ha lanzado ninguna búsqueda ni se ha tocado el entorno.

---

# Tercera tanda (05/12/2026)

Encargo de Pablo: estudiar si los puntos se pueden encontrar comparando varias fotos, de dos en dos y de tres en tres, apoyándose cada uno en los anteriores, hasta tener medidas o planos que abatir.

| N.º | Punto | Estado | Resultado |
|---|---|---|---|
| 11 | El mismo punto en varias fotos | **Hecho como estudio, con fotos inventadas** | `proceso/entre_fotos.py` y 6 pruebas. La idea funciona: de 2 puntos señalados salen unos 130 sin ninguno falso; con ventanas idénticas o fotos muy distintas hacen falta 4 del mismo plano. De paso resuelve «¿este punto está en el plano?» y da en metros lo que está fuera de una cara conocida (la torre detrás de la fachada). Números y límites en `DOCUMENTACION_PRODUCTO.md`, apartado 14. **No está probado con fotos reales ni unido al tablero** |

| 12 | De lo grande a lo pequeño (criterio de Pablo: «saber con qué puntos se empieza y cómo se sigue es donde está la inteligencia») | **Hecho, con edificio inventado** | El tablero tiene niveles (volumen fundamental, secundarios, huecos y salientes, ventanas, carpinterías) y el marco de cada pieza. No se pide un nivel hasta que su marco está atado; lo que está en una cara cabe dentro de ella; cada nivel pide su precisión y su encuadre de foto. El orden de los puntos sale de ahí: primero las esquinas de las caras del volumen (se señalan), después lo de dentro de cada cara atada (se busca solo, dentro de su contorno). Con la cara de frente se lee el ritmo de las ventanas (una cada 4,0 m, diez a lo ancho, en la fachada inventada). 9 pruebas nuevas, 173 en total. En los tres edificios: solo el tercero tiene niveles declarados (bloque como volumen fundamental, torre y sala como secundarios); los otros dos cargan igual que antes. **Falta:** que lo hallado en las fotos vuelva al tablero como medida, y probarlo con fotos reales |

| 13 | Construir algo de verdad: medir en fotos reales | **Hecho para una pieza de un edificio** | `proceso/leer_cajas.py` y funciones nuevas en `proceso/abatir.py`: afinar contra los bordes lo señalado a grandes rasgos, fugas por todas las líneas de cada cara, perspectiva de dos y de tres puntos de fuga, pie tapado, cara puesta de frente y ritmo, aviso de lectura no fiable. 3 pruebas nuevas, 176 en total. **Resultado real (torre del tercer edificio, foto actual):** alto sobre el bloque 56,5 m (el alzado dice 54,8), planta de 4,2 m (66,3 ÷ 16 = 4,15), fondo 16,9 m (15,4 a 18,5), que no se sabía. La foto de época no confirma: su escala depende de un ritmo ambiguo y el lector la marca como no fiable. En el tablero el fondo y el alto de la torre pasan de niebla y supuesto a medidos (por una sola foto, de hoy). **Falta:** dónde está la torre en fondo (sin eso no se dibuja en planta), una segunda foto buena, y lo mismo para los otros dos edificios |

Lo siguiente: situar la torre en fondo y conseguir una segunda foto buena de ella; después, lo mismo con el volumen fundamental de los otros dos edificios.

