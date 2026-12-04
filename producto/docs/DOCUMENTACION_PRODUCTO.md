# Documentación del producto

| | |
|---|---|
| **Versión** | 1.0 — 04/12/2026 |
| **Qué es este documento** | La referencia única del producto: qué es, para quién, cómo funciona, qué exige, qué hay construido y en qué orden se sigue |
| **A quién sustituye** | Ordena y pone al día `DEFINICION_PRODUCTO.md`, `ESTADO_Y_ROADMAP.md`, `PROCESO_BUSCAMINAS.md`, `SPEC_LECTURA_COMPLETA.md`, `SPEC_FUSION_FUENTES.md` e `INTERFAZ_BUSCAMINAS.md`. Esos documentos quedan como detalle o historia (apartado 16) |
| **Cómo se ha hecho** | Revisando el repositorio el 04/12: módulos, casos y pruebas (85 pruebas automáticas, las 85 pasan). Lo que no está comprobado se dice |

---

## 1. Resumen

**El producto.** Se escribe el nombre de un edificio y se obtienen sus planos (planta, sección, alzado) y un modelo 3D medible, que se
puede comparar con las fotos, medir y corregir señalando sobre ellas. Sirve para cualquier edificio, sin planos previos.

**Cómo lo consigue.** Un agente busca entre 30 y 50 fotos y documentos. Varios lectores sacan de cada uno medidas y hechos. Un tablero
tridimensional, el **buscaminas**, guarda lo que se sabe de cada pieza del edificio en cada eje, con su fuente; cierra lo que confirman
dos fuentes independientes, marca lo que se contradice y dice qué falta y desde dónde habría que verlo. Los planos y el volumen salen
de ese tablero.

**Dónde está hoy.** Existen las piezas sueltas y funcionan por separado: el buscador, el expediente con su comprobador, la lectura de
vistas desde arriba, el lector de planos acotados, el cruce de hechos entre fotos y la pantalla. **No existe todavía el tablero que las
une**, ni la propagación entre medidas, ni el paso de simular el modelo sobre las fotos. Ningún edificio se ha resuelto de punta a
punta sin intervención manual.

**Por dónde se sigue.** Por el tablero en su forma sencilla (piezas × ejes), empezando por el contrato de datos que comparten todos
los lectores. El razonamiento está en el apartado 14.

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
| **Niebla / acotada / cerrada** | Estados de una variable: sin datos; con un rango aún ancho o de una sola fuente; confirmada por dos fuentes independientes dentro de tolerancia |
| **Mina** | Dos fuentes fiables que se contradicen |
| **Jugada** | Lo siguiente que conviene hacer: qué buscar, desde qué lado y a qué altura, o qué preguntar |
| **Expediente** | Los archivos de un proyecto donde queda todo lo anterior |

---

## 7. Recorrido del usuario

| # | Quién | Paso | Estado hoy |
|---|---|---|---|
| 1 | Usuario | Escribe el nombre del edificio y la época | A mano en archivos; no hay pantalla de proyectos |
| 2 | Agente | Busca y enseña 30–50 fotos, planos y medidas | Busca y filtra; la selección final no se ha ejecutado de punta a punta en un caso real |
| 3 | Usuario | Acepta, rechaza y añade las suyas | Puede subir fotos; no puede aceptar ni rechazar |
| 4 | Sistema | Divide el edificio en piezas | No existe: las piezas las escribo yo |
| 5 | Sistema | Lee cada fuente y rellena el tablero | Parcial: lee planos acotados y vistas desde arriba; las fotos las leo yo |
| 6 | Sistema | Dibuja planta, sección y alzado | Solo una planta de cubiertas, y no es válida |
| 7 | Sistema | Levanta el volumen y genera el STL | Lo construye desde el expediente, con una descripción de piezas escrita por mí |
| 8 | Usuario | Compara con las fotos y señala lo que no cuadra | Ve, marca y mide; comparar desde el mismo punto de vista, solo en una foto |
| 9 | Sistema | Vuelve a comprobar y pide lo que falta | Comprueba y avisa; no busca solo lo que falta |
| 10 | Usuario | Mide y descarga | STL y medir, sí; planos, no |

