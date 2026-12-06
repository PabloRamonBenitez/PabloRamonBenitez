# Diseño: piezas giradas y plantas de polígono en el tablero

Para decidirlo con Pablo antes de tocar el centro del sistema (06/12/2026, madrugada). No se ha cambiado nada del tablero.

## 1. El problema, con los tres edificios

El tablero describe cada pieza en tres ejes comunes a todo el edificio: X (a lo ancho), Y (en fondo) y Z (en alto). Una caja es su
posición y su tamaño en cada eje (x, ancho, y, fondo, base, coronación); una pieza redonda, su centro y su radio.

- **Lo que está girado no cabe.** Las dos salas del Crematorio miran a 150°. Su «ancho» y su «fondo» en los ejes del tablero no son
  suyos: son los de la caja que las envuelve. Hoy se marcan como giradas, el diario y la pasada esconden esas cuatro variables, y se
  miden con variables propias (la mitad del ancho, el largo). Es un parche: funciona para las salas porque son una forma registrada.
- **Una planta que no es un rectángulo no se puede describir.** La base del Salut tiene alas; el bloque del Instituto, tramos. Se
  dibuja la caja que los envuelve y se avisa.
- **Consecuencia.** Los planos y el 3D solo son fieles con cajas alineadas, cuerpos redondos y las formas del registro (lente, concha
  entre dos arcos). Un edificio cualquiera necesita más.

## 2. La propuesta: cada pieza con su propio marco

1. **El giro, una variable más.** Cada pieza tiene un centro en planta y un giro (en grados), con su rango, su fuente y su estado, como
   cualquier otra medida. Sin giro declarado, el giro es 0 por convenio y todo funciona como hoy.
2. **Las medidas, en el marco de la pieza.** Su ancho y su fondo son los suyos, medidos a lo largo de sus fachadas. La caja que la
   envuelve en los ejes del edificio sale de ellos y del giro (ancho envolvente = ancho·|cos giro| + fondo·|sen giro|). Mientras el
   giro no se sepa, esa caja sale con un rango ancho y no se cierra nada en los ejes del edificio: es lo honesto.
3. **Plantas de polígono, de un catálogo.** En vez de vértices sueltos (muchas incógnitas, difíciles de medir dos veces), un catálogo
   de plantas con pocas medidas cada una: rectángulo, L, T, U, trapecio, círculo, y las formas propias que ya existen. Cada una dice qué
   medidas tiene (el largo y el ancho de cada brazo de la L, por ejemplo) y cómo se dibuja en planta, alzado y sección. Es lo mismo que
   ya se hace con la concha entre dos arcos.

## 3. Qué cambia en cada parte

| Parte | Qué cambia |
|---|---|
| Tablero | El giro como variable; la caja envolvente sale del giro y de las medidas propias (con rangos, porque lleva senos y cosenos). Las reglas de apoyo, igualdad y cadena no cambian. Las de alineación entre dos piezas solo valen si tienen el mismo giro: si no, se avisa |
| Buscaminas | Desaparece el caso «girada»: se pide el giro (desde arriba, por la dirección de una fachada) y las medidas propias. Las caras de frente y de lado de una pieza girada son las de su marco |
| Lectores | La vista desde arriba mide el giro y las medidas propias. Abatir, leer cajas y situar calculan las esquinas en el marco de la pieza. El lector de alzados ya trabaja con medidas propias |
| Planos y 3D | Se dibujan en el marco de la pieza. El 3D por piezas ya lo hace con las salas del Crematorio |
| Lecturas antiguas | Lo leído en los ejes del edificio de una pieza girada se marca y no se usa como medida propia |

## 4. Riesgos

- **Tocar el centro puede romper los tres edificios.** Se hace detrás de una prueba de no regresión: con todos los giros a 0, los tres
  tableros tienen que dar exactamente lo mismo que hoy.
- **Rangos con senos y cosenos.** Se propagan por cotas (el mínimo y el máximo de la expresión en el rango del giro), no por la regla
  lineal de hoy. Es más lento, pero las piezas son pocas.
- **Un giro mal medido lo arrastra todo.** Por eso el giro tiene que cerrarse con dos fuentes como cualquier otra medida antes de
  usarse para cerrar las medidas de la caja envolvente.

## 5. Orden de trabajo (cada paso con sus pruebas y sin romper lo anterior)

1. El giro como variable, con convenio 0 y sin efectos. Prueba: los tres tableros, idénticos a hoy.
2. La caja envolvente a partir del giro. Las salas del Crematorio pasan a usarla y se quitan los parches de «girada».
3. La vista desde arriba mide el giro; abatir y situar trabajan en el marco de la pieza.
4. El catálogo de plantas: L y trapecio primero, para la base del Salut y el bloque del Instituto.

Estimación: el paso 1 y el 2, una noche; el 3 y el 4, otra.

## 6. Lo que tiene que decidir Pablo

- ¿Catálogo de plantas o vértices sueltos? Mi recomendación: catálogo, porque cada forma tiene pocas medidas que se pueden comprobar
  dos veces, y es como dibuja un arquitecto.
- ¿Cuándo? Mi recomendación: después de cerrar las alturas con los alzados (tu método) y de tener el visor, que son lo que más cambia
  los resultados de los tres edificios ahora.
