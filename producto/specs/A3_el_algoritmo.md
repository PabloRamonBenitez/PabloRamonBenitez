# A3 · El algoritmo entrenado, dentro del camino

**Para qué.** El encargo del 29/11 (`docs/historico/MVP_IA.md`): las lecturas «cuántas plantas, cuántas ventanas, dónde acaba la visera, el paso entre forjados» las hacía una persona, «eso es lo que hay que automatizar». Pablo, después: «tenemos el algoritmo que habíamos entrenado, ¿no? ¿Dónde está esto?» (01/12) y «coger TODA la información de cada foto».

**Lo que hay hoy.**

- **El modelo existe y funciona aquí sin red.**
  - Es SegFormer B0, ajustado con 506 fachadas de CMP, en 11 clases más el fondo: ventana, puerta, balcón, cornisa, antepecho…
  - Está en `modelos/segformer_b0_cmp`, con la misma huella que la copia de Hugging Face.
  - Medido hoy, da lo mismo que cuando se entrenó: coincidencia media 0,466 y ventana 0,59 en las 60 fotos de prueba.
  - Tarda 0,3 s por foto.
- **No está en el camino.**
  - Solo se usa con una orden aparte (`--detalle`), que el guion de cada edificio borra al regenerarse.
  - Escribió una sola vez: 4 «ventanas» en el Crematorio, que no tiene ventanas, y desaparecieron 40 minutos después.
  - Nada de lo que mide (plantas, paso, filas) llega al volumen ni a la puerta.
  - Los 402 huecos del Instituto no son suyos: son del lector de rectángulos.
- **El programa que cuenta sobre lo que ve el modelo falla.**
  - En una rejilla dibujada de 6 × 8, el modelo ve las 48 ventanas, pero el programa cuenta 3 plantas y un paso de 189,5 px, cuando son 6 y 90.
  - Falla en 3 de 7 rejillas, y se ajustó mirando las fotos del Salut.
  - Con teselas, las ventanas salen «persiana».
- **Nunca dice «no puedo».** Con ventanas de más de 37 px a la entrada del modelo no las ve, y aun así da un número. También da número con un muro sin ventanas o con una foto de lado.
- **Prueba ciega del Salut:** acertó 9 de 33 plantas, sin abstenerse nunca.
- **Peso muerto:** 12 versiones de los pesos en el historial, unos 230 de los 299 MB del repositorio, y tres copias más en entrenamiento/. La versión entrenada con imágenes del modelo del Salut (`ckpt_syn`) no se puede usar en su examen.

## Qué tiene que pasar

1. **Una entrada, una salida.** `proceso/algoritmo.py`, `leer_fachada(imagen, m_por_px)`, recibe la cara enderezada de una fachada y sus metros por píxel. Reescala la imagen para que la ventana llegue al modelo con el tamaño que reconoce. Devuelve:
   - si aplica, y si no, por qué;
   - plantas {n, mín, máx};
   - paso {px, m};
   - forjados en px;
   - filas, con huecos vistos, ritmo y tamaño;
   - huecos, con su clase y su confianza;
   - la huella del modelo que lo leyó.
2. **Cuenta bien lo que ve.** En rejillas dibujadas dentro de su rango: plantas exactas, paso a menos del 1 % y al menos el 95 % de los huecos.
3. **Dice que no cuando no puede.** Muro sin ventanas, ventanas demasiado pequeñas o una cara sin enderezar dan «no aplica», con el porqué, y ningún número.
4. **Entra en el camino (A1).**
   - En «leer» propone marcas (forjados, filas de huecos) que el lector confirma.
   - En «comprobar», la puerta lo pasa por cada fachada de frente y falla `plantas_de_las_fotos` si el volumen no tiene lo que la foto cuenta (C06): plantas × paso frente a la altura, y huecos por fila.

   Con la cámara de la foto, ese paso en metros es una medida independiente de la altura de un piso. Es la comprobación que habría pillado los pisos de 3,10 m.
5. **Un solo modelo registrado.** `modelos/registro.json` dice cuál es el vigente (nombre, versión, archivo, huella y con qué datos se entrenó). Su archivo tiene esa huella y no hay otros pesos sueltos en el repositorio.
6. **Su calidad, medida y guardada.** `evaluaciones/algoritmo.json`, hecho con el modelo registrado, guarda:
   - en CMP prueba, coincidencia media ≥ 0,46 y ventana ≥ 0,59;
   - en las rejillas dibujadas, los mínimos del punto 2;
   - en la prueba ciega del Salut, acierto y cobertura por separado.

## Cómo se comprueba (`specs/pruebas/test_A3_algoritmo.py`)

Fachadas dibujadas de rejilla conocida (`escena_fachada.py`).

| Prueba | Escenario → se espera |
|---|---|
| A3.1 lo que devuelve | Una rejilla de 6 × 8 → todos los campos y la huella del modelo registrado |
| A3.2 cuenta bien (5 rejillas) | De 4 a 8 plantas y de 5 a 10 columnas → plantas exactas, paso a <1 %, huecos ≥ 95 % |
| A3.3 no aplica (2 casos) | Muro sin ventanas y ventanas de 5 px → «no aplica», con el porqué, sin número |
| A3.4 en la puerta | Caja de 21 m con una foto que cuenta 6 plantas de 3 m (18 m) → falla `plantas_de_las_fotos` |
| A3.5 un solo modelo | Registro con huella; ningún otro peso suelto |
| A3.6 calidad al día | evaluaciones/algoritmo.json del modelo registrado, por encima de los mínimos |

**Hoy:** fallan las 11.

**Lo que no cubre.** Pablo llama «el algoritmo» a algo más amplio: leer toda la estructura de cada foto y relacionar unas fotos con otras. Ningún modelo entrenado hace eso todavía. Es E11 («leer los bordes solos») y E9 («todas las fotos»), y se escribirá con este mismo formato.