Los pasos 4 a 9 son un ciclo que se repite con cada fuente nueva (R11).

---

## 8. Cómo funciona: tres papeles y un tablero

```
            ┌──────────────────────── lo que falta, con lado y altura ───────────────────────┐
            ▼                                                                                │
   ┌─────────────────┐     fuentes      ┌──────────────────┐   medidas y hechos   ┌──────────┴─────────┐
   │ EL QUE BUSCA    │ ───────────────► │ LOS QUE LEEN     │ ───────────────────► │ EL QUE DECIDE      │
   │ agente buscador │   (30–50)        │ lectores         │   con su fuente      │ tablero buscaminas │
   └─────────────────┘                  └──────────────────┘                      └──────────┬─────────┘
            ▲                                    ▲                                           │
            │ fotos propias                      │ ¿encaja el modelo con cada foto?          ▼
        Usuario ◄──── pantalla: planos, modelo, dudas dibujadas ◄──────────────── planos y volumen
```

- **El que busca** no mide. **Los que leen** no deciden. **El que decide** no busca ni mide.
- Todo pasa por el tablero: ningún lector habla con otro ni con el agente.

### 8.1 Componentes

| Componente | Qué hace | Dónde está | Estado |
|---|---|---|---|
| Buscador | Localiza el edificio, reúne candidatas de varias fuentes, filtra, quita duplicados, selecciona por lados y alturas; busca documentos y medidas publicadas | `curador/` | Funciona; en el caso real se equivocó en 22 de 91 al decidir si era el edificio; la selección no está conectada con el resto |
| Selección por cobertura y cruce de hechos | Elige fuentes para que cada pieza tenga dos independientes; cruza hechos; trata el proyecto aparte | `proceso/fuentes.py` | Funciona; trabaja al margen del tope de 30–50 del buscador |
| Lector de planos acotados | Cotas, cadenas, niveles y escala, comprobando cada número contra el dibujo | `proceso/leer_plano.py` | Funciona en un plano inventado y en uno real; no asigna medidas a piezas |
| Lector de vistas desde arriba | Círculos, rectas, manchas; relaciones entre ellos | `proceso/inventario_planta.py`, `planta_cubiertas.py` | Funciona; confunde sombra con cubierta oscura |
| Comparador de vistas desde arriba | Distingue lo que está en planta de lo que es alto e inclinado; comprueba cada tramo en cada vista | `proceso/comparar_vistas.py` | Funciona entre dos vistas; tosco en zonas con textura |
| Lector de fotos | Medidas y hechos de cada foto | — | **No existe como programa**: lectura visual con formato fijo |
| Escala por objetos | Personas, coches, puertas, escalones como referencia de tamaño | `expediente/escala.py` | Catálogo hecho; la medición en la foto es manual |
| Situar cámaras | Coloca una foto en el espacio | `proceso/situar_foto.py` | Funciona en sintético; falló en una foto real |
| Expediente y comprobador | Guarda medidas con su fuente; comprueba el modelo contra cada una | `expediente/` | Funciona |
| Rangos | Cruza las lecturas de cada medida; cerrada, abierta, mina | `expediente/rangos.py` | Funciona, medida a medida; sin ejes ni propagación |
| Ciclo | Memoria de lo leído, emparejar entre fuentes, diario, preguntas | `proceso/ciclo.py` | Versión mínima: solo empareja círculos entre vistas desde arriba |
| **Tablero 3D** | Piezas × ejes, reglas que propagan, jugadas con dirección | `proceso/tablero.py` | Capa 1 hecha y probada con un edificio inventado; sin conectar a los lectores ni a ningún caso real |
| Formas | Reconoce y construye formas matemáticas | `representador/formas.py` | Funciona |
| Constructor del volumen | Levanta el modelo desde el expediente | `representador/construir.py` | Funciona; la descripción de piezas se escribe a mano |
| Abatimiento | Lleva una cara conocida a verdadera magnitud y mide sobre ella en una foto | `proceso/abatir.py` | Funciona con una cámara inventada; sin probar con fotos reales; los puntos se señalan a mano |
| Siguiente jugada | De lo que falta a una petición: leer una imagen que ya hay, o buscar una nueva | `proceso/jugadas.py` | Genera las peticiones; el buscador aún no las ejecuta |
| Simulador | Calcula cómo se vería el modelo en cada foto | — | **No existe**; hay un borrador externo revisado (pasa 4 de 6 de sus pruebas) |
| Planos | Planta, sección y alzado como salidas | `proceso/planta_*.py` | Solo planta de cubiertas, no válida |
| Pantalla | Ver, comparar, medir, subir fotos, preguntas | `pantalla/` | Funciona; no enseña el tablero |
| Proyectos | Lista, crear, guardar fuentes y versiones | — | **No existe** |

