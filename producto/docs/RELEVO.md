# Relevo: cómo seguir este trabajo

Para quien continúe (otra sesión, otro modelo). Léelo entero antes de tocar nada. Fecha: 05/12/2026.

## 0. El diagrama manda

El **diagrama de arquitectura** (`docs/MAPA_PRODUCTO_05DIC.html`, imagen en `docs/ARQUITECTURA.png`) es la referencia principal. Antes de
empezar cualquier trabajo, di en qué caja o flecha del diagrama está. Si no está en ninguna, para y pregunta a Pablo. Al acabar cada
bloque, copia el diagrama con la fecha nueva y actualiza el color de las cajas; nunca dibujes otro distinto. El estado caja por caja y la
auditoría de cuánto nos desviamos están en `docs/ESTADO_Y_ROADMAP.md`, sección 2c. **Salirse del diagrama es como se pierde el rumbo:**
ya pasó (lectores de más, un motor de forma construido sin unir a nada, la pantalla y el buscador parados).

## 0b. Descubrir un poco, comprobar, y otra vez

Regla de método de Pablo (05/12): nada de levantarlo todo y comprobar al final. Cada pieza nueva avanza un paso pequeño, lo contrasta
con lo ya comprobado y con el tablero, y solo entonces da el siguiente; lo que no pasa se aparta con su motivo y se reintenta después.
El tablero ya trabaja así (`proceso.proyecto --que-toca`); el motor de forma, desde `forma.crecer`. Cualquier pieza nueva, igual.

## 1. Qué es el producto, en dos frases

Se dice el nombre de un edificio y se obtienen sus planos (planta, sección, alzado) y un volumen 3D fiel y medible, sacado de fotos,
vídeos y planos. **No se resuelve un edificio: se construye un método que valga para cualquiera.** Los edificios son casos de prueba.

## 2. Reglas de Pablo que siguen en pie (no se negocian)

- **Método, no ejemplo.** Cada pieza se prueba primero con un edificio INVENTADO del que se conoce la respuesta, y luego se pasa por los
  tres de desarrollo sin tocar el código entre uno y otro. Ningún nombre de edificio en el código general (hay una prueba que lo vigila).
- **Honestidad con los números.** Lo que no se sabe se dice. Lo dudoso se dibuja como dudoso. Nunca un número inventado.
- **Hablar claro, en español, sin jerga ni códigos** en lo que lee Pablo ni en la pantalla.
- **Revisar la documentación antes y después** de cada tanda de trabajo.
- Fotos y vídeos de terceros: NUNCA al repositorio (es público). Solo en la carpeta de trabajo de la sesión o en artefactos privados.
- No descargar vídeos ni rascar Instagram o Google Imágenes. No lanzar búsquedas web de pago sin que Pablo lo diga. No tocar el entorno
  (lo denegó). No abrir PR si no lo pide. Nada de claves en archivos.
- Rama `ccr-3578fcb9-cjje54`; otra sesión también sube a ella: `git pull --rebase` antes de subir. Un commit por punto, con las pruebas pasando.
- `maqueta_salut/` es de solo lectura.

## 3. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Referencia del producto (larga; el estado se repite y se desfasa: fíate antes del código) | `docs/DOCUMENTACION_PRODUCTO.md` |
| Diario de todo lo hecho, punto a punto, con lo que falló | `docs/COLA_DE_TRABAJO.md` |
| Primera auditoría (el tablero) y su estado | `docs/AUDITORIA_2026-12-05.md` |
| Segunda auditoría (el motor de forma): **el camino a seguir** | `docs/AUDITORIA_2_2026-12-05.md` |
| Diagrama de arquitectura con el estado de cada pieza | `docs/MAPA_PRODUCTO_05DIC.html` (el diagrama de siempre: se copia el anterior y se actualiza; imagen en `docs/ARQUITECTURA.png`) |
| Un comando por proyecto | `python -m proceso.proyecto casos/<x> [imágenes] [salida]`; `--que-toca`; `--comprobar` |
| Pruebas (232; tardan ~2 min) | `python -m pytest -q curador/tests proceso/tests expediente/tests representador/tests pantalla` desde `producto/` |

## 4. La arquitectura, en una idea

Hay **dos motores** y un reparto de trabajo.

- **El tablero** (`proceso/tablero.py`): guarda lo que se sabe de cada pieza del edificio en cada eje, como rango con su fuente. Cierra un
  dato con dos fuentes de verdad independientes, marca lo que se contradice, trabaja de lo grande a lo pequeño (volumen → huecos →
  ventanas) y dice qué falta. De él salen planos y un volumen de piezas simples. Da **escala, verdad y planos**.
- **El motor de forma** (`proceso/fotogrametria.py`, y lo que falta por traer): saca la **superficie real** de muchas fotos o de vídeo.
  Da la forma, sin escala ni garantía.
- **Agente y algoritmo**: el algoritmo decide qué hace falta y lo pide como encargo concreto; un modelo que mira la foto (o una persona)
  solo clasifica o señala; el algoritmo afina, mide, comprueba y acepta o rechaza.

El tablero pone en metros y comprueba lo que el motor de forma levanta. Hoy los dos existen y **no están unidos**.

## 5. Estado real, sin adornos

