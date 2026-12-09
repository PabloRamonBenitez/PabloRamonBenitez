# Specs: lo que el programa tiene que hacer, antes de escribirlo

Cómo se trabaja desde el 07/12/2026, a petición de Pablo («escribe los specs y tests, los revisaré»):

1. **Spec.** Cada mejora se escribe primero aquí, en una página: para qué, qué tiene que pasar (con números) y cómo se comprueba.
2. **Pruebas.** Cada spec tiene sus pruebas en `specs/pruebas/`. Muestran qué es el éxito y hoy fallan, porque el programa todavía no lo hace.
3. **Revisión de Pablo.** No se toca el programa hasta que Pablo revisa y aprueba specs y pruebas.
4. **Programa.** Se escribe y se corrige hasta que pasan las pruebas, sin tocarlas. Después se pasa la puerta.

Las pruebas usan edificios inventados con su verdad exacta, dibujados con una cámara propia de las pruebas (`specs/pruebas/escena.py`). Nunca usan las funciones del programa para fabricar sus datos: si lo hicieran, un fallo de esas funciones se taparía a sí mismo.

**En total: 14 specs y 118 pruebas.** Al escribirlos (07/12 por la mañana) fallaban 109; el 07/12 por la tarde fallan 5 (M1, A2.6 y E7.1 ×3). A2.6 ya no pide el lado de la foto, que Pablo retiró porque no hace falta (decisión D20); falla porque el código del agente cambió y hay que volver a medirlo. Lo que queda y por qué: `memoria/PROGRESO.md`.
- 5 de arquitectura (A1–A5): 37 pruebas, fallan 34.
- 1 de memoria (M): 12 pruebas, fallan 12.
- 8 del método (E1–E8): 69 pruebas, fallan 63.

Las 9 que pasan vigilan que un arreglo no rompa lo que ya funciona.

Para lanzarlas, desde `producto/`:
- todas: `python -m pytest specs -q`;
- sin las lentas: `python -m pytest specs -q -m "not lenta"`.

## La arquitectura (lo primero)

Lo que falla de base no es una pieza: es que las piezas no forman un programa. Entre pieza y pieza hay trabajo a mano, y ahí se pierde lo que cada una sabe. Estos specs piden un camino: el nombre del edificio entra y el archivo 3D sale.

| | Spec | Lo esencial | Pruebas | Fallan hoy |
|---|---|---|---|---|
| A1 | [Un solo camino, de punta a punta](A1_un_solo_camino.md) | Ocho etapas con un dueño por archivo y la huella de lo que usó cada una; personas solo en dos sitios (Google y marcas); lo que falta se dice | 9 | 9 |
| A2 | [El agente busca y clasifica para el método](A2_el_agente.md) | Sus fuentes llegan al método (formato 2: si es el edificio, rumbo, vista); sin pago y repetible; lo que falta vuelve como petición; calidad medida con fotos reales | 6 | 6 |
| A3 | [El algoritmo entrenado, dentro del camino](A3_el_algoritmo.md) | Una entrada y una salida; cuenta bien lo que ve; dice «no aplica»; la puerta compara sus plantas con el volumen; un solo modelo registrado; calidad medida | 11 | 11 |
| A4 | [Una sola manera de hacer cada cosa](A4_una_sola_manera.md) | Una cámara, un generador de volumen, el legado aparte | 6 | 3 |
| A5 | [El mapa del producto, siempre al día](A5_el_mapa_al_dia.md) | El mapa sale del código; «¿dónde estamos?» de cada edificio; documentos sin citas rotas | 5 | 5 |

## La memoria del proyecto

Por qué se pierden una y otra vez la intención y el conocimiento: [`memoria/AUDITORIA_MEMORIA.md`](../memoria/AUDITORIA_MEMORIA.md).

| | Spec | Lo esencial | Pruebas | Fallan hoy |
|---|---|---|---|---|
| M | [La memoria del proyecto](M_la_memoria.md) | Todo en la rama principal; una memoria escrita en seis partes (intención, decisiones, conocimiento, componentes, aportes, preguntas); nada en sitios que se borran; se enseña sola al empezar; cada corrección vigilada | 12 | 12 |