---

## 9. El buscaminas tridimensional

### 9.1 Por qué en tres dimensiones

Cada fuente es una proyección: enseña dos ejes del edificio y esconde el tercero. Una planta dice dónde está algo y no su altura; un
alzado dice ancho y alto y no el fondo. La pregunta útil no es cuántas fuentes ven una pieza, sino **qué eje de esa pieza no ha visto
nadie**.

### 9.2 Capa 1 — piezas × ejes

- Cada pieza tiene sus variables, cada una en un eje: posición y tamaño en X, en Y y en Z, más las propias de su forma (radio, giro).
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
| Oficio | alturas de planta, escalones, petos, como rangos de partida declarados |

- **Mina:** dos rangos fiables que no se tocan. Se marca; no se corrige (R9).
- **Lo que queda libre:** cuántas variables siguen sin atar, y en qué eje.
- **Las relaciones se prueban, no se declaran:** se atan dos piezas y, si las fuentes se explican igual con menos números, la relación
  se queda.

### 9.3 Capa 2 — el espacio en celdas

- El volumen que ocupa el edificio se divide en celdas. Cada una: llena, vacía o niebla, con las fuentes que lo dicen.
- Un plano fija planos exactos; una vista desde arriba abre columnas; un alzado abre filas en profundidad; una foto vacía lo que hay
  entre la cámara y la silueta.
- No obliga a elegir de antemano la forma de cada pieza.
- Necesita las cámaras situadas y más cálculo. Va después de la capa 1.

### 9.4 Lo que sale del tablero

- **Planos:** la planta es un corte horizontal, la sección uno vertical, el alzado una proyección. Lo cerrado, en línea continua; lo
  demás, en discontinua (R8).
- **Volumen:** las piezas con sus valores centrales; en la capa 2, las celdas llenas reconocidas como formas.
- **Siguiente jugada:** la variable o la zona con más niebla y el eje que le falta dan el lado y la altura desde los que hay que
  verla. Eso se le pide al agente o al usuario, dibujado.

---

## 10. Datos

| Entidad | Contenido | Hoy |
|---|---|---|
| Proyecto | Edificio, época, estado | Una carpeta por caso; sin gestión |
| Fuente | Tipo, papel, autor, licencia, dirección, construido o proyecto | `evidencias.json`, `fuentes.json` (dos listas sin unificar) |
| Pieza | Nombre, forma, piezas de las que depende | `representacion.json`, escrita a mano |
| Variable | Pieza, nombre, eje, rango, estado | **No existe**: hoy hay «cotas» sueltas con texto libre |
| Medida | Variable, rango, fuente, método, quién la leyó | `lecturas.json`: tiene fuente; no tiene eje ni método formal |
| Hecho | Tipo, piezas, fuentes, estado | `seleccion.json` |
| Regla | Tipo, variables, origen | **No existe** |
| Mina | Variable, las dos fuentes, diferencia | Dentro de `rangos.json` |
| Jugada, pregunta, diario | Qué falta, qué se preguntó, qué cambió | `preguntas.json`, `diario.json` (mínimos) |
| Plano | Tipo, elementos, estado de cada línea | Solo `planta_cubiertas.json` |
| Volumen | Malla, versión, fecha | STL sin versiones |

**El contrato que falta y del que depende todo lo demás:**

> medida = pieza · variable · eje · rango · fuente · método de medida · lector

