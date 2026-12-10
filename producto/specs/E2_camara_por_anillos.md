# E2 · La cámara por anillos, bien hecha

**Para qué.** La cámara de una foto de una torre redonda sale de los bordes de sus cuerpos redondos (los «anillos»). Es lo que mide el Salut desde fotos hechas desde otro sitio. Hoy:

- **El punto «cerca».** El ajuste lo toma en la dirección de la cámara, pero quien señala marca el punto más alto o más bajo del arco. Con la torre fuera del centro de la foto, la cámara sale mal (`proceso/revolucion.py:36`).
  - Medido en la torre inventada: 0,9 px de error a 8° del centro y 1,9 px a 15°.
  - En la revisión, con otra torre a 8°: la cámara 14 m bajo el suelo, a 242 m en vez de 150, y las cotas +0,24 m.
- **No hay límites físicos.** Se aceptan cámaras bajo el suelo o ladeadas 45°, y se mide con ellas.
- **Los márgenes no contienen la verdad.** Con 1,5 px de ruido, la cota verdadera solo cae dentro del margen del 95 % en 14 de 60 casos. El margen sale de lo que dice quien señala, no del propio ajuste.
- **Lento.** 53 s por ajuste con rumbo libre. En cada pasada la cámara se ajusta dos veces, y buscar el rumbo tarda unos 29 min.
- **Rumbo por defecto.** Sin rumbo y con los anillos en el eje, la cámara se pone al sur sin avisar.

## Qué tiene que pasar

1. **Puntos sueltos del borde.** De un anillo se pueden marcar puntos cualesquiera de su borde (3 o más). El ajuste mide la distancia de cada punto al anillo visto desde la cámara. Se siguen aceptando izq, der y cerca: izq y der donde el borde toca la silueta, y cerca en cualquier punto del arco.
2. **Exacto con marcas exactas.** Con marcas exactas dibujadas por una cámara independiente, y la torre a 0°, 8° y 15° del centro de la foto:
   - error de menos de 0,5 px;
   - cotas y radios a ±0,10 m;
   - distancia de la cámara a ±2 %;
   - altura de la cámara a ±0,5 m.
3. **Límites físicos.**
   - Altura de la cámara: por encima de −0,5 m.
   - Ladeo (alabeo): entre −30° y 30°.
   - Inclinación (cabeceo): entre −80° y 80°.
   - Focal: entre 0,3 y 10 veces el ancho de la imagen.

   Una foto que solo encaja fuera de ellos se rechaza diciendo por qué («cámara imposible: … bajo el suelo»).
4. **Márgenes del propio ajuste.** Salen del error que queda tras ajustar, contando las incógnitas. Con 1,5 px de ruido y el lector diciendo 0,5 px, la cota verdadera cae dentro del margen del 95 % en al menos el 90 % de los casos.
5. **Rápido.**
   - Un ajuste con rumbo libre, 5 s como mucho.
   - La cámara de cada foto se ajusta una vez por pasada: el margen sale de ese ajuste.
   - Todas las comprobaciones de un caso con una foto así, 20 s como mucho.
6. **Sin rumbo por defecto.** Si los anillos no dicen de qué lado está hecha la foto y la vista no lo declara, falla «rumbo sin decir».

## Cómo se comprueba (`specs/pruebas/test_E2_anillos.py`)

La torre inventada:

| Cuerpo | Radio (m) | Cotas (m) |
|---|---|---|
| Fuste | 4 | 0–11 |
| Barril | 15 | 11–29 |
| Tambor | 13 | 29–32 |
| Visera | 12 | 32–34 |
| Remate | 5 | 34–41 |

La foto se hace a 150 m al sur, a 1,6 m del suelo, con focal 1800 px. La escala es el radio de la visera (Google) y el cero, el pie del fuste.

| Prueba | Escenario → se espera |
|---|---|
| E2.2 torre fuera del centro (0°, 8°, 15°) | Marcas exactas izq, der y cerca → lo del punto 2 |
| E2.1 puntos sueltos | A 8°, nueve puntos por anillo → lo mismo |
| E2.3 cámara imposible | Marcas de una cámara a −13 m, o ladeada 45° → falla diciendo que la cámara no es posible |
| E2.4 márgenes | 12 fotos con 1,5 px de ruido → la verdad, dentro en al menos el 90 % de los casos |
| E2.5 rapidez | Visera corrida (−2,5; −5) m y rumbo libre → 5 s o menos, rumbo a ±1°; en una pasada, un solo ajuste y 20 s o menos |
| E2.6 sin rumbo | Anillos en el eje, sin rumbo → «rumbo sin decir» |

**Hoy:** fallan 9 de 10. Pasa la torre en el centro de la foto (0°).
