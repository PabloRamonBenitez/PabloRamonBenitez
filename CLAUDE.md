# Cómo se trabaja en este proyecto

Escrito el 07/12/2026 después de lo que dijo Pablo («estoy pasando contigo el mismo proceso que con el Hotel Salut; en vez de hacer un
método estoy corrigiendo un edificio; me estás haciendo perder el tiempo»). Estas reglas mandan sobre todo lo demás.

1. **Es un método, no un edificio.** Cuando Pablo señala un error en un edificio, no se arregla ese edificio a mano: se escribe la
   comprobación automática que lo habría encontrado, se pasa por todos los edificios y se arregla el programa. Si el error no se puede
   convertir en una comprobación general, se dice así y no se toca el edificio.
2. **Pablo no es el control de calidad.** No se le enseña ningún volumen, lámina ni comparación que no haya pasado antes, sin él:
   - el examen del Salut: el método saca el Salut solo, desde sus fuentes, y un programa lo compara con su maqueta
     (`maqueta_salut/`, solo lectura) y da un número; la respuesta y su historial viven en `producto/examen/`, que un lector
     a ciegas no abre;
   - que el volumen devuelva sus propios alzados (mirado de frente, de lado y desde arriba coincide con lo trazado) y que entre una
     vista y otra no se invente superficie: lo que las vistas dicen que es recto, sale recto;
   - que cada borde marcado en una foto con cámara coincida con la arista del volumen (recto con recto, curvo con curvo);
   - las comprobaciones con el tablero.
   Lo que no pase se le dice con el número y el sitio. No se le pide que mire a ver.
   La orden que lo pasa todo: desde producto/, `python -m proceso.puerta` (examen + comprobaciones de todos los edificios).
3. **Si los datos están bien y el volumen sale mal, el fallo es del programa.** No se piden más fotos, fotogramas ni medidas para
   tapar un fallo del programa.
4. **Antes de pedirle algo a Pablo, se busca en lo que ya dio:** sus mensajes, sus capturas y sus medidas de Google Earth.
5. **Si en tres intentos el número del examen no mejora, se para esa línea** y se le dice, en vez de seguir produciendo.
6. **Al empezar y después de cada resumen de la conversación, se lee la memoria antes de hacer nada:** `producto/memoria/MEMORIA.md`
   (sale de `producto/memoria/memoria.json`; el arranque del repositorio la enseña sola) y, si hay trabajo en curso,
   `producto/memoria/PROGRESO.md`. Cada decisión, lección, aporte o respuesta de Pablo entra en `memoria.json` en el mismo cambio
   que la aplica, y se rehace la página con `python -m proceso.memoria`.
7. Respuestas en español, cortas, con números y sin jerga. El resto de reglas que siguen en pie: `producto/docs/RELEVO.md`, apartado 2.

## Cómo es el producto

Se carga solo, aquí debajo, al empezar cada sesión y después de cada resumen de la conversación. Explica:
- las piezas;
- qué lee y qué escribe cada una;
- cómo se hablan entre ellas;
- dónde se rompe hoy el camino;
- qué documentos mandan.

Manda sobre los documentos antiguos de `producto/docs/`: el diagrama, los mapas y RELEVO, salvo su apartado 2. Lo que Pablo ha dado, y dónde está a salvo, está en `producto/memoria/aportes/LEEME.md`.

@producto/docs/ARQUITECTURA.md