Con él, cualquier lector puede escribir en el tablero y cualquier regla puede propagar.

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
| F14 | Buscar lo que el tablero pide, con lado y altura | N |
| F15 | Admitir fuentes subidas por el usuario | H |
| F16 | Proponer a quién pedir material de archivo, sin enviar nada | P |
| **Leer** | | |
| F20 | Clasificar cada fuente por papel y por construido o proyecto | P (manual) |
| F21 | Leer un plano acotado y comprobar sus números | P |
| F22 | Leer una vista desde arriba | P |
| F23 | Leer una foto: medidas y hechos | N (manual) |
| F24 | Sacar la escala de objetos reconocibles | P |
| F25 | Comparar vistas entre sí y separar planta de altura | P |
| F26 | Situar la cámara de una foto | P |
| **Tablero** | | |
| F30 | Dividir el edificio en piezas con variables por eje | N |
| F31 | Guardar cada medida como rango con fuente y método | P |
| F32 | Cerrar con dos fuentes independientes (autor para hechos, método para metros) | P (solo por autor) |
| F33 | Propagar con reglas en cascada | N |
| F34 | Detectar y enseñar minas | P (medida a medida) |
| F35 | Probar relaciones (igualdad, simetría) en vez de declararlas | N |
| F36 | Decir qué queda libre y en qué eje | N |
| F37 | Proponer la siguiente jugada con lado y altura | N |
| F38 | Tablero en celdas (capa 2) | N |
| F39 | Memoria, caducidad y diario | P |
| **Planos y volumen** | | |
| F40 | Planta, sección y alzado desde el tablero, con continuo y discontinuo | N |
| F41 | Volumen desde el tablero | P (piezas escritas a mano) |
| F42 | Simular el modelo en cada foto y medir cuánto encaja | N |
| F43 | Comprobar el modelo contra cada medida | H |
| F44 | Descargar STL y planos | P (solo STL) |
| **Pantalla** | | |
| F50 | Ver modelo y fotos, y medir | H |
| F51 | Señalar lo que no cuadra | P |
| F52 | Enseñar lo que falta y preguntar, dibujado y sin códigos | P |
| F53 | Enseñar el tablero y el diario | N |

Resumen: **5 hechos, 17 parciales, 14 sin empezar**, de 36.

---

## 12. Requisitos de calidad

| Id | Requisito | Cómo se comprueba | Hoy |
|---|---|---|---|
| C1 | Generalidad: nada depende de un edificio | Prueba automática contra nombres de edificios en el código; prueba a ciegas con edificios reservados | La primera pasa; la segunda no se ha hecho |
| C2 | Trazabilidad: toda medida tiene fuente | El comprobador rechaza números sin fuente | Hecho |
| C3 | Honestidad: lo dudoso se ve como dudoso | Revisión de planos y pantalla | Incumplido el 04/12: se publicó una planta sin comprobar |
| C4 | Funciona sin tarjeta gráfica y sin entrenar modelos | Entorno actual | Hecho, con dos salvedades: el filtro del buscador usa un modelo ya entrenado, y hay un modelo de fachadas entrenado aparte, hoy parado |
| C5 | Licencias y privacidad | Fotos fuera del repositorio; sin claves en archivos | Hecho |
| C6 | Repetible | Cada pieza tiene su prueba con un edificio inventado | 85 pruebas |
| C7 | Coste conocido | Medir el gasto por edificio | Sin medir |

---

## 13. Cómo se da por bueno

1. **Cada pieza del sistema** se prueba primero con un edificio inventado, del que se conoce la respuesta.
2. **Tres edificios de desarrollo**, que se pueden mirar: un hotel con torre cilíndrica, un conjunto de láminas de hormigón, y un
   conjunto de torre, bloque y cubierta de revolución. Una pieza es general si pasa por los tres sin tocar el código entre uno y otro.
3. **Tres edificios reservados**, que no se miran hasta el final (`casos/PRUEBA.md`). Con el código congelado, el proceso los
   resuelve una sola vez y se informa de todo: aciertos, errores frente a medidas publicadas y preguntas hechas.

**Estado de los casos de desarrollo**

| Caso | Medidas | Volumen | Planos |
|---|---|---|---|
| Hotel | 40: 34 cerradas, 5 abiertas, 1 mina | Coincide un 77,5 % con la maqueta hecha a mano | No |
| Láminas | 13: 2 cerradas, 9 abiertas, 2 supuestas | No válido | Una planta, no válida |
| Torre, bloque y cubierta | Un alzado leído (8 cotas y 3 niveles); sin expediente | No | No |

