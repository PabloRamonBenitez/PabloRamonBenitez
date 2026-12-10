# Documentación del producto

> **Desfasado desde el 07/12/2026: no fiarse.** Cómo es el producto hoy está en `docs/ARQUITECTURA.md`, que se carga solo en cada sesión.

| | |
|---|---|
| **Versión** | 1.9 — 05/12/2026 (la 1.0 es del 04/12/2026; de la 1.1 a la 1.8, del 05/12). La 1.9 une el buscaminas en un solo cerebro, con encargos para cada herramienta, la clasificación contestada que entra sola, el abatimiento dentro del ciclo y el diario de cada pasada (8.1 y 13; cuarta auditoría en `AUDITORIA_4_2026-12-05.md`). La 1.8 añadió el motor de forma y su enlace con el tablero (8.1, 9.3 y 16) |
| **Qué es este documento** | La referencia única del producto: qué es, para quién, cómo funciona, qué exige, qué hay construido y en qué orden se sigue |
| **Qué cambia en la 1.7** | Situar una pieza respecto a otra en una sola foto (recta y plano desde una referencia conocida) y el reparto de trabajo entre el agente que señala y el algoritmo que mide, comprueba y aprende de él. Apartados 8, 11, 14, 15 y 17 |
| **Qué cambió en la 1.6** | La selección de la fuente para cada dato (fallo señalado por Pablo: no se eligió el alzado acotado que ya se tenía). Apartados 8.1, 14, 15 y 17 |
| **Qué cambió en la 1.5** | Primera medida real de un volumen en fotos reales: lector de un volumen visto en esquina (dos y tres puntos de fuga, bordes afinados, fugas por todas las líneas, ritmo de plantas, aviso de lectura no fiable). Apartados 8.1, 11, 13, 14, 15 y 17 |
| **Qué cambió en la 1.4** | De lo grande a lo pequeño (criterio de Pablo del 05/12): niveles en el tablero, peticiones por nivel, orden de los puntos y ritmo de una cara. Apartados 9.2, 11, 14, 15 y 17 |
| **Qué cambió en la 1.3** | Añade el estudio de «el mismo punto en varias fotos» (idea de Pablo del 05/12): componente, apartado 14, método, requisito F2A y riesgos |
| **Qué cambió en la 1.2** | Lo construido en la segunda tanda de trabajo (05/12): la pantalla enseña el tablero; lo que las fotos dicen entre piezas entra como relación; el tablero admite límites por un solo lado y una regla de fuerza (lo débil no corrige a lo fuerte); una sola manera de situar cualquier pieza; alturas por sombra y por desplome. Cambian el resumen, el recorrido, los componentes, los apartados 9 a 17 |
| **Cómo se ha comprobado** | Contra el repositorio el 05/12: 208 pruebas automáticas, las 199 pasan; auditoría independiente del 05/12 (`AUDITORIA_2026-12-05.md`); los tres edificios de desarrollo vueltos a cargar con el mismo código. Lo que no está comprobado se dice |
| **Decisiones de Pablo (04/12)** | Este documento es la referencia única · El tercer edificio de desarrollo es el de torre, bloque y sala en forma de disco; los tres reservados no cambian · Los proyectos en la pantalla van en el paso 5 |

---

## 1. Resumen

**El producto.** Se escribe el nombre de un edificio y se obtienen sus planos (planta, sección, alzado) y un modelo 3D medible, que se
puede comparar con las fotos, medir y corregir señalando sobre ellas. Sirve para cualquier edificio, sin planos previos.

**Cómo lo consigue.** Un agente busca entre 30 y 50 fotos y documentos. Varios lectores sacan de cada uno medidas y hechos. Un tablero
tridimensional, el **buscaminas**, guarda lo que se sabe de cada pieza del edificio en cada eje, con su fuente, su método y su época;
cierra lo que confirman dos mecanismos de medida independientes, marca lo que se contradice y dice qué falta y desde dónde habría que
verlo. Los planos y el volumen salen de ese tablero.

**Dónde está hoy.** El tablero existe y los tres edificios de desarrollo se cargan en él con el mismo código. De él salen ya planta,
alzado, sección y volumen, con un trazo distinto según lo seguro que es cada dato, y la lista de lo que falta convertida en peticiones.
Hay lectores que escriben en él (planos acotados, vistas desde arriba, el expediente anterior y lo que las fotos dicen de unas piezas
respecto a otras), una herramienta de geometría descriptiva (abatir una cara conocida y medir sobre ella) y otra de alturas por sombra.
La pantalla enseña ya los planos del tablero, lo que se contradice y lo que falta. **Lo que no hay:** nadie lee las fotos sin
intervención (los puntos se señalan a mano), el buscador no ha ejecutado todavía ninguna petición del tablero, no hay proyectos en la
pantalla, el modelo 3D de la pantalla aún no es el que sale del tablero y ningún edificio se ha resuelto de punta a punta.

**Por dónde se sigue.** Por decidir quién señala los puntos en las fotos, que es lo que frena todo lo demás, y por cerrar el lazo con
el buscador (apartados 16 y 17).

---

## 2. Problema y oportunidad

- De muchos edificios, sobre todo de arquitectura del siglo XX fuera de los circuitos habituales, no hay planos accesibles. Hay fotos
  dispersas, alguna vista de satélite y, con suerte, un dibujo o una maqueta de proyecto.
- Levantar un modelo a mano desde esas fotos lleva días y deja sin rastro de dónde sale cada medida.
- Las herramientas automáticas que hay producen algo «que se parece», sin escala y sin poder comprobarlo (ejemplo real del 04/12: un
  alzado acotado con 8 cotas dio un modelo de tres cajas sin ninguna medida).

**La diferencia que busca este producto:** cada medida del modelo lleva su fuente y su comprobación, y el sistema sabe y enseña lo
que no sabe.

---

## 3. Usuarios y lo que necesitan

| Usuario | Lo que quiere hacer | Lo que no quiere |
|---|---|---|
| Arquitecto o maquetista que quiere reproducir un edificio (usuario principal: Pablo) | Decir el edificio, ver planos y modelo, medir, corregir señalando, descargar | Aprender una nomenclatura, hacer el trabajo del sistema, recibir un modelo que no puede comprobar |
| Quien revisa o hereda el trabajo | Ver de dónde sale cada medida y qué quedó dudoso | Fiarse a ciegas |

---

## 4. Alcance

**Dentro**
- Edificios existentes, demolidos o de proyecto, por fuera (volumen y envolvente).
- Fuentes públicas: fotos, vistas aéreas, planos, dibujos, maquetas, textos con medidas. Más lo que suba el usuario.
- Salidas: planta de cubiertas, sección, alzado, modelo 3D (STL), y el expediente que justifica cada medida.

**Fuera, por ahora**
- Interiores y distribución.
- Instalaciones, estructura, detalle constructivo.
- Precisión de obra: el objetivo es de decímetros a un par de metros según las fuentes, declarado en cada medida.
- Enviar correos o contactar con terceros: el sistema solo propone a quién pedir material.

---

## 5. Reglas del producto

Son las decisiones de Pablo que todo lo demás respeta.

| N.º | Regla |
|---|---|
| R1 | **El producto es el modelo y sus planos, no el agente.** El único agente es el que busca imágenes y documentos |
| R2 | **Sirve para cualquier edificio.** Ningún código lleva el nombre ni los números de un edificio. Los edificios son casos de prueba |
| R3 | **Primero los planos, después el volumen**, y el volumen sale de ellos. Los planos y el volumen tienen que contar lo mismo |
| R4 | **Cada medida lleva su fuente y es un rango**, no un número suelto. Lo que no se sabe es una incógnita y no para el trabajo |
| R5 | **Una medida se cierra con dos fuentes independientes.** Para hechos (son simétricas, hay tres cuerpos), independientes de autor. Para metros, independientes de método de medida |
| R6 | **Se usa toda la información de cada fuente, y de todas las fuentes a la vez.** Una forma sacada de una sola fuente es una hipótesis, no un plano |
| R7 | **Proyecto no es construido.** Maquetas y dibujos de proyecto cuentan, pero no cierran nada sin una foto de lo construido |
| R8 | **El sistema enseña lo que no sabe.** Lo dudoso se dibuja como dudoso; nunca con seguridad falsa |
| R9 | **Se anota, no se corrige sin permiso.** Una contradicción se marca y se enseña; el modelo no cambia solo |
| R10 | **La persona no aprende la jerga del sistema.** Lo que falta se enseña dibujado, con palabras corrientes |
| R11 | **Es un proceso, no una acción.** Cada fuente nueva vuelve a poner en marcha el ciclo |
| R12 | **Fotos de terceros fuera del repositorio.** Solo su dirección, autor y licencia. Nada de claves en archivos |

