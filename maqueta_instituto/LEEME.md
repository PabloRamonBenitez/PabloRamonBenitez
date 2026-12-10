# Maqueta del Instituto de Información Científica (UkrINTEI), Kyiv

Hecha a mano el 09/12/2026, como la del Salut, a petición de Pablo. Es la respuesta de este edificio:
**un lector a ciegas no abre esta carpeta.**

- `cotas.py`: cada medida en metros y de dónde sale.
- `edificio.py`: el volumen. `python3 edificio.py [salida.stl]` → STL estanco en milímetros a 1:300 (507 × 115 × 204 mm).
- `comprobar.py`: comprueba el volumen contra cada medida de Pablo, la sección, el alzado y las juntas; sale con error
  si algo no pasa. Con la vista de Google enderezada (`r121.png`, fuera del repositorio) dibuja encima la planta del
  volumen: `python3 comprobar.py x CARPETA`.

Las imágenes que dio Pablo (alzado, láminas de la torre y del ovni, fotos y medidas de Google) no están en el
repositorio, porque es público.

## Cómo se sacó la planta (método de Pablo, 09/12)

La vista de Google, girada para que la fachada quede horizontal y escalada a 8 px/m con su medida de 98,75 m, sobre
una cuadrícula de metros; encima, el alzado A-Б a la misma escala. Con el alzado × 0,94 coinciden:

| Pieza | Google enderezado | Alzado × 0,94 | Volumen |
|---|---|---|---|
| Torre (a lo largo, desde la esquina del pico) | 103–141 | 103–140 | 101,6–139,9 |
| Ovni | 36–70 | 36–71 | 35,4–69,6 |
| Borde NO de la base | 98,5 (Pablo 97,27–98,75) | — | 98,5 |
| Testero A | 156 (borde exterior) | 152 | 152 |

El fondo de cada parte sale de la sección y de las medidas de Pablo: en Google los saltos de fondo entre partes
alejadas no son de fiar (la base sale 12 m por delante de la fachada del pico; las fotos y el alzado la dan en la
misma recta).

## Qué sale de cada fuente

| Pieza | Medida | Fuente |
|---|---|---|
| Pico | testero 13,5 perpendicular; diagonal hasta 9,9 a lo largo y 7,6 de fondo | puntos leídos en la captura de 13,5 m de Pablo, enderezada y girada 1,3° |
| Tramo del pico, dos anchos | 7,6 m hasta el escalón (19,3 m de la esquina); 6,8 m de ahí al disco, bajo la sombra | Pablo: 6,77; 20,69 |
| Tramo del medio | 11,58 m (media de 11,44 / 11,6 / 11,71), de la base hasta el borde NO del disco | Google; corte del ovni (11,6 bajo el disco) |
| Base de la torre | rectángulo de 23 m de fondo | sección de la torre (5+5+3+5+5); Pablo: ángulo recto |
| Torre | 38,3 × 13 m, centrada; +60,0 | alzado, Google, planta tipo, sección |
| Ovni | Ø 34,28 (Google, cúpula: 33,6–34,1); centro a 51,7 m de la esquina (Pablo: 34,87 y 35,56, las dos dan 51,7) y 5,72 m detrás de la fachada | corte, Google |
| Junta ovni–bloque | el borde de la lente a la altura de la cornisa (+11,5); la cornisa y el pretil acaban en el borde del disco; dentro, el bloque llega hasta la cara de abajo de la lente; el anillo de vidrio arranca a +11,5 | fotos 109, 111, 113 y la de detrás; Pablo |
| Bandas de la fachada | zócalo 0–1,4; ventanas 1,4–4,6; granito 4,6–7,3; ventanas 7,3–9,8; imposta 9,8–11,5 | alzado (124), foto 113 |
| Fachada de detrás | las mismas dos bandas de ventanas; bajo el disco, ventanal de paños de 3 × 1,5 m hasta la lente | foto de detrás; Pablo |
| Base de la torre | ventanas en sus cuatro caras | foto de la obra; Pablo |
| Pollete | 0,35 m de alto y 0,25 m de grueso | Pablo («30 o 40 cm») |
| Ventanas | bandas de 0,8–4,0 y 6,1–9,4 m, también bajo la lente; vidrio a 6 cm de la cara, montantes de 12 cm | fotos 109 y 111, alzado; Pablo |
| Anillo del ovni | vidrio a 0,5 m del borde, bajo el vuelo de la cúpula; 32 montantes (el círculo de 15,7 m de la planta es el de las columnas) | fotos 109, 111, 113 |

## Dudas, con números

1. **Testero A:** el alzado da 152 m; Pablo en Google, 150,54 hasta la esquina de la calle y 154,48 hasta la de atrás (con 23 m de fondo serían 151–152,7). Se usa 152.
2. **Dónde cambia el fondo (11,44 → 7,04 m):** queda debajo del disco, así que no se ve. Google ve la franja estrecha
   hasta 31–36 m y el corte ve 11,6 m bajo el centro del disco. Se pone en el borde NO del disco, a 36,3 m.
3. **Fondo del ovni:** se toma el corte, con el disco centrado sobre el cuerpo de 11,44 m. En Google sale 2–4 m más
   adelante, pero eso entra en lo que mueve el mosaico.
4. **Las letras de la fachada del cuerpo bajo** (foto histórica) no se leen: no están.
5. **Fachadas traseras:** sin fuente; lisas.

## Dudas abiertas (09/12)

- **Altura del ovni:** el alzado (124) pone el borde de la lente a +13,4 y la cúpula a +23,05; las fotos de calle (109, 113) lo ven a la altura de la cornisa (+11,5), que es como está. Diferencia de 2 m.
- **Volumen bajo detrás del tramo del medio, junto al disco** (foto 140): una planta más bajo, con ventanas. Falta su largo y fondo.