---

## 14. Decisión: por dónde empezar

### 14.1 Opciones

| Opción | Qué desbloquea | De qué depende | Riesgo |
|---|---|---|---|
| **A. Tablero, capa 1** (piezas × ejes, reglas, minas, lo que queda libre) | El contrato de datos común; la propagación; la jugada con dirección; los planos desde el tablero; el volumen sin escribir piezas a mano | De nada que no exista: usa planos y vistas desde arriba, que ya se leen | Hay que decir de dónde salen las piezas (hoy, de una lectura) |
| B. Conectar los lectores al expediente actual | Que el lector de planos sirva ya | Del formato actual, que no tiene ejes | Se haría dos veces: el formato cambia con A |
| C. Simulador y cámaras | Comprobar el modelo contra las fotos | De situar cámaras, lo más frágil que hay | Alto; y sin tablero no hay dónde anotar lo que encuentre |
| D. Tablero, capa 2 (celdas) | Formas libres, planos como cortes | De C | Alto |
| E. Lector automático de fotos | Quitarme a mí del proceso | De un formato de salida estable, que define A | Medio |
| F. Proyectos | Varios edificios en la pantalla | De nada | Bajo; pero guardaría datos con un formato que A va a cambiar |

### 14.2 Conclusión

**Sí: la capa 1 es la mejor manera de empezar**, con tres condiciones.

1. **Empieza por el contrato de datos** (apartado 10), no por el algoritmo. Es lo que necesitan todos los lectores para escribir en
   el mismo sitio, y es la mitad del trabajo.
2. **Se construye sobre lo que ya funciona**, no se copia el borrador externo: los rangos, la independencia de fuentes y el
   comprobador ya existen. Se añaden los ejes, las reglas en cascada y lo que queda libre.
3. **Las piezas entran declaradas** en esta primera versión, y se dice. Dividir el edificio en piezas sin ayuda (F30 completo) es
   posterior.

**Por qué esta y no otra**
- Es la única opción de la que dependen las demás: B, E y F necesitan su formato; C y D necesitan dónde anotar.
- No depende de situar cámaras, que es lo que más ha fallado.
- Aprovecha de inmediato las fuentes más fiables que ya se leen: planos acotados y vistas desde arriba.
- Se prueba entera con un edificio inventado, sin fotos.
- Es la propagación que `PROCESO_BUSCAMINAS.md` pedía desde el 03/12 (paso 3 de su orden) y que nunca se construyó.

**Qué no resuelve**
- No lee fotos, no sitúa cámaras y no hace formas libres.
- Con piezas tipo caja o cilindro va bien; una lámina curva necesita variables propias de su forma, que salen del catálogo de formas.

### 14.3 Orden que resulta

| Paso | Entrega | Se da por bueno cuando |
|---|---|---|
| 1 | Contrato de datos y tablero capa 1 | Con un edificio inventado: propaga en cascada, detecta una mina puesta a propósito y dice qué eje queda libre |
| 2 | Los lectores que ya existen escriben en el tablero (planos, vistas desde arriba, objetos de escala) | Los tres edificios de desarrollo cargan sin tocar el código entre uno y otro |
| 3 | Planos y volumen desde el tablero, con continuo y discontinuo | Planta, sección y alzado de los tres, coherentes con el volumen |
| 4 | Siguiente jugada con lado y altura, conectada al buscador | Pide una vista concreta y esa vista cierra una variable |
| 5 | Proyectos y tablero en la pantalla | Se abre un edificio nuevo desde la pantalla y se ve qué falta |
| 6 | Simulador y cámaras; después, capa 2 | Tres fotos reales situadas con error conocido |
| 7 | Lector automático de fotos | Entrega lo mismo que la lectura visual en los tres edificios |
| 8 | Prueba a ciegas | Informe completo de los tres edificios reservados |

---

## 15. Riesgos y decisiones pendientes

