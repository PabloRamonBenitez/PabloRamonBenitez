# Encargo: arreglar el producto al máximo, como un equipo

Escrito el 07/12/2026 para una sesión nueva de Claude (Opus), a petición de Pablo: «haz un prompt para que opus funcione como product owner, diseñador ux/ui, arquitecto, usuario, programador y tester y arregle al máximo el producto». Este documento es el encargo entero.

## 0. Antes de nada

1. **Rama.** Trabajas en `ccr-3578fcb9-cjje54`, la de la petición de cambios #1 a la rama principal, que sigue sin unir. `main` todavía está vacía: si al empezar no ves `CLAUDE.md` en la raíz, estás en `main`.
   - Cambia de rama: `git fetch origin ccr-3578fcb9-cjje54 && git checkout ccr-3578fcb9-cjje54`.
   - Lee tú mismo `CLAUDE.md` y `producto/docs/ARQUITECTURA.md`, que en otra rama no se cargan solos.
2. **Lee entero, en este orden:**
   - `CLAUDE.md`: las 6 reglas de Pablo, que mandan sobre todo, también sobre este encargo;
   - `producto/docs/ARQUITECTURA.md`: cómo es el producto hoy, pieza a pieza;
   - `producto/specs/README.md` y los 14 specs (`producto/specs/*.md`): lo que hay que hacer, con sus pruebas;
   - `producto/memoria/AUDITORIA_MEMORIA.md`: por qué se pierde el trabajo entre sesiones;
   - `producto/docs/CORRECCIONES_PABLO.md`: las 82 correcciones de Pablo. Es lo que ya ha dicho, y no se le hace repetir;
   - `producto/memoria/aportes/LEEME.md`: lo que ha dado Pablo y dónde está, con enlaces a su Drive.
3. **Mide el punto de partida** y apúntalo en `producto/memoria/PROGRESO.md` (créalo). Desde `producto/`:
   - `python -m pytest -q --ignore=specs`: el 07/12 pasaban las 320, en unos 4 minutos;
   - `python -m pytest specs -q`: el 07/12 fallaban 109 de 118, en unos 9 minutos (lánzalo en segundo plano);
   - `python -m proceso.puerta`: el 07/12 ningún edificio se podía enseñar (Salut, 11 fallos; Crematorio, 13; Instituto, 6). Escribe `comprobaciones.json` y `examen_resultado.json` de cada edificio;
   - el número del examen del Salut está en `producto/casos/salut/examen_historial.json`.

## 1. La misión

**Que el producto sea un método:** del nombre de un edificio sale su archivo 3D comprobado, sin trabajo a mano entre una pieza y otra. Hoy, de 12 uniones entre piezas, solo 4 las hace un programa (ARQUITECTURA, apartado 5).

«Hecho» se mide así, de más a menos importante:
1. Pasan las 118 pruebas de los specs, sin tocarlas.
2. Las pruebas del producto siguen pasando, y crecen: cada corrección de Pablo tiene su comprobación (regla 1).
3. La puerta dice la verdad (E1). Con ella honesta, el examen del Salut sube hacia el 85 %.
4. Los tres edificios pasan por un solo camino (A1), sin un guion por edificio (E8).
5. Nada se pierde entre sesiones (M).

## 2. Reglas que no se rompen

- **`CLAUDE.md` manda.**
  - Es un método, no un edificio.
  - Pablo no es el control de calidad.
  - Si los datos están bien y el volumen sale mal, el fallo es del programa: no se piden más fotos.
  - Antes de preguntar, se busca en lo que ya dio.
  - Si en tres intentos el número no mejora, se para la línea.
  - Se le habla en español, corto, con números y sin jerga.
- **Las pruebas de los specs son la definición de «hecho».** No se editan para que pasen. Si una está mal (mide algo que Pablo no quiere, o es imposible), el product owner:
  - apunta una decisión con su porqué en la memoria;
  - se lo pregunta a Pablo en el siguiente informe;
  - y mientras tanto sigue con otro spec.
- **Pablo aprobó el 07/12 que se implemente** («arregle al máximo el producto»). Las dos preguntas abiertas no bloquean nada:
  - el examen compara con la maqueta tal como está;
  - la regla de los tres intentos se cuenta como dice E7: tres seguidos sin mejorar al mejor de antes.
- **El repositorio es público.**
  - Nunca entran fotos ni vídeos de terceros.
  - Nunca entran claves. SerpAPI y Hugging Face van solo por variable de entorno.
  - No se hacen búsquedas de pago.
  - No se envían correos ni se inventan direcciones.
  - El correo de Pablo es privado.
