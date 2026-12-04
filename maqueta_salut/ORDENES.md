# Órdenes y mandatos del usuario: lista viva (se repasa ENTERA antes de cada entrega)

Cada orden lleva su fecha y cómo se comprueba. Si una entrega contradice una línea, no sale.
**A** = automática (`auditoria_planos.py` / `coherencia_vistas.py`), **F** = foto (collage o lámina), **M** = revisión manual en la hoja de nudos.

## Método (cómo trabajar)
| # | Orden | Fecha | Control |
|---|---|---|---|
| M1 | Lo nuevo **complementa** lo medido; nunca se pisa un dato comprobado (p. ej. la triangulación A–B–C–D) con una lectura suelta | 25/11 | A (triangulación) |
| M2 | Nada inventado sin datos; el 3D solo lo que se sabe. Los supuestos, marcados como tales en planos e informes | 26/11 | M |
| M3 | Cada duda: aislarla, reunir **todas** las fotos, intentar resolverla; si no, **preguntar con gráfico**, nunca solo con texto | 26/11 | M |
| M4 | Una imagen tiene que coincidir con **todas**: cada cambio se compara con todas las fotos que lo muestran, no solo con una | 26/11, 27/11 | F |
| M5 | Las cámaras ajustadas no valen; se trabaja con proporciones y geometría descriptiva (abatimientos, giros, homografías de planos conocidos) | 26/11 | M |
| M6 | Repasar la conversación y esta lista antes de entregar; leer las marcas del usuario en su contexto | 26/11, 27/11 | esta lista |
| M7 | Una cota, una fuente: ninguna medida definida en dos sitios (p. ej. suelos del barril → `niveles_suelo()`) | 27/11 | A (escalera = forjado) |
| M8 | Alamy manda en la torre en **alturas y posiciones**; en anchos por encima del tambor mandan las otras 5 fotos | 25–26/11 | F (collage Alamy y F09) |
| M9 | **Dos referencias:** toda medida del modelo tiene que encajar con al menos **dos fotos o referencias distintas** (fotos con su propia escala, satélite). Con una sola no se da por buena; si una tercera discrepa, se señala. Control automático: `revision_20.py` → `REVISION_20.md` (20 puntos absolutos). Sustituye a M8 en anchos por encima del tambor (las 5 fotos de la plaza agrandaban la visera por perspectiva) y a la «A–D exacta» | 28/11 | `revision_20.py` |
| M9 | Plano de lugar y entorno: **según la foto histórica (1984)**, no según la actual (vallas, Google) | 26/11, 27/11 | F (F01, F47, F23) |

## Representación
| # | Orden | Fecha | Control |
|---|---|---|---|
| R1 | Normas de Ching y de graficación: solo líneas, sin colores; cortado grueso con trama, visto fino, por encima discontinuo | 26/11 | M |
| R2 | Rampas: contorno y triángulo muy fino, base en el arranque y vértice arriba, sin punto; nunca curvas de nivel | 26/11 | M |
| R3 | Sistema de cotas relacionadas (planta ↔ sección ↔ alzado) y proyecciones de vigas | 26/11 | M |
| R4 | Escalera en planta y sección de ida y vuelta: rellano de vuelta en el cono, rellanos de planta = forjados, paso libre, acaba en la última planta | 26/11, 27/11 | A + M |
| R5 | Carpintería dibujada como en arquitectura (marco, hoja, vidrio, vierteaguas) | 26/11 | M |
| R6 | Textos de los juegos A3/A4 y del plano de lugar en **ucraniano** | 26/11 | A (0 palabras en español) |
| R8 | Sin símbolos repetidos: un solo camión, como referencia de tamaño | 27/11 | M |
| R10 | **Representación gráfica extraordinaria**: ningún rótulo pisa a otro, ni cae sobre líneas, ni se sale de su dibujo o de la hoja. Halo blanco en todos los rótulos. Antes de entregar se revisa cada hoja ampliada, a mano | 27/11 | A (`calidad_grafica.py` → `CALIDAD_GRAFICA.md`, 0 en A3, A4 y lugar) + M |
| R9 | En planta, lo que queda **debajo** de un elemento más alto se oculta: la cubierta del restaurante y la rampa bajo el barril, incluidos sus rótulos. Los rótulos caben en la parte que se ve | 27/11 | M (`laminas.oculta`) |
| R7 | Sin interiores inventados, salvo lo autorizado: núcleo 0,45, pasillo 1,20, muros radiales en el eje de las aletas (solo en planos) | 26/11 | M |