| Riesgo | Efecto | Qué se hace |
|---|---|---|
| Situar cámaras de fotos reales no sale | Las fotos solo aportarían hechos y proporciones, no posiciones | Se sabrá en el paso 6; hasta entonces no se depende de ello |
| El sistema se ajusta a tres edificios | No serviría para otros | Regla R2 y prueba a ciegas |
| La lectura de fotos sigue siendo manual | No hay producto autónomo | Paso 7; se dice en cada resultado quién leyó |
| Una pieza con la forma equivocada | El modelo cuadra con números y no se parece | Residuo por foto en el paso 6; revisión visual |
| Sombra confundida con cubierta | Plantas falsas | Las sombras pasan a ser dato (posición en el suelo), pendiente |
| Dos sesiones escriben en la misma rama | Conflictos | Traer cambios antes de subir |

**Decisiones de Pablo (04/12/2026)**
1. Este documento es la referencia única. **Confirmado.**
2. El tercer edificio de desarrollo es el Instituto de Información de Kyiv (torre, bloque y sala en forma de disco). **Confirmado.** Los
   tres reservados no cambian.
3. Los proyectos en la pantalla van en el paso 5. **Confirmado.**

**Avance del paso 1 (04/12/2026).** Existe el contrato de datos y el tablero de piezas × ejes (`proceso/tablero.py`): medidas con
fuente, método y mecanismo; reglas en cascada (identidad, apoyo, cadena, igualdad, centro común, proporción); minas de medida y de
regla, que nombran las medidas originales que no pueden ser ciertas a la vez; lo que queda en niebla por eje; y jugadas en palabras
corrientes, por pieza y eje. Probado con un edificio inventado. Las relaciones se declaran; probarlas en vez de declararlas (F35)
sigue pendiente.

**Avance del paso 2 (04/12/2026).** `proceso/al_tablero.py` lleva al tablero lo que hay en la carpeta de cada proyecto: el expediente
que ya existía (por la relación que el constructor del volumen tiene entre piezas y medidas), los planos leídos (con dónde cae cada
pieza en el dibujo, declarado) y los textos (número de plantas, como supuesto). Los tres edificios de desarrollo cargan con el mismo
código:

| Edificio | Piezas | Medidas | Cerradas | Acotadas | Supuestas | En niebla | Notas |
|---|---|---|---|---|---|---|---|
| Hotel | 8 | 29 | 11 | 1 | 0 | 51 | 1 lectura discordante (la misma que ya señalaba el sistema anterior). De sus 40 medidas, solo las que alimentan una pieza del modelo de 8 piezas llegan al tablero |
| Láminas | 4 | 12 | 1 | 5 | 5 | 25 | La cerrada es el radio de la plataforma (dos vistas de satélite) |
| Torre, bloque y sala | 3 (+7 tramos) | 20 | 0 | 20 | 2 | 6 | Todo viene de un solo alzado de proyecto: nada puede cerrarse. La niebla es toda del eje de fondo: falta una planta o una vista desde arriba. Se descartó solo el supuesto «2 plantas de altura normal» para el bloque, que chocaba con el nivel escrito |

Límites: las posiciones de las piezas casi no llegan al tablero (en el expediente antiguo son valores derivados); dónde cae cada pieza
en un plano se declara a mano; las vistas desde arriba y las fotos solo entran por las lecturas que ya estaban en el expediente.

**Avance del paso 3 (04/12/2026).** `proceso/planos_tablero.py` saca de cualquier tablero la planta, el alzado, la sección y el volumen,
todos con los mismos números. Reglas generales que aplica:
- cada línea la sitúa una coordenada, y lleva el trazo del estado de esa coordenada (continua, discontinua o punteada);
- una pieza solo se dibuja en una vista si se conocen sus dos ejes; si no, se dice qué falta;
- las formas están en un registro ampliable (caja, cuerpo redondo, cuerpo de revolución); una forma sin registrar se dibuja como su
  caja y se avisa.

Tres reglas del tablero que salieron al hacerlo: el origen de coordenadas es un convenio y no una incógnita; una relación declarada y
no comprobada no puede cerrar un dato; lo que el modelo antiguo usaba sin fuente trazable entra como supuesto y se dibuja punteado.

