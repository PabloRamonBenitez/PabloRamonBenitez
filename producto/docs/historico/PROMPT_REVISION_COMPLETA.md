# Prompt: leerlo todo y dejar el producto listo

Pegar en esta misma sesión (aquí están las conversaciones enteras y las fotos privadas, que no están en el repositorio).

---

Voy a estar fuera. Cuando vuelva quiero el código y el producto listos. Tienes mi permiso, y te lo pido: cambia el código
para que el producto sea mejor. Trabaja solo, sin preguntarme, hasta que esté hecho.

**El producto.** Digo el nombre de un edificio y sale una composición 3D en STL que se puede medir y reconstruir, con sus planos:
planta de cubiertas, alzado frontal, alzado lateral y sección, acotados. Sale de fotos, planos, textos y medidas de Google Earth.
Tiene que servir para cualquier edificio: no queremos un edificio, queremos un método.

**El método, que es la columna del producto.** Con una planta de cubiertas, un alzado frontal y un alzado lateral sale el volumen
(geometría descriptiva: tres ejes, X, Y, Z, y todo tiene que encajar). Se trabaja por piezas, de lo grande a lo pequeño.
- La planta de cubiertas tiene al menos un plano sin deformar y da las medidas.
- Abatir es lo que convierte una perspectiva en un alzado. Un alzado puede estar retranqueado respecto a otro (la planta baja del
  Instituto): cada trazo vale para su plano, y lo de detrás se mide con la planta y el lateral.
- Con el alzado hecho, el buscaminas coloca ventanas, puertas y detalles por referencia en las perspectivas.
- El buscador busca para esto: la vista de arriba, la foto más de frente y la más de lado de cada pieza.
- La contabilidad de medidas (el tablero) va debajo, apuntando de dónde sale cada medida.

## 1. Primero, léelo todo, entero, sin saltarte nada

1. La conversación entera de esta sesión: `/root/.claude/projects/-home-user-PabloRamonBenitez/e5d033a3-6a61-5fe8-ba4a-e47557d7ab1c.jsonl`.
   Ocupa 208 MB: no se lee en bruto. Saca con un programa todos mis mensajes (eventos de usuario y `attachment.queued_command.prompt`;
   hay repetidos por reinicios) y tus respuestas de texto, y léelos enteros; las salidas de herramientas no hacen falta.
   En los mensajes hay claves y tokens que pegué: no los copies nunca a ningún sitio.
2. Lo que te subí, en `/root/.claude/uploads/e5d033a3-6a61-5fe8-ba4a-e47557d7ab1c/`: `662e9e62-conversacion_completa.md` (la
   conversación de la semana del Salut, entera), `0a53afb4-edificio_3d_dataset_agent_spec.md` (la especificación del agente) y
   `68b8b262-archiscan-plan-flow.zip`. Los vídeos no hace falta verlos.
3. Los documentos: `producto/docs/AUDITORIA_5_2026-12-06.md`, `RELEVO.md`, `MAPA_PRODUCTO_06DIC.html`, `ESTADO_Y_ROADMAP.md`,
   `COLA_DE_TRABAJO.md`, y los LEEME de cada carpeta y de cada caso.
4. Todo el código de `producto/`, archivo por archivo, con sus pruebas. No por encima: entero.
5. `maqueta_salut/` (solo lectura): sus programas y documentos. Ahí está lo que ya se hizo a mano (alzados desde fotos, fotos
   superpuestas al modelo, normas de representación, el visor). Antes de construir algo, mira si ya existe ahí o en mi galería de
   artefactos.

Cuando acabes de leer, escribe en la conversación (no en un documento nuevo) qué hace cada parte, qué sirve al método y qué no.

## 2. Cambios que apruebo (auditoría del 06/12, punto 7)

- **Retira** lo que no sirve al método: la cámara por círculos del suelo y por trozos de arco, el ciclo antiguo, la comparación de
  vistas antigua y la planta por hechos, con sus pruebas. Ojo: `proceso/tests/test_alzado.py` usa `situar_foto.camara/proyectar`;
  lleva antes lo que haga falta a un sitio común.