---

## 6. Glosario

| Término | Significado |
|---|---|
| **Proyecto** | Un edificio en una época concreta, con sus fuentes, su tablero, sus planos y sus volúmenes guardados |
| **Fuente** | Cualquier documento del edificio: foto, vista aérea, plano, dibujo, maqueta, texto |
| **Papel de una fuente** | Lo que puede aportar: posición en planta, altura y forma, enlace entre las dos, lo oculto, o la intención de proyecto |
| **Lector** | Programa (o, hoy, lectura visual) que saca de una fuente medidas y hechos en un formato fijo |
| **Pieza** | Cada cuerpo en que se divide el edificio (una torre, un bloque, una cubierta) |
| **Variable** | Un número de una pieza: posición, ancho, fondo, alto, radio, giro. Cada una pertenece a un eje del edificio |
| **Medida** | Lo que una fuente dice de una variable: un rango, con su fuente y su método |
| **Hecho** | Algo que no es un número: «son simétricas», «apoya sobre», «hay tres cuerpos» |
| **Regla** | Relación entre variables que propaga información: apilamiento, igualdad, simetría, centro común, suma de una cadena de cotas |
| **Tablero (buscaminas)** | Todo lo que se sabe y no se sabe del edificio, por pieza y por eje, con sus fuentes |
| **Niebla / supuesta / acotada / cerrada** | Estados de una variable: sin datos; solo un supuesto; con un rango aún ancho o de un solo mecanismo; confirmada por dos mecanismos independientes dentro de tolerancia |
| **Mina** | Dos fuentes fiables que se contradicen |
| **Mecanismo** | Lo que hace que dos medidas compartan error: el mismo plano, la misma vista de satélite, la misma foto con las mismas referencias. Dos medidas del mismo mecanismo cuentan como una |
| **Época** | El momento del edificio que describe una fuente. El proyecto declara la suya |
| **Cambio** | Una diferencia entre lo que dice una fuente de la época del proyecto y otra de otra época. No es una mina |
| **Supuesto** | Un valor sin fuente, declarado como tal. No puede cerrar nada y se descarta si choca con una medida |
| **Abatir** | Llevar una cara del edificio a verdadera magnitud, vista de frente, a partir de puntos conocidos de ella en una foto |
| **Jugada** | Lo siguiente que conviene hacer: qué buscar, desde qué lado y a qué altura, o qué preguntar |
| **Expediente** | Los archivos de un proyecto donde queda todo lo anterior |

---

## 7. Recorrido del usuario

| # | Quién | Paso | Estado hoy |
|---|---|---|---|
| 1 | Usuario | Escribe el nombre del edificio y la época | A mano en archivos; no hay pantalla de proyectos |
| 2 | Agente | Busca y enseña 30–50 fotos, planos y medidas | Busca y filtra; la selección final no se ha ejecutado de punta a punta en un caso real |
| 3 | Usuario | Acepta, rechaza y añade las suyas | Puede subir fotos; no puede aceptar ni rechazar |
| 4 | Sistema | Divide el edificio en piezas | No existe: las piezas se declaran |
| 5 | Sistema | Lee cada fuente y rellena el tablero | Parcial: planos acotados, vistas desde arriba, expediente anterior y relaciones vistas en las fotos entran solos; para medir en fotos y en sombras, los puntos se señalan a mano |
| 6 | Sistema | Dibuja planta, sección y alzado | Hecho desde el tablero, con el trazo según el estado de cada dato; tres formas en el registro |
| 7 | Sistema | Levanta el volumen y genera el STL | Hecho desde el tablero para las piezas con los tres ejes conocidos |
| 8 | Usuario | Compara con las fotos y señala lo que no cuadra | Ve, marca y mide; comparar desde el mismo punto de vista, solo en una foto |
| 9 | Sistema | Vuelve a comprobar y pide lo que falta | Genera las peticiones (leer una imagen que ya hay, buscar una nueva, o decidir entre dos cosas que no cuadran) y la pantalla las enseña; el buscador las acepta pero no se ha lanzado |
| 10 | Usuario | Mide y descarga | STL y medir, sí; planos, como imagen, fuera de la pantalla |

Los pasos 4 a 9 son un ciclo que se repite con cada fuente nueva (R11).

---

## 8. Cómo funciona: tres papeles y un tablero

```
            ┌──────────────────────── lo que falta, con lado, altura y época ────────────────┐
            ▼                                                                                │
   ┌─────────────────┐     fuentes      ┌──────────────────┐   medidas y hechos   ┌──────────┴─────────┐
   │ EL QUE BUSCA    │ ───────────────► │ LOS QUE LEEN     │ ───────────────────► │ EL QUE DECIDE      │
   │ agente buscador │   (30–50)        │ lectores         │   con su fuente      │ tablero buscaminas │
   └─────────────────┘                  └──────────────────┘                      └──────────┬─────────┘
            ▲                                    ▲                                           │
            │ fotos propias                      │ caras conocidas para abatir               ▼
        Usuario ◄──── pantalla: planos, modelo, dudas dibujadas ◄──────────────── planos y volumen
```

- **El que busca** no mide. **Los que leen** no deciden. **El que decide** no busca ni mide.
- Todo pasa por el tablero: ningún lector habla con otro ni con el agente.

### 8.1 Componentes