| Edificio | Planta | Alzado | Sección | Volumen | Líneas continuas |
|---|---|---|---|---|---|
| Hotel | 8 piezas | 8 piezas | 8 piezas | Sí | 2 en planta, 6 en alzado, 6 en sección: las cotas confirmadas y el origen. El resto, punteado: posiciones y tamaños sin fuente trazable |
| Láminas | 4 piezas | 4 piezas | 4 piezas | Sí | Ninguna. Las salas salen como su caja (su forma no está en el registro) |
| Torre, bloque y sala | No se puede: falta el fondo | 3 piezas, en discontinua | No se puede: falta el fondo | No: ninguna pieza tiene los tres ejes | Ninguna: una sola fuente, y de proyecto |

Límites: el registro tiene tres formas; las piezas giradas respecto a los ejes no se dibujan giradas; la sección es la proyección de
lado, no un corte por un plano elegido; la pantalla aún no enseña estos planos.

**Avance del paso 4 (04/12/2026).** `proceso/jugadas.py` convierte cada hueco del tablero en una petición: qué vista lo enseñaría; si
entre las imágenes del proyecto ya hay una sin leer que sirva (y cómo sacarle el dato: midiendo en planta con su escala, o abatiendo
una cara conocida); y, si no la hay, qué pedir al agente buscador (altura de cámara, lado y palabras de búsqueda). Probado con un
edificio inventado y pasado por los tres de desarrollo. **Lo que falta para cerrar el lazo:** que el buscador ejecute esas peticiones
y que la imagen, una vez leída, vuelva sola al tablero; hoy la petición se genera y la lectura sigue siendo manual.

### 14.4 Geometría descriptiva dentro del sistema

El tablero es un sistema diédrico: la planta es el plano horizontal de proyección, el alzado el vertical y la sección el de perfil.
Las operaciones clásicas para obtener verdaderas magnitudes tienen su sitio en el método:

| Operación | Qué es en el sistema | Estado |
|---|---|---|
| **Abatir un plano** para verlo en verdadera magnitud | Una cara de una pieza de la que se conocen puntos se lleva a vista de frente y se mide sobre ella. En una foto (proyección cónica) bastan cuatro puntos conocidos del plano, sin saber nada de la cámara | Hecho: `proceso/abatir.py`. Con una cámara inventada recupera las medidas; con 1 píxel de error al señalar, ±0,3 m junto a la referencia y ±1 m a 40 m de ella |
| **Abatir una curva plana** punto a punto y unirla | Un arco de fachada, un anillo del suelo o el borde de una lámina se abaten como cualquier figura de su plano; en verdadera magnitud se reconoce qué curva es (recta, circunferencia, parábola, elipse: gana la más simple) y se miden su radio, su luz y su flecha. Es la vía de entrada de los edificios curvos: por sus curvas planas | Hecho: `proceso/abatir.py`. Un arco de 5 m de radio visto en escorzo vuelve a ser circunferencia; un círculo del suelo, visto como elipse, también |
| **La charnela no se mueve** | La arista que comparten dos caras pertenece a las dos. Si la cara contigua es un rectángulo, el ángulo recto fija su proporción en la foto, y con el largo conocido de la arista sale el otro lado (por ejemplo, el fondo a partir de la fachada) | Primera versión hecha (`lado_por_charnela`): con la cámara inventada, 14,0 m de fondo con ±0,3 m a 1 píxel de error. **Dos riesgos sin resolver:** supone que la cara es rectangular (no lo comprueba) y que la foto no está recortada (un recorte descentrado dio 17,4 m en vez de 14 sin avisar) |
| **Afinidad** entre la proyección y la figura abatida | En planos y vistas desde arriba (proyección cilíndrica), para un plano inclinado basta la charnela y la cota de un punto: menos puntos conocidos que en una foto | Pendiente |
| **Comprobar que el punto pertenece al plano** antes de abatirlo | Lo que sobresale o se retira del plano da una medida falsa. Antes de aceptar un punto hay que comprobar que está en la cara | Pendiente: hoy se confía en quien señala |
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

Una superficie de doble curvatura no se abate entera: se describe por sus curvas planas (bordes, arcos, secciones), y cada una sí.

Las caras conocidas salen del tablero y lo medido vuelve a él con su margen y su mecanismo («abatimiento sobre esta foto con estas
referencias»): el tablero sabe que esa medida hereda el error de las esquinas de referencia.

### 14.5 Vistas desde arriba como lector general (04/12/2026)

