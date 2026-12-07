# A5 · El mapa del producto, siempre al día

**Para qué.** «¿Dónde estamos?» lo ha preguntado Pablo 11 veces, y el diagrama «manda». Pero el diagrama y los documentos se escriben a mano y se quedan atrás:

- el mapa del 06/12 pone el tablero en el centro y no tiene la puerta, ni el examen, ni las comprobaciones;
- DOCUMENTACION_PRODUCTO.md cita archivos borrados (proceso/ciclo.py y proceso/situar_foto.py, ya borrados);
- LEEME.md no nombra proceso/;
- RELEVO.md dice que el camino principal es el buscaminas.

## Qué tiene que pasar

1. **El mapa sale del código.** `docs/ARQUITECTURA.md` es el mapa del producto: las etapas del camino (A1), en su orden, con lo que lee y escribe cada una, y quién hace qué (Pablo, el agente, el algoritmo, el lector, el programa). Una prueba comprueba que dice lo mismo que `proceso/camino.py`. Si el código cambia y el mapa no, la prueba falla.
2. **«¿Dónde estamos?» tiene respuesta para cada edificio.** `python -m proceso.camino --estado casos/<edificio>` dice, de cada etapa, si está hecha, al día, si falta algo (y qué) o si hay un error. Lo dice sin cambiar nada: es lo que se le enseña a Pablo cuando pregunta.
3. **Los documentos vivos no mienten.**
   - Cada archivo que citan (LEEME, ARQUITECTURA, RELEVO, DOCUMENTACION_PRODUCTO y los specs) existe.
   - Lo histórico (auditorías, mapas de días pasados) va a docs/historico/ y no cuenta.

## Cómo se comprueba (`specs/pruebas/test_A5_mapa_al_dia.py`)

| Prueba | Escenario → se espera |
|---|---|
| A5.1 el mapa y el código | docs/ARQUITECTURA.md nombra las etapas en el orden del código y lo que escribe cada una |
| A5.2 dónde estamos (3 edificios) | En una copia de cada edificio, el estado de cada etapa, diciendo qué falta, sin cambiar ningún archivo |
| A5.3 citas | Ningún documento vivo cita un archivo que no existe (hoy: 6, entre ellos ciclo.py y situar_foto.py) |

**Hoy:** fallan las 5.