| Componente | Qué hace | Dónde está | Estado |
|---|---|---|---|
| Buscador | Localiza el edificio, reúne candidatas, filtra, quita duplicados, selecciona por lados y alturas; busca documentos | `curador/` | Funciona; acepta las peticiones del tablero (`--jugadas`), sin ejecutar aún; en el caso real se equivocó en 22 de 91 al decidir si era el edificio |
| Selección por cobertura y cruce de hechos | Elige fuentes para que cada pieza tenga dos independientes; cruza hechos; las relaciones entre piezas vistas por dos fuentes pasan al tablero | `legado/proceso_antiguo/fuentes.py`, `legado/proceso_antiguo/al_tablero.py` | Funciona; al margen del tope de 30–50 del buscador; los hechos los escribe hoy quien lee las fotos |
| Lector de planos acotados | Cotas, cadenas, niveles y escala, comprobando cada número contra el dibujo | `proceso/leer_plano.py` | Funciona en un plano inventado y en uno real; dónde cae cada pieza en el dibujo se declara |
| Vistas desde arriba | Mosaico de satélite con su escala, huella del mapa, ejes del edificio, círculos con pista y aviso de fiabilidad | `proceso/vista_arriba.py` | Funciona; un caso real; los rectángulos no se miden solos |
| Lector de vistas desde arriba (anterior) | Círculos, rectas, manchas; comparación entre dos vistas | `legado/proceso_antiguo/inventario_planta.py`, `planta_cubiertas.py`, `comparar_vistas.py` | Funciona; no escribe en el tablero; confunde sombra con cubierta oscura |
| Alturas por sombra y por desplome | En una vista de satélite, con una pieza de altura conocida, la altura de las demás | `legado/proceso_antiguo/sombras.py` | Funciona con imágenes inventadas; **ninguna lectura real todavía**; los puntos se señalan a mano |
| El mismo punto en varias fotos | De pocos puntos señalados en tres fotos saca los demás: cada uno estrecha dónde buscar el siguiente y la tercera foto lo confirma; dice qué puntos no están en el plano; con una cara conocida en dos fotos da en metros lo que está fuera de ella | `legado/proceso_antiguo/entre_fotos.py` | Funciona con fotos inventadas; **sin probar con fotos reales**; sin unir todavía al tablero |
| Volumen visto en esquina | En una foto real: afina contra los bordes lo señalado a grandes rasgos, saca las fugas de todas las líneas de cada cara, distingue perspectiva de dos y de tres puntos de fuga, da el alto y el fondo con margen, pone cada cara de frente y lee su ritmo; avisa si la lectura no es de fiar | `legado/proceso_antiguo/leer_cajas.py`, `proceso/abatir.py` | Funciona con caja inventada y **con dos fotos reales del tercer edificio** (una lectura buena, una marcada como no fiable); las dos caras se señalan a mano, a grandes rasgos |
| Situar una pieza respecto a otra | De una pieza conocida vista en esquina sale la cámara; un punto de altura conocida de otra pieza (su pie en el suelo o en una cubierta) se sitúa cortando su recta con ese plano. Con una sola foto. Comprueba que las marcas encajen con las medidas de la referencia | `legado/proceso_antiguo/situar.py` | Funciona con edificio y cámaras inventados; **sin lectura real**; necesita una referencia con forma de caja |
| Selector de fuentes | Calcula qué fuente da cada dato: de dónde mira cada fuente sale qué ejes enseña y con qué finura (un alzado no dice nada del fondo; un dibujo acotado da centímetros; una foto, un metro o más según lo de canto que vea ese eje). Ordena las que sirven y dice por qué no sirven las demás. Lo usan las peticiones y los encargos | `legado/proceso_antiguo/seleccion.py` | Funciona; desde dónde mira cada fuente lo declara quien la clasifica; la finura es de orden de magnitud |
| Encargos y colaboración | Un encargo por cada paso de la pasada que necesita que alguien mire una imagen (clasificar, leer un dibujo, medir desde arriba, caja en esquina, contorno redondo, situar, abatir): en qué imagen, qué señalar exactamente, en qué archivo se contesta y con qué forma; o, si ahí no se puede, el motivo (`no_se_puede.json`). La vuelta siguiente lee la respuesta, la mide, la acepta o la rechaza con motivo (y lo rechazado no se vuelve a pedir con esa imagen); de las respuestas se estima cuánto se equivoca quien señala | `legado/proceso_antiguo/proyecto.py` (`encargos`, `aplicar_clasificacion`, `aplicar_no_se_puede`, `si_hay_cambios`, `vigilar`), `legado/proceso_antiguo/situar.py` (`colaboracion`) | Funciona en los tres edificios; contestados de verdad los del tercero que tenían su imagen. **La respuesta se da a mano** (una persona o un modelo); la vuelta se lanza sola al llegar |
| Cuerpo redondo como referencia | De un cilindro de radio y cotas conocidos, la cámara (ajustando su contorno); de cualquier otro anillo del mismo eje, su radio y su cota con dos puntos | `proceso/revolucion.py` | Funciona con torre y cámaras inventadas y con **una lectura real** (una foto del primer edificio), que cuadra con lo confirmado; no da direcciones, solo alturas, radios y distancias |
| **Buscaminas** (la pasada) | Para cada dato que falta, la siguiente jugada: leer una fuente que ya hay y con qué herramienta, buscar una nueva, resolver una contradicción, o dónde se para y por qué. No pide lo que no hace falta (el fondo de una pieza que está en una fachada, el ancho de lo redondo aparte de su radio, la huella de una pieza girada) y exige que la segunda fuente sea independiente. De aquí salen la pasada, las peticiones y los encargos; cada vuelta escribe el diario | `legado/proceso_antiguo/buscaminas.py`; `legado/proceso_antiguo/proyecto.py` (`--que-toca`, `--comprobar`, `diario`) | Funciona en los tres edificios |
| Geometría descriptiva | Abatir una cara conocida y medir sobre ella; curvas planas; de una cara a la contigua; detectar y corregir un recorte | `proceso/abatir.py` | Abatir una cara: dentro del ciclo (la pasada lo propone, se encarga, la respuesta entra al tablero) y **una lectura real** en el tercer edificio, que entra al tablero; solo sobre caras de esquinas medidas. Curvas, charnela y recorte: sin uso |
| Lector de fotos | Medidas y hechos de cada foto | — | **No existe como programa** |
| Escala por objetos | Personas, coches, puertas como referencia de tamaño | `expediente/escala.py` | Catálogo hecho; la medición es manual |
| Situar cámaras | Coloca una foto en el espacio | proceso/situar_foto.py (borrado; su cámara vive en `proceso/camara.py`) | Funciona en sintético; falló en una foto real. El abatimiento evita necesitarlo para medir en una cara |
| Expediente y comprobador | Guarda medidas con su fuente; comprueba un modelo contra cada una | `expediente/` | Funciona (formato anterior, medida a medida) |
| De las fuentes al tablero | Lleva al tablero lo que haya en la carpeta del proyecto | `legado/proceso_antiguo/al_tablero.py` | Funciona con los tres edificios |
| **Tablero** | Piezas × ejes, mecanismos, reglas en cascada (igualdades y límites por un lado), minas, épocas, relaciones comprobadas o desmentidas, lo que falta | `legado/proceso_antiguo/tablero.py` | Capa 1 hecha; capa 2 (celdas) sin empezar |
| Planos y volumen | Planta, alzado, sección y malla desde el tablero | `legado/proceso_antiguo/planos_tablero.py` | Funciona; tres formas; sin giros ni cortes elegidos |
| **Motor de forma** | La superficie real de un vídeo o de fotos seguidas: cortar en tomas, preparar cada toma con la máscara de lo que no es imagen, colocar las cámaras (una por toma, cada foto casada con todas), profundidad entre fotos vecinas confirmada por otros pares, malla; ponerla de pie, separar el edificio y medirlo; crecer toma a toma comprobando cada paso | `legado/proceso_antiguo/fotogrametria.py`, `legado/proceso_antiguo/forma.py` | Funciona de punta a punta con un vídeo inventado y con el vídeo real del segundo edificio (resultado en `ESTADO_Y_ROADMAP.md` 2c). No mide piezas por separado; no saca todavía planos de la malla |
| Enlace tablero ↔ forma | El tablero le da a la forma lo que sabe (alto del conjunto, largo y ancho en planta); la forma toma la escala de lo mejor conocido, contrasta lo demás y mete en el tablero lo que corresponde a una variable, apoyado en esa referencia; lo que no cuadra y las tomas apartadas llegan a las jugadas | `legado/proceso_antiguo/levantar_forma.py` | Funciona; probado con edificio inventado (cierra un alto que solo daba un alzado); en el segundo edificio no contrasta todavía porque sus cotas son supuestos |
| Tallar con siluetas | Volumen por siluetas, celda a celda (capa 2) | `legado/proceso_antiguo/tallar.py` | Camino secundario, sin uso: con siluetas reales se comía el edificio |
| Siguiente jugada | Peticiones al buscador (`jugadas.json`) | `legado/proceso_antiguo/jugadas.py` | Ya no decide por su cuenta: es la lista del buscaminas |
| Ciclo (anterior) | Memoria de lo leído, diario, preguntas | proceso/ciclo.py (borrado) | Versión mínima anterior al tablero; sin uso (el diario lo escribe ya el comando del proyecto). Las preguntas «¿es lo mismo?» siguen solo aquí |
| Formas | Reconoce y construye formas matemáticas | `representador/formas.py` | Funciona; sin unir al registro de formas de los planos |
| Constructor del volumen (anterior) | Levanta el modelo desde el expediente | `representador/construir.py` | Funciona; descripción de piezas a mano |
| Simulador | Calcula cómo se vería el modelo en cada foto | — | **No existe**; hay un borrador externo revisado |
| Pantalla | Ver, comparar, medir, subir fotos, preguntas; planos del tablero, lo que se contradice, lo que las fotos dicen entre piezas; lo que toca ahora, los encargos que esperan respuesta y la última vuelta con lo que la lanzó | `pantalla/` | Funciona; publicada con el formato nuevo para un edificio de los tres; **el modelo 3D que enseña aún es el anterior**; los encargos todavía no se contestan desde ella |
| Proyectos | Lista, crear, guardar fuentes y versiones | — | **No existe** |

---

## 9. El buscaminas tridimensional

### 9.1 Por qué en tres dimensiones

Cada fuente es una proyección: enseña dos ejes del edificio y esconde el tercero. Una planta dice dónde está algo y no su altura; un
alzado dice ancho y alto y no el fondo. La pregunta útil no es cuántas fuentes ven una pieza, sino **qué eje de esa pieza no ha visto
nadie**.

### 9.2 Capa 1 — piezas × ejes

- Cada pieza tiene sus variables, cada una en un eje. **Toda pieza se sitúa igual, sea cual sea su forma:** en cada eje, dónde
  empieza, cuánto mide y dónde está su centro (a lo ancho y en fondo) o dónde acaba (en alto), atados por definición. A eso se suman
  las propias de su forma (radio, giro); las que por definición fijan una medida general lo hacen solas (el ancho de un cuerpo redondo
  es dos veces su radio).
- Cada variable es un rango con sus fuentes. Estados: niebla, acotada, cerrada.
- Cada fuente estrecha solo las variables de los ejes que ve.
- **Reglas que propagan en cascada**, como cuando en el buscaminas se destapa un cero:

| Regla | Ejemplo |
|---|---|
| Identidad | cota superior = cota de base + alto |
| Apilamiento | una pieza apoya sobre otra: su base es la coronación de la de abajo |
| Cadena | varios tramos seguidos suman el total acotado |
| Igualdad y simetría | dos piezas comparten medidas: lo medido en una vale para la otra |
| Centro o eje común | varias piezas comparten una posición |
| Proporción | una altura es tantas veces otra, leída en una foto |
| Orden (límite por un lado) | una pieza está detrás de otra, llega más alto, sobresale: no da un número, da un tope. Lo acotado por un solo lado sigue en niebla, pero se dice y orienta la búsqueda |
| Oficio | alturas de planta, escalones, petos, como rangos de partida declarados |