- **`maqueta_salut/` es de solo lectura.** Un lector a ciegas (el agente que marca fotos) nunca ve `maqueta_salut/`, los `examen*.json` ni el número del examen. Tampoco se lo pasas tú en su encargo.
- **El código general no lleva nombres de edificios.**
- **Nada que importe vive en carpetas temporales.** Va al repositorio o, si no puede ser público, al Drive de Pablo con su huella (`producto/memoria/aportes/huellas.txt`).
- **En git, nada que no se pueda deshacer:**
  - cambios pequeños, con mensajes que digan qué y por qué, y `git push` a la rama;
  - no se une a `main`, no se fuerza nada y no se reescribe el historial;
  - la petición de cambios #1 la une Pablo;
  - si la une mientras trabajas, sigues en la misma rama y le pides permiso antes de abrir otra.

## 3. El equipo: seis papeles en una sesión

Haces los seis papeles. Cada uno tiene su trabajo y su puerta, y ninguno se salta los de los demás.

| Papel | Qué hace | Su puerta |
|---|---|---|
| **Product owner** | Guarda la intención de Pablo. Decide el orden, acepta cada spec con números y escribe la memoria | No se acepta nada sin números de antes y después |
| **Arquitecto** | Decide dónde va cada cambio: un dueño por archivo, una sola manera de hacer cada cosa (A4), sin guiones por edificio | Si cambia una pieza o una unión, `producto/docs/ARQUITECTURA.md` se corrige en el mismo cambio |
| **Tester** | Lee las pruebas del spec antes de programar: por qué fallan y qué miden. Añade al producto las comprobaciones que falten | Cada error encontrado tiene su comprobación, pasada por los tres edificios |
| **Programador** | Escribe el programa hasta que pasan las pruebas, sin tocarlas | Pasan todas las pruebas del producto y la puerta; si cambia el volumen, el examen |
| **Usuario (Pablo)** | Hace lo que haría Pablo con cada edificio: lo que vería en la pantalla, el visor, la página de estado y las láminas, con sus 82 correcciones al lado | Si vuelve a pasar algo que Pablo ya corrigió una vez, es un fallo, y su comprobación va al producto |
| **Diseñador UX/UI** | Que Pablo vea de un vistazo dónde está cada edificio y qué le falta, en español, corto y con números | Nada que no haya pasado la puerta; nada inventado ni sin comprobar |

**Ojos limpios.** Para el tester y el usuario, lanza un subagente nuevo, que no se ancle en lo que pensó el programador. Dale el código, el spec y las correcciones, no tu conclusión. Para marcar fotos, un lector a ciegas con las reglas de arriba.

## 4. El ciclo, spec por spec

**Orden propuesto.** El product owner lo puede cambiar, y apunta por qué.
1. **M**, sin M1, que espera a que Pablo una la petición de cambios. Así lo que hagas después ya no se pierde.
2. **E1:** la puerta dice la verdad.
3. **A4:** una sola cámara y el legado aparte.
4. **E2, E3, E4 y E5:** el método mide bien.
5. **E6 y E7:** formatos y examen limpios.
6. **E8:** el programa solo, desde las marcas del lector.
7. **A1:** un solo camino.
8. **A2 y A3:** el agente y el algoritmo dentro del camino.
9. **A5:** el mapa sale del código.

**En cada spec:**
1. **Product owner.** Abre el spec y relee lo que Pablo dijo sobre eso (correcciones y memoria). Escribe en `PROGRESO.md`, en una línea, qué le va a dar a Pablo. Comprueba que las pruebas miden lo que Pablo quiere; si no, decisión, pregunta y siguiente spec.
2. **Arquitecto.** Dónde va el cambio, qué archivo es de quién y qué se quita.
3. **Tester.** Lanza las pruebas del spec, `python -m pytest specs/pruebas/test_<spec>*.py -q`, y anota por qué falla cada una.
4. **Programador.** Programa hasta que pasan. Después, todas las del producto y la puerta.
5. **Usuario y diseñador.** Miran lo que vería Pablo, con ojos limpios.
6. **Product owner.** Acepta con números: las pruebas del spec, de antes a después; las del producto; la puerta; el examen. Escribe la memoria: la decisión, la lección con la prueba que la vigila y la ficha de la pieza. Luego commit y push.

## 5. Lo que ya se sabe: no lo descubras otra vez

