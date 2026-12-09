# Maqueta del Instituto de Información Científica (UkrINTEI), Kyiv

Hecha a mano el 09/12/2026, como la del Salut, a petición de Pablo. Es la respuesta de este edificio:
**un lector a ciegas no abre esta carpeta.**

- `cotas.py`: cada medida en metros y de dónde sale.
- `edificio.py`: el volumen. `python3 edificio.py [salida.stl]` → STL estanco en milímetros a 1:300 (553 × 130 × 204 mm).

Las imágenes que dio Pablo (alzado, láminas de la torre y del ovni, fotos y medidas de Google) no están en el
repositorio, porque es público.

## Qué sale de cada fuente

| Pieza | Medida | Fuente principal | Segunda referencia |
|---|---|---|---|
| Cuerpo bajo | largo 165,9 m | alzado (cadena de cotas) | — |
| | alto 11,5 m | alzado (+11,500) | sección de la torre (11,5 sobre el suelo) |
| | fondo 23 m bajo la torre | sección de la torre (5+5+3+5+5) | — |
| | fondo 13,5 m hasta el ovni | Google (13,5 m) | Google anterior (13,41 m) |
| | fondo 11,44 m pasado el ovni | Google anterior | — |
| | desnivel 1,07 m en el extremo A | alzado | — |
| Torre | de x = 13,3 a 53,6 m | alzado | Google: esquina → ovni 34,9 y 35,6 m |
| | 13 m de fondo, centrada | planta tipo (13,0) | sección (5+3+5) |
| | alto +60,0 m | sección de la torre (rótulo) | **dudosa**, ver abajo |
| Ovni | Ø 34,28 m | corte, planta y texto | Google: 34,1 m |
| | centro en x = 105,88 m | alzado | Google: 106,3 m |
| | lente de abajo a +5,5, anillo 10,5–12,3, tope +19,66 | corte (R 32, +19,66) | fotos: el anillo a la altura de la cornisa |
| | vidrio del anillo a radio 15,7 | planta del ovni | corte («1.7» = 15,7 desde el eje) |
| Zapato | empieza en x ≈ 151 m, 24 m de fondo, lado NO abierto 5,9 m | Google (97,3 / 97,4 / 98,8 m desde la esquina) | foto aérea antigua (solo la forma) |

## Dudas, con números

1. **Alto de la torre.** El rótulo de la sección dice +60,0 m y es el que se usa. Medida en píxeles, esa misma sección da 55,2 m;
   el alzado, unos 66 m. La foto de frente de hoy da más de 60 (muro cortina 1,43 veces más alto que ancho, y desde abajo).
2. **Diámetro del ovni en el alzado:** lo dibuja de 37,44 m. Se usa 34,28 (corte, planta, texto y Google 34,1).
3. **Fondo del centro del ovni:** Google lo pone 2,0–2,4 m detrás de la fachada; el corte dibuja el cuerpo de debajo
   centrado en el disco, lo que lo pondría a unos 6,5 m. Se usa Google (2,2 m).
4. **Largo de la torre:** el alzado da 40,3 m; la planta tipo, entre 32 y 36 m según qué cota se tome para la escala. Se usa el alzado.
5. **Zapato:** su largo hacia Б sale del alzado (hasta 165,9 m). En Google el edificio de ese extremo sigue unos 46 m más:
   parece posterior. El alto del zapato no está medido: se deja en 11,5 m.
6. **Fachadas traseras y testero SE:** sin fuente; lisos.