- **Mina:** dos rangos fiables que no se tocan. Se marca; no se corrige (R9). Si la mayoría tiene dos apoyos independientes, la que
  discrepa es una «lectura discordante», no una mina. Un supuesto que choca con medidas se descarta y se dice.
- **Mecanismo:** lo que hace que dos medidas compartan error (el mismo plano, la misma vista de satélite, la misma foto con las mismas
  referencias). Dos medidas del mismo mecanismo cuentan como una. Para cerrar hacen falta dos mecanismos, y al menos uno de lo construido.
- **De lo grande a lo pequeño (niveles):** como se dibuja un edificio. Cada pieza tiene un nivel —volumen fundamental, volúmenes
  secundarios, huecos y salientes, ventanas, carpinterías— y un marco: la pieza dentro de la cual o respecto a la cual se sitúa. Un
  nivel no se busca hasta que su marco está atado (lo que está en una cara espera a esa cara). Lo que está en una cara cabe dentro de
  ella: es un límite, no una medida, y no cuenta como fuente. Cada nivel pide su precisión (metros en el volumen, 5 cm en una ventana,
  2 cm en una carpintería) y su encuadre de foto (el edificio entero, la fachada, el detalle), y eso es lo que se le pide al buscador.
- **Medida apoyada en otra:** la que se saca con ayuda de otra (una altura por sombra a partir de la altura de otra pieza, un ancho
  abatido sobre una cara de medidas conocidas) declara en qué se apoya, y junto a eso no cuenta como fuente independiente.
- **Lo débil no corrige a lo fuerte:** un supuesto nunca estrecha un dato medido; lo que sale de medidas sustituye al supuesto, no se
  cruza con él; una relación sin comprobar no toca un dato ya cerrado.
- **Origen:** la posición de una pieza de referencia es un convenio, no una incógnita.
- **Épocas:** el proyecto declara su época y cada medida la suya. Una medida de otra época se adopta si no había nada (y no cierra),
  apoya si coincide, o se anota como cambio si no coincide. Nunca es una mina.
- **Estado de cada relación:** segura (una definición), comprobada (las medidas de sus dos lados la cumplen: ya puede cerrar datos),
  compatible (cabe, pero con margen ancho), sin comprobar, o desmentida (deja de propagar).
- **Lo que queda libre:** cuántas variables siguen sin atar, y en qué eje.
- **Relaciones vistas en las fotos:** lo que dos fuentes independientes ven entre dos piezas (son simétricas, son iguales, tienen el
  mismo centro, una apoya sobre otra, está encima, detrás o delante, llega más alto, sobresale) entra como relación, con cuántas
  fuentes lo dicen. Una relación vista no es una medida: pasa lo medido de una pieza a la otra sin darlo por cerrado.
- **Las relaciones se prueban, no se declaran.** Se comprueban cuando sus variables se conocen por medidas, directas o a través de
  definiciones. Si las medidas no la cumplen, la relación «no cuadra»: deja de propagar, no se culpa a las medidas, y se pide decidir
  (comprobar las medidas o la lectura de las fotos). Proponerlas solo (atar dos piezas y ver si las fuentes se explican igual con
  menos números) está pendiente. Lo que no se sabe pasar a números («son paralelas», un solo testigo) se lista y no se inventa.

### 9.3 Capa 2 — el espacio en celdas

- El volumen que ocupa el edificio se divide en celdas. Cada una: llena, vacía o niebla, con las fuentes que lo dicen.
- Un plano fija planos exactos; una vista desde arriba abre columnas; un alzado abre filas en profundidad; una foto vacía lo que hay
  entre la cámara y la silueta.
- No obliga a elegir de antemano la forma de cada pieza.
- Necesita las cámaras situadas y más cálculo. Va después de la capa 1.
- Lo que hoy cumple ese papel es el **motor de forma** (`legado/proceso_antiguo/forma.py`): no divide en celdas, sino que levanta la superficie de un vídeo,
  y su enlace con el tablero (`legado/proceso_antiguo/levantar_forma.py`) le pone escala y la contrasta. El tallado por celdas (`legado/proceso_antiguo/tallar.py`) queda
  como camino secundario.

### 9.4 Lo que sale del tablero

- **Planos:** la planta es un corte horizontal, la sección uno vertical, el alzado una proyección. Lo cerrado, en línea continua; lo
  demás, en discontinua (R8).
- **Volumen:** las piezas con sus valores centrales; en la capa 2, las celdas llenas reconocidas como formas.
- **Siguiente jugada:** la variable o la zona con más niebla y el eje que le falta dan el lado y la altura desde los que hay que
  verla. Eso se le pide al agente o al usuario, dibujado.

---

## 10. Datos

**Cómo se ejecuta un proyecto:** `python -m proceso.proyecto casos/<proyecto> [carpeta de imágenes] [carpeta de salida]`. Un solo comando:
lleva las fuentes al tablero, lee lo que depende de él, repite hasta que nada cambie y escribe planos, peticiones y encargos.

Cada proyecto es una carpeta. El contrato que comparten todos los lectores ya existe:

> medida = pieza · variable · eje · rango · fuente · método · mecanismo · época · lector (· en qué otra medida se apoya, si se apoya en alguna)

| Entidad | Contenido | Dónde |
|---|---|---|
| Proyecto | Edificio, época | Una carpeta por caso; sin gestión desde la pantalla |
| Pieza | Nombre, forma, variables propias | `tablero.json` (de `tablero_base.json` o del modelo anterior) |
| Variable | Pieza, nombre, eje, rango, estado, mecanismos, de qué se dedujo | `tablero_estado.json` |
| Medida | El contrato de arriba | `tablero.json` |
| Regla | Tipo, variables, si está comprobada | `tablero.json`; su estado, en `tablero_estado.json` |
| Mina, lectura discordante, supuesto descartado, cambio entre épocas | Qué fuentes, qué valores | `tablero_estado.json` |
| Plano | Tramos con su trazo y de qué dependen; lo que no se puede dibujar | `planos_tablero.json` |
| Petición | Leer o buscar, pieza, eje, cómo | `jugadas.json` |
| Lecturas de cada lector | Plano leído, vistas desde arriba (con sombras y desplomes señalados), abatimientos, textos | `plano_*.json`, `vistas_arriba*.json`, `abatimientos*.json`, `textos.json` |
| Fuente | Tipo, papel, autor, licencia, dirección | `fuentes.json` y `evidencias.json` (dos listas sin unificar) |
| Hecho | Tipo, piezas, fuentes | `fuentes.json` y `seleccion.json`; las relaciones entre piezas pasan al tablero como reglas |
| Volumen | Malla | STL fuera del repositorio, sin versiones |

Pendiente: unificar las dos listas de fuentes y guardar versiones.

---

## 11. Requisitos funcionales

Estado: **H** hecho · **P** parcial · **N** no existe.

