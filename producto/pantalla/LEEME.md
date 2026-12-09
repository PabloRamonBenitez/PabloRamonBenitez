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

## El visor STL (`visor_stl.html`)

Es el visor del proyecto del Salut (publicado desde el 01/12; copia en `maqueta_salut/visor_stl/`), incorporado al producto **tal cual**: mismo aspecto, mismo corte por
altura, mismo medir con dos clics, los mismos datos (triángulos, medida X × Y × Z, volumen, malla cerrada), arrastrar un .stl y separar
las dos partes de una maqueta desmontable. Lo único que cambia es que la lista de modelos, sus partes y su unidad (mm para las maquetas,
m para los edificios) vienen de los datos, para que sirva con cualquier edificio.

```
python -m pantalla.empaquetar_stl SALIDA --tablero casos/crematorio --tablero casos/instituto \
    --stl salut_desmontable "Hotel Salut · maqueta 1:300 desmontable" mm "Nota" A_base_ENVIO.stl B_tambor_ENVIO.stl --partes "A base,B tambor"
```

`--tres-vistas casos/<edificio>` empaqueta el volumen sacado de planta, alzado frontal y alzado lateral (`proceso/tres_vistas.py`), con
sus piezas; como las piezas se solapan, el modelo lleva el volumen del conjunto (`volumen`) y el visor enseña ese. `--tablero` empaqueta el volumen que sale del tablero de ese edificio, pieza a pieza (`proceso/modelo3d.py`), en metros; `--stl`, uno o
varios STL ya hechos. Escribe un `.json` por modelo (los STL en base64, como en el visor original), `modelos.json` (la lista del
desplegable) y copia la página. Prueba en el navegador (three.js 0.160 en local): `THREE160=…/package node pantalla/prueba_visor_stl.js SALIDA CAPTURAS PUERTO`
con `python3 -m http.server PUERTO --directory SALIDA` en marcha.

Publicado (privado): https://claude.ai/artifact/GnGzMGbqNaVDVfRFpCcpDE — con la maqueta del Salut (las mismas dos partes y la pieza
completa del visor original) y los volúmenes del tablero del Crematorio y del Instituto. El visor original del Salut sigue en
https://claude.ai/artifact/C97kmvKCnWSYm8vxeEPyYk.

El visor que se hizo la noche del 5 al 6 de diciembre (`visor.html`, con planos en ortogonal y fichas) se retiró el 06/12: Pablo prefiere
este, que ya existía. Queda en el historial de git (commit `fdecd98`).

## La Mesa del edificio (`mesa_del_edificio.html`)

La interfaz (decisión D21 de la memoria): cuatro visores (planta sobre el satélite, alzado, perspectiva y 3D), tira de fotos, escala a mano, medidas en metros, dibujo sobre las fotos y un 3D que se rehace con cada medida.
En el alzado, «Perfil» (con una referencia puesta) da la forma de una pieza trazando su contorno de arriba: la planta por el perfil; con dos alzados manda el más bajo; una pieza redonda gira su perfil; se puede dibujar a mano alzada, arrastrando por la foto (para las formas curvas).
En el alzado, «Hueco» (dos esquinas opuestas) marca una ventana o una puerta de la pieza elegida: se miden en metros con la referencia, se arrastran sus esquinas, salen en el 3D como una marca oscura delante de la pared (no en el STL) y las medidas del .zip las llevan.
Cada pieza lleva su cubierta (ficha de iconos arriba a la izquierda de la planta): plana, una agua, dos aguas, cuatro aguas o bóveda; si es redonda, plana, cono o cúpula. La altura de la pieza es la del alero y la cubierta sube sobre ella los metros que se escriban (por defecto, 30°). Si la pieza tiene perfil dibujado, manda el perfil.
Se publica como página con la base de datos, el almacén de fotos y las descargas. El satélite y las fotos de cada edificio (`edificios.json`, `sat/`, `g/`) van aparte de la página y no están en el repositorio.

Prueba, desde `producto/` (hace falta Node con Playwright):
```
python3 pantalla/preparar_prueba_mesa.py
node pantalla/prueba_mesa.js DIR_CAPTURAS
```
Son 113 comprobaciones en un navegador, con ratón y con pantalla táctil, con imágenes inventadas y una base de datos, un almacén y unas descargas simulados. Tarda unos 2 minutos.
