# Especificación: lectura completa de cada foto

Estado: propuesta para aprobar (01/12/2026). Vale para cualquier edificio.

**No es una acción suelta: es cómo se «abren casillas» dentro del proceso del buscaminas (`PROCESO_BUSCAMINAS.md`).** Pasos 1 a 3 del ciclo: leer entera, situar y emparejar. El proceso decide qué leer, propaga lo aprendido y repite.

## 1. Problema

Hoy el sistema solo saca de una foto la medida que alguien (yo) decidió buscar en ella. Todo lo demás que la foto enseña se pierde: circunferencias en el suelo, rectas, juntas, gradas, sombras, coches, personas. Por eso faltan segundas referencias que ya estaban en las fotos, y por eso al usuario se le acaban pidiendo fotos que no hacían falta.

## 2. Objetivo

Cada foto, plano o vista de satélite que entra se **lee entera**, sin saber de antemano qué medida se busca:

1. Se hace el **inventario** de todo lo que tiene geometría reconocible.
2. Se **sitúa** la foto respecto al edificio.
3. Se **empareja** lo que aparece en varias fuentes.

Cada pareja es una referencia más para una medida. Lo que queda sin pareja se guarda, no se tira: puede emparejarse con la siguiente foto que entre.

## 3. Qué se extrae de cada fuente (el inventario)

| Clase de elemento | Qué es | Cómo se detecta | Ejemplos |
|---|---|---|---|
| Recta | Arista, junta, forjado, borde de acera, cornisa | Detector de segmentos sobre los bordes | Forjados del Salut, borde de la plaza |
| Familia de paralelas | Varias rectas que en la realidad son paralelas | Agrupación por punto de fuga | Las tres direcciones principales de una fachada |
| Circunferencia o arco | En planta, un círculo; en perspectiva, una elipse | Votación de centros por gradiente, ajuste de elipse | Gradas, podios, cúpulas, tambores |
| Contorno o silueta | Borde de un volumen contra el cielo o el suelo | Segmentación y contorno | Silueta de las conchas, del tambor |
| Región | Cubierta, fachada, suelo, cielo, vegetación, agua | Segmentación (el modelo entrenado sirve aquí) | Cubiertas en la ortofoto |
| Repetición | Elementos iguales a paso constante | Periodicidad (autocorrelación) | Ventanas, módulos, escalones, aletas |
| Objeto de escala | Algo de tamaño conocido | Detector de objetos y catálogo `expediente/escala.py` | Personas, coches, autobuses, puertas, escalones |
| Sombra | Región oscura proyectada por un volumen | Umbral y forma, más la dirección del sol | Sombras de las conchas en la ortofoto |
| Texto | Letreros, rótulos | Lector de texto | «САЛЮТ», «СЛАВА ПРАЦІ» |
| Metadatos | Fecha, autor, licencia, cámara, posición | Ficha de la foto, EXIF | Año de la foto (qué versión del edificio enseña) |

Cada elemento guarda:
- identificador y foto de origen;
- clase;
- geometría en píxeles de la foto;
- incertidumbre en píxeles;
- confianza de la detección;
- método (automático o marcado a mano);
- cuando la foto está situada, su geometría en coordenadas del edificio, en metros.

## 4. Situar cada fuente respecto al edificio

| Fuente | Cómo se sitúa | Qué da |
|---|---|---|
| Ortofoto o satélite | Escala conocida (m/px) y un punto común con el modelo | Planta directa: x, y en metros |
| Foto aérea oblicua o de calle | Cámara a partir de los puntos de fuga (orientación y focal), más puntos comunes con lo ya situado | Rectas y elipses llevadas a planos del edificio. En cada plano de fachada, medida verdadera con un objeto de escala |
| Dibujo o plano | Tipo de vista declarado (planta, alzado, sección, axonometría) y una cota o escala gráfica | Medidas directas en su plano |
| Documento | Sin geometría | Lecturas literales (superficies, largos, número de plantas) |

Una foto que todavía no se puede situar entra igualmente al inventario. Se sitúa cuando haya con qué.

## 5. Emparejar: de elementos a referencias