| Id | Requisito | Estado |
|---|---|---|
| **Proyectos** | | |
| F01 | Crear un proyecto con el nombre del edificio y la época | N |
| F02 | Guardar por proyecto fuentes, tablero, planos y volúmenes con versión | N |
| F03 | Lista de proyectos en la pantalla | N |
| **Buscar** | | |
| F10 | Localizar el edificio y reunir candidatas de varias fuentes | H |
| F11 | Filtrar, quitar duplicados y decidir si es el edificio | P (falla a menudo) |
| F12 | Entregar 30–50 fuentes repartidas por lados y alturas | P (no ejecutado de punta a punta) |
| F13 | Encontrar documentos con medidas publicadas | H |
| F14 | Buscar lo que el tablero pide, con lado, altura y época | P (las peticiones se generan y el buscador las acepta; no se ha lanzado) |
| F15 | Admitir fuentes subidas por el usuario | H |
| F16 | Proponer a quién pedir material de archivo, sin enviar nada | P |
| **Leer** | | |
| F20 | Clasificar cada fuente por papel, por construido o proyecto y por época | P (manual) |
| F21 | Leer un plano acotado y comprobar sus números | P (falta situar las piezas en el dibujo) |
| F22 | Leer una vista desde arriba | P |
| F29 | Sacar alturas de sombras y desplomes en una vista desde arriba | P (puntos a mano; sin lectura real) |
| F23 | Leer una foto: medidas y hechos | N (manual) |
| F2A | Encontrar el mismo punto en varias fotos a partir de unos pocos señalados, y comprobarlo en una tercera | P (fotos inventadas) |
| F24 | Sacar la escala de objetos reconocibles | P |
| F25 | Comparar vistas entre sí y separar planta de altura | P |
| F26 | Situar la cámara de una foto | P |
| F27 | Abatir una cara conocida y medir sobre ella, también curvas planas | P (puntos a mano; una prueba real) |
| F28 | Pasar de una cara a la contigua y detectar una foto recortada | P (cámara inventada y dos fotos reales; las caras se señalan a grandes rasgos y el sistema las afina) |
| **Tablero** | | |
| F30 | Dividir el edificio en piezas con variables por eje | P (las piezas se declaran) |
| F31 | Guardar cada medida como rango con fuente, método, mecanismo y época | H |
| F32 | Cerrar con dos mecanismos independientes, uno al menos de lo construido | H |
| F33 | Propagar con reglas en cascada | H |
| F34 | Detectar y enseñar minas, lecturas discordantes y supuestos descartados | H |
| F35 | Probar relaciones en vez de declararlas | P (se comprueban con medidas y definiciones; no se proponen solas) |
| F46 | Llevar al tablero las relaciones entre piezas vistas en las fotos | H |
| F47 | Que lo débil no corrija a lo fuerte, y que una medida apoyada en otra no cuente dos veces | H |
| F49 | Situar una pieza respecto a otra con una sola foto, con margen y comprobación | P (edificio inventado; referencia en forma de caja) |
| F4A | Encargos del algoritmo al agente, respuesta aceptada o rechazada con motivo, y error de quien señala estimado de sus respuestas | P (solo para situar piezas) |
| F48 | Trabajar de lo grande a lo pequeño: niveles, marco de cada pieza, peticiones y precisión por nivel | P (los niveles se declaran con las piezas; solo el tercer edificio los tiene) |
| F36 | Decir qué queda libre y en qué eje | H |
| F37 | Proponer la siguiente jugada con lado y altura | P (sin ejecutar) |
| F38 | Tablero en celdas (capa 2) | N |
| F39 | Memoria, caducidad y diario | P (anterior al tablero) |
| F45 | Separar épocas: adoptar, apoyar o anotar un cambio | H |
| **Planos y volumen** | | |
| F40 | Planta, sección y alzado desde el tablero, con el trazo según el estado | P (tres formas; sin giros; sección sin corte elegido) |
| F41 | Volumen desde el tablero | P (mismas tres formas) |
| F42 | Simular el modelo en cada foto y medir cuánto encaja | N |
| F43 | Comprobar el modelo contra cada medida | H |
| F44 | Descargar STL y planos | P (STL; planos como imagen) |
| **Pantalla** | | |
| F50 | Ver modelo y fotos, y medir | H |
| F51 | Señalar lo que no cuadra | P |
| F52 | Enseñar lo que falta y preguntar, dibujado y sin códigos | P |
| F53 | Enseñar el tablero, los planos y las peticiones | P (planos, contradicciones, relaciones y peticiones, sí; el modelo 3D aún no sale del tablero; un edificio publicado) |

Resumen: **13 hechos, 27 parciales, 6 sin empezar**, de 46. En la versión 1.1 eran 11, 21 y 7, de 39; en la 1.0, 5, 17 y 14, de 36.

---

## 12. Requisitos de calidad

| Id | Requisito | Cómo se comprueba | Hoy |
|---|---|---|---|
| C1 | Generalidad: nada depende de un edificio | Prueba automática contra nombres de edificios en el código; prueba a ciegas con edificios reservados | La primera pasa; la segunda no se ha hecho |
| C2 | Trazabilidad: toda medida tiene fuente | El comprobador rechaza números sin fuente | Hecho |
| C3 | Honestidad: lo dudoso se ve como dudoso | Revisión de planos y pantalla | Corregido el 05/12: la planta sin comprobar que se publicó el 04/12 ya no se enseña; la pantalla enseña los planos del tablero con su trazo. Queda: el modelo 3D de la pantalla es el anterior, y lo dice |
| C4 | Funciona sin tarjeta gráfica y sin entrenar modelos | Entorno actual | Hecho, con dos salvedades: el filtro del buscador usa un modelo ya entrenado, y hay un modelo de fachadas entrenado aparte, hoy parado |
| C5 | Licencias y privacidad | Fotos fuera del repositorio; sin claves en archivos | Hecho |
| C6 | Repetible | Cada pieza tiene su prueba con un edificio inventado | 208 pruebas |
| C7 | Coste conocido | Medir el gasto por edificio | Dos medidas: señalar las dos caras de un volumen en una foto, unos 70.000 tokens y 20 s; clasificar 16 fotos, unos 98.000 tokens y 49 s (unos 6.000 por foto). Falta un edificio entero |

---

## 13. Cómo se da por bueno

1. **Cada pieza del sistema** se prueba primero con un edificio inventado, del que se conoce la respuesta.
2. **Tres edificios de desarrollo**, que se pueden mirar: un hotel con torre cilíndrica, un conjunto de láminas de hormigón, y un
   conjunto de torre, bloque y sala en forma de disco. Una pieza es general si pasa por los tres sin tocar el código entre uno y otro.
3. **Tres edificios reservados**, que no se miran hasta el final (`casos/PRUEBA.md`). Con el código congelado, el proceso los
   resuelve una sola vez y se informa de todo.

**Los tres edificios de desarrollo en el tablero (05/12/2026, noche)**

| | Hotel | Láminas | Torre, bloque y sala |
|---|---|---|---|
| Piezas | 8 | 4 | 5 (se añaden la entrada y la banda entre plantas, de la fachada) |
| Medidas | 63 | 32 | 36 |
| Variables cerradas | 10 (eran 19 antes de la primera auditoría: nueve no estaban confirmadas de verdad) | 3 | 2 |
| Acotadas | 23 | 21 | 36 |
| Supuestas | 46 | 20 | 0 |
| En niebla | 0 | 0 | 14 (entre ellas, el fondo de la entrada y de la banda: están en la fachada y no se piden) |
| Minas | 0 | 0 | 1: la base de la banda entre plantas, según el alzado del proyecto y según la foto abatida |
| Cambios entre épocas | — | — | 3 |
| Lecturas discordantes | 1 | 0 | 0 |
| Relaciones vistas en las fotos | — (sin lista de fuentes) | 1, sin comprobar | 3: una comprobada, una que no cuadra, una sin comprobar |
| Planta / alzado / sección (piezas dibujadas) | 8 / 8 / 8 | 4 / 4 / 4 | 2 / 3 / 2 |
| Líneas continuas | 10 | 0 | 0 |
| Peticiones (05/12, noche) | 36 leer | 17 leer | 14 leer, 1 buscar, 2 decidir |
| Encargos al agente (05/12, noche) | 8: clasificar y 7 contornos | 5: clasificar, un contorno y 3 medidas desde arriba | 5: dos lecturas del alzado, dos medidas desde arriba y una caja en esquina |

Las cuentas de variables han subido respecto a la versión 1.1 porque cada pieza tiene ahora también su centro en cada eje; y han
desaparecido 22 «en niebla» del hotel y de las láminas que no lo eran (el ancho de un cilindro de radio conocido).

Cómo leerlo:
- **Hotel:** lo cerrado son cotas y radios confirmados por fotos distintas. Lo supuesto son las posiciones y los tamaños que el modelo
  anterior usaba sin fuente trazable: el tablero los enseña como lo que son. No tiene lista de imágenes en el formato nuevo, y por eso
  todas sus peticiones son «buscar».
- **Láminas:** casi todo es supuesto. Sus salas se dibujan como su caja, porque su forma no está en el registro. Nueve fuentes
  independientes ven que las dos salas son simétricas: el alto y el ancho medidos en una pasan a la otra, sin cerrar, hasta que haya
  medidas de las dos.
- **Torre, bloque y sala:** casi todo viene de un alzado de proyecto y de una vista de satélite de hoy; nada puede cerrarse aún. El
  fondo de la torre ya está medido en una foto real (16,9 m, de 15,4 a 18,5); falta dónde está la torre en fondo (solo se sabe que
  empieza detrás del bloque), y por eso aún no se dibuja en planta. Las fotos dicen que la sala «apoya sobre» el bloque y el alzado
  dice que su base está 3 m por debajo de la cubierta del bloque: no cuadra, y el tablero pide decidir. Que la sala sobresale del
  bloque por delante y por detrás sí lo confirman las medidas.

Ningún edificio está resuelto. El método da resultados distintos con datos distintos y no rellena lo que no sabe: eso es lo que se
ha comprobado.

---

## 14. Geometría descriptiva dentro del sistema