## El método (los ocho specs anteriores, dentro del camino)

| | Spec | Lo esencial | Pruebas | Fallan hoy |
|---|---|---|---|---|
| E1 | [La puerta no aprueba lo que no ha mirado](E1_la_puerta_no_aprueba_sin_mirar.md) | Contar lo mirado; romperse es fallar; cada pieza comparada con sus fotos; no publicar sin puerta en verde; la puerta sin legado | 17 | 13 |
| E2 | [La cámara por anillos, bien hecha](E2_camara_por_anillos.md) | Marcas sueltas del borde; exacta con la torre fuera del centro; límites físicos; márgenes que contienen la verdad; 5 s por ajuste | 10 | 9 |
| E3 | [Fotos estiradas y recortadas](E3_fotos_estiradas_y_recortadas.md) | El estiramiento solo con una forma conocida medida en la foto; lo que no se puede medir, al margen | 4 | 4 |
| E4 | [Cada medida a su profundidad](E4_cada_medida_a_su_profundidad.md) | La lección del 11 % (los pisos de 3,10 m): cada trazo, a la profundidad de lo que marca; comprobación con su número | 3 | 3 |
| E5 | [La foto contra el volumen, coherente](E5_la_foto_contra_el_volumen.md) | El 90 % de los puntos; solo la pieza del trazo; lo que situó la cámara no cuenta; el mismo margen en las dos comparaciones; recto contra curvo | 7 | 7 |
| E6 | [Procedencia y supuestos con datos](E6_procedencia_y_supuestos.md) | Un esquema; de dónde sale cada escala y cada cero; supuestos con su rango; regenerar da lo mismo | 14 | 14 |
| E7 | [El examen mide el método](E7_el_examen_mide_el_metodo.md) | Los guiones no hacen cuentas; un intento cuenta si cambia el volumen; la respuesta, aparte; la regla de los tres, escrita igual | 10 | 9 |
| E8 | [Examen sintético](E8_examen_sintetico.md) | Un edificio inventado: el programa solo, desde marcas de un lector, saca el volumen (≥ 90 %) y la puerta lo aprueba | 4 | 4 |
| | **Total** | | **69** | **63** |

Las 6 pruebas que pasan hoy vigilan que un arreglo no se pase de frenada; por ejemplo, que una pieza bien comparada no falle por error.

**Orden propuesto.**
- Primero E1: una puerta que diga la verdad. Saldrá más rojo, pero el volumen no cambia.
- Después E2 a E5: el método mide bien.
- Luego E6 y E7: formatos y examen limpios.
- Al final E8, el más grande: es el que convierte el método en un método y deja el guion del Salut en las marcas del lector.

## Lo que viene después (sin spec todavía)

Sale de lo que Pablo ha pedido y sigue sin hacerse (revisión del 07/12). Se escribirán como estos, cuando toque:

- **E9 · Todas las fotos.** Cada foto que ve una pieza se sitúa contra el volumen y se compara, sin marcar puntos a mano. Es la corrección que más veces ha hecho Pablo (17).
- **E10 · Edificios sin cuerpos redondos.** La cámara sale de aristas y esquinas con la planta del satélite, para el Crematorio y el Instituto.
- **E11 · Leer los bordes solos.** El programa propone los bordes de cada foto y el lector solo confirma de qué pieza son.
- **E12 · Del nombre al archivo 3D.** El buscador (30–50 fotos, por vistas) entrega sus fuentes al método.
- **E13 · Pantalla con proyectos.** Subir fotos, dar medidas de Google y ver qué falta.
- **E14 · Camino limpio.**
  - Una sola cámara en el código.
  - El legado congelado y archivado.
  - Documentos y diagrama al día.
  - Una prueba de que las rutas citadas existen.

## Sin decidir

Pablo, el 07/12: «lo vemos después». Las dos siguen abiertas.

- **La maqueta del Salut.** Lleva pisos de 3,10 m; seis fotos medidas con perspectiva dan 2,62–2,75 m (E4 explica el error). Mientras Pablo no decida, el examen compara con la maqueta tal como está.
- **La regla de los tres intentos.** Ver E7: se escribe «tres seguidos sin mejorar al mejor de antes».
