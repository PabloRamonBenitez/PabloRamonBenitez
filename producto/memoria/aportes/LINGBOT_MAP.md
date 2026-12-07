# LingBot-Map: ¿nos sirve? (lectura del 07/12/2026)

Documento que pasó Pablo el 07/12: «LingBot-Map y Reconstrucción 3D» (11 páginas). Está en su Drive, en «03 Aportes de Pablo»; su huella, en `huellas.txt`.

## Qué es

Un modelo abierto que recibe el vídeo de una sola cámara y devuelve, fotograma a fotograma:
- dónde estaba la cámara;
- su objetivo;
- la profundidad de cada punto;
- una nube de puntos en color.

Lo hace de una pasada, sin ajuste posterior.

## Lo que dice el documento, con sus números

- **Velocidad:** 12 fotogramas por segundo en una RTX 4090. El «~20» del anuncio no es en una tarjeta normal.
- **Tarjeta gráfica:** 8 GB con recortes, de 16 a 24 GB lo normal. En este ordenador de trabajo no hay.
- **Resolución:** trabaja a 518 × 378 píxeles.
- **Escala:** relativa. No sabe cuántos metros mide nada.
- **Licencia:**
  - la versión 1 es libre (Apache-2.0);
  - la 2.0 es solo para uso no comercial (CC BY-NC 4.0), y sus pesos con «reconsolidación» aún no están publicados.
- **Drones:** ni una prueba con números. Sus pruebas son interiores, a pie y en coche.

## Dónde nos sirve

1. **Los vídeos del dron del Crematorio** (los 6 del 05/12, unos 98 s en total). Es su caso: una cámara que se mueve sin parar.
   - Daría la cámara de cada fotograma y una nube de puntos del edificio.
   - La escala la pondría una medida de Google, como siempre.
   - Con esa nube, el volumen se compara con algo que no sale del método: un examen independiente para los edificios que no tienen maqueta.

   Pegas:
   - son grabaciones de pantalla, con rótulos y botones encima, que habría que tapar;
   - no hay pruebas con dron que digan cuánto se equivoca.

   **El producto ya tuvo este camino, del vídeo a las cámaras.** Lo hacía `proceso/fotogrametria.py`, con COLMAP, y la superficie salía en `proceso/forma.py`. Se congeló el 06/12 porque daba resultados falsos sin avisar. LingBot sería otra manera de hacer esa primera mitad, y habría que medirlo antes de fiarse de él (E9).
2. **Sus parientes para fotos sueltas** (VGGT y MASt3R, que el documento cita como la generación anterior). Sirven para lo que más veces ha pedido Pablo (17): situar todas las fotos de un edificio contra el volumen sin marcar puntos a mano (E9). También sirven al agente, para saber de qué lado está cada foto (A2).

## Dónde no

- **No sustituye al método.** La nube no es un volumen limpio, y la escala sigue saliendo de Google.
- **No sirve para las fotos históricas sueltas.** Son de otra época, de otra cámara y pocas: no son un vídeo. Ahí sirven los parientes, no LingBot.
- **No corre aquí.** Hace falta una tarjeta gráfica: un ordenador de Pablo o uno alquilado.
- **La 2.0 no se puede usar si el producto se vende.**

## Qué se propone

Un spec nuevo, **E9 «Todas las fotos»**, escrito como los demás (con pruebas que hoy fallan). Tendría dos pruebas:

1. **Fotos sueltas de un edificio inventado:** las cámaras salen bien situadas, con un margen que fija el spec.
2. **Los vídeos del dron del Crematorio:**
   - la nube, escalada con una medida de Google, se compara con el volumen;
   - el número que salga se apunta como examen independiente.

Se escribe cuando Pablo revise los specs.