El tablero es un sistema diédrico: la planta es el plano horizontal de proyección, el alzado el vertical y la sección el de perfil.
Las operaciones clásicas para obtener verdaderas magnitudes tienen su sitio en el método:

| Operación | Qué es en el sistema | Estado |
|---|---|---|
| **Abatir un plano** para verlo en verdadera magnitud | Una cara de una pieza de la que se conocen puntos se lleva a vista de frente y se mide sobre ella. En una foto (proyección cónica) bastan cuatro puntos conocidos del plano, sin saber nada de la cámara | Hecho: `proceso/abatir.py`. Con una cámara inventada recupera las medidas; con 1 píxel de error al señalar, ±0,3 m junto a la referencia y ±1 m a 40 m de ella |
| **Abatir una curva plana** punto a punto y unirla | Un arco de fachada, un anillo del suelo o el borde de una lámina se abaten como cualquier figura de su plano; en verdadera magnitud se reconoce qué curva es (recta, circunferencia, parábola, elipse: gana la más simple) y se miden su radio, su luz y su flecha. Es la vía de entrada de los edificios curvos: por sus curvas planas | Hecho: `proceso/abatir.py`. Un arco de 5 m de radio visto en escorzo vuelve a ser circunferencia; un círculo del suelo, visto como elipse, también |
| **La charnela no se mueve** | La arista que comparten dos caras pertenece a las dos. Si la cara contigua es un rectángulo, el ángulo recto fija su proporción en la foto, y con el largo conocido de la arista sale el otro lado (por ejemplo, el fondo a partir de la fachada) | Primera versión hecha (`lado_por_charnela`): con la cámara inventada, 14,0 m de fondo con ±0,3 m a 1 píxel de error. **Dos riesgos sin resolver:** supone que la cara es rectangular (no lo comprueba) y que la foto no está recortada (un recorte descentrado dio 17,4 m en vez de 14 sin avisar) |
| **Afinidad** entre la proyección y la figura abatida | En planos y vistas desde arriba (proyección cilíndrica), para un plano inclinado basta la charnela y la cota de un punto: menos puntos conocidos que en una foto | Pendiente |
| **Comprobar que el punto pertenece al plano** antes de abatirlo | Lo que sobresale o se retira del plano da una medida falsa. Con dos fotos se comprueba solo: los puntos de un plano cumplen entre las dos fotos una relación fija, y el que no la cumple está fuera del plano o mal casado | Hecho con fotos inventadas (`legado/proceso_antiguo/entre_fotos.py`): un punto 10 m detrás de la fachada se aparta decenas de píxeles. Con una sola foto se sigue confiando en quien señala |
| **Cambio de plano** | Un alzado auxiliar paralelo a una pieza girada respecto a los ejes del edificio | Pendiente: hoy las piezas giradas no se dibujan giradas |
| **Giro** | Lo mismo, girando la pieza en vez del plano | Pendiente |
| **Desabatir**: de la verdadera magnitud a las proyecciones | Proponer una forma en su plano (un círculo, un polígono regular) y calcular cómo se vería en cada foto y en cada plano, para compararla con lo que se ve. Es el paso «simular» | Pendiente (paso 6) |

**Primera prueba con una foto real (04/12/2026).** Foto aérea de época del tercer edificio de desarrollo, 1550 px de ancho, puntos
señalados a mano con ±3 píxeles. Se abatió la fachada principal del bloque bajo con las medidas del alzado (165,9 m de largo, 11,50 m
de alto; el encuentro con el suelo, con ±1,5 m porque la calle tiene pendiente) y se midió sobre ella:

| Qué | Por abatimiento en la foto | El alzado dice | |
|---|---|---|---|
| Posición de la puerta de entrada | 41,3 m (33 a 49) | puertas entre 34,3 y 45,4 m | cuadra |
| Suelo delante de la entrada | 0,2 m (−1,7 a 1,7) | 0,000 | cuadra |
| Borde de arriba de la banda entre plantas | 6,2 m (5,0 a 7,3) | 7,5 a 8,1 m | no cuadra |
| Borde de abajo de la banda entre plantas | 4,2 m (2,9 a 5,4) | 6,1 a 6,7 m | no cuadra |

Lo que enseña: el método corre sobre una foto real y da márgenes; los márgenes son anchos (±8 m a lo ancho) porque la foto es pequeña
y el edificio muy largo; la torre y el disco no están en el plano de la fachada y no se pueden medir así; y la banda entre plantas no
coincide entre el alzado (que es una propuesta) y la foto de lo construido: es justo la diferencia entre proyecto y construido de la
regla R7, o un error mío al señalar, y hace falta una foto mejor para decidirlo. El fondo del bloque no se pudo sacar de esta foto: el
borde trasero de la cubierta no se lee con seguridad a esa resolución.

**La sombra y el desplome (05/12/2026).** En una vista tomada desde muy lejos, el sol y el sensor están en el infinito: es una
proyección cilíndrica oblicua, y la sombra es otra. El vector de lo alto de un punto a su sombra, y el del pie de una arista a lo
alto, son paralelos en toda la imagen y proporcionales a la altura. Con una pieza de altura conocida salen las demás, sin escala,
fecha ni hora (`legado/proceso_antiguo/sombras.py`). Se comprueba que los vectores sean paralelos y que dos referencias den la misma constante.
Probado con un edificio y un satélite inventados; con las dos vistas reales del tercer edificio no se ha podido leer nada con
seguridad (vistas muy inclinadas y el pie de la torre tapado), y no se ha puesto ningún número.

**Primera medida real de un volumen (05/12/2026).** La torre del tercer edificio, en una foto actual tomada desde la esquina (1024 px).
Se señalaron a grandes rasgos sus dos caras; el sistema las afinó contra los bordes (se movieron de 0 a 3 px), sacó las fugas de 316 y
205 líneas de forjado, reconoció que es una perspectiva de dos puntos de fuga (verticales corregidas, como casi toda la fotografía
de arquitectura: el primer intento, que suponía una cámara normal, dio 12 m de alto) y, con el ancho de la fachada tomado del alzado
(40,2 m), midió:

| Qué | En la foto | Con qué se compara | |
|---|---|---|---|
| Alto de la torre sobre el bloque | 56,5 m (53,5 a 60,1) | 54,8 m en el alzado | cuadra |
| Altura de planta (ritmo de la fachada puesta de frente) | 4,2 m | 66,3 m ÷ 16 plantas del texto = 4,15 m | cuadra |
| Plantas visibles sobre el bloque | 13,4 | — | |
| **Fondo de la torre** | **16,9 m (15,4 a 18,5)** | no se sabía | dato nuevo |

La segunda foto, la de época, tiene el pie de la torre tapado y la fachada ancha casi de canto. Su proporción fondo/alto es estable,
pero su escala tenía que entrar por el ritmo de la fachada, y leído de otra foto ese ritmo admitía dos lecturas (15,7 u 11,8 m).
**El fallo era de selección:** el proyecto tenía un alzado acotado que dibuja el despiece de esa fachada, y no se había elegido
porque estaba en otra lista y figuraba como «ya leído». Tomando de él la referencia (el despiece más menudo, que no tiene la duda de
la planta y su mitad), la foto de época da **15,0 m (11,3 a 18,6)**, que solapa con la actual. El alzado además confirma la fachada
puesta de frente: diez vanos, paño ciego a un lado y banda ciega arriba, igual que sale de la foto.

Lo que enseñó: (1) hay que usar todas las líneas de la cara, no ocho esquinas: con las esquinas solas el margen del fondo era de 4,5 a
77 m; (2) una fachada tiene ritmos dentro de ritmos (el despiece del vidrio dentro de la planta) y elegir mal el periodo cambia la
escala por 1,5; (3) una lectura que cambia al calcularla de otra forma igual de válida no es una medida, y eso se puede comprobar solo; (4) antes de
medir en una foto hay que preguntar qué fuente da ese dato antes y mejor: un dibujo acotado manda.

**Situar una pieza respecto a otra (05/12/2026).** Intersección de recta y plano. De una pieza de medidas y posición conocidas, vista
en esquina, sale dónde estaba la cámara; cualquier punto de la foto es entonces una recta en el espacio, y si de ese punto se sabe
la altura (el pie de otra pieza en el suelo o sobre una cubierta de cota conocida), la recta corta ese plano en un solo sitio. Basta
una foto, y el punto no tiene que estar en ningún plano de la referencia. Con el edificio inventado: exacto con marcas exactas; con
error al señalar, desde una vista alta el fondo sale con pocos metros de margen y la verdad cae dentro 23 veces de 25 o más; **a ras
de calle el margen es más de cuatro veces mayor** (la recta casi no corta el suelo), y por eso el algoritmo pide primero la vista
alta. Si las dos caras señaladas no encajan con las medidas de la referencia, no mide nada y lo dice.