## Edificio: decisiones cerradas (no se pueden perder)
| # | Orden | Fecha | Control |
|---|---|---|---|
| E1 | Planta redonda; 19 módulos; balcones de 1,20 con el suelo a la cota de la habitación | 21/11, 26/11 | A |
| E2 | Sin ángulo de 90° en la parte de atrás; línea posterior paralela al chaflán | 22/11, 25/11, 26/11 | A |
| E3 | X sale de la triangulación (A–B 7,3 · A–C 16,66 · A–D 106,69 · D–C ≤ 1,5 %) | 22/11, 25/11, 26/11 | A |
| E4 | Ala larga recta, sin zapato ni tacón; el muro de ventanas retranqueado 0,80 llega hasta el testero | 22/11, 23/11, 26/11, 27/11 | A |
| E5 | Base de la torre en ángulo recto: fondo plano, vigas rectas, aletas con escalón, 1.ª planta de pavés enrasada, cuello sin losa volada | 26/11 | A + F (collage base) |
| E6 | Escalera: cuña con 16 lamas, cristalera y puerta a la izquierda, muro de coronación sobre el tambor que vierte hacia dentro | 25/11, 26/11 | A + F |
| E7 | Letrero САЛЮТ ×2 en arco y **en volumen**, arriba, alrededor del remate | 22/11, 26/11, 27/11 | A + F |
| E8 | Visera R 12,9 y remate R 5,1 (5 fotos); banda desplazada; remate en el eje | 26/11 | A + F |
| E9 | Concha P2 / G3; giro de 180° en U; techo del restaurante inclinado (no rampa de paso); cristalera bajo el arco: 3 paños | 26/11 | A |
| E10 | Fachada del chaflán plana (sin el «sofito» de los toldos); 5 y pico + 4 y pico ventanas; cristaleras en la PB bajo las dos bandas | 26/11, 27/11 | A |
| E11 | Garaje en la PB del ala corta junto a la medianera, bajo la logia (F72) | 27/11 | A |
| E12 | **Sin fuente** | 27/11 | A |
| E13 | 6 lucernarios pequeños bajo el cuello (≈ 75°), en el camino de la rampa | 26/11 | A |
| E14 | 10 lucernarios del bloque alto: **pirámides** de base cuadrada (1,30 × 1,20, `PIR_*` en el cuadro), junto a la medianera. Colocación **H1, decidida por el usuario (27/11)**: 2 filas de 5 paralelas a la medianera, a tresbolillo (`DUDA8_LUCERNARIOS.png`) | 26/11, 27/11 | F (duda 8) |
| E15 | Gárgolas: una por módulo y planta (solo en planos) | 26/11 | A |

## Entorno (plano de lugar, foto histórica)
| # | Orden | Fecha | Control |
|---|---|---|---|
| L1 | Desde arriba, con el verde exterior según la foto histórica; sin vallas posteriores | 26/11 | F (F47, F01) |
| L2 | Caminos según las marcas verdes del usuario: vial paralelo al ala desde la plaza que **rodea el testero por detrás**, paso transversal a la fachada, senda junto al césped | 26/11 | F (F47) |
| L3 | Recorrido de un vehículo de servicio que pueda maniobrar (dibujado con su barrido) | 26/11 | M |
| L5 | Todo recorrido **empieza y acaba en la vía pública**: que se vea desde dónde llega el vehículo. Entra por la calle Ivana Mazepy y cruza la plaza, que está abierta a la calle (F14, F01). El tramo del patio, sin foto, va a trazos con «?» | 27/11 | M (`ACCESO_VEHICULO.png`) |
| L4 | Nada de la foto actual (Google) que contradiga la histórica | 27/11 | F |

## Molde
| # | Orden | Fecha | Control |
|---|---|---|---|
| D1 | Versión paralela del volumen para molde de silicona y colada de hormigón, con el detalle que tenga sentido a 15 cm | 27/11 | A (`molde_stl.py`) |
| D2 | A proveedores se les comparte **solo** STL de baja resolución (el modelo entero o las dos piezas A y B) de la carpeta «Stl salyt» de Drive (enlace de solo lectura). **27/11: el usuario autoriza que yo escriba por él en Etsy**, solo con los textos de `PROVEEDORES_MOLDES.md` y para pedir presupuestos; hace falta su ordenador conectado para usar su sesión de Etsy | 27/11 | M |
| D3 | Ningún STL sale sin pasar `stl_limpio.comprobar`: estanco, 0 aristas no manifold, 0 abiertas, volumen igual al original | 27/11 | A (`molde_stl.py`, `vistas3d.py`) |
| D4 | **Maqueta desmontable**: el tambor (toda la torre redonda) es una pieza con un cilindro que baja y encaja en un hueco circular de la base. Cuatro modelos: original, menos detalle, original desmontable, menos detalle desmontable. **Primero el plano de la división para que el usuario lo repase (`DESMONTABLE_DIVISION.png`); los modelos, después de su visto bueno** | 28/11 | M (aprobación del plano) |
| D5 | **Solo cuentan dos archivos, los dos a 1:300 y con las dos partes (base y tambor) dentro, separadas**: uno con todo el detalle y otro para el molde de silicona y microcemento. En el de molde **solo cambia lo que no se puede desmoldar** (barandillas fuera; quizá nada más) y las letras van pegadas al cilindro. Antes de entregarlos se mide el propio archivo contra el cuadro de cotas × 1000/300. Viven en `FINAL_1-300/`; todo lo demás es de trabajo o histórico | 04/12 | A (`comprobar_medidas.py` → `MEDIDAS_1-300.md`) |

## Correo, permisos y compras
| # | Orden | Fecha | Control |
|---|---|---|---|
| C1 | **Correo permitido sin pedir permiso cada vez** (Gmail del usuario): solo para pedir presupuestos o información a proveedores, con los textos de `PROVEEDORES_MOLDES.md` y `MENSAJES_PROVEEDORES.md` y los adjuntos de D2 (STL de baja resolución). El usuario está cansado de aprobar cada envío | 30/11 | M |
| C2 | **Prohibido comprar**: no pagar, no aceptar un presupuesto, no confirmar ni lanzar un pedido, no meter tarjeta ni datos de pago, no «Comprar/Pedir ahora», no suscripciones. Un correo nunca puede comprometer una compra. Si una web o un proveedor pide confirmar, **se para** y se avisa al usuario con precio, plazo y enlace; compra siempre el usuario | 30/11 | M |
| C3 | **Instrucciones claras** al usuario: una acción por línea, con el nombre del sitio o chat y la acción; sin párrafos largos ni conceptos sin explicar. Cada correo enviado se cuenta después en una línea: a quién, qué pedía, qué adjuntaba | 30/11 | M |