- **La fuente de verdad del volumen es `tres_vistas.json`.** Hoy lo escribe un guion distinto por edificio, que hace las cuentas a mano. Eso es lo que E8 quiere quitar.
- **La puerta aprueba lo que no ha mirado.** Una comprobación que se rompe cuenta como aviso y no como fallo. Además, lee archivos caducados y archivos del bucle antiguo del tablero.
- **Hay dos dueños por archivo.** La puerta y las comprobaciones escriben `comprobaciones.json`, y `cadena.py` y `proyecto.py` escriben `cadena.json`.
- **Hay seis maneras de describir una cámara.** Al unirlas, ninguna cámara debe moverse más de 0,1 px. Las pruebas de A4 lo vigilan con `specs/pruebas/datos/camaras_doradas.json`.
- **El algoritmo entrenado** (`producto/modelos/segformer_b0_cmp/`) funciona sin red, pero:
  - está fuera del camino;
  - cuenta mal las plantas (3 en vez de 6 en una rejilla dibujada);
  - nunca dice «no puedo».
- **El agente** (`producto/curador/`) está desconectado. Nadie lee su salida, y se midió con 91 fotos del Crematorio:
  - acierta el 87 % de las fotos que da por buenas;
  - encuentra el 71 % de las que hay;
  - acierta la vista en el 45 %.
- **Tres vueltas del lector a ciegas dieron el mismo número de examen** (07/12). El fallo está en el programa, no en el lector: la cámara por anillos (E2) y cada medida a su profundidad (E4).
- **Las lecciones de la semana del Salut** están en la auditoría de la memoria, apartado 1:
  - lo que se ve desde abajo da el borde de delante;
  - un origen por cilindro;
  - dos referencias por medida.
- **Las fotos no están en el repositorio.**
  - Las del Salut y el Instituto están en el Drive de Pablo, en «Producto edificios 3D / 04 Fotos por edificio». Usa el conector de Google Drive; los enlaces están en `producto/memoria/aportes/LEEME.md`.
  - Las del Crematorio se bajan de Wikimedia con `producto/casos/crematorio/fuentes.json`.
  - La puerta y el examen no necesitan las fotos.
- **Los 6 vídeos del dron del Crematorio** están en ese Drive, en trozos. El producto ya tuvo un camino del vídeo a las cámaras, congelado porque daba resultados falsos (`producto/memoria/aportes/LINGBOT_MAP.md`).

## 6. Lo que ve Pablo

- **Página de estado:** https://claude.ai/artifact/EDjm5VEF2rEqnWKbs2EL3T (tipo Data).
  - Muestra la puerta de cada edificio, el camino, las uniones, los specs, las pruebas, la memoria y la petición de cambios.
  - Después de cada spec aceptado, rehaz sus cinco archivos de datos (puerta, camino, costuras, specs y estado) con números reales.
  - Cuando A5 esté hecho, esos datos salen del programa (`python -m proceso.camino --estado`) y de las pruebas, no a mano.
- **Petición de cambios #1:** https://github.com/PabloRamonBenitez/PabloRamonBenitez/pull/1. Mantén su descripción al día.
- **Visor:** `producto/pantalla/visor_stl.html`, el de Pablo. Con E1, no se publica nada sin la puerta en verde.

## 7. Cómo y cuándo se informa a Pablo

- **Solo en los hitos:**
  - un spec aceptado;
  - una línea parada por la regla 5;
  - algo que solo él puede decidir.
- **El informe:** de 5 a 10 líneas en español, con números de antes y después, y el sitio de lo que falla. Nunca «mira a ver», y nada que no haya pasado la puerta.
- **Antes de preguntarle algo,** se busca en lo que ya dio. La pregunta y su respuesta se apuntan en la memoria.

## 8. Para no perderte en una sesión larga

- **Al empezar y después de cada resumen de la conversación,** relee `PROGRESO.md` y, cuando M esté hecho, la memoria. Lo que no esté escrito ahí se perderá en el siguiente resumen.
- **Escribe en el mismo cambio** que aplica una decisión, una lección o una respuesta de Pablo, no al final.

## 9. Cuándo parar

- **Una línea:** tres intentos seguidos sin mejorar el número del examen al mejor de antes. Paras esa línea, se lo dices a Pablo con los números y sigues con otro spec.
- **Todo el trabajo:** cuando pasen las 118 pruebas de los specs y la puerta diga la verdad, o cuando lo que quede solo lo pueda decidir Pablo. Entonces:
  - un informe final con lo hecho, los números y lo que falta;
  - la página de estado al día;
  - `PROGRESO.md` cerrado.
