# Maqueta del Instituto de Información Científica (UkrINTEI), Kyiv

Hecha a mano el 09/12/2026, como la del Salut, a petición de Pablo. Es la respuesta de este edificio:
**un lector a ciegas no abre esta carpeta.**

- `cotas.py`: cada medida en metros y de dónde sale.
- `edificio.py`: el volumen. `python3 edificio.py [salida.stl]` → STL estanco en milímetros a 1:300 (503 × 121 × 204 mm).

Las imágenes que dio Pablo (alzado, láminas de la torre y del ovni, fotos y medidas de Google) no están en el
repositorio, porque es público.

## Marco

- La esquina de las medidas de Google es la del **pico** (extremo Б), no la de la torre (corrección de Pablo, 09/12).
- x a lo largo, desde el extremo A (torre) hasta Б (pico); y, fondo desde la fachada principal; z hacia arriba.
- El alzado está dibujado 1,1 veces grande: se multiplica por 0,91. Tres comprobaciones lo confirman:
  - largo: 150,9 / 165,9 = 0,910;
  - ovni: 34,28 / 37,44 = 0,916;
  - torre: 60 / 65,4 = 0,917.

## Qué sale de cada fuente

| Pieza | Medida | Fuente principal | Segunda referencia |
|---|---|---|---|
| Cuerpo bajo | largo 150,9 m | Google | alzado 165,9 × 0,91 |
| | alto 11,5 m | alzado (+11,500) | sección de la torre |
| | base de la torre: cuadrilátero de 25,3 m de fondo, lado NO inclinado | Google | sobresale 2,3 m (delante) y unos 6 m (detrás) de la torre: Pablo, «2 o 3 metros» |
| | fondo 11,44 m hasta el centro del ovni | Google | — |
| | fondo 7,1 m del ovni al pico | Google (franja de 6,45–7,19 m) | — |
| | pico: testero de 13,5 m perpendicular, diagonal hasta 11,2 m de la esquina | Google (13,5 y 13,27 m) | foto aérea antigua |
| | pretil de 0,35 m alto y 0,25 m grueso | Pablo («30 o 40 cm») | — |
| | desnivel 1,07 m en el extremo A | alzado | — |
| Torre | de x = 11,4 a 47,0 m (35,6 m) | Google (planta) | alzado 40,3 × 0,91 = 36,7 |
| | 13 m de fondo, de y = 5 a 18 | planta tipo | sección (5+3+5) |
| | alto +60,0 m | sección (rótulo) | alzado 65,4 × 0,91 = 59,8 |
| | letras УКРІНТЕІ en vertical, 1,8 m, salen 0,4 | fotos de Pablo | — |
| Ovni | Ø 34,28 m | corte, planta y texto | Google 34,1 |
| | centro a 52,4 m de la esquina, 6,05 m detrás de la fachada | Google; corte | Google con mejor dirección de fachada: 5,6 m |
| | lente a +5,5, anillo 10,5–12,3, tope +19,66 | corte (R 32) | fotos |

## Dudas, con números

1. **El cambio de fondo bajo el ovni** (11,44 → 7,1 m) se pone en el centro del disco: queda tapado. El corte dibuja 12,1 m
   bajo el disco; Google no ve debajo.
2. **Fondo del ovni:** corte 6,05 m, Google 5,6 m. Se usa el corte.
3. **«Un área rectangular un trozo»** entre el ovni y el pico: en Google no se distingue de la franja de 7,1 m.
4. **Las letras de la fachada del cuerpo bajo** (foto histórica) no se leen: no están.
5. **Fachadas traseras:** sin fuente; lisas.
