# Problema: sacar los planos de un edificio a partir de un conjunto de fotos, sin planos previos

## 1. Qué estoy construyendo

Un sistema que, dado el nombre de **un edificio cualquiera**, produce sus planos (planta de cubiertas, sección y alzado) y, a partir de
ellos, un modelo 3D medible. Trabaja en este orden, como un arquitecto: primero los planos, después el volumen.

- Un agente buscador entrega por edificio un conjunto acotado de **30 a 50 fotos** ya seleccionadas: del edificio correcto, sin
  duplicados, repartidas por lados y alturas de cámara.
- La mezcla cambia de un edificio a otro: a veces hay vista de satélite y a veces no; a veces hay maqueta o dibujos y a veces no;
  una parte puede tener diez fotos y otra una sola.
- Ninguna foto trae datos fiables de cámara (ni posición, ni focal, ni orientación).
- No hay planos, ni nube de puntos, ni acceso al edificio.

El método tiene que servir para cualquier edificio. El de las imágenes adjuntas es solo el caso de desarrollo.

## 2. Cómo organizo las fotos: por papel, no por número

| Papel | Tipo de foto | Qué puede dar |
|---|---|---|
| Posición y escala en planta | Vistas desde arriba (satélite, dron cenital) | Dónde está cada cosa, en metros |
| Enlace entre planta y alzado | Aéreas inclinadas | Planta y altura a la vez |
| Altura y forma | Desde el suelo, de frente y de perfil | Alzados, secciones |
| Lo oculto | Interiores, obra, otra época, otra luz | Lo que tapa una sombra o un árbol |
| La intención | Maquetas y dibujos de proyecto | Lo proyectado, que puede no ser lo construido |

Regla de trabajo: cada parte del edificio necesita, para cada plano, **al menos dos fuentes independientes** (autores distintos). Un
dato visto por dos fuentes independientes queda cerrado; por una, abierto; si dos fuentes se contradicen, es una contradicción a
resolver con una tercera. Maquetas y dibujos cuentan, pero no cierran nada sin una foto del edificio construido.

## 3. El caso de desarrollo y las imágenes adjuntas

Dos salas de despedida de hormigón (1975), cada una formada por conchas de lámina curva, sobre una plataforma circular con gradas
concéntricas, dentro de una plaza mayor también circular. Entre las dos salas hay piezas altas y puntiagudas («aletas») y una concha
pequeña y baja.

**Sistema de coordenadas** (el de las imágenes A1 y A2): x hacia el este, y hacia el norte, en metros. El origen es un punto
arbitrario cerca del centro de la sala sur. El centro de las gradas está en (10,35 ; 8,70).

| Archivo | Papel | Qué enseña |
|---|---|---|
| A1_satelite_toma1.png | Planta | Vista de satélite, 0,19 m/píxel, con rejilla de 10 m |
| A2_satelite_toma2.png | Planta | Otra toma: otro proveedor, otra hora, otro ángulo. Misma rejilla |
| B1_aerea_inclinada_sala_de_frente.jpg | Enlace | Una sala de frente desde alto, con portón, aleta y gradas |
| B2_aerea_inclinada_frente_con_personas.jpg | Enlace | Una sala de frente; dos personas junto al portón |
| B3_aerea_baja_las_dos_salas_desde_atras.jpg | Enlace | Las dos salas a la vez, desde algo alto |
| C1_suelo_las_dos_salas_de_espaldas.jpg | Alzado | Las dos salas de espaldas, con sus aletas hacia el centro |
| C2_suelo_las_dos_salas_desde_lejos.jpg | Alzado | Las dos salas y lo que hay entre ellas |
| C3_suelo_perfil_de_una_sala.jpg | Alzado, sección | Una sala de perfil: conchas escalonadas |
| C4_suelo_porton_de_frente.jpg | Alzado | Portón de frente |
| C5_suelo_frente_con_plataforma.jpg | Alzado | Frente de una sala con la plataforma delante |
| C6_suelo_centro_entre_las_salas.jpg | Alzado | La zona central entre las salas |
| C7_suelo_centro_y_aletas.jpg | Alzado | Aletas y concha pequeña del centro |
| C8_suelo_gradas_con_nieve.jpg | Planta, alzado | Las gradas marcadas por la nieve, con una aleta |
| C9_suelo_tres_cuartos.jpg | Alzado | Una sala en tres cuartos, con su aleta |
| D1_mi_comprobacion_del_trazado_en_las_dos_vistas.png | (mío) | Mi trazado comprobado en A1 y A2; ver apartado 5 |