**Qué fuente para qué dato.** Se calcula en un solo sitio (`legado/proceso_antiguo/seleccion.py`). Un alzado de frente da el ancho y el alto y nada
del fondo; una planta o una vista cenital, ancho y fondo; una foto en esquina o aérea, los tres, cada uno peor. Cada encargo dice lo
que ya está situado y por qué fuente, lo que falta, la fuente que mejor lo da y por qué no sirven las otras. En el tercer edificio:
«la torre ya está situada a lo ancho y en alto por el alzado; falta el fondo; el alzado no sirve para eso porque mira justo en esa
dirección; la que mejor lo da es la vista aérea de época».

**El reparto entre el agente y el algoritmo.** El algoritmo decide qué hace falta (del tablero) y en qué foto (de la lista de
fuentes), y lo pide como encargo concreto: «en esta foto, señala a grandes rasgos las dos caras de A y el pie de una esquina de B».
El agente —una persona en la pantalla o un modelo que mira la foto— solo señala. El algoritmo afina contra los bordes, mide,
comprueba y contesta a cada encargo: aceptado, o rechazado y por qué. De cada respuesta estima cuánto se equivoca quien señala (lo
que hubo que mover sus marcas) y con ese error calcula el margen de lo que no se puede afinar.

**El mismo punto en varias fotos (idea de Pablo, 05/12/2026).** Un punto señalado en una foto no es de fiar; lo es cuando se
reconoce en dos y lo confirma una tercera. Y se encuentran de uno en uno: con dos puntos comunes entre dos fotos se sabe giro, tamaño
y desplazamiento; con tres, además, cuánto se aplasta; con cuatro del mismo plano, la relación exacta para todo ese plano, que es lo
que hace falta para abatir. Cada punto nuevo se busca solo dentro del círculo donde los anteriores dicen que tiene que estar.
Resultados con una fachada inventada de 40 × 12 m y tres cámaras inventadas (fotos de 900 px):

| Qué | Resultado |
|---|---|
| Radio del círculo donde buscar, según los puntos comunes | 43 px con dos; 23 con tres; 3 px con seis o más (con cuatro justos sube: aún no hay con qué comprobar la relación exacta) |
| Fachada variada, 2 puntos señalados | 132 puntos más, ninguno falso |
| Fachada de ventanas idénticas, 2 puntos señalados | 3 más, ninguno falso: se calla (el círculo abarca varias ventanas iguales) |
| Fachada de ventanas idénticas, 4 puntos señalados | 132 más, ninguno falso |
| Fotos que difieren hasta unos 40°, 2 puntos señalados | unos 130 más, ninguno falso |
| Fotos que difieren 50–60°, 2 puntos señalados | casi nada |
| Fotos que difieren 50–60°, 4 puntos señalados | unos 130 más, ninguno falso |
| Punto 10 m detrás de la fachada | se delata: se aparta decenas de píxeles de donde lo pone la relación del plano |
| Ese punto, en metros, con la fachada conocida en dos fotos y 1 px de error al señalar | fondo con ±1 m si las dos fotos están bien separadas y en escorzo; ±4 m si una ve la fachada casi de frente |

**Con qué puntos se empieza y cómo se sigue.** La tabla de arriba elige los puntos donde la foto tiene contraste: no sabe qué son.
El orden bueno sale de los niveles del tablero (`orden_de_puntos`): primero, las cuatro esquinas de cada cara del volumen
fundamental —pocas, visibles en casi todas las fotos, y las que fijan los planos—, que hay que señalar; con una cara atada, lo que
está en ella se busca solo, dentro de su contorno y con su relación exacta; y así hacia abajo. Con la cara ya de frente, las ventanas
iguales dejan de ser una confusión y son un dato: en la fachada inventada de ventanas idénticas, vista en escorzo, sale «una cada
4,0 m, diez a lo ancho»; en la fachada sin repetición no sale nada.

Conclusión: bastan dos puntos en los casos fáciles y cuatro del mismo plano en los difíciles; a partir de ahí el sistema encuentra
los demás y no da ninguno falso, porque prefiere callar. **Límites:** son fotos inventadas (misma luz, sin árboles ni coches delante,
fachada plana); con fotos reales de autores y fechas distintas no está probado. La búsqueda automática es para puntos de un plano;
lo que está fuera se detecta y se mide, pero hay que casarlo a mano.

Una superficie de doble curvatura no se abate entera: se describe por sus curvas planas (bordes, arcos, secciones), y cada una sí.

Las caras conocidas salen del tablero y lo medido vuelve a él con su margen y su mecanismo («abatimiento sobre esta foto con estas
referencias»): el tablero sabe que esa medida hereda el error de las esquinas de referencia.

---

## 15. El método, pieza a pieza

| Pieza del método | Regla general | Probado con | Límite conocido |
|---|---|---|---|
| Contrato de la medida | Toda medida lleva pieza, variable, eje, rango, fuente, método, mecanismo, época y lector | Edificio inventado; tres de desarrollo | No todos los lectores antiguos escriben así |
| Cierre | Dos mecanismos independientes, uno al menos de lo construido, y rango dentro de tolerancia | Inventado; hotel | — |
| Cascada | Identidad, apoyo, cadena, igualdad, centro común, proporción, y límites por un solo lado | Inventado; tercer edificio (el alto de una pieza sale de dos niveles; la torre «no empieza antes de 10 m») | La simetría solo como igualdad de medidas, sin eje |
| Posición | Toda pieza: dónde empieza, cuánto mide y dónde está su centro, en cada eje | Inventado; tres de desarrollo (los planos no cambian) | Sin giros |
| Fuerza de lo que se sabe | Cerrado > medido > por relación sin comprobar > supuesto; lo débil no corrige a lo fuerte | Inventado; segundo edificio (un supuesto estrechaba una medida) | — |
| Medida apoyada en otra | Declara en qué se apoya y no cuenta dos veces | Inventado | — |
| Minas | Dos rangos fiables que no se tocan; nombra las medidas originales | Inventado | — |
| Supuestos | Lo que no tiene fuente entra como supuesto; si choca, se descarta y se dice | Inventado; tercer edificio (descartó «2 plantas de altura normal») | — |
| Origen | La posición de la pieza de referencia es un convenio | Inventado; hotel; tercer edificio | — |
| Relaciones | Segura, comprobada, compatible, sin comprobar o «no cuadra»; las vistas en las fotos entran con su respaldo | Inventado; segundo edificio (simetría de 9 fuentes) y tercero (una comprobada, una que no cuadra) | Los hechos los escribe quien lee las fotos; «paralelas» no se usa |
| Épocas | Adoptar, apoyar o anotar un cambio; nunca una mina | Inventado; tercer edificio (3 cambios) | La época de cada fuente se declara a mano |
| Planos | Cada línea lleva el trazo de la coordenada que la sitúa; lo que falta no se dibuja y se dice | Inventado; tres de desarrollo | Tres formas; sin giros; sección sin corte elegido |
| Peticiones y selección de fuente | Leer una fuente que ya hay (y cómo) o buscar (lado, altura, época, palabras). Para cada dato: acotado antes que foto, época del proyecto antes que otra, solo los ejes que la fuente enseña, leída solo para lo que ya dio | Inventado; tres de desarrollo (en el tercero, de 3 «buscar» a 0: todo lo que falta está en fuentes que ya se tienen) | El buscador no se ha lanzado; qué enseña cada fuente lo declara quien la clasifica |
| Lector de planos | No se fía de lo que lee: escala, cadenas y niveles se comprueban entre sí | Plano inventado; un alzado real (8 cotas, cadena que suma, un nivel mal leído señalado) | Dos convenciones de marca; situar las piezas en el dibujo es manual |
| Vistas desde arriba | Escala de la proyección del mapa; círculo con pista y aviso de fiabilidad; la huella del mapa no es fuente aparte si coincide con una vista | Imágenes inventadas; tercer edificio (una lectura buena, una mala descartada por su ajuste) | Rectángulos y alturas no se miden solos |
| Alturas por sombra y desplome | Vectores paralelos y proporcionales a la altura; una referencia basta; dos se comprueban entre sí | Edificio y satélite inventados, con ruido al señalar | Ninguna lectura real; puntos a mano; suelo horizontal |
| El mismo punto en varias fotos | Cada punto común estrecha dónde buscar el siguiente; la tercera foto confirma; lo que se parece a más de un sitio se rechaza | Fachada y tres cámaras inventadas (tabla del apartado 14) | Sin fotos reales; solo puntos de un plano; lo hallado aún no vuelve al tablero como medida |
| De lo grande a lo pequeño | Niveles y marco de cada pieza; no se busca un nivel sin su marco atado; el orden de los puntos sale de ahí; el ritmo de una cara | Edificio inventado con los cinco niveles; tercer edificio (un volumen fundamental y dos secundarios) | Los niveles se declaran a mano con las piezas; el ritmo, solo con fachada inventada |
| Volumen visto en esquina | Bordes afinados, fugas por todas las líneas, dos o tres puntos de fuga, escala por el ancho conocido o por el módulo de planta, aviso de lectura no fiable | Caja y cámaras inventadas; dos fotos reales del tercer edificio | Las dos caras se señalan a mano; el ritmo de plantas puede ser ambiguo; no da todavía dónde está la pieza, solo cuánto mide |
| Situar por recta y plano | Cámara desde una referencia conocida; punto de altura conocida; encaje comprobado; margen por repetición | Edificio y cámaras inventados (a nivel, mirando arriba y desde lo alto) | Sin lectura real; la referencia tiene que ser una caja; en edificios curvos hará falta partir de una figura conocida en el suelo |
| Encargos y colaboración | El algoritmo pide, el agente señala, el algoritmo comprueba y aprende el error de quien señala | Inventado; en el tercer edificio genera un encargo; en los otros dos, ninguno (uno no tiene lista de fuentes y el otro no tiene ninguna pieza en forma de caja) | Solo cubre situar piezas; no hay todavía un agente automático que responda |
| Geometría descriptiva | Apartado 14 | Cámara inventada; una fachada real | Puntos señalados a mano |
| Mismo plano | Solo se mide por abatimiento lo que está en el plano de la cara; si no se sabe, es un supuesto | Inventado; tercer edificio | — |
| Foto recortada | Tres direcciones de una caja dan el eje de la cámara; se detecta y se corrige | Cámara inventada | Sin probar con fotos reales |