- **Congela** (ni se toca ni se enseña): el motor de vídeo, la pantalla antigua, situar por una caja y las sombras.
- Simplifica lo que sea burocracia para mí (encargos, rechazos, diario) si no aporta al método. Lo que me llegue, sin jerga ni códigos.

## 3. Mejorar el producto alrededor de las tres vistas

Ya existe `proceso/tres_vistas.py` (trazos → lámina, STL por piezas, comprobaciones, volumen sobre las fotos) y un pabellón del
Crematorio hecho con él. Faltan, por este orden:

1. **Órdenes simples**, como te las pediría yo: foto → alzado frontal; foto → alzado lateral; vista de arriba con medidas → planta de
   cubiertas acotada; tres vistas → volumen; un alzado y unas medidas de ancho → volumen. Cada una, un comando que sirva para cualquier
   edificio y que deje el dibujo acotado.
2. **Trazar sin hacerlo todo a ojo**: que el programa proponga el contorno (por color, por bordes o con el segmentador entrenado de
   fachadas) y se corrija; con rejillas ampliadas y superposiciones para comprobar.
3. **Abatir dentro del método**: una foto en perspectiva, abatida, se convierte en una vista más de las tres vistas (`proceso/abatir.py`
   ya existe). Que el programa elija en cada caso el método que más convenga: alzado casi frontal, abatimiento o medida en perspectiva.
4. **Detalles por referencia**: con el alzado puesto, portones, ventanas y bandas se colocan con el buscaminas y con el medidor entrenado.
5. **El buscador**: que clasifique de qué lado está hecha cada foto y elija, para cada pieza, la más de frente, la más de lado y la vista
   de arriba.
6. **Láminas como las del Salut**: solo líneas, lo cortado grueso y lo visto fino, cotas claras; y las cinco comprobaciones antes de
   entregar, con el volumen superpuesto a las fotos.

## 4. Edificios

1. **Crematorio entero**: las dos salas, las aletas sueltas, la plaza y la plataforma; portón y vidrios como detalles.
2. **Instituto de Información**: tiene un alzado acotado; ojo al retranqueo de la planta baja.
3. **Hotel Salut por el mismo método**, comparado con la maqueta hecha a mano, para saber cuánto se equivoca el método.

## 5. Reglas que no se negocian

- La escala sale de los metros de Google Earth o de cotas. Personas y coches solo si no hay ninguna medida en metros.
- No me pidas planos ni fotos de archivo. Si hace falta una medida de Google Earth, apúntala y dime exactamente cuál al final.
- `maqueta_salut/` es de solo lectura. No subas nunca fotos ni vídeos de terceros al repositorio (es público): fotos solo en el
  espacio de trabajo privado. Nada de claves ni tokens en archivos ni en commits.
- Sin búsquedas de pago, sin descargar vídeos, sin raspar Instagram ni Google Imágenes. No mandes correos. No toques el entorno.
- Sin nombres de edificios en el código general (`expediente/tests/test_generalidad.py`).
- Un commit por cosa, con todas las pruebas pasando; antes de subir, `git pull --rebase --autostash`; rama `ccr-3578fcb9-cjje54`.
  Sin PR.
- Sin documentos nuevos: se actualizan el relevo, el estado y el diagrama (copiándolo, no redibujándolo).

## 6. Cuando vuelva quiero encontrar

- El visor publicado (https://claude.ai/artifact/GnGzMGbqNaVDVfRFpCcpDE) con los volúmenes nuevos, piezas incluidas.
- Las láminas de cada edificio y la comprobación sobre las fotos, mandadas a mí.
- Un resumen corto en castellano, con números honestos: qué medidas cuadran con dos fuentes, qué es supuesto, qué falta y qué medida
  de Google Earth lo cerraría.
- El código más corto y más claro que hoy, con las pruebas pasando y todo subido.