En ninguna foto de suelo sé con certeza si la sala que se ve es la norte o la sur.

## 4. Lo que tengo medido (con su origen)

| Dato | Valor | Cómo se obtuvo |
|---|---|---|
| Escala de A1 y A2 | 0,1903 m/píxel | Nivel de zoom de las teselas |
| Encaje entre A1 y A2 en el suelo | 0,6 m | Diferencia entre los centros de las gradas detectados en cada una |
| Radio exterior de las gradas | 22,3 m (A1) y 22,4 m (A2) | Detección automática de círculos en cada vista |
| Otros anillos de las gradas | 8,9 – 10,1 – 21,9 m (A1) | Ídem, solo en una vista |
| Alto de la fachada de una sala | 17,8 m ± 1,5 | En B2, con dos personas como escala (1,70 m = 26,3 px) |
| Ancho de la fachada | 22,8 m ± 2 | Ídem |
| Portón | 7,1 m de alto × 6,5 m de ancho | Ídem |
| La sala baja hacia atrás | la parte trasera mide 0,80 veces la delantera | En C3, de perfil, sin corregir la perspectiva |
| Distancia entre los centros de las dos salas | unos 27 m | En A1, a ojo: poco fiable |

Las personas de B2 están unos metros por delante de la fachada, así que las medidas de fachada pueden quedar algo cortas.

## 5. Lo que he intentado y en qué ha fallado

1. **Tracé la planta sobre una sola vista (A1).** Contorno de la sala sur a ojo; de la sala norte solo se ve un casquete iluminado,
   el resto es sombra.
2. **Crucé hechos entre fotos.** Leyendo las 69 fotos válidas de las 91 descargadas (todavía sin recortar al tope de 30–50), varios autores independientes coinciden en que: las dos salas son simétricas
   en espejo (9 fuentes); cada sala tiene una aleta alta en el lado que mira a la otra (12); los portones miran hacia fuera (8); hay
   gradas concéntricas (8); entre las salas hay una concha pequeña y aletas (7); cada sala son 3 conchas escalonadas (2). La lectura
   de las fotos la hace hoy un modelo de visión con un formato fijo, no un algoritmo.
3. **Usé la simetría para dibujar la sala norte como reflejo de la sur**, buscando el eje que mejor explicara el casquete visible.
   Resultado: el casquete queda 97 % dentro, pero el 17 % de la copia cae sobre suelo que se ve despejado, y el eje sale a 6 m del
   centro de las gradas.
4. **Comparé A1 con A2 y el trazado no se sostiene** (imagen D1):
   - La mancha blanca triangular del centro aparece con la misma forma en las dos vistas (coincidencia del 79 %) pero **desplazada
     5,5 m hacia el este**. Lo que está en el suelo no se mueve entre dos vistas aéreas: es una pieza alta e inclinada, y lo que se
     ve es su cara, no su huella en planta.
   - De 90 tramos trazados, solo 27 tienen un borde en las dos vistas; 49 solo en una; 14 en ninguna.
   - En A2 la sala sur parece un abanico con el frente hacia el suroeste, no la forma que tracé en A1.
   - Por tanto el reflejo del punto 3 copia una forma sin confirmar y no vale.