**Tres cosas que los casos reales enseñaron al método**
1. Una vista de satélite no es una planta para un edificio alto o curvo, y la vista de hoy puede no ser el edificio de la época.
2. Un plano de proyecto y lo construido no coinciden siempre: en el tercer edificio, el diámetro de la sala (37,44 m en el alzado; de
   33 a 36 m en el satélite) y la altura de la banda entre plantas.
3. Un lector automático se equivoca; lo que importa es que su propio ajuste lo delate (nivel mal leído, círculo enganchado a una sombra).
4. Lo que se ve a ojo en una foto («apoya sobre») puede no ser lo que dicen las medidas (está encajado 3 m): por eso una relación
   vista se comprueba y no se da por buena. Y al comprobarla salió un dato mal declarado (un centro dado como borde): las relaciones
   también sirven para encontrar errores propios.

---

## 16. Orden de trabajo

La decisión del 04/12 fue empezar por el tablero de piezas × ejes, y por su contrato de datos, porque de él dependen los demás pasos y
no depende de situar cámaras. Estado de cada paso:

| Paso | Entrega | Estado |
|---|---|---|
| 1 | Contrato de datos y tablero capa 1 | **Hecho** |
| 2 | Los lectores escriben en el tablero | **Hecho** para planos, vistas desde arriba, textos, expediente anterior, relaciones vistas en las fotos y alturas por sombra. Falta: medir en fotos sin señalar a mano, lector anterior de vistas desde arriba |
| 3 | Planos y volumen desde el tablero | **Hecho** con tres formas |
| 4 | Siguiente jugada, conectada al buscador | **A medias**: peticiones generadas y buscador preparado; sin lanzar; lo leído no vuelve solo |
| 5 | Proyectos y tablero en la pantalla | **A medias**: la pantalla enseña los planos del tablero, lo que no cuadra y lo que falta (publicada para un edificio). Falta: proyectos, que el modelo 3D sea el del tablero, y que el usuario señale puntos |
| 6 | Simulador y cámaras; después, capa 2 | Sin empezar. El abatimiento cubre parte de lo que se esperaba de este paso |
| 7 | Lector automático de fotos (incluye encontrar solo los puntos que hoy se señalan a mano) | Sin empezar |
| 8 | Prueba a ciegas con los tres edificios reservados | Al final |
| 9 | Motor de forma dentro del sistema, unido al tablero en los dos sentidos | **Hecho** (05/12). Falta: planos desde la malla, medir piezas dentro de la forma y enseñarla en la pantalla (orden en `ESTADO_Y_ROADMAP.md` 2c) |

---

## 17. Riesgos y decisiones pendientes

| Riesgo | Efecto | Qué se hace |
|---|---|---|
| Los puntos de las fotos se señalan a mano | No hay producto autónomo; el margen depende de quién señala | Paso 7. Primer avance: con 2 a 4 puntos señalados en tres fotos, el sistema encuentra los demás (fotos inventadas). Falta probarlo con fotos reales y que el usuario señale esos pocos en la pantalla |
| El sistema se ajusta a tres edificios | No serviría para otros | Regla R2 y prueba a ciegas |
| Las fuentes del proyecto en listas separadas | La selección no ve lo que no está en su lista: se midió en una foto lo que un alzado acotado ya daba | Corregido en el tercer edificio (una sola lista); falta que la pantalla y el buscador escriban siempre en esa lista |
| Los niveles y las piezas se declaran a mano | El orden de trabajo depende de quien los declara | Entran con la declaración de piezas; que el sistema divida el edificio solo sigue sin existir (recorrido, paso 4) |
| Una pieza con la forma equivocada | El modelo cuadra con números y no se parece | El registro de formas tiene tres; unirlo al catálogo de formas |
| Suponer que una cara es rectangular o que una foto no está recortada | Medidas falsas sin aviso | El recorte ya se detecta con verticales señaladas; la rectangularidad no se comprueba |
| Sombra confundida con cubierta | Lecturas falsas desde arriba | El ajuste delata algunas; la sombra ya se puede usar como dato de altura, pero aún no hay ninguna lectura real |
| Los hechos entre piezas los escribe quien lee las fotos | Una relación mal vista entra en el tablero | Solo entra lo que ven dos fuentes; el tablero la comprueba con las medidas y dice si no cuadra |
| Mezclar épocas | Contradicciones falsas | Resuelto en el tablero; la época de cada fuente aún se declara a mano |
| Dos sesiones escriben en la misma rama | Conflictos | Traer cambios antes de subir |

**Decisiones de Pablo pendientes** (detalle en `COLA_DE_TRABAJO.md`)
1. ¿De qué época es el alzado «propuesta» del tercer edificio?
2. ¿Quién señala los puntos en las fotos: el usuario en la pantalla, o se intenta que los encuentre el sistema?
3. ¿Se lanza el buscador con las peticiones del tablero? Consume cuota de pago.
4. La torre del tercer edificio: su fondo ya lo dan dos fotos. Dónde está en fondo se puede leer en la foto aérea de época que ya se tiene (no hace falta buscar); está por hacer.
5. En el tercer edificio, ¿la sala en forma de disco apoya sobre el bloque o está encajada 3 m en él? Las fotos dicen lo primero; el alzado, lo segundo.

---

## 18. Mapa de documentos

| Documento | Para qué queda |
|---|---|
| **`DOCUMENTACION_PRODUCTO.md`** (este) | Referencia vigente |
| `COLA_DE_TRABAJO.md` | Lo hecho punto a punto en cada tanda de trabajo, y las decisiones que quedan |
| `PROCESO_BUSCAMINAS.md` | Detalle del ciclo; su tablero de «zonas × fuentes» queda sustituido por el del apartado 9 |
| `SPEC_FUSION_FUENTES.md`, `SPEC_LECTURA_COMPLETA.md` | Detalle de la selección y de la lectura de fuentes |
| `INTERFAZ_BUSCAMINAS.md` | Detalle de la pantalla |
| `ESPECIFICACION_AGENTE.md` | Detalle del buscador |
| `PROBLEMA_PARA_MODELO_EXTERNO.md` | El planteamiento enviado a otro modelo |
| `MAPA_PRODUCTO_05DIC.html` (el más reciente) | **El diagrama de arquitectura: referencia principal.** Todo trabajo se sitúa en una de sus cajas |
| `ESTADO_Y_ROADMAP.md` (sección 2c) | Estado de cada caja del diagrama, auditoría de rumbo y lo siguiente |
| `DEFINICION_PRODUCTO.md`, los mapas del 01/12 y del 04/12 (`docs/historico/`) | Historia: cómo se llegó hasta aquí |
| `casos/PRUEBA.md` | Edificios de desarrollo y reservados |
