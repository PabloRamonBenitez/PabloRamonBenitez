# E1 · La puerta no aprueba lo que no ha mirado

**Para qué.** Que Pablo no sea el control de calidad (CLAUDE.md, regla 2). Hoy la puerta da por bueno lo que no ha comprobado:

- En el Salut, la comparación con las fotos no mira ninguno de los 19 trazos que dan forma a sus piezas. Están marcados «construido» y se saltan (`proceso/comprobaciones.py:97`, `proceso/tres_vistas.py:559`).
- `cobertura_de_fotos` y `fuente_elegida` miran 0 piezas del Salut: buscan la clave «tablero» y el Salut usa «parte».
- Una comprobación que se rompe cuenta como aviso y la puerta deja pasar (`proceso/comprobaciones.py:563`).
- Las «comprobaciones» que trae el propio documento no las juzga nadie. En el Salut, 6 de 11 se salen del margen.
- El visor se publica sin mirar la puerta (`pantalla/empaquetar_stl.py`). Hoy enseña el Crematorio y el Instituto, que no la pasan.
- La puerta carga 37 módulos, el legado incluido. 8 de las 11 fallas del Salut vienen del tablero antiguo, no del volumen.

## Qué tiene que pasar

1. **Contar lo mirado.** Cada comprobación dice cuántas cosas ha mirado (`examinados`). Si tenía algo que mirar y miró 0, falla: «no ha mirado nada».
2. **Romperse es fallar.** Una comprobación que da error es una falla: «no se ha podido comprobar», con el error.
3. **Cada pieza, comparada con sus fotos.** Cada pieza que se construye se compara, en cada foto con cámara que la ve, con al menos un borde medido en esa foto. Ser «construido» no la libra. Si no tiene ninguno, falla con su nombre: «ningún borde de foto comparado».
4. **Las comprobaciones del documento se juzgan** (`comprobaciones_del_documento`):
   - fuera de máx(0,30 m; 2 %), falla: «se sale del margen»;
   - si se compara una medida con la misma fuente de la que sale, falla: «compara con su propia fuente».
5. **Una sola manera de saber de qué parte es una pieza.** Vale «parte» o «tablero», y la usan todas las comprobaciones.
6. **No se publica sin la puerta en verde para ese mismo volumen.**
   - La puerta deja `puerta.json` con la huella del tres_vistas.json que ha mirado y si se puede enseñar.
   - Empaquetar el visor se niega si no hay puerta, si está en rojo o si su huella es de otro volumen.
7. **La puerta solo mira el volumen.**
   - Las comprobaciones del proceso antiguo (tablero, valores sin fuente, cadena…) van a un informe aparte (`informe_del_proceso`) que no bloquea.
   - La puerta no carga ningún módulo del legado.

## Cómo se comprueba (`specs/pruebas/test_E1_puerta.py`)

| Prueba | Escenario → se espera |
|---|---|
| E1.1 dice cuánto ha mirado | Caja vista de frente → `examinados` por comprobación |
| E1.1 mirar nada es falla | Caja hecha solo con un trazo «construido», sin bordes marcados → «no ha mirado nada» |
| E1.3 pieza sin bordes | El mismo caso → falla con «caja»: «ningún borde de foto comparado» |
| E1.3 pieza con su borde | Con la cara de delante trazada → ninguna falla de esas (vigila que no se pase) |
| E1.2 romperse es falla | «apoyo» da error → falla «no se ha podido comprobar» y puerta en rojo |
| E1.4 fuera de margen | Ancho 10 m frente a 10,5 m (5 %) → «se sale del margen» |
| E1.4 dentro de margen | 10 m frente a 10,1 m → nada (vigila) |
| E1.4 su propia fuente | Se compara con la foto de la que sale → «compara con su propia fuente» |
| E1.5 parte o tablero | 2 fotos ven la caja, se usa 1 → «1 de las 2», con una clave o con la otra |
| E1.6 publicar | Sin puerta, puerta roja o huella de otro volumen → se niega nombrando la puerta; con la puerta en verde → se publica |
| E1.6 la puerta deja su resultado | Tras pasarla → `puerta.json` con la huella |
| E1.7 sin legado | Pasar la puerta no carga ningún módulo del legado |
| E1.7 lo del proceso aparte | Una medida sin fuente en el tablero antiguo → no está entre los motivos; sí en el informe aparte |

**Hoy:** fallan 13 de 17. Las 4 que pasan vigilan que el arreglo no se pase de frenada.
