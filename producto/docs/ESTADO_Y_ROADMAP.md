# Arquitectura, estado y roadmap (04/12/2026)

Sustituye como guía de trabajo al apartado 7 de `ROADMAP.md` (que queda como historia). Detalle de cada parte: `PROCESO_BUSCAMINAS.md`, `SPEC_LECTURA_COMPLETA.md`, `INTERFAZ_BUSCAMINAS.md`, `../casos/PRUEBA.md`.

## 1. Arquitectura

El producto: se dice el nombre de un edificio y sale un STL que se puede ver, comparar con las fotos, medir y corregir.

```
 BUSCADOR ──► FUENTES ──► LEER ENTERA ──► SITUAR ──► EMPAREJAR ──► RANGOS ──► MODELO ──► STL
 (fotos,      (fotos,     (inventario:    (escala,   (lo mismo      (cada      (formas     y planos
 satélite,    satélite,   rectas, arcos,  cámara)    visto en dos   medida     matemá-
 documentos)  dibujos,    sombras,                   fuentes)       se cierra) ticas)
     ▲        documentos) objetos de escala)                           │
     │                                                                 ▼
     └──────── SIGUIENTE JUGADA ◄──────── PROPAGAR (reglas) ◄──── MINAS / INCÓGNITAS
                    │
                    ▼
               LA PERSONA (pantalla): ve el modelo pintado, confirma parejas, decide en las minas, sube fotos
```

Todo lee y escribe el **expediente** del edificio (una carpeta de datos). El ciclo no para mientras quede algo por saber.

## 2. Estado de cada pieza

| Pieza | Estado | Dónde |
|---|---|---|
| Expediente y comprobador (dos referencias) | Hecho | `expediente/` |
| Medidas como rangos, minas anotadas | Hecho. Falta el margen propio de cada lectura | `expediente/rangos.py` |
| Buscador de fotos y documentos | Hecho, pero no recibe órdenes del tablero | `curador/` |
| Leer entera una vista de satélite | A medias: arcos, anillos, rectas, ejes. Faltan sombras, coches, simetrías, quitar ruido | `proceso/inventario_planta.py` |
| Leer entera una foto desde el suelo | Sin empezar | — |
| Situar fotos | Hecho en escenas sintéticas. Con una foto real falló (gran angular sin verticales) | `proceso/situar_foto.py` |
| Emparejar entre fuentes | Sin empezar | — |
| Reglas que propagan | Sin empezar | — |
| El ciclo con su diario y la siguiente jugada | Sin empezar | — |
| Modelo con formas matemáticas | Hecho: prismas, cilindros, láminas, troncos entre arcos, catálogo que reconoce 8 formas | `representador/` |
| Escala con objetos de tamaño conocido | Hecho como catálogo y en la pantalla. No detecta los objetos solo | `expediente/escala.py` |
| Pantalla | A medias: modelo pintado por estado, lectura dibujada sobre la foto, subir fotos, medir. Falta la interfaz del proceso (confirmar parejas, minas, diario) | `pantalla/` |
| Modelo entrenado (ventanas y fachadas) | Parado. Sirve para una medida del Salut | `modelos/`, `medir_fachada.py` |
| Prueba con edificios que no se han mirado | Fijados cuatro. Sin pasar | `casos/PRUEBA.md` |

Edificios de desarrollo: Salut (35 de 40 medidas con dos referencias; desde su expediente el volumen coincide 0,775 con el modelo hecho a mano) y crematorio (13 medidas, 1 con dos referencias; el 3D aún no se parece al edificio).

**Dónde estamos:** las piezas sueltas existen; **falta el lazo que las une** (emparejar, propagar, ciclo). Hoy lo que el programa lee solo llega al modelo si lo paso yo a mano.

## 3. Roadmap

Cada etapa termina con un número o una prueba, no con una opinión.

| # | Etapa | Terminada cuando |
|---|---|---|
| A | **Cerrar el lazo en pequeño.** Emparejar un elemento entre dos fuentes y que su medida pase sola a tener dos referencias. `fisicos.json`, regla «mismo elemento», margen propio por lectura | En escena sintética y en un caso real, una medida pasa de una a dos referencias sin intervención |
| B | **Situar fotos reales.** Elegir por foto el método que le sirve (verticales, puntos de fuga, anillo) y descartar pronto las que no valen. Corregir la deformación de lente si hace falta | Tres fotos reales situadas con error conocido; las que no valen, descartadas con su motivo |
| C | **Leer entera una foto desde el suelo.** Rectas y puntos de fuga, elipses, siluetas, personas y vehículos con un detector ya entrenado | Inventario de las fotos de los dos edificios de desarrollo, con su tasa de falsos |
| D | **Completar la lectura desde arriba.** Sombras (alturas), coches (escala), simetrías, quitar ruido por coherencia | La carretera del crematorio deja de salir como anillo; una altura medida por sombra |
| E | **Propagar y ciclo.** Reglas (centros comunes, juntas, simetrías, normas de la época), diario, disparo automático al entrar una fuente | Se añade una foto y el diario cuenta solo qué cambió |
| F | **Siguiente jugada y buscador dirigido.** El tablero le dice al buscador qué zona falta y desde dónde | El buscador trae una foto pedida por el tablero y esa foto cierra una medida |
| G | **La interfaz del proceso.** «¿Es lo mismo?», decidir en una mina, diario, corregir el inventario, petición dibujada | Pablo cierra una mina y confirma una pareja sin leer un código |
| H | **Del rango al modelo sin manos.** El proceso propone las piezas y sus formas a partir de lo emparejado (hoy la representación la escribo yo) | El modelo del crematorio se regenera solo al cerrarse una medida |
| I | **Prueba a ciegas.** Código congelado, los cuatro edificios de prueba una sola vez | Informe con aciertos, errores frente a medidas publicadas y preguntas que hubo que hacer |

Orden: A → B → C → D → E → F, con G en paralelo desde A (cada capacidad nueva entra en la pantalla en cuanto existe) y H tras E. La I es la última.

## 4. Lo siguiente (etapa A, y el principio de B)

1. `fisicos.json` y la regla «mismo elemento en dos fuentes», con su prueba sintética.
2. Margen propio de cada lectura (píxeles, escala, objeto de escala), para que los rangos sean de verdad.
3. Caso real: situar la foto frontal y la lateral de 2013 del crematorio (lente normal, verticales del portón) y emparejar con la vista de satélite.
4. En la pantalla: la primera pregunta «¿Es lo mismo?».

## 5. Riesgos

- **Situar fotos reales es lo más frágil.** El único intento real falló. Si no se resuelve en la etapa B, el proceso depende de que la persona marque verticales o parejas a mano, y habría que decirlo así.
- **Afinar para dos edificios.** Lo controla la prueba a ciegas de la etapa I.
- **Formas complejas.** Las conchas del crematorio siguen sin parecerse; el paso H decide si el modelo sale solo o con ayuda de una persona.
- **Dos sesiones en la misma rama** (esta y la de la maqueta del Salut): cada una toca su carpeta; hay que traer los cambios antes de subir.