5. **Intenté situar la cámara de una foto de suelo** con un círculo del suelo y verticales, barriendo la focal. En una foto de gran
   angular sin verticales claras la altura salía entre 9 y 18 m: inútil.

## 6. Los retos

- **R1. Una vista de satélite no es una planta** cuando el edificio es alto o curvo: cada pieza aparece desplazada según su altura y
  el ángulo de toma. No conozco el ángulo de toma de A1 ni de A2.
- **R2. Sombras.** La sala norte queda en sombra propia y arrojada en las dos vistas. Además, mi detector toma por «cubierta» lo
  claro y por «sombra» lo oscuro, lo cual confunde sombra con cubierta oscura.
- **R3. Superficies curvas sin aristas.** Las conchas no tienen esquinas que emparejar entre fotos; los bordes que se ven son
  contornos aparentes, que cambian con el punto de vista.
- **R4. Cámaras desconocidas** en todas las fotos, con focales muy distintas (incluido gran angular).
- **R5. Ambigüedad de identidad.** Con dos salas simétricas, en una foto de suelo no sé cuál es cuál.
- **R6. Huella frente a silueta.** Necesito dónde toca el suelo cada pieza, y las fotos enseñan sobre todo lo que sobresale.
- **R7. Generalidad.** Nada puede depender de conocer este edificio ni de que haya un tipo concreto de foto.
- **R8. Saber cuándo parar** y marcar lo dudoso, en vez de dibujar con seguridad lo que no está comprobado.

## 7. Lo que te pido

**Parte 1 — Lectura independiente de las imágenes (hazla antes de usar mis conclusiones del apartado 5).**
Para este edificio, usando A1 y A2 con su rejilla y las fotos B y C:
1. Huella aproximada en planta de cada sala: vértices o eje mayor, eje menor y orientación, en metros en el sistema de A1/A2.
2. Hacia dónde mira el portón de cada sala (rumbo en grados o punto cardinal).
3. Dónde está el eje de simetría entre las dos salas (un punto y una dirección) y si pasa o no por el centro de las gradas.
4. Qué piezas son altas y cuáles bajas, con una altura estimada de cada una.
5. Dónde tocan el suelo las aletas y la concha pequeña del centro.
6. Para cada afirmación: de qué imagen o imágenes sale, y si la mides o la supones.

**Parte 2 — Método general.**
7. Con dos vistas desde arriba de ángulos desconocidos, ¿cómo estimar esos ángulos y separar huella de altura? Opciones que veo:
   sombras (dirección y longitud), desplazamiento de una pieza de altura conocida (fachada ≈ 17,8 m), o las dos. ¿Qué precisión cabe
   esperar a 0,19 m/píxel?
8. Cómo situar la cámara de las fotos inclinadas y de suelo usando lo que haya de forma conocida en el suelo (aquí, círculos
   concéntricos de radio conocido; en otro edificio, una retícula de pavimento o una fachada medida), y cómo resolver cuál sala es
   cuál.
9. El ciclo completo: proponer huella y alturas → calcular cómo se vería cada pieza en cada foto → comparar con lo que se ve →
   corregir → repetir. Qué se compara exactamente en superficies curvas (¿siluetas?, ¿contornos aparentes?), con qué medida de
   error, y cuál es el criterio de parada.
10. Cómo degradar cuando falta un tipo de foto: sin satélite, sin aéreas inclinadas, o con una sola vista de una parte.
11. Qué foto adicional pedirías para este edificio, y por qué papel, para cerrar lo que quede dudoso.

## 8. Condiciones de la respuesta

- Separa siempre lo que mides en las imágenes de lo que supones.
- Da las coordenadas en el sistema de A1/A2 y las alturas en metros, con su margen de error.
- Los algoritmos tienen que poder implementarse en Python con OpenCV, NumPy y Shapely, sin GPU y sin entrenar modelos.
- Si algo de mi planteamiento está mal enfocado, dilo antes de resolverlo.
- Si no puedes determinar algo con estas imágenes, dilo y di qué haría falta.