**Funciona con material real:** tablero; planos y volumen simple desde el tablero; lector de planos acotados; medir un volumen en caja visto
en esquina (una lectura buena); medir cuerpos redondos por su contorno (una lectura, cuadra con lo confirmado); clasificar fuentes con un
modelo; selector de fuentes; la pasada (`--que-toca`); colocar cámaras de un vídeo.

**Funciona solo con edificio inventado:** situar una pieza respecto a otra; alturas por sombra; el mismo punto en varias fotos; círculos
planos como referencia; tallar con siluetas.

**Probado fuera del repositorio y pendiente de traer (lo más valioso que hay):** superficie densa en CPU desde vídeo. De un plano de 7 s
salió una malla reconocible del segundo edificio en 9 minutos. Guiones en la carpeta de trabajo de la sesión, `auditoria2/`
(`sfm_plano.py`, `sfm_todo.py`, `denso.py`, `poisson.py`, `planos.py`). **Esa carpeta es temporal: si ya no existe, hay que rehacerlo
siguiendo `AUDITORIA_2_2026-12-05.md`, que describe cada paso.**

**Ningún edificio está resuelto de punta a punta.**

## 6. Lo siguiente, por orden

**Hecho ya (tarde del 05/12):** el punto 1 en su parte dura (`proceso/forma.py`: profundidad, fusión, malla) y la primera versión del
punto 3 (`de_pie`, `medir`, `escala`), con pruebas y una pasada real. Después se añadió separar el edificio (`sujeto`), la vertical por las cámaras y los cortes de la malla (`corte`); ver `ESTADO_Y_ROADMAP.md` 2c. **Empieza por aquí:** (a) contrastar la escala con una segunda medida del tablero (hoy solo el alto); (b) cortar el vídeo en planos y
colocar cámaras con una cámara por plano, dentro del repositorio (hoy `forma.desde_reconstruccion` lee una reconstrucción ya hecha);
(c) juntar varios planos; (d) cortes de la malla para los planos. Los datos reales de la prueba están en la carpeta temporal
`auditoria2/pl3` (si ya no existe, se rehacen desde el vídeo de Pablo).

El orden bueno, dicho con las cajas del diagrama, es el de `ESTADO_Y_ROADMAP.md` sección 2c. Lo de abajo es el detalle técnico de sus puntos 1, 2 y 5.

1. **Traer el motor de forma al repositorio como piezas generales con pruebas** (edificio y cámaras inventados, imágenes sintéticas):
   cortar un vídeo en planos; imagen entera con máscara de lo que no es imagen; una cámara por plano; casado seguido dentro del plano y
   cruzado entre planos; profundidad densa entre fotogramas vecinos (rectificar, estéreo, fusión exigiendo acuerdo); malla.
2. **Corregir lo que la segunda auditoría señaló** en `fotogrametria.py` (no contar dos veces la misma reconstrucción; unir por puntos
   comunes del espacio, no por centros de cámara; vertical por el plano junto al edificio) y en `tallar.py` (zona común; votos
   proporcionales). El tallado queda para cerrar huecos, con siluetas sacadas de la malla.
3. **Unir los dos motores:** poner la malla de pie y en metros con una medida del tablero, y contrastarla con las demás (en el segundo
   edificio: diámetro de la plaza 76 m, distancia entre salas ~27 m, alto de las salas 16–19 m). Si no cuadran, decirlo.
4. **De la malla a los planos:** cortes horizontales y verticales de la malla, dibujados con el mismo criterio de trazo que el tablero.
5. **Lo que queda de la primera auditoría:** convenciones en un solo sitio; un formato para los tres casos; partir la documentación.
6. **Prueba a ciegas** con los tres edificios reservados (`casos/PRUEBA.md`), al final y con el código congelado.

## 7. Errores que ya se cometieron (para no repetirlos)

- **Resolver un edificio en vez de hacer método.** Pablo lo corrigió muchas veces.
- **Concluir sin comprobar.** «El hormigón no da puntos», «la densa no corre sin tarjeta gráfica», «he unido los dos trozos»: las tres
  eran falsas. Antes de decir que algo no se puede, probar otra vía; antes de decir que algo ha salido, dibujarlo y mirarlo.
- **No elegir la mejor fuente.** Se midió en una foto lo que un alzado acotado ya daba. Preguntar siempre qué fuente da el dato antes y mejor.
- **Preparar mal el material.** Recortar de más, una cámara por fotograma, mezclar planos. El material manda más que el algoritmo.
- **Dar por cerrado lo que no lo estaba.** La primera auditoría bajó los datos cerrados del primer edificio de 19 a 10.
- **Las auditorías independientes encuentran lo que el autor no ve.** Las dos lo hicieron. Encargar una tras cada bloque grande.

## 8. Lo que Pablo tiene pendiente de decidir o aportar

- El vídeo original del dron del segundo edificio (no la grabación de pantalla): mejoraría mucho la forma.
- En el tercer edificio: desde qué lado está tomada la foto aérea de época (la torre sale a la derecha del disco, y en el alzado a la
  izquierda); y si el disco apoya sobre el bloque o está encajado 3 m.
- Si se lanza el buscador con las peticiones del tablero (consume cuota de pago).
- Límite honrado ya dicho: de un edificio demolido con solo fotos de archivo sueltas saldrá un volumen acotado con márgenes (tablero),
  no una superficie medida (motor de forma), salvo que aparezca vídeo o una serie de fotos seguidas.
