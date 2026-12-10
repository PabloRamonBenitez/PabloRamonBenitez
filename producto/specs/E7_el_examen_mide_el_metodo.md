# E7 · El examen mide el método, no el guion

**Para qué.** El examen del Salut tiene que medir el método. Hoy mide el guion de un edificio:

- **El guion hace las cuentas.** El guion del Salut calcula a mano la focal, el horizonte, la distancia de la cámara y el corrimiento del satélite, y escribe rectángulos y círculos ya en metros. proceso/ solo une cajas y cilindros. Los tres guiones importan herramientas de cálculo (math, numpy).
- **Intentos que no cambian nada cuentan igual.** Dos de los tres intentos no cambiaron el volumen y contaron para la regla de los tres intentos: el historial mira la huella del archivo, no la del volumen.
- **La respuesta está junto a las fuentes.**
  - En casos/salut/ hay 14 archivos sacados de la maqueta (cotas, rangos, lecturas, evidencias, tablero…), además de los del examen.
  - volumen/modelo_salut_cotas.json, en git, guarda medidas de la maqueta.
  - Un lector «a ciegas» los tiene al lado.
- **La regla de los tres intentos no está escrita igual en todas partes.** El código cuenta tres intentos después del primero; el mensaje a Pablo contó tres con el primero.

## Qué tiene que pasar

1. **Los guiones no hacen cuentas.** El guion de cada edificio solo apunta píxeles, nombres, medidas de Google y declaraciones (qué pieza es cada trazo, qué es supuesto), y no importa herramientas de cálculo. Las cuentas las hace proceso/, probado antes con edificios inventados (E2, E4, E8).
2. **Un intento cuenta solo si cambia el volumen construido** (huella de la malla). La versión apuntada es la huella de proceso/ y la de la entrada.
3. **La respuesta, aparte.** Lo que sale de la maqueta y del examen vive en examen/salut/. En casos/salut/ no queda nada de eso, y ningún módulo del método (salvo examen.py) nombra la maqueta.
4. **La regla de los tres intentos, escrita igual en el código y en CLAUDE.md.** Se para cuando tres intentos seguidos no mejoran al mejor de los anteriores. Es una función con nombre, `examen.hay_que_parar`.

## Cómo se comprueba (`specs/pruebas/test_E7_examen.py`)

| Prueba | Escenario → se espera |
|---|---|
| E7.1 los guiones no hacen cuentas | Ningún guion de casos/ importa math, numpy, scipy, cv2, shapely ni manifold3d |
| E7.2 un intento sin cambio | Dos intentos con el mismo volumen y distinta nota → uno solo en el historial |
| E7.3 nada de la respuesta en el caso | En casos/salut/ no quedan cotas, rangos, lecturas, evidencias, tablero, examen… |
| E7.3 el método no lee la respuesta | Ningún módulo de proceso/ (salvo examen.py) nombra la maqueta (vigila) |
| E7.4 la regla de los tres | [0,60; 0,60; 0,60] → seguir. [0,60; 0,60; 0,60; 0,60] → parar. Si uno mejora, se cuenta desde él |

**Hoy:** fallan 9 de 10.

**Decisión para Pablo:** la regla 5 dice «si en tres intentos el número no mejora». Aquí se escribe «tres intentos seguidos sin mejorar al mejor de antes», que es lo que hace hoy el código. Si querías contar el primero, se cambia esta prueba.
