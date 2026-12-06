# pantalla/: la pantalla del producto

`index.html` es la pantalla: eliges una zona del edificio, ves sus fotos con el estado de cada celda de la matriz (OK, ≈, «?» caducada, NO), el modelo 3D al lado, marcas sobre la foto lo que no cuadra y mides. Es una página sola (sin servidor) que lee `datos.json`, `modelo.stl` y `fotos/`.

## Qué hace

- **Faltan fotos** (arriba): qué partes del edificio necesitan fotos, por qué (medidas con menos de dos referencias independientes, zonas que no salen en ninguna foto) y cómo hacerlas para que sirvan. Lo genera `empaquetar.py` desde el expediente.
- **Subir fotos a mano**, para una parte concreta o sueltas: el archivo va al almacén del artefacto (`assets`) y la anotación a la base de datos (colección `fotos_subidas`: para, qué, zona, nombre, asset_id, creada), donde Claude las lee.
- **Escala con objetos de tamaño conocido** (persona, coche, rueda, puerta, escalón, ladrillo…; `expediente/escala.py`), con su margen arrastrado hasta la medida.
- Edificios **sin matriz** todavía: las zonas son las partes de las medidas y las fotos del expediente salen «·» (sin contrastar).

- **Zonas** con el recuento de sus celdas; las que tienen alguna medida cambiada salen con «?» y la foto explica qué medida cambió y de cuánto a cuánto.
- **Fotos de la zona**, solo las que la ven; si una foto no está en el paquete se dice y se ve igualmente su estado y su nota.
- **Marcar** sobre la foto una zona, una línea o un punto, con un texto. Se guarda en la base de datos del artefacto (colección `observaciones`: zona, foto, tipo, puntos normalizados 0–1, texto, estado). El sistema las lee de ahí.
- **Medir en la foto**: se fija una escala con una medida conocida del expediente y se mide. El resultado se da como **estimado**, solo válido en el plano de la referencia (no corrige la perspectiva).
- **Medir en el modelo**: dos puntos sobre el STL. Medido, no estimado.
- **Ver el modelo desde la foto**: solo para las fotos con cámara en `camaras.json` y `usable`. En el Salut es **solo F01** (error de ajuste 12,3 px); la de F73 está marcada como no utilizable. La cámara es **aproximada y no verifica nada** (orden M5): sirve para superponer la foto con opacidad ajustable, como en los collages del Salut.

## Preparar los datos (desde `producto/`)

```
python volumen/modelo_salut.py                      # una vez: genera la malla del Salut (no está en git)
python -m pantalla.empaquetar casos/salut DIR_FOTOS DIR_SALIDA volumen/modelo_salut.npz   # el Salut
python -m pantalla.empaquetar casos/crematorio DIR_FOTOS DIR_SALIDA casos/crematorio/crematorio_v0.stl   # cualquier otro, con su STL
```

`DIR_FOTOS` tiene las fotos llamadas como su evidencia (`F01.webp`; `ALAMY.png` es `Alamy`). `DIR_SALIDA` tiene que estar **fuera del repositorio**: las fotos son de terceros y el empaquetador se niega a escribir dentro. Las fotos del Salut están en el artefacto privado de Pablo (`producto/fotos_salut/LEEME.md`).

## Probar la pantalla

Con Playwright y una copia local de three.js (la prueba sirve esos archivos en lugar del CDN y simula la base de datos):

```
npm pack three@0.128.0 && tar xzf three-0.128.0.tgz            # deja ./package
python -m http.server 8765 --directory DIR_SALIDA &              # con DIR_SALIDA/test.html = la página dentro de un documento completo
THREE_DIR=$PWD/package/ node pantalla/prueba_navegador.js DIR_CAPTURAS
```

Imprime un JSON con lo comprobado (zonas, marcas guardadas, escala, medidas, vista móvil, modo sin base de datos) y guarda capturas. Los datos del empaquetador tienen sus pruebas en `pantalla/tests/`.

## Límites

- Los vínculos entre zonas y medidas son un juicio de Claude (paso 2). Si un vínculo está mal, una celda caduca de más o de menos.
- Las zonas no están ligadas a partes del modelo, así que no se resaltan en el 3D.
- La foto y el modelo se comparan superpuestos o uno al lado del otro; no hay todavía una cámara para cada foto.

Prueba de «Faltan fotos», subida y escala con objetos: `THREE_DIR=... PAGE_URL=... node pantalla/prueba_subida.js DIR_CAPTURAS` (almacén y base de datos simulados).

Publicadas: Salut https://claude.ai/artifact/CkzSVcigf7BRKSNiiMt7FZ · crematorio https://claude.ai/artifact/VcE3kif96fviqM9PMfb8X1

**El visor** (pantalla nueva, los tres edificios): https://claude.ai/artifact/GnGzMGbqNaVDVfRFpCcpDE (privado; base de datos «medidas» para lo que escribe Pablo).

## Visor de edificios (`visor.html`)

Una sola pantalla para varios edificios con tablero: el 3D sacado de las medidas (cada pieza del color de lo bien que se conoce), la planta, el alzado y la sección con un corte que se mueve, medir con dos toques (cada punto se engancha a la esquina más cercana), la ficha de cada pieza (sus medidas, su margen y de dónde sale cada una), lo que le queda al edificio y las medidas que solo se pueden tomar a mano en Google Earth.

```
python -m pantalla.visor SALIDA casos/salut casos/crematorio casos/instituto
```

Escribe en `SALIDA` (fuera del repositorio) `datos.json`, un `.stl` por edificio y `visor.html`. Cada edificio junta las piezas de `proceso/modelo3d.py` con lo que le queda de `proceso/que_le_queda.py`. Se abre el primero de la lista (después, el último que se miró). Al publicarlo como artefacto, `datos.json` va al lado de la página y se declaran las capacidades `db` y `downloads`.

Las medidas que se apuntan van a la colección `medidas` de la base de datos del artefacto: `{edificio, paso, pieza, variable, factor, medido, margen_medido, nota, tipo: "medida" | "no_se_puede", motivo, creada}`. Al tablero va `factor × medido`, con `margen_medido` de margen. Al recogerlas se les pone el campo `recogida`: la pantalla las enseña como recogidas y ya no deja borrarlas.

Prueba en el navegador (three.js local, base de datos y descargas simuladas; escribe `SALIDA/test.html`): `python3 -m http.server 8766 --directory SALIDA &` y `THREE_DIR=$PWD/package/ node pantalla/prueba_visor.js SALIDA DIR_CAPTURAS`.
