# E3 · Fotos estiradas y recortadas

**Para qué.** Una postal escaneada o una captura de pantalla puede estar estirada o recortada, y los anillos solos no lo pueden ver nunca:

- una foto estirada un 5 % en vertical encaja igual de bien (0,00 px) y todas sus alturas salen un 5 % más altas (en la torre inventada, el remate a 43,0 m en vez de 41);
- una foto recortada (con el centro óptico corrido un 10 %) también encaja igual y da cotas un 1,4 % mal, con un margen tan estrecho que no las contiene;
- F09 está estirada un 5 % según su señal de tráfico cuadrada (39 × 37 px). Pero con ±1 px esa señal da 1,054 ± 0,037: no lo prueba.

Lo importante: el estiramiento no se puede suponer. El error de los pisos de 3,10 m de la maqueta empezó por dar por «deformada» una captura sin haberlo medido.

## Qué tiene que pasar

1. **Solo con prueba.** Una vista «foto» puede llevar un estiramiento vertical («aspecto») solo si sale de una forma conocida marcada en la propia foto:
   - un círculo o un cuadrado, diciendo cómo está orientado (de frente a la cámara, o con su dirección sacada de la planta);
   - o de dos cotas conocidas independientes.

   El método lo calcula, con su margen. Un «aspecto» escrito a mano sin esa prueba falla («foto_deformada»).
2. **Si es dudoso, no se aplica.** Si el margen del estiramiento no excluye 1,00, no se aplica («aplicado»: falso) y se suma al margen de cada medida de esa foto.
3. **Lo que no se puede medir va al margen.** Sin forma conocida, el estiramiento posible (±3 %) y el recorte posible (centro óptico ±10 % del tamaño) se suman al margen de cada cota y radio de esa foto.

## Cómo se comprueba (`specs/pruebas/test_E3_fotos_deformadas.py`)

La misma torre y la misma foto que en E2.

| Prueba | Escenario → se espera |
|---|---|
| E3.1 de una forma conocida | Foto estirada un 5 % con un círculo de 3 m pintado de frente → estiramiento 1,05 ± 0,01, y cada cota a menos del 1 % |
| E3.1 escrito a mano | «aspecto»: 1,05 sin forma conocida → falla «foto_deformada» |
| E3.2 dudoso | Foto estirada un 2 %, círculo pequeño (0,8 m, unos 20 px) marcado con 1 px de error → no se aplica, y el margen de cada cota contiene la verdad |
| E3.3 recortada | Centro óptico 120 px por debajo del centro de la imagen → el margen de cada cota contiene la verdad |

**Hoy:** fallan las 4.