- Un **elemento físico** es una cosa real del edificio, por ejemplo «la primera grada» o «la arista del alero norte». Junta todas sus observaciones en distintas fuentes.
- **Regla para emparejar:** misma clase y geometría compatible una vez llevada a coordenadas del edificio, dentro de la incertidumbre de cada fuente. Una circunferencia de radio R en planta y una elipse en una foto oblicua son el mismo elemento si la elipse es la proyección de esa circunferencia con la cámara de la foto.
- **Cada elemento físico observado en dos fuentes independientes** da las lecturas de sus medidas (radio, largo, altura…), y entra en la regla de las dos referencias de siempre.
- **Los elementos sin pareja** quedan como «observaciones sin uso». El sistema intenta emparejarlos cada vez que entra una fuente nueva. Si un elemento físico no tiene medida en el expediente, se propone como medida nueva.
- **El emparejamiento automático se puede corregir a mano:** unir o separar.

## 6. Lo que ve la persona

- Sobre cada foto, el inventario dibujado por capas (rectas, circunferencias, objetos de escala, sombras). Cada elemento va pintado según tenga pareja en otra fuente o no.
- En el modelo, en planta y en perspectiva, el color por estado. Al tocar una pieza se ven las fotos y los elementos que la miden.
- Solo se pide algo cuando una parte del modelo no tiene **ningún elemento en ninguna fuente**. Se pide dibujado: la parte marcada en el plano y una flecha desde dónde haría falta mirarla. Nunca con códigos.

## 7. Cambios en el formato del expediente

- `elementos.json`: el inventario, uno por elemento detectado o marcado, con los campos del apartado 3.
- `fisicos.json`: los elementos físicos, cada uno con sus observaciones (identificadores de `elementos.json`), las medidas que alimenta y si se emparejó automáticamente o a mano.
- `evidencias.json`: cada fuente añade cómo está situada (escala y origen, o cámara, o tipo de vista) y con qué incertidumbre.
- Las lecturas que salen de un elemento físico guardan de qué elementos vienen. Así la independencia se calcula como hasta ahora, por fuente.

## 8. Pruebas de aceptación

1. **Crematorio, ortofoto:** el inventario automático encuentra el conjunto de gradas y anillos concéntricos del podio y la plaza, con su centro común, sin que nadie le diga dónde mirar. Se acepta si el centro cae dentro del podio y los anillos visibles a ojo están detectados.
2. **Crematorio, contraste:** al menos uno de esos anillos se encuentra también en una foto de suelo, como elipse, y la medida pasa a tener dos referencias.
3. **Salut, recuperación a ciegas:** con el inventario de las fotos del Salut, sin las lecturas escritas a mano, ¿cuántas de las 40 medidas encuentra el sistema solo, con dos referencias? Se informa el número.
4. **Falsos positivos:** se informa cuántos elementos detectados no corresponden al edificio. En el primer intento las terrazas curvas del cementerio se confundían con el podio.

## 9. Riesgos y límites

- **Falsas detecciones del entorno** (terrazas, caminos, coches aparcados): hay que limitar la búsqueda al edificio y exigir coherencia entre elementos. Por ejemplo, anillos con el mismo centro.
- **Elipse a circunferencia:** necesita saber en qué plano está la circunferencia (suelo, cubierta). Sin ese dato es una hipótesis declarada.
- **Ortofotos:** no son proyecciones perfectas. Lo alto se desplaza, así que una cubierta no cae exactamente sobre su planta. Para el suelo vale y para lo alto hay que corregir.
- **Coste:** el inventario completo de 30 a 50 fotos es cálculo local, no modelos de pago. Solo se usa un modelo de lenguaje para nombrar elementos físicos y para dudas.

## 10. Orden de construcción

1. Formato (`elementos.json`, `fisicos.json`) y validación.
2. Inventario en ortofotos: rectas, circunferencias, sombras y coches.
3. Situar fotos oblicuas y de calle por puntos de fuga.
4. Inventario en fotos oblicuas y de calle: rectas, elipses, objetos de escala con un detector de personas y vehículos ya entrenado, repeticiones.
5. Emparejamiento y paso a lecturas.
6. Pantalla: capas sobre cada foto y petición dibujada de lo que falte.
7. Pruebas de aceptación 1 a 4, con números.
