# E5 · La foto contra el volumen, coherente

**Para qué.** Comparar cada foto con cámara con el volumen visto desde esa misma cámara («lo que se ve») es la comprobación principal, y hoy se puede engañar:

- Solo mira la media: un trazo con un 30 % de sus puntos 15 px fuera pasa, porque su media cabe en el margen.
- Acepta el borde de cualquier pieza: en el Salut, el borde del fuste pasa pegado al borde del ala izquierda.
- Cuenta como prueba los puntos con los que se situó la cámara: en F14, dos trazos a 0,0 px.
- **Tolerancias incoherentes.** En F14, con el cero abajo, la comparación de anillos pasa (+0,55 m < 0,78) y «lo que se ve» falla (7,3 > 4,9 px). Con el cero arriba, al revés. La tolerancia de anillos es el 2 % de la altura total, no del tramo medido.
- `vistas_sin_escala` exige una «escala» de adorno a una vista «foto», aunque la escala la lleve su cámara.
- **Recto contra curvo** (CLAUDE.md, regla 2) solo se mira en bordes_fotos.json, que el Salut no tiene.

## Qué tiene que pasar

1. **El 90 % de los puntos.** Un trazo pasa si al menos el 90 % de sus puntos quedan dentro del margen, no solo la media.
2. **Solo cuenta su pieza.** Solo cuentan los bordes de la pieza que el trazo dice ser.
3. **Lo que situó la cámara no cuenta como prueba.** Un trazo cuyos puntos coinciden (a menos de 1 px) con las marcas con las que se situó la cámara no cuenta. Si no queda ningún trazo que compruebe la foto, falla: «sin comprobar».
4. **El mismo margen en las dos comparaciones.** En anillos y en «lo que se ve», el margen es el 2 % del tramo medido desde el cero de esa foto (con un mínimo en píxeles). El veredicto es el mismo pongas donde pongas el cero.
5. **Una foto con cámara ya tiene escala.** Con anillos y un radio conocido de Google («escala_de»), no se le pide otra.
6. **Recto con recto, curvo con curvo, en cualquier foto con cámara.** Si un trazo es recto y el borde del volumen en esa cámara es curvo (o al revés), falla diciendo «recto» y «curvo».

## Cómo se comprueba (`specs/pruebas/test_E5_foto_contra_volumen.py`)

| Prueba | Escenario → se espera |
|---|---|
| E5.1 el 90 % | Canto de una caja con 3 de 10 puntos 15 px fuera (media 4,5 px, dentro del margen) → falla |
| E5.2 su pieza | Un trazo de la caja A sobre una arista de la caja B, a 4 m → falla |
| E5.3 lo que situó la cámara | El único trazo repite las marcas de la visera → falla «sin comprobar» |
| E5.4 el mismo veredicto (1,9 % y 4 %) | La foto mide la torre un 1,9 % más alta que el volumen → nada falla, con el cero abajo o en la visera; con un 4 % → fallan las dos comprobaciones con los dos ceros |
| E5.5 ya tiene escala | Vista «foto» con anillos y «escala_de», sin «escala» → no se le pide |
| E5.6 recto contra curvo | Canto curvo de un cilindro (flecha del 3,6 %) marcado recto y dentro del margen → falla «recto» contra «curvo» |

**Hoy:** fallan las 7.