`proceso/vista_arriba.py` baja, para cualquier latitud y longitud, el mosaico de satélite de dos proveedores con su escala, y la huella
del edificio en el mapa abierto; gira las medidas a los ejes del edificio y busca círculos partiendo de una pista de otra fuente,
diciendo cuánto contorno ve y si la lectura es fiable. Lo leído entra en el tablero por `al_tablero.py`.

Primera aplicación al tercer edificio de desarrollo, con tres resultados que afectan al método:

1. **Cada fuente tiene su época.** La vista de hoy no es el edificio de 1971: se ha construido alrededor y del bloque bajo quedan dos
   tramos (104 m de huella frente a 166 m del alzado). El tablero aún no separa épocas: hoy solo se han metido medidas de lo que sigue
   en pie. Es un requisito nuevo: **cada medida lleva su época y el proyecto declara cuál es la suya** (F31 ampliado).
2. **Una mina real, encontrada sola.** Diámetro de la sala en forma de disco: el alzado de proyecto dice 37,44 m; la vista de satélite
   de lo construido, entre 33,3 y 35,2 m. No se corrige: queda para resolver con una tercera fuente.
3. **Una lectura automática mala, descartada por su propio ajuste.** En una de las dos vistas el programa se enganchó al borde de la
   sombra (radio 19,6 m, 66 % de contorno, ajuste 0,47 m) y la marcó como no fiable. La huella del mapa coincide al decímetro con la
   otra vista: se da por trazada sobre ella y no cuenta como fuente independiente.

Con esto el tercer edificio pasa de no poder dibujar planta ni sección a dibujarlas para dos de sus tres piezas (en discontinua). Falta
la torre: su cubierta se ve en el satélite y sus lados no están medidos.

### 14.6 Cinco piezas de método añadidas (noche del 04/12/2026)

Detalle y resultados en `COLA_DE_TRABAJO.md`. Todas probadas con edificio inventado y pasadas por los tres de desarrollo.

| Pieza | Regla general |
|---|---|
| Épocas | El proyecto declara su época y cada medida la suya. Una medida de otra época se adopta si no había nada (y no cierra), apoya si coincide, o se anota como cambio si no coincide. Nunca es una mina |
| Relaciones comprobadas | Una relación declarada pasa a comprobada, desmentida o compatible cuando todas sus variables tienen medida propia. Solo una comprobada puede cerrar datos; una desmentida deja de propagar |
| Mismo plano | Solo se mide por abatimiento lo que está en el plano de la cara abatida. Si no se sabe, lo medido es un supuesto. Un cuerpo redondo nunca |
| Foto recortada | Las tres direcciones de una caja dan el eje de la cámara: se detecta el recorte y se corrige la medida. Sin verticales señaladas, se dice que no se ha comprobado |
| Trazos | Continua solo para lo confirmado por dos fuentes de la época del proyecto. El origen de medidas y lo de otra época tienen trazo propio |

Requisitos que cambian de estado: F31 (medida con fuente, método **y época**) y F35 (relaciones probadas) pasan a parcial avanzado; F32
(cierre por mecanismos independientes) queda hecho en el tablero.

---

## 16. Mapa de documentos

| Documento | Para qué queda |
|---|---|
| **`DOCUMENTACION_PRODUCTO.md`** (este) | Referencia vigente |
| `PROCESO_BUSCAMINAS.md` | Detalle del ciclo; su tablero de «zonas × fuentes» queda sustituido por el del apartado 9 |
| `SPEC_FUSION_FUENTES.md`, `SPEC_LECTURA_COMPLETA.md` | Detalle de la selección y de la lectura de fuentes |
| `INTERFAZ_BUSCAMINAS.md` | Detalle de la pantalla |
| `ESPECIFICACION_AGENTE.md` | Detalle del buscador |
| `PROBLEMA_PARA_MODELO_EXTERNO.md` | El planteamiento enviado a otro modelo |
| `ESTADO_Y_ROADMAP.md`, `DEFINICION_PRODUCTO.md`, `MAPA_PRODUCTO_*.html` | Historia: cómo se llegó hasta aquí |
| `casos/PRUEBA.md` | Edificios de desarrollo y reservados |
