# E4 · Cada medida a su profundidad (la lección del 11 %)

**Para qué.** En una foto, lo que está más cerca sale más grande. El frente de una torre redonda está más cerca de la cámara que su silueta. Si el alto se mide en el frente y se pasa a metros con la escala sacada del ancho de la silueta, la torre sale demasiado alta.

Es el error que dio los pisos de 3,10 m de la maqueta del Salut. En F70 se ve en la propia foto: un piso mide 70 px en el centro de la torre y 63 px en el borde; la perspectiva predice 69.

Hoy el método no protege contra eso:

- Una torre de 12 m de radio y 30 m de alto, fotografiada desde 110 m, sale de 33,3 m (+11 %) y todas las comprobaciones pasan.
- Con una foto sin cámara («distancia»), nada lo puede ver.
- Las escalas y los planos no dicen a qué profundidad están.
- Hoy están expuestas dos vistas sin distancia del Crematorio (la lateral y la de las aletas).

## Qué tiene que pasar

1. **Sin cámara, nada redondo ni a varias profundidades.** Una foto usada como alzado sin decir desde dónde está hecha (sin «distancia») no puede construir una pieza redonda, ni piezas cuyo fondo difiera más de 0,5 m entre sí. Si lo hace, falla «misma_profundidad»: «necesita cámara».
2. **Cada trazo, a la profundidad de lo que marca.** Con cámara, cada trazo que construye se pasa a metros con la profundidad real de lo que marca, no con la del plano de la escala. El método calcula esa profundidad desde la planta: «fondo»: «frente» (lo más cercano de la pieza) o «silueta» (donde el contorno toca la silueta).
3. **Una comprobación compara el fondo supuesto con el real.** Para cada trazo, el fondo supuesto se compara con el real del volumen visto desde esa cámara. Si el error de tamaño que produce pasa del 1 %, falla y dice el número en %.
4. **La escala y los planos dicen a qué fondo están**, y pasan la misma comprobación.

## Cómo se comprueba (`specs/pruebas/test_E4_misma_profundidad.py`)

Una torre de 12 m de radio y 30 m de alto, a 110 m, fotografiada a 1,6 m del suelo. La escala es el ancho de su silueta (24 m, de Google). El alto, el de los cantos de arriba y de abajo en el frente.

| Prueba | Escenario → se espera |
|---|---|
| E4.1 sin cámara | La foto, sin «distancia», construye la torre → falla «necesita cámara» |
| E4.2 con el fondo de cada cosa | Cantos con «fondo»: «frente» y escala con «fondo»: «silueta» → la torre mide 30,0 ± 0,1 m y arranca en 0,0 ± 0,1 m |
| E4.3 fondo mal puesto | Los mismos trazos sin fondo → falla «misma_profundidad» con un número entre el 10 y el 14 % |

**Hoy:** fallan las 3.
