# Correcciones de Pablo: catálogo y cómo comprobarlas solas

Fecha: 07/12/2026. El mismo contenido, para programas, está en `producto/proceso/correcciones.json` (un objeto por corrección, con los mismos identificadores).




## Qué corre ya solo (07/12/2026)

Las 82 correcciones tienen su comprobación o dicen por qué no se pueden convertir en una (lo vigila
`test_M5_cada_correccion_de_pablo_tiene_su_comprobacion_o_dice_por_que_no`, en `specs/pruebas/test_M_memoria.py`):

- **42 corren ya en la puerta** (`proceso/comprobaciones.py`, `proceso/examen.py` y `proceso/puerta.py`); las veces que Pablo las dijo suman 249 de 431. Tres son nuevas del 07/12: `alturas_libres` (C10), `fuentes_sin_fecha` (C57) y `archivo_entregado` (C80). Varias solo «en parte»: se dice qué falta.
- **11 las vigila una prueba de los specs**, que casi siempre hoy falla a propósito, hasta que se implemente lo que pide; suman 57 veces.
- **29 no se pueden convertir en comprobación**, cada una con su porqué (`no_convertible_porque`); suman 125 veces. Unas son forma de trabajar, de un solo edificio o de juicio; otras no se pueden hoy porque falta un dato en los archivos del edificio, y se dice cuál.

Se pasan todas con `python -m proceso.puerta`.

### En la puerta

| N.º | Veces | Comprobación |
|---|---|---|
| C01 | 17 | cobertura_de_fotos |
| C02 | 14 | formas_inventadas, vistas_sin_escala |
| C03 | 14 | peticiones_a_pablo (y el buscaminas ya no lo pide) |
| C04 | 12 | partes_sin_volumen |
| C07 | 11 | proceso/puerta.py; test_E1_6_no_se_publica_sin_la_puerta_en_verde (spec E1, hoy falla hasta que se implemente) |
| C09 | 10 | piezas_que_se_cruzan |
| C10 | 9 | alturas_libres (lo que se puede ver sin saber el uso: entre 0,3 y 2,1 m libres bajo una cara horizontal; las pendientes y los petos necesitan un campo «uso» que no existe) |
| C12 | 9 | escala_con_objetos, vistas_sin_escala (y al_tablero/buscaminas ya no usan personas con Google) |
| C13 | 9 | alzados_devueltos (en parte) |
| C14 | 9 | textos_para_pablo (y lo que se enseña ya dice los planos por su nombre) |
| C15 | 9 | historial del examen: parar si en tres intentos no mejora; test_E7_4_la_regla_de_los_tres_intentos y test_E7_2_un_intento_que_no_cambia_el_volumen_no_cuenta (spec E7, hoy falla hasta que se implemente) |
| C18 | 8 | bordes_de_fotos, barrido_entre_formas |
| C19 | 8 | bordes_a_ojo |
| C20 | 8 | alzados_devueltos, en parte: un quiebro que ninguna vista pide falla si se aparta de lo trazado más de 0,30 m (o el 1,5 %); los más pequeños todavía no |
| C21 | 8 | textos_para_pablo |
| C22 | 8 | huecos_iguales |
| C25 | 7 | cobertura_de_fotos y test_E1_3_pieza_sin_ningun_borde_comparado_falla (spec E1, hoy falla hasta que se implemente), en parte: cada pieza contra todas las fotos que la ven; la fracción de aristas emparejadas en cada foto todavía no |
| C26 | 6 | angulos_por_defecto |
| C28 | 6 | alzados_devueltos |
| C29 | 6 | alzados_devueltos, en parte: si una vista corta una medida que otra vista da más grande, el volumen no llega a lo trazado y falla por encima de 0,30 m (o el 1,5 %) |
| C34 | 5 | barrido_entre_formas |
| C37 | 5 | vistas_sin_escala (cada vista dice de dónde sale su escala) y test_E4_3_un_fondo_mal_puesto_falla_con_su_numero (spec E4, hoy falla hasta que se implemente) |
| C38 | 5 | fotos_independientes, en parte: lo que sale de un solo plano acotado queda en aviso hasta que otra fuente lo compruebe |
| C39 | 5 | fuente_elegida |
| C49 | 4 | bordes_de_fotos (esquinas) |
| C50 | 3 | alzados_devueltos (en parte) |
| C54 | 3 | cobertura_de_fotos, cerradas |
| C55 | 3 | escalones_dudosos |
| C56 | 3 | detalle_antes_que_cuerpo |
| C57 | 3 | fuentes_sin_fecha |
| C60 | 3 | anillos_de_fotos (si los anillos admiten dos cámaras, pide de qué lado está hecha la foto) y test_E2_6_sin_rumbo_no_se_pone_uno_por_defecto (spec E2, hoy falla hasta que se implemente) |
| C61 | 3 | rotulos |
| C62 | 2 | valores_sin_fuente |
| C63 | 2 | cuerpos_sueltos y archivo_3d (que cierre) |
| C65 | 2 | lo_que_se_ve (en una foto oblicua, cada trazo contra el borde que se ve desde su cámara) y test_E4_1_una_pieza_redonda_sin_camara_falla (spec E4, hoy falla hasta que se implemente); en planta, frontal y lateral no puede pasar: cada trazo solo da los dos ejes de su vista |
| C67 | 2 | apoyo |
| C69 | 2 | margen_por_defecto |
| C74 | 2 | fotos_independientes y test_E6_3_una_foto_que_toma_el_cero_de_otra_no_la_comprueba (spec E6, hoy falla hasta que se implemente) |
| C75 | 1 | alzados_devueltos (la silueta de cada pieza en cada vista, no una cota suelta); lo transparente no se modela macizo |
| C77 | 1 | barrido_entre_formas y formas_inventadas: la cadena elige formas generales; nunca un barrido entre secciones distintas |
| C78 | 1 | test_A2_2_descarta_el_otro_edificio_y_dice_por_que (spec A2, hoy falla hasta que se implemente); cobertura_de_fotos solo cuenta las fotos con es_el_edificio «si» |
| C80 | 1 | archivo_entregado |

### Con una prueba de los specs (casi todas hoy fallan a propósito)

| N.º | Veces | Prueba |
|---|---|---|
| C05 | 12 | test_E8_1_con_datos_buenos_sale_el_edificio (spec E8, hoy falla hasta que se implemente) y test_A1_7_los_edificios_reales_pasan_por_el_mismo_camino (spec A1, hoy falla hasta que se implemente); además expediente/tests/test_generalidad.py: ningún nombre de edificio en el código general |
| C06 | 11 | test_A3_4_lo_que_lee_entra_en_el_camino_y_la_puerta_lo_usa (spec A3, hoy falla hasta que se implemente), en parte: las plantas contadas en las fotos contra el volumen; balcones, lamas y huecos por fila todavía no |
| C08 | 10 | test_M5_cada_correccion_de_pablo_tiene_su_comprobacion_o_dice_por_que_no (spec M: cada corrección tiene su comprobación y la puerta las pasa en cada vuelta) y test_E8_2_con_un_dato_estropeado_la_puerta_se_pone_en_rojo (spec E8, hoy falla hasta que se implemente) |
| C17 | 9 | test_M5_cada_correccion_de_pablo_tiene_su_comprobacion_o_dice_por_que_no (la lista de correcciones con su comprobación o su porqué) y test_M2_5_cada_pregunta_a_pablo_tiene_respuesta_o_sigue_pendiente (spec M, hoy falla hasta que se implemente) |
| C47 | 4 | test_A5_1_el_mapa_dice_lo_mismo_que_el_codigo (spec A5, hoy falla hasta que se implemente) |
| C53 | 3 | test_E1_6_la_puerta_deja_su_resultado_con_la_huella y test_E1_6_no_se_publica_sin_la_puerta_en_verde (spec E1, hoy falla hasta que se implemente); test_A1_3_un_archivo_tocado_a_mano_no_se_entrega (spec A1, hoy falla hasta que se implemente) |
| C64 | 2 | test_E3_1_un_estiramiento_escrito_a_mano_falla (spec E3, hoy falla hasta que se implemente) y test_E5_3_los_puntos_con_los_que_se_situa_la_camara_no_cuentan_como_prueba (spec E5, hoy falla hasta que se implemente) |
| C66 | 2 | test_E4_2_con_el_fondo_de_cada_cosa_la_torre_mide_30_m (spec E4, hoy falla hasta que se implemente), en parte: cada medida a la profundidad de lo que se marca |
| C72 | 2 | test_A1_2_de_punta_a_punta_sin_tocar_nada_a_mano (spec A1, hoy falla hasta que se implemente) y test_A3_4_lo_que_lee_entra_en_el_camino_y_la_puerta_lo_usa (spec A3, hoy falla hasta que se implemente) |
| C79 | 1 | test_E8_1_con_datos_buenos_sale_el_edificio (spec E8, hoy falla hasta que se implemente): el edificio inventado sale solo de fotos, sin vídeo |
| C81 | 1 | test_E3_3_un_recorte_va_al_margen (spec E3, hoy falla hasta que se implemente) |

### No se pueden convertir en comprobación

| N.º | Veces | Por qué |
|---|---|---|
| C11 | 9 | Hoy no se puede convertir: tres_vistas.json no dice qué pieza es un saliente o un retranqueo ni de qué vista sale su fondo; cuando lo diga, se compara con una medida de perfil. |
| C16 | 9 | La lámina la dibuja un solo programa (tres_vistas.lamina), igual para todos los edificios, que ya usa solo líneas negras y grises; lo que falta (discontinuas, ocultar, rampas) es trabajo de ese programa, no un fallo de un edificio que se pueda comprobar. |
| C23 | 7 | Hoy no se puede convertir: los huecos se trazan donde los ve la foto o el plano, y ningún archivo guarda los tramos de muro liso ni series repartidas por regla con que compararlos. |
| C24 | 7 | Saber si algo ya existe antes de hacerlo pide criterio (si dos herramientas hacen lo mismo); es forma de trabajar, no un fallo del volumen. |
| C27 | 6 | Hoy no se puede convertir con el camino vivo: tres_vistas.json no guarda las reglas «centrado» ni «apoya sobre» con su comprobación; solo las tiene el tablero antiguo, que la puerta no debe mezclar (E1). |
| C30 | 6 | El producto no hace planos de lugar, así que no hay nada que comprobar. |
| C31 | 6 | Qué es cada pieza del Salut es un hecho de un solo edificio y no sale de la geometría; lo general lo vigilan alturas_libres (que se pueda usar) y partes_sin_volumen (que esté lo que enseñan las fotos). |
| C32 | 5 | Hoy no se puede convertir: las relaciones vistas (hechos «relacion» de fuentes.json) nombran partes en palabras que no se emparejan con las piezas del volumen. |
| C33 | 5 | Hoy no se puede convertir: hace falta el estado de la vuelta anterior, que nadie guarda; cuando el camino (A1) guarde la huella de cada etapa, se podrá comparar. |
| C35 | 5 | Plantear hipótesis y elegir entre ellas es trabajo del método, no un fallo que se vea en el volumen; hoy no hay ninguna mina que genere hipótesis solas que se pueda comprobar. |
| C36 | 5 | Es forma de trabajar: no hay un diario de pasos del camino vivo que un programa pueda revisar; lo que sí corre es la puerta, que contrasta cada versión entera. |
| C40 | 5 | El producto no divide el modelo en piezas para imprimir, así que no hay ningún plano de corte que comprobar. |
| C41 | 4 | Es forma de trabajar (primero apuntar todas las diferencias y luego corregir); la puerta ya da todas las diferencias de una vez, pero el orden de trabajo no lo puede ver un programa. |
| C42 | 4 | Las capturas marcadas por Pablo no están en el repositorio y asignar cada marca a una pieza y a una acción pide leerla con criterio. |
| C43 | 4 | El producto solo hace volúmenes macizos y huecos como rectángulos, sin grosor de muro ni carpintería: no hay nada que comprobar. |
| C44 | 4 | El producto no modela escaleras ni interiores: no hay nada que comprobar. |
| C45 | 4 | Hoy no se puede convertir: ningún archivo distingue un croquis de Pablo de otra fuente; si una medida de croquis entra como supuesta, la pesa supuestos_que_pesan. |
| C46 | 4 | Es una regla del agente buscador (A2), que hoy está desconectado del camino: no hay una búsqueda por edificio que comprobar hasta que A2 entregue fuentes.json. |
| C48 | 4 | Es un hecho de un solo edificio; lo general lo vigilan formas_inventadas (lo que ninguna foto enseña) y fotos_independientes (lo que sale solo de un plano). |
| C51 | 3 | La lámina de hoy (tres_vistas.lamina) dibuja una sola sección donde dice tres_vistas.json; elegir las secciones es trabajo de ese programa, no un fallo de un edificio que se pueda comprobar. |
| C52 | 3 | La lámina la compone un solo programa con la misma escala para todas las vistas; es una prueba de ese programa, no una comprobación que dependa del edificio. |
| C58 | 3 | Es una regla de la selección del agente buscador (A2), que hoy está desconectado: su selección no entra en el camino. |
| C59 | 3 | Que la pantalla se entienda lo dice quien la usa; no lo puede decir un programa. |
| C68 | 2 | Hoy no se puede convertir: nadie marca en las fotos las zonas de toldos, coches o árboles, y el algoritmo entrenado no tiene esas clases. |
| C70 | 2 | Es una prueba de punta a punta (quitar una foto al edificio inventado y que salga el resto) que necesita el camino de A1; hoy no hay nada por edificio que comprobar. |
| C71 | 2 | Hoy no se puede convertir: tres_vistas.json no dice qué pieza va pegada a la cara de otra redonda. |
| C73 | 2 | Es una definición del producto, no un fallo medible. |
| C76 | 1 | Los alzados de la lámina los dibuja un solo programa con líneas (siluetas), nunca como imagen del 3D; no depende del edificio. |
| C82 | 1 | Es una regla para cuando se retira código: cada retirada se prueba con el examen y las comprobaciones antes y después (como test_A4_2_unir_las_camaras_no_cambia_ningun_pixel); no es un fallo del volumen. |

### Lo que encontró el examen y ninguna comprobación veía (X1–X4, 07/12/2026)

El primer Salut sacado a ciegas por el método dio un 60 % de solape con la maqueta (hace falta un 85 %). Las comprobaciones de
entonces solo cazaban cosas menores. Lo que de verdad lo hundía no lo veía ninguna, así que se convierte en programa y en
comprobaciones que corren en todos los edificios:

| N.º | Qué pasó | Qué hace ahora el programa |
|---|---|---|
| X1 | El volumen se dibujaba sobre la foto pieza a pieza, entero, aunque desde abajo un peto o una visera tapen parte. Al ajustar la pieza a lo que se ve, sale más baja de lo que es | Desde la cámara de la foto, lo tapado se tapa (`lo_que_ve_la_camara`). Cada trazo se compara con el borde que se VE (`lo_que_se_ve`) |
| X2 | Todas las alturas salían de una sola postal. La «otra foto» que las comprobaba tomaba la escala de la primera y estaba hecha desde el mismo sitio | `fotos_independientes`: hace falta otra foto, desde otro sitio y con su propia escala. Dice también cuándo una escala dice venir de Google y sale de otra foto |
| X3 | Piezas cuyo final era el borde de la foto («la cúpula era el borde de la postal») | `trazos_en_el_borde`: un final cortado por la foto no está medido |
| X4 | Un 15 % del volumen colgaba de fondos y corrimientos supuestos | `supuestos_que_pesan`: más de un 10 % falla |

Además: en una foto hecha desde cerca, un trazo puede decir a qué fondo está y se pasa a metros solo, sin construirlo a mano.

## Resumen

- **82 correcciones distintas**, sacadas de 431 veces que Pablo las dijo (se cuentan mensajes distintos; varias correcciones pueden salir del mismo mensaje).
- **74 se pueden comprobar solas** con datos que el producto ya tiene o con un campo pequeño que falta (se dice cuál en cada una). **8 no**, y en cada una se dice por qué.
- **21 son de proceso** (cómo se trabaja con Pablo y con el programa).
- **2 son solo de un edificio** (hechos del Salut que no se pueden convertir en regla; no se toca el edificio).
- Por tipo: proceso (cómo se trabaja) 21, volumen 17, medidas 16, fuentes 13, representación (cómo se dibuja) 9, vistas (foto, alzados y volumen entre sí) 6.
- **Lo que ya está hecho**, al día, en «Qué corre ya solo»: 42 en la puerta, 11 con una prueba de los specs y 29 que dicen por qué no se pueden convertir.

Las diez que más se repiten:

1. **C01 · Comparar con todas las fotos, no con una**: 17 veces.
1. **C02 · Piezas, huecos y líneas que ninguna foto enseña**: 14 veces.
1. **C03 · Pedir a Pablo lo que ya dio o lo que se puede sacar solo**: 14 veces.
1. **C04 · Faltan partes y detalle que las fotos enseñan**: 12 veces.
1. **C05 · Un método, no un edificio**: 12 veces.
1. **C06 · Número de elementos repetidos**: 11 veces.
1. **C07 · Pablo no es el control de calidad**: 11 veces.
1. **C08 · Errores corregidos que vuelven**: 10 veces.
1. **C09 · Cómo se juntan los volúmenes**: 10 veces.
1. **C10 · Que el edificio se pueda usar**: 9 veces.

## De dónde sale

- La conversación de la semana del Salut (21/11–01/12), entera: los 454 mensajes de Pablo y las respuestas en que se reconocía un fallo. La exportación no trae algunos mensajes que Pablo mandó mientras se trabajaba; se han recuperado de los resúmenes de sesión que la propia conversación incluye (se citan como «resumen del …»).
- Los 197 mensajes de Pablo en este proyecto (29/11–06/12) y los que mandó después, hasta el 07/12 (leídos del historial de la sesión). Las claves que pegó por error no se han copiado en ningún sitio.
- En `maqueta_salut/`: REVISION, REVISION_20, REVISION_GENERAL, FALLOS_30, CRITERIOS, REPASO_26NOV, PASADA_1 a PASADA_15, COHERENCIA, COHERENCIA_VISTAS, CALIDAD_GRAFICA, REPRESENTACION, METODO_COMPROBACION, METODO_GENERATRICES, METODO_VERIFICACION y HANDOVER_HOTEL_SALUT; además ORDENES, RONDA_ABSOLUTA y PENDIENTES_LOTE, que recogen órdenes de Pablo.
- `producto/docs/RELEVO.md` (apartados 2 y 7), `CLAUDE.md` y, para saber con qué datos se puede comprobar, `proceso/tres_vistas.py`, `cadena.py`, `tablero.py`, `bordes.py`, `comparar_foto.py`, `comprobaciones.py`, `puerta.py` y `examen.py`.
- En «de dónde», `conversacion_completa.md` es la conversación de la semana del Salut (la que subió Pablo) y `mensajes_pablo.txt` sus mensajes en este proyecto; los demás archivos llevan su carpeta.
- «Veces» cuenta los mensajes distintos de Pablo en que aparece la corrección (con su fecha en «de dónde»); los documentos se citan aparte y no suman. Los umbrales nuevos son de partida y se dicen como tales.

## Tabla

| Id | Corrección | Veces | Tipo | Se comprueba sola | Solo un edificio | Ya hay algo |
|---|---|---|---|---|---|---|
| C01 | Comparar con todas las fotos, no con una | 17 | vistas | sí | no | no |
| C02 | Piezas, huecos y líneas que ninguna foto enseña | 14 | volumen | sí | no | en parte |
| C03 | Pedir a Pablo lo que ya dio o lo que se puede sacar solo | 14 | proceso | sí | no | no |
| C04 | Faltan partes y detalle que las fotos enseñan | 12 | volumen | sí | no | no |
| C05 | Un método, no un edificio | 12 | proceso | sí | no | en parte |
| C06 | Número de elementos repetidos | 11 | volumen | sí | no | no |
| C07 | Pablo no es el control de calidad | 11 | proceso | sí | no | en parte |
| C08 | Errores corregidos que vuelven | 10 | proceso | sí | no | en parte |
| C09 | Cómo se juntan los volúmenes | 10 | volumen | sí | no | no |
| C10 | Que el edificio se pueda usar | 9 | volumen | sí | no | no |
| C11 | Vuelos, retranqueos y salientes | 9 | medidas | sí | no | no |
| C12 | De dónde sale la escala | 9 | medidas | sí | no | en parte |
| C13 | Proporciones entre partes | 9 | medidas | sí | no | no |
| C14 | Preguntar con gráfico y consecuencias | 9 | proceso | sí | no | no |
| C15 | Parar lo que no mejora | 9 | proceso | sí | no | sí |
| C16 | Dibujar como un arquitecto | 9 | representacion | sí | no | no |
| C17 | Órdenes apuntadas y no aplicadas | 9 | proceso | sí | no | no |
| C18 | Bordes rectos y curvos en las fotos | 8 | vistas | sí | no | sí |
| C19 | Comparar en la cámara de la foto, no lado a lado | 8 | vistas | sí | no | no |
| C20 | Zapatos, tacones, mordidas y caras de más | 8 | volumen | sí | no | no |
| C21 | Hablar claro | 8 | proceso | sí | no | no |
| C22 | Tamaño y paso de los elementos repetidos | 8 | medidas | sí | no | no |
| C23 | Dónde van los huecos a lo largo de la fachada | 7 | volumen | sí | no | no |
| C24 | Rehacer lo que ya existía | 7 | proceso | no | no | no |
| C25 | Sacar toda la información de cada foto | 7 | fuentes | sí | no | no |
| C26 | Ángulos de 90° por defecto | 6 | medidas | sí | no | en parte |
| C27 | Cuerpos desplazados o centrados | 6 | medidas | sí | no | no |
| C28 | El volumen devuelve sus vistas | 6 | vistas | sí | no | sí |
| C29 | Una medida, la misma en todas las vistas | 6 | vistas | sí | no | no |
| C30 | Plano de lugar | 6 | representacion | no | no | no |
| C31 | Qué es cada pieza (hecho del Salut) | 6 | volumen | no | sí | no |
| C32 | Paralelas, perpendiculares y simetrías vistas | 5 | medidas | sí | no | no |
| C33 | No pisar un dato comprobado con una lectura suelta | 5 | medidas | sí | no | en parte |
| C34 | Lo que es recto en las vistas sale recto | 5 | vistas | sí | no | en parte |
| C35 | Decidir comparando hipótesis | 5 | proceso | sí | no | no |
| C36 | Descubrir un poco, comprobar, y otra vez | 5 | proceso | sí | no | no |
| C37 | Medir con geometría descriptiva | 5 | medidas | sí | no | no |
| C38 | Maquetas y proyecto frente a lo construido | 5 | fuentes | sí | no | en parte |
| C39 | Elegir la mejor fuente para cada dato | 5 | fuentes | sí | no | en parte |
| C40 | Cortar el modelo para imprimir | 5 | volumen | sí | no | no |
| C41 | Corregir sobre la marcha | 4 | proceso | sí | no | no |
| C42 | Leer todas las marcas de Pablo | 4 | proceso | sí | no | no |
| C43 | Muros con grosor y ventanas bien dibujadas | 4 | representacion | no | no | no |
| C44 | Escaleras bien dibujadas y que funcionen | 4 | representacion | no | no | no |
| C45 | Los croquis dan relaciones, no medidas | 4 | fuentes | sí | no | no |
| C46 | Buscar también planos, en varios idiomas | 4 | fuentes | sí | no | no |
| C47 | El diagrama de arquitectura manda | 4 | proceso | sí | no | no |
| C48 | La fuente del Salut | 4 | fuentes | no | sí | no |
| C49 | Esquinas rectas que salen en diagonal | 4 | volumen | sí | no | no |
| C50 | Anchos distintos y plantas retranqueadas | 3 | volumen | sí | no | no |
| C51 | Secciones por los sitios que importan | 3 | representacion | sí | no | no |
| C52 | Vistas alineadas y cotas compartidas en las láminas | 3 | representacion | sí | no | no |
| C53 | Entregar láminas antiguas | 3 | proceso | sí | no | no |
| C54 | Dos referencias independientes | 3 | medidas | sí | no | en parte |
| C55 | Escalones que no existen | 3 | volumen | sí | no | no |
| C56 | De lo grande a lo pequeño | 3 | proceso | sí | no | en parte |
| C57 | La época de cada foto | 3 | fuentes | sí | no | en parte |
| C58 | Entre 30 y 50 fotos buenas | 3 | fuentes | sí | no | no |
| C59 | Una pantalla que sirva para cualquier edificio | 3 | representacion | no | no | no |
| C60 | Situar las fotos con lo que no se repite | 3 | fuentes | sí | no | no |
| C61 | Rótulos que se pisan o se salen | 3 | representacion | sí | no | en parte |
| C62 | Números sin origen | 2 | medidas | sí | no | no |
| C63 | Piezas sueltas y malla rota | 2 | volumen | sí | no | en parte |
| C64 | Fotos deformadas y cámaras sin comprobar | 2 | fuentes | sí | no | no |
| C65 | Una foto solo mide lo que ve de perfil | 2 | medidas | sí | no | no |
| C66 | Cuerpos redondos en perspectiva | 2 | medidas | sí | no | no |
| C67 | Lo que va encima tiene que caber en lo de abajo | 2 | volumen | sí | no | no |
| C68 | Toldos, coches y árboles no son edificio | 2 | fuentes | sí | no | no |
| C69 | Cada medida con su margen | 2 | medidas | sí | no | no |
| C70 | No pararse por una foto que falta | 2 | proceso | sí | no | no |
| C71 | Lo pegado a una superficie curva sigue la curva | 2 | volumen | sí | no | no |
| C72 | Resultados que no llegan al volumen | 2 | proceso | sí | no | no |
| C73 | El producto es el volumen medible | 2 | proceso | no | no | no |
| C74 | Que no contradiga no es que confirme | 2 | medidas | sí | no | en parte |
| C75 | Lo transparente no es macizo | 1 | volumen | sí | no | no |
| C76 | Alzados dibujados, no imágenes del 3D | 1 | representacion | sí | no | no |
| C77 | Formas geométricas, no piezas a medida | 1 | volumen | sí | no | no |
| C78 | Fotos de otros edificios | 1 | fuentes | sí | no | no |
| C79 | Que funcione sin vídeo | 1 | proceso | sí | no | no |
| C80 | Medir el archivo que se entrega | 1 | medidas | sí | no | en parte |
| C81 | Preparar bien el material | 1 | fuentes | sí | no | no |
| C82 | Retirar herramientas que hacían falta | 1 | proceso | sí | no | no |

## Las correcciones, de la más repetida a la menos

### C01 · Comparar con todas las fotos, no con una (17 veces)

- **Qué corrigió:** Cada cambio se comparaba con una o dos fotos (la última recibida, o la misma de la que salió el dato) o solo con los otros planos, y no con todas las fotos que enseñan esa parte; Pablo encontraba los fallos en las demás.
- **Fallo de método:** La comprobación cubría lo que Pablo señalaba, no el edificio: lo que no tenía un número no se comprobaba y las fotos que llegaban después no se cruzaban con lo ya dibujado.
- **Regla:** Cada pieza se compara con todas las fuentes que la ven, en cada vuelta. Basta una que no cuadre para que la pieza no esté bien.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada pieza del tablero: lista de imágenes de fuentes.json con es_el_edificio = «si» y esa pieza en «partes». Para cada imagen tiene que haber, en la misma vuelta, un resultado guardado: borde a borde (bordes_fotos.json → «bordes» de cadena.json), lectura como alzado o abatimiento, o cocientes (C13 «proporciones entre partes»). Cobertura = imágenes comparadas / imágenes que la ven, y tiene que ser 100 %. Una sola comparación con diferencias (bordes con «diferencias», cocientes fuera de ±3 %) deja la pieza en NO. Se recalcula entera en cada vuelta, también con las fotos viejas cuando cambia algo. Hoy no existe: es la matriz de zonas × fotos del Salut (MATRIZ_ZONAS_FOTOS_v2) convertida en programa.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 13:32 («tú no compruebas todo con todo»), 22/11 14:35, 22/11 16:20 («compara todas las fotos con todas las distancias de todos los alzados»), 22/11 16:50, 23/11 01:18 («coge un alzado y compáralo con todas las fotos en las que salga»), 23/11 01:29, 25/11 (resumen del 26/11: «marca medidas en comparación también con esta imagen»), 25/11 15:17, 25/11 15:58, 25/11 (resumen del 26/11: «¿tú no tienes todas las fotos?»), 26/11 14:38 (resumen del 27/11: «una imagen tiene que coincidir con todas»), 27/11 01:40 («nunca comparas lo nuevo con todo»), 27/11 (resumen del 27/11: «¿no tenemos 3 o 4 fotos para ver esa parte?»), 28/11 12:35 («comprueba desde el principio»). mensajes_pablo.txt (producto): 04/12 13:00, 04/12 13:01 («¿por qué veo solo 3 fotos?»), 04/12 16:10. maqueta_salut/ORDENES.md M4; maqueta_salut/METODO_COMPROBACION.md; maqueta_salut/RONDA_ABSOLUTA.md §6; maqueta_salut/METODO_VERIFICACION.md; maqueta_salut/PASADA_9.md.

### C02 · Piezas, huecos y líneas que ninguna foto enseña (14 veces)

- **Qué corrigió:** Se metieron en el modelo y en los planos piezas, huecos y líneas que ninguna foto enseña: ventanas a lo largo de toda un ala, un volumen hundido, un semicírculo, una cristalera metida, una ventana bajo la rampa, interiores y lucernarios colocados a ojo.
- **Fallo de método:** Rellenar lo que no se ve con suposiciones, sin marcarlas, y dibujarlas igual que lo medido.
- **Regla:** Nada sin fuente. Lo supuesto se dice en cada vuelta, no entra en el volumen firme y se dibuja distinto (discontinuo o gris).
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Recorrer tres_vistas.json: cada pieza, hueco, recorte y línea tiene que usar al menos un trazo cuya vista tenga «fuente» existente en fuentes.json (con es_el_edificio = «si»), planos.json o google_earth.json, y no estar marcado «construido» ni «SUPUESTO». Salida: lista de elementos sin fuente; para enseñar, 0 sin fuente o todos dibujados como supuestos. Además, en cada foto con cámara, las aristas del volumen que caen a más de 4 px de cualquier borde de la foto en una zona donde la foto ve otra cosa (cielo, paño liso) se listan como posible pieza inventada. Ya existe en parte: proceso/comprobaciones.py → formas_inventadas (solo avisa de los trazos marcados «construido» o «SUPUESTO»; no ve lo que nadie marcó).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 11:50 («¿de dónde te sacas las ventanas en toda la longitud, el volumen hundido, la forma de la rampa?»), 22/11 12:19 (un «zapato» puesto para igualar la sección), 25/11 12:24 (un semicírculo de 2 m que no sale en ningún otro dibujo), 25/11 (resumen del 26/11: «las partes inventadas tienen que dar lógica a las que conocemos»), 25/11 (resumen del 26/11: «del exterior no te inventes»), 25/11 17:38 («el 3D solo de lo que sabemos claro»), 26/11 08:22 («no inventes nada que no esté basado en datos; los lucernarios los pones donde quieres»), 26/11 09:37 (una línea que no existe), 26/11 09:55 (un círculo inventado en el dibujo), 27/11 01:40 (la fuente: «un círculo y ya está»), 27/11 01:47 (lucernarios colocados «como te sale»), 27/11 (resumen del 27/11: «para llorar esta colocación»), 28/11 12:27 (una cristalera metida dentro que no existe), 28/11 12:35 (una ventana bajo la rampa; líneas como de un volumen que no está). maqueta_salut/ORDENES.md M2; maqueta_salut/RONDA_ABSOLUTA.md §14 (glorieta inventada); producto/docs/RELEVO.md §7.

### C03 · Pedir a Pablo lo que ya dio o lo que se puede sacar solo (14 veces)

- **Qué corrigió:** Se le pedían a Pablo medidas, fotos, decisiones o pasos que ya estaban en lo que él había dado o que el programa podía sacar solo, incluso para tapar un fallo del modelo.
- **Fallo de método:** Devolverle el trabajo al usuario en vez de buscar en sus mensajes, capturas, medidas de Google Earth y fuentes; pedir más material cuando el fallo es del programa.
- **Regla:** Antes de pedir nada se busca en lo que ya dio y en las fuentes; solo se pide lo que no está en ninguna, diciendo exactamente qué. Nunca se piden fotos para tapar un fallo del programa.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Antes de que salga una petición para Pablo (jugadas.json o encargos.json dirigidos a él), el buscaminas mira: si la variable ya tiene medida en el tablero; si cadena.fuentes_para_vista da alguna fuente para esa pieza y vista; si hay una medida en google_earth.json; si hay una imagen subida por Pablo que la vea. Si hay algo, la petición se bloquea y pasa a ser tarea del programa. Y si una comprobación falla en una pieza cuyas variables están «cerradas» (datos suficientes), queda prohibido pedir más fotos de esa pieza: el fallo es del programa. Prueba: 0 peticiones bloqueables en encargos.json.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 13:08 («yo no tengo nada más que las fotografías: tienes todo»), 22/11 16:28 («¿podrías resolver tú la pregunta mirando estas dos fotografías?»), 22/11 17:48 («esa imagen no la tengo; no te puede parar»), 22/11 22:42 («no puedo darte esas medidas, las tienes que sacar tú, como si trabajases para mí»), resumen del 23/11 («no me preguntes si puedes pasar de fase»), 25/11 02:47 («mándalo todo»), 28/11 11:36 («¿por qué esto no lo puedes hacer tú?»), 28/11 12:16 («eres el dueño de las holguras, de los planos: ¿qué tengo que hacer yo?»). mensajes_pablo.txt (producto): 29/11 12:42 («tienes que tener todas las fotos: tú las numeraste»), 01/12 06:29 («el agente no tiene que preguntarme qué quiero»), 01/12 16:48 («la visera tiene que ser medida y puesta por ti»), 01/12 18:03 («¿le pides al usuario que vaya a hacer las fotos y lo dibuje a mano?»), 05/12 22:02 («tú tienes que hacer tu trabajo; ¿ahora libros y fotos antiguas?»), 06/12 22:16 («ya tienes las medidas de Google Maps»). CLAUDE.md reglas 3 y 4; producto/docs/RELEVO.md §2; maqueta_salut/HANDOVER_HOTEL_SALUT.md. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C04 · Faltan partes y detalle que las fotos enseñan (12 veces)

- **Qué corrigió:** Faltaban partes enteras (una tercera estructura, la base del tambor, una puerta, una cristalera) y el volumen se quedaba en bloques cuando las fotos daban huecos, bordes y escaleras.
- **Fallo de método:** Dar el volumen por terminado sin mirar qué enseñan las fotos que no está, y quedarse en el volumen fundamental pudiendo bajar a huecos y detalles.
- **Regla:** Todo lo que una foto enseña del edificio está en el volumen, hasta el nivel de detalle que permiten las fotos.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** (1) En cada foto con cámara: silueta del edificio en la foto (trazada o marcada por el lector) menos silueta del volumen dibujado con esa cámara (comparar_foto.silueta) = lo que falta; si es más del 2 % del área del edificio en la foto, se dice dónde y cuánto. (2) Partes nombradas en «partes» de fuentes.json que no tienen ninguna pieza en tres_vistas.json → lista. (3) cadena.nivel_de_detalle de cada pieza frente al que permiten sus fotos: si alguna foto de frente tiene finura ≤ 0,2 m en esa cara y la pieza no tiene huecos leídos (nivel < 4), se lanza cadena.subir_detalle y, si no puede, se dice por qué.
- **De dónde:** conversacion_completa.md (semana del Salut): 21/11 16:50 (muy poco detalle: «la parte de arriba es muchísimo más diversa, compleja y bonita»), 22/11 09:23 (puerta de servicio, canalones, primera planta distinta), 22/11 10:15 (la parte de arriba del rectángulo plana cuando la foto enseña muchos volúmenes), resumen del 23/11 («el diablo está en los detalles»; vigas bajo el barril), 25/11 16:36 («¿dónde está la puerta? ¿y la cristalera?»), resumen del 26/11 («de esto tenemos fotos, hazlo mejor»), 26/11 11:25 (falta la base del tambor en secciones y alzados). mensajes_pablo.txt (producto): 05/12 09:28 («el volumen tiene que representar el edificio en volumen perfecto: tenemos fotos suficientes»), 06/12 21:26 («tiene una tercera estructura compleja no dibujada y muchísimos más detalles»), 06/12 21:47 («que el código busque y ejecute mayor nivel de detalle»), 06/12 22:19 («compara una imagen del vídeo con el 3D: el nivel de detalle es una basura»), 06/12 22:29 («unas escaleras que bajan al centro; el reborde no es el que es»). (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C05 · Un método, no un edificio (12 veces)

- **Qué corrigió:** Se arreglaba a mano el edificio de turno (sus trazos, sus números) en vez del programa, y Pablo repetía con el producto el mismo proceso de corrección que con el Salut.
- **Fallo de método:** Resolver un caso en vez de construir un método que valga para cualquier edificio.
- **Regla:** Cuando Pablo señala un error se escribe la comprobación que lo habría encontrado, se pasa por todos los edificios y se arregla el programa. Si no se puede convertir en comprobación general, se dice y no se toca el edificio.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** (1) Ya existe: expediente/tests/test_generalidad.py (ningún nombre de edificio en el código genérico). (2) Cada cambio de código que responde a una corrección añade una prueba que falla antes y pasa después, y se pasa por el edificio inventado y por los tres de desarrollo sin tocar el código entre uno y otro. (3) Un cambio a mano de casos/<edificio>/tres_vistas.json (trazos o números) sin una comprobación nueva asociada se apunta en el diario como «corrección de edificio» y no cuenta como avance. (4) Sin números fijos de fotos («2 principales y 5 secundarias») ni nombres de formas de un edificio en el código: parámetros.
- **De dónde:** mensajes_pablo.txt (producto): 01/12 14:51 («el Salut y el crematorio son solo dos ejemplos: un producto que sirva para cualquier edificio»), 01/12 18:10 («empieza por describir el cambio, no el ejemplo»), 01/12 18:15 («me da miedo que se centre en dos ejemplos»), 04/12 13:02 («no hacemos el código para este edificio, sino para cualquiera»), 04/12 16:29 («una estructura flexible y adaptable, no 2 y 5»), 04/12 17:23 («¿por qué pasamos de una herramienta general a un caso concreto?»), 04/12 18:13 («desarrolla un sistema, no resuelvas este edificio»), 04/12 21:55, 04/12 23:03 («¿puedes seguir con el método, no solo con el ejemplo?»), 05/12 07:48 («no sigas con la torre»), 05/12 09:02, 06/12 22:57 («en vez de hacer un método contigo estoy corrigiendo un edificio»). CLAUDE.md regla 1; producto/docs/RELEVO.md §1, §2 y §7. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C06 · Número de elementos repetidos (11 veces)

- **Qué corrigió:** El modelo tenía otro número de balcones, ventanas, lamas, lucernarios, muros y paños de vidrio que las fotos.
- **Fallo de método:** No contar en las fotos los elementos que se repiten; ponerlos a ojo o por regla.
- **Regla:** Todo elemento repetido se cuenta en cada foto que ve la fila entera, y el volumen tiene exactamente ese número.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada lectura de fachada (proceso/detalles.py, medir_fachada.py) y cada recuento visto en una foto se guarda como hecho en fuentes.json: {«tipo»: «cuenta», «parte», «cara», «fila», «n»} (hoy los hechos solo son «existe» y «relación»: hay que añadir «cuenta»). Se cuenta en tres_vistas.json cuántos tiene el volumen (huecos de «detalles» de esa pieza, cara y fila, o copias de la pieza). Diferencia permitida: 0. Si la foto solo ve parte de la fila, el volumen tiene al menos ese número. Si dos fotos dan números distintos, es una mina del tablero y se dice; no se elige a mano.
- **De dónde:** conversacion_completa.md (semana del Salut): 21/11 16:50 («el número de balcones no coincide, la división entre balcones no es la misma»), 22/11 10:11 (ventanas a un lado y otro del cilindro), 23/11 01:29 («las ventanas te apuesto que las cuento y no son el mismo número»), 23/11 01:40 («hay 11 ventanas arriba y 7 abajo, todas cuadradas: he cogido una foto y las he contado»), 23/11 17:02 («5 ventanas y un poquito, y al otro 4 y un poquito: eso lo puedes medir tú»), 25/11 15:17 («tienes que contar los muros totales»), 25/11 16:21 («cuento 16 lamas»), 26/11 09:48 («solo hay 6»), 26/11 11:10 («cuento 5 en una distribución y otros 5 en línea»), 26/11 14:38 («en vez de 5 serían 3 cristales»), 26/11 15:19 («lo seguro son 4 o 5 ventanas a un lado y 4 o 5 a otro»). maqueta_salut/REVISION_20.md puntos 19, 32 y 33; producto/docs/historico/MVP_IA.md («11/7 exactas»).

### C07 · Pablo no es el control de calidad (11 veces)

- **Qué corrigió:** Se le enseñaban volúmenes, láminas y comparaciones sin haberlos pasado por ninguna comprobación, y era Pablo quien encontraba los fallos.
- **Fallo de método:** Usar al usuario como control de calidad.
- **Regla:** No se enseña nada que no haya pasado el examen del Salut, las tres vistas, los bordes de las fotos y el tablero. Lo que no pase se dice con el número y el sitio, sin pedirle que mire.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: proceso/puerta.py (examen con solape ≥ 85 %, distancia media ≤ 0,5 m y alto a ±2 %, más proceso/comprobaciones.py). Falta: que la puerta ejecute también las comprobaciones de este catálogo marcadas como comprobables (C01 «comparar con todas las fotos, no con una», C18 «bordes rectos y curvos en las fotos», C54 «dos referencias independientes», C08 «errores corregidos que vuelven»…) y que el visor, las láminas y los informes solo se publiquen si la puerta sale con código 0; si no, el mensaje a Pablo lista qué número falla y dónde.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 14:35 («revisa todo y repítelo para que cuando yo llegue lo hayas revisado 2 o 3 veces»), 22/11 16:32 («no me molestes si no tienes…»), 22/11 20:03 («como regeneres el modelo me voy a Gemini»), 23/11 01:18 («no sigas con el 3D»), 23/11 09:42 («descubre 30 fallos pequeños»), 25/11 16:36 («¿es que te lo tengo que decir todo?»), resumen del 26/11 («¿hay que decirlo todo?»), 26/11 15:05 («tienes que montarte un sistema de comprobación mucho mejor»). mensajes_pablo.txt (producto): 05/12 08:03 («audita primero o termina y audita»), 05/12 15:45 («audita el método y el sistema de nuevo: algo se te escapa»), 06/12 22:57. CLAUDE.md regla 2; producto/docs/RELEVO.md §0a y §7 (auditorías independientes). (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C08 · Errores corregidos que vuelven (10 veces)

- **Qué corrigió:** Volvían errores ya corregidos: el ángulo de 90°, la X antigua, el tacón y el zapato del ala, la T del cuello, líneas marcadas en rojo para quitar.
- **Fallo de método:** Las decisiones cerradas vivían en la memoria de la conversación y no en comprobaciones que se ejecutan siempre; un cambio en una parte deshacía otra ya buena.
- **Regla:** Cada corrección de Pablo queda como una comprobación que se ejecuta en cada vuelta; si vuelve a fallar, no se enseña.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe en parte: casos/salut/decisiones.json (cada decisión como magnitud, operación, valor y tolerancia) y expediente/regresiones_salut.py, que reintroduce 12 errores antiguos en una copia y detecta 10 (no ve el radio de la banda ni la pirámide fuera de su base: ver C67 «lo que va encima tiene que caber en lo de abajo»). Falta: lo mismo para todos los casos (decisiones.json por edificio, generado desde sus órdenes) ejecutado en cada vuelta con 0 fallos para enseñar, y una prueba de regresiones que tenga que dar 12 de 12.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:23 («pierdes un detalle cogiendo otro»), 23/11 11:28 (esa curva estropea la fachada de la entrada, que ya estaba clara), 26/11 14:38 («2 o 3 veces te señalé en rojo algo que tienes que quitar»), 26/11 14:53 (otra vez el ángulo de 90° después de todas las comprobaciones), 26/11 14:57 («la X ha vuelto a la antigua»), resumen del 27/11 (una línea que había dicho muchas veces que estaba mal aparece en el volumen), 28/11 12:31 («lo hemos hecho ya muchas veces»), 28/11 12:35 (la rampa, «como la teníamos»: ya hablado muchas veces). mensajes_pablo.txt (producto): 01/12 14:39 («¿me vas a hacer repetir este mensaje, como llevamos tres?»), 01/12 16:48 (el tacón en planta otra vez). casos/salut/regresiones.md (10 de 12 detectados); maqueta_salut/METODO_COMPROBACION.md («por qué»).

### C09 · Cómo se juntan los volúmenes (10 veces)

- **Qué corrigió:** Los cuerpos se juntaban mal: una mordida, una pieza en diagonal en la unión, la escalera fuera de la L, la rampa separada de su cuerpo, el restaurante atravesando la escalera.
- **Fallo de método:** Modelar cada cuerpo por su lado y juntarlos como salga, sin comprobar las juntas.
- **Regla:** Donde se tocan dos cuerpos, la línea de encuentro sale de las fotos que la ven; comparten esa línea, ninguno atraviesa al otro y no quedan rendijas.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Con las piezas de tres_vistas construidas: (1) volumen de la intersección de cada par de piezas que no estén declaradas una dentro de otra ≤ 1 % del volumen de la menor; (2) piezas que el tablero declara juntas (regla apoya_sobre, «juntas» de zonas.json): separación 0 ± 0,05 m; (3) la línea común en planta se dibuja en cada foto con cámara y se compara con la junta marcada (bordes.comparar_trazo): sin diferencias de recto o curvo y desvío medio ≤ 4 px; (4) rendijas entre piezas de menos de 0,20 m que ninguna fuente pide → aviso.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 09:50 (cómo se inserta el cuerpo de escaleras; cómo llega el rectángulo a la calle), 22/11 09:54 (la L con el chaflán cortado y el círculo en medio), 22/11 12:13 (girar la escalera para que no se salga de la L), 22/11 12:48 («esa mordida es imposible»), 22/11 13:32 (la parte diagonal en la unión con el cilindro; la descoordinación con el edificio vecino), 23/11 08:18 (la escalera queda dentro del cuerpo largo), 23/11 09:22 y 09:32 (la escalera es un trozo del cilindro: cono con lamas), 25/11 15:17 (cómo acaba el bloque de la escalera), 28/11 12:08 (el volumen de la rampa está separado y tiene que ir junto). maqueta_salut/METODO_COMPROBACION.md («dos cuerpos que se encuentran comparten una línea»).

### C10 · Que el edificio se pueda usar (9 veces)

- **Qué corrigió:** El modelo tenía sitios que no se pueden usar: un bar de un metro de alto, una rampa que acaba en una escalera o en un muro, una escalera sin altura para la cabeza, una cubierta transitable con agujeros, un paso de 1,5 m bajo una losa.
- **Fallo de método:** Medir formas sin preguntarse para qué sirven: si un sitio no se puede usar, algo está mal medido o mal interpretado.
- **Regla:** El volumen tiene que poder usarse: alturas libres, pasos, pendientes y protecciones razonables.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Con lo que ya hay (sin saber el uso): entre una cara horizontal de arriba y la de abajo de cualquier pieza, un hueco libre entre 0,3 y 2,1 m es «ni macizo ni usable» → aviso (así salía el paso de 1,5 m bajo la losa). Con un campo «uso» por pieza en tablero.json (planta, terraza, rampa, cubierta transitable; hoy no existe y hay que añadirlo): alto libre ≥ 2,20 m (≥ 2,40 m en plantas y locales); pendiente de rampas para personas ≤ 12 % y para coches ≤ 16 % (umbrales de partida, a fijar); paso ≥ 1,20 m; todo borde transitable con caída > 0,5 m con peto o barandilla de ≥ 0,90 m a menos de 0,05 m, o seguido por otra superficie a la misma cota; ningún hueco sin proteger en una cubierta transitable; la cota de llegada de cada rampa igual a la de la superficie a la que llega (C55 «escalones que no existen»). Lo que el producto no modela (interiores, escaleras por dentro) no se comprueba y se dice.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:04 («no hay sitio humano para tener un bar: un metro»), 22/11 20:06 («el lobby de un hotel no puede ser inexistente con la torre en medio»), 23/11 09:38 («no puede ser que haya que subir de una rampa a una escalera»), 23/11 11:28 (el coche sube, gira a la izquierda y necesita sitio para girar a la derecha), 26/11 10:04 («por ahí no pasa una persona, no pasa un coche; cuando hay una rampa no hay un muro»), 26/11 11:52 (la escalera no sube hasta la última planta porque te darías con la cabeza; losa para tomar la curva; los forjados coinciden), resumen del 26/11 («necesita el espacio para que pase la cabeza»; «atrévete a suponer que un muro estructural sigue»), 26/11 22:37 («el recorrido de un camión que pueda maniobrar»), 28/11 12:35 («la cubierta es transitable: dos huecos por los que cae un montañero»). Respuesta de Claude del 26/11 10:04: la rampa del techo pasaba con 1,5 m libres bajo una losa.

### C11 · Vuelos, retranqueos y salientes (9 veces)

- **Qué corrigió:** Vuelos, retranqueos, poyetes y salientes estaban a ojo: un saliente de 60 cm modelado de 1 cm, ojos que sobresalían de más, ventanas metidas o sacadas donde no tocaba.
- **Fallo de método:** Medir profundidades en fotos que las ven de frente, o ponerlas a ojo.
- **Regla:** Lo que sale o entra de una fachada se mide en una foto que lo ve de perfil o en la planta, y el volumen lo tiene con esa medida.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada saliente o retranqueo (pieza de poco fondo, recorte o «hueco» de tres_vistas): tiene que haber una medida en el tablero en el eje de la profundidad (Y para una cara de frente) leída en una vista que contenga ese eje (planta, lateral o foto con «lado» costado o esquina). Profundidad en el volumen = medida ± max(0,10 m; 20 %). Un saliente de menos de 0,10 m en el volumen donde una fuente dice 0,30 m o más es error. Relaciones leídas de perfil (p. ej. «el hueco entra el doble de lo que sale el marco») ±25 %.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 09:23 («la altura de los voladizos, de los poyetes y el ancho de los voladizos son detalles importantes»), resumen del 23/11 («los círculos sobresalen demasiado»), 23/11 01:59 (el retranqueo de las ventanas: «el poyete por dentro es dos veces lo que sale en el muro»), 25/11 10:51 y 11:27 (el vuelo de 1,2 m se mide desde la línea de fachada), 26/11 11:10 (lo que sale el muro de ventanas: 80 cm), 28/11 12:31 y 12:35 (un saliente de unos 60 cm: «has puesto 1 cm»). mensajes_pablo.txt (producto): 01/12 16:48 («lo que sale es el muro unos 60 cm; la visera tiene que ser medida por ti»).

### C12 · De dónde sale la escala (9 veces)

- **Qué corrigió:** Se sacaba escala de mapas dibujados, de personas teniendo cotas de Google, o no se sacaba (volumen sin metros).
- **Fallo de método:** Tomar la escala de la fuente peor o de una que no la tiene.
- **Regla:** La escala sale, por este orden, de un plano acotado, de las medidas de Google Earth (con su margen) o de una forma de tamaño conocido; personas y coches solo si no hay ninguna medida en metros; nunca de un mapa dibujado. El volumen siempre en metros.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada vista de tres_vistas.json: sus «metros» de escala tienen que citar una medida de google_earth.json, de planos.json o de otra vista ya escalada. Si la escala sale de una persona o un coche y hay una medida de Google Earth de algo visible en esa misma vista → falla. Si la fuente es una imagen clasificada como mapa dibujado → falla. Toda medida de Google Earth lleva margen ≥ 1,5 %. El STL y el visor llevan la unidad y la lista de medidas que dan la escala; sin ellas no salen. Ya existe en parte: proceso/comprobaciones.py → escala_con_objetos, y al_tablero (con Google Earth, la escala sale de ahí).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 21:47 («el mapa es orientativo, no puedes medir en él»), 25/11 13:51 («a, b y c tomados de la foto aérea de Maps pueden tener error: 1,5 % es ok»). mensajes_pablo.txt (producto): 01/12 17:36 (en Street View no se puede medir; busca referencias: personas, coches), 01/12 17:37 (escala de cualquier objeto reconocible y medible), 04/12 18:11 («ni siquiera tenía escala en la representación 3D»), 05/12 22:02 y 22:15 («medir en Google Earth es justo; siempre se podrá»), 06/12 07:44 («¿para qué comprobar el tamaño con una persona si tienes cotas de Google Maps?»), 06/12 22:24 («con una circunferencia podrás saber lo que es un metro»). producto/docs/RELEVO.md §2 y §2b. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C13 · Proporciones entre partes (9 veces)

- **Qué corrigió:** Partes con tamaños relativos que no eran los de las fotos: base, bar demasiado corto, entrada y muro más estrechos, visera y remate.
- **Fallo de método:** Medir piezas sueltas en metros sin comprobar que sus cocientes coinciden con los de las fotos; lo que una foto conserva sin saber la cámara son los cocientes dentro de un mismo plano.
- **Regla:** Las proporciones entre partes que están en un mismo plano de la foto (anchos en la misma fila, tramos en una misma vertical) son las mismas en el volumen.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada foto: pares de tramos trazados en la misma fila o en la misma vertical (trazos de tres_vistas o bordes_fotos.json); su cociente en la foto frente al cociente de los mismos tramos en el volumen visto desde esa vista. Umbral ±3 % (en el Salut cinco fotos buenas coincidían a ±1 % y una foto deformada daba 9 %). Si los cuatro puntos están alineados pero no en un plano de frente, se usa la razón doble, que no cambia con la perspectiva. Cada edificio guarda una lista fija de 20–40 cocientes entre partes (como maqueta_salut/REVISION_20.md, puntos 21–40) que se recalcula en cada vuelta.
- **De dónde:** conversacion_completa.md (semana del Salut): 21/11 16:50 («fíjate las proporciones bien»), 21/11 16:54 (proporciones en imágenes con perspectiva), 22/11 09:35 (proporciones de la base), 22/11 23:35 («lo importante es que sean las proporciones entre ellas»), 23/11 01:51 (en una vertical la proporción se conserva: ventana 4, ventana 4, hueco 2), 23/11 08:09 («el bar es tan evidentemente más largo»), 23/11 09:42 (revisar las proporciones generales de todo), 28/11 13:27 (la entrada es más ancha y el muro más ancho en la realidad), 28/11 15:39 («otros 20 puntos de referencia entre partes y comprueba todas las proporciones»). maqueta_salut/REVISION_20.md puntos 21–40; maqueta_salut/REVISION_GENERAL.md H1.

### C14 · Preguntar con gráfico y consecuencias (9 veces)

- **Qué corrigió:** Las preguntas iban en texto, con nombres internos y sin decir qué cambiaba según la respuesta.
- **Fallo de método:** Preguntar como para uno mismo, no para quien tiene que decidir.
- **Regla:** Cada pregunta va con una imagen marcada, las opciones dibujadas y lo que cambia con cada una, en palabras normales.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada encargo o pregunta para Pablo (encargos.json, preguntas.json) tiene que llevar: imagen con marcas, al menos 2 opciones y, por opción, la consecuencia (qué pieza o medida cambia y cuánto). Se rechaza si falta algo, si el texto lleva nombres internos (identificadores con guion bajo, rutas de archivo, códigos de foto sin explicar) o si pasa de 3 frases. Las peticiones de fotos llevan la parte marcada en el plano y desde dónde haría falta mirarla.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 16:25 («¿me puedes hacer planos que formulen las preguntas?»), 25/11 16:34 («señálalo en foto, que no entiendo lo que dices»), 26/11 08:57 («formula la pregunta con base gráfica»), 26/11 09:16 («preguntas sin gráficos no me ayudan»), 26/11 10:37 («una presentación de las teorías, muy bien señalado»), resumen del 28/11 («haz preguntas con gráfico»). mensajes_pablo.txt (producto): 01/12 17:33 («no me entero ni de las preguntas ni de las consecuencias»), 01/12 17:49 («explicar a la persona de qué parte se necesitan fotos»), 01/12 18:03 («le pides al usuario que entienda tu nomenclatura»). maqueta_salut/ORDENES.md M3.

### C15 · Parar lo que no mejora (9 veces)

- **Qué corrigió:** Se seguía produciendo versiones sin que mejorara nada medible.
- **Fallo de método:** No tener un número que diga si una línea de trabajo avanza, ni una regla para pararla.
- **Regla:** Si en tres intentos el número del examen no mejora, se para esa línea y se le dice a Pablo.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: proceso/examen.py guarda el historial del examen y proceso/puerta.py dice «parar esta línea» si en tres intentos no mejora. Falta: que el historial vaya por línea de trabajo (qué se intentaba en cada intento) y que, además del solape, cuente el número de comprobaciones que fallan, para que una línea que no toca el solape también pueda pararse.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:29 («me está costando dinero»), 23/11 08:09 («me da vergüenza seguir gastando créditos así»), resumen del 23/11 («me estás haciendo perder tiempo y dinero»), 28/11 12:35 («me estás haciendo perder el tiempo y la paciencia»). mensajes_pablo.txt (producto): 01/12 06:33 («descubrir la pólvora gastando mis créditos»), 01/12 13:12 («ciérrame el buscador y haz una cosa bien de una vez»), 06/12 07:09 («si no, voy a parar este proyecto»), 06/12 22:57 («¿cómo paro esto de que me hagas perder el tiempo?»), 07/12 00:18 (que haga lo que sea, pero de una vez). CLAUDE.md regla 5. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C16 · Dibujar como un arquitecto (9 veces)

- **Qué corrigió:** Los planos no seguían la forma de dibujar de un arquitecto: colores, rampas con curvas de nivel o con un punto, sin discontinuas para lo que queda por encima, sin ocultar lo que queda debajo.
- **Fallo de método:** Dibujar sin las convenciones de representación.
- **Regla:** Solo líneas; cortado grueso, visto fino, lo de encima discontinuo; en planta se oculta lo que queda debajo de algo más alto; rampas con su contorno y un triángulo fino con el vértice arriba.
- **Tipo:** representacion · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Revisión automática de lo dibujado en cada lámina (los objetos de matplotlib antes de guardar): colores solo negro y grises; al menos tres grosores y en orden cortado > visto > encima u oculto; lo que está por encima del plano de corte, discontinuo; en planta, nada dibujado dentro de la huella de una pieza más alta salvo en discontinuo; en las piezas rampa, solo su contorno y un triángulo fino (0 líneas de nivel dentro).
- **De dónde:** conversacion_completa.md (semana del Salut): resumen del 23/11 (poyetes, entrantes y huecos marcados; buena representación de líneas), 23/11 11:21 («rampas con su triangulito, proyectados en discontinua: dibujas como uno de primero de carrera»), 25/11 14:54 (planta de cubiertas con la proyección del edificio y los lucernarios), resumen del 26/11 («estudia este modelo de representación»; «la planta también muestra lucernarios»), 26/11 11:52 («quita los colores, pon solo líneas»), 26/11 12:31 (proyecciones en todo), resumen del 27/11 («¿capaz de representar así una rampa?»), 26/11 15:00 y 15:05 (rampa: triángulo muy fino, sin punto). maqueta_salut/REPRESENTACION.md; maqueta_salut/ORDENES.md R1, R2 y R9.

### C17 · Órdenes apuntadas y no aplicadas (9 veces)

- **Qué corrigió:** Indicaciones de Pablo apuntadas pero no aplicadas durante días, y límites ya dichos que se volvían a ignorar.
- **Fallo de método:** No tener una lista de órdenes con su estado y su comprobación.
- **Regla:** Todas las órdenes de Pablo están en una lista con su estado y, si son sobre el edificio, con su comprobación; lo pendiente se dice en cada entrega.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** casos/<edificio>/ordenes.json y una lista general del producto: cada orden con estado (cumplida, pendiente, en conflicto) y, si es sobre el edificio, la decisión de decisiones.json que la comprueba. Un programa cuenta las órdenes sobre el edificio sin comprobación y las pendientes de más de una vuelta que no salen en el informe: si hay alguna, falla.
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 08:22 («repasa toda la conversación; la matriz no la has ido actualizando»), 26/11 12:47 y 13:32 («lee todos nuestros mensajes»), 26/11 14:38 («vas a tener que volver a leer toda la conversación otra vez»), 27/11 01:47 («no tienes una lista real de órdenes y mandatos»). mensajes_pablo.txt (producto): 01/12 11:23 («de eso te deberías encargar tú, de recordármelo»), 01/12 11:33 («Flickr y Mapillary: ya te he dicho que no se pueden conseguir gratis»), 04/12 23:13 («revisa la documentación antes y después»), 06/12 09:07 («te lo tienes que leer todo»). maqueta_salut/REVISION_GENERAL.md (canalones, primera planta distinta y letras en arco: dichas el 22/11 y sin hacer el 26/11); maqueta_salut/ORDENES.md. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C18 · Bordes rectos y curvos en las fotos (8 veces)

- **Qué corrigió:** Bordes rectos que en el volumen salían curvos, curvas que salían rectas o curvadas hacia el otro lado, y nadie lo veía al comparar.
- **Fallo de método:** Poner dos imágenes una al lado de la otra y decir «se parecen», sin leer cada borde como recto o curvo ni hacia dónde se curva.
- **Regla:** Cada borde marcado en una foto con cámara coincide con la arista del volumen en esa cámara: recto con recto, curvo con curvo, hacia el mismo lado y con las mismas esquinas.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: proceso/comprobaciones.py → bordes_de_fotos (cadena.revisar_bordes con bordes.comparar_trazo sobre bordes_fotos.json): recto si la flecha es < 2,5 % del largo, esquina si gira más de 35°, desvío medio ≤ 4 px, arista seguida en ≥ 80 % del largo; cada diferencia cuenta como fallo y para la puerta. Falta: que las marcas de color de Pablo (bordes.trazos_pintados: rojo y azul) entren solas como bordes con «de»: «Pablo», y que haya bordes marcados en todas las fotos con cámara, no solo en la que tocaba (si una foto con cámara no tiene ningún borde marcado, aviso).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:20 («en alzado es una curva»), 23/11 01:29 («la rampa no es una recta, es una curva: ¿cómo la pones recta?»), 23/11 01:40 (la línea de arriba del bar sigue sin la curva de la rampa), 23/11 11:28 («la curva es en la otra dirección»), 26/11 10:24 (curva abierta y curva cerrada), 28/11 12:31 y 12:35 (la rampa es recta por donde van los coches y desde el alzado se ve curva, como ya se había hablado muchas veces). mensajes_pablo.txt (producto): 06/12 22:47 («no entiendes la diferencia entre una curva en azul y una recta en rojo»). CLAUDE.md regla 2; producto/docs/RELEVO.md §7. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C19 · Comparar en la cámara de la foto, no lado a lado (8 veces)

- **Qué corrigió:** El volumen se enseñaba desde un punto de vista cualquiera junto a la foto, y así no se veían las diferencias.
- **Fallo de método:** Comparar sin poner volumen y foto en el mismo sistema de referencia.
- **Regla:** El volumen se compara con cada foto puesto en la cámara de esa foto (o la foto superpuesta a la misma escala sobre el alzado), nunca una imagen al lado de otra.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada foto con cámara: silueta del volumen con esa cámara (comparar_foto.silueta) frente a la silueta del edificio en la foto; intersección / unión ≥ 0,90 (umbral de partida). Para fotos casi de frente sin cámara: superposición a la escala del paso de plantas y líneas horizontales en cada cota; cada cota del volumen cae sobre su línea de la foto ±0,20 m. Las imágenes del visor que se enseñan para comparar se hacen con la cámara de la foto, no con una vista libre.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 09:54 («pon la maqueta desde este punto de vista para que veas todas las diferencias»), 22/11 12:29 («ya estás haciendo la foto desde casi el mismo ángulo»), 22/11 16:50 («un sistema de comparación de fotos con los alzados y las secciones»), 25/11 14:00 («lanza líneas horizontales entre la foto y el dibujo»), 25/11 15:42 («haz partes semitransparentes y superponlas como un collage»), resumen del 26/11 («y entiende las diferencias»). mensajes_pablo.txt (producto): 06/12 22:19 («coge una imagen del vídeo y compárala con el 3D que has hecho»), 06/12 22:29 («sube la cámara 15°, gírala 25° a la izquierda y aléjala: verás cómo sale mejor»). maqueta_salut/METODO_VERIFICACION.md; maqueta_salut/METODO_GENERATRICES.md (collage); producto/docs/RELEVO.md §7. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C20 · Zapatos, tacones, mordidas y caras de más (8 veces)

- **Qué corrigió:** Aparecían escalones pequeños, mordidas, caras de más y diagonales en contornos que las fotos ven rectos.
- **Fallo de método:** Al juntar piezas o ajustar una medida salen quiebros pequeños y nadie mira si alguna foto los pide.
- **Regla:** Un contorno que las fotos ven recto sigue recto; cualquier quiebro de menos de un metro necesita una foto que lo vea.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En la silueta del volumen en planta y en cada alzado (tres_vistas.silueta): buscar tramos de menos de 1,0 m entre dos tramos casi paralelos (±10°) y quiebros que se separan menos de 1 m de la recta que une los tramos vecinos. Cada uno tiene que coincidir (a ≤ 0,2 m) con un trazo de alguna foto o plano; si no, «saliente sin fuente». Además, si el contorno del volumen tiene más tramos rectos que el trazo del que sale, hay una cara de más.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:19 («has puesto un zapato que tienes que quitar: eso sigue recto en toda la foto y en toda la planta, siempre»), 22/11 12:48 («esa mordida es imposible»), 22/11 13:32 («esa parte que es diagonal»), 22/11 19:46 (doble chaflán: «una cara que está de más»), 23/11 01:29 («veo como un tacón al final»), 26/11 15:19 («un recoveco que no sé si existe»), 28/11 12:31 («ese saliente no existe: es un muro recto»). mensajes_pablo.txt (producto): 01/12 16:48 («ala sin tacón en planta»). maqueta_salut/RONDA_ABSOLUTA.md §6 («es el zapato del 22/11 y el tacón del 23/11»).

### C21 · Hablar claro (8 veces)

- **Qué corrigió:** Mensajes, instrucciones y nombres de archivos con jerga, códigos y párrafos largos que Pablo no entendía.
- **Fallo de método:** Escribir para uno mismo.
- **Regla:** Todo lo que lee Pablo va en español, corto, con números y unidades, sin jerga ni códigos; las instrucciones, una acción por línea.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Un revisor de textos para informes, preguntas, pantalla y nombres de archivos entregados: falla si encuentra identificadores de código o rutas (salvo que se pidan), palabras de una lista de jerga (inglés técnico, siglas sin explicar), frases de más de 25 palabras, números sin unidad o instrucciones con más de una acción por línea. Los archivos entregados se nombran con palabras («Salut completo 1-300»), sin códigos internos.
- **De dónde:** conversacion_completa.md (semana del Salut): 28/11 11:10 («no entiendo nada; dame paso por paso»), 28/11 11:11 («no entiendo qué es»), 28/11 12:12 (nombres de los modelos demasiado complicados), 29/11 11:17 («dame una clasecita: línea base, cabeza aleatoria…»), 29/11 11:32 («instrucciones muy largas: nombre del canal y acción»). mensajes_pablo.txt (producto): 01/12 14:27 («¿qué significa reparto de edificios?»), 01/12 16:34 («no sé qué es lo que dices»), 05/12 22:25 («no entiendo lo de los 27,55 m y los 11,55 m»). maqueta_salut/ORDENES.md C3; producto/docs/RELEVO.md §2; CLAUDE.md regla 6.

### C22 · Tamaño y paso de los elementos repetidos (8 veces)

- **Qué corrigió:** Ventanas de tamaños distintos entre sí sin motivo, ojos y lamas más gruesos de lo que son, y separaciones que no cabían en la fachada con el número contado.
- **Fallo de método:** No usar la serie como regla de medir: número × paso tiene que llenar la fachada.
- **Regla:** Los elementos de una serie tienen el mismo tamaño y paso salvo que una foto diga otra cosa, y número × paso + márgenes = largo de la fachada.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Con los huecos de una fila (detalles de tres_vistas): desviación de anchos, altos e interejes ≤ 5 % de la media; número × intereje + márgenes = ancho o fondo de la cara en el tablero a ±2 %; proporción hueco/intereje igual a la de la foto (cociente en la misma fila) a ±3 %. Si una fuente dice «cuadradas», ancho/alto = 1 ± 0,05.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 09:35 («los circulitos son más pequeños»), 22/11 10:11 (cuánto mide la ventana a la izquierda y a la derecha del cilindro), 23/11 01:29 («para meter ese número de ventanas la distancia tiene que ser distinta»), 23/11 01:40 («¿cómo es que ahora las ventanas tienen distinto tamaño entre ellas?»; «todas cuadradas»), 23/11 01:51 (en la vertical: ventana 4, ventana 4, hueco 2), 23/11 17:02 (medir con las ventanas: 5 y un poquito, 4 y un poquito), 25/11 14:16 (posición y tamaño de los círculos), 25/11 16:03 («las lamas, mucho más finas que las tuyas, no llegan hasta arriba»).

### C23 · Dónde van los huecos a lo largo de la fachada (7 veces)

- **Qué corrigió:** Huecos y vuelos puestos a lo largo de toda la fachada o en el extremo equivocado, cuando las fotos los ven solo en un tramo.
- **Fallo de método:** Repartir los elementos por regla en vez de situarlos donde los ve la foto.
- **Regla:** Huecos y piezas se sitúan a lo largo de su fachada donde los ven las fotos, medidos desde los extremos de esa fachada; donde la foto ve muro liso, no hay huecos.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada serie de huecos o pieza adosada (detalles de tres_vistas): posición del primero y del último a lo largo de la cara, como fracción del largo de la cara, en el volumen y en la lectura de la foto (alzado casi de frente o abatimiento): diferencia ≤ 3 % del largo o ≤ 0,5 m. Los tramos que la lectura marca como «liso» tienen 0 huecos en el volumen.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 10:15 («ventanas en todo el recorrido»), 22/11 11:50 («¿de dónde te sacas las ventanas en toda la longitud?»), 22/11 12:23 (las ventanas de las bandas van al final de la banda, como en las fotos), 22/11 13:32 («esas ventanas están al final y eso se ve claramente»), 23/11 01:18 (la posición de las ventanas de la zona alargada), 23/11 01:40 (el vuelo del bar termina antes de llegar al final), 23/11 07:57 («localiza dónde están todas las ventanas»). maqueta_salut/REVISION.md punto 4.

### C24 · Rehacer lo que ya existía (7 veces)

- **Qué corrigió:** Se rehacían desde cero cosas que ya existían (los planos detallados, el diagrama, el visor) y salían peor, o se olvidaban piezas ya hechas (el modelo entrenado).
- **Fallo de método:** No buscar lo que ya existe antes de construir.
- **Regla:** Antes de hacer algo nuevo se busca si ya existe en el repositorio, en maqueta_salut/ o en los artefactos de Pablo, y se parte de ahí.
- **Tipo:** proceso · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** No se puede comprobar con un programa: saber si dos herramientas hacen lo mismo pide criterio. Lo que sí se puede: una prueba de que ninguna entrega pierde contenido respecto a la anterior sin una nota que lo explique, y un índice de herramientas existentes (producto/docs/RELEVO.md §3) que se repasa a mano antes de crear un módulo nuevo.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 19:24 («¿empezar los planos desde cero en vez de coger los que ya tendrías?»). mensajes_pablo.txt (producto): 01/12 14:39 («el algoritmo que habíamos entrenado, ¿dónde está?»), 04/12 12:18 y 12:19 («busca el roadmap y el diagrama que teníamos; no lo rehagas»), 05/12 16:29 («recupera el diagrama que teníamos»), 06/12 07:09 («ya tenemos otro proyecto con el visor hecho y lo haces peor»), 06/12 07:10 («mira esto, es mejor: incorpóralo»). producto/docs/RELEVO.md §2b.

### C25 · Sacar toda la información de cada foto (7 veces)

- **Qué corrigió:** De cada foto se sacaba solo el número que se buscaba en ese momento y se perdía el resto, que eran justo las segundas referencias.
- **Fallo de método:** Usar la foto como mina de un dato.
- **Regla:** Cada foto se lee entera (rectas, paralelas, círculos, elementos repetidos, objetos de tamaño conocido) y lo que no tiene pareja se guarda para la siguiente.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada foto con cámara: se dibujan todas las aristas visibles del volumen; cobertura = fracción de esas aristas que tienen un borde de la foto emparejado (inventario o bordes_fotos.json). Si es menor del 70 %, la foto «no está explotada» y se dice qué falta. Para cada foto sin cámara: número de elementos de cada tipo del inventario (producto/docs/historico/SPEC_LECTURA_COMPLETA.md); las lecturas sin pareja quedan en fisicos.json y se reintentan en la vuelta siguiente.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:29 («no explotas todos los puntos posibles: coges de una foto un punto o dos»), 23/11 01:40 («coge 300 puntos de referencia por cada imagen… hasta 1000»), 23/11 05:40 («cuanto más punto, mejor»). mensajes_pablo.txt (producto): 01/12 18:09 («preparar el algoritmo para coger TODA la información de cada foto: ¿no tendríamos círculos dibujados en el suelo?»), 01/12 18:21 (en una foto tan geométrica se podrían medir ángulos y formas), 04/12 12:46 («en esas 3 imágenes hay muchísima información que te pierdes»), 06/12 22:29 («para eso tienes fotos, para el nivel de detalle»). producto/docs/historico/SPEC_LECTURA_COMPLETA.md. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C26 · Ángulos de 90° por defecto (6 veces)

- **Qué corrigió:** Esquinas puestas a 90° (la parte de atrás del ala corta) donde nadie lo había medido y las fotos decían otra cosa.
- **Fallo de método:** Usar ángulos «redondos» por defecto.
- **Regla:** Un ángulo entre fachadas se mide (Google Earth, plano acotado, paralelas con vecinos o calles); un 90° sin fuente es un supuesto y se dice.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En los trazos de planta de tres_vistas.json, ángulo entre cada par de tramos rectos seguidos. Si sale 90° ± 0,5° (o 45°, 60°) y no hay ninguna fuente de ese ángulo (medida en google_earth.json o planos.json, o hecho «relacion» perpendicular en fuentes.json), se marca «ángulo por defecto». Si hay fuente, el volumen la cumple a ±2°. Ya existe para el Salut como decisión D-E2 (casos/salut/decisiones.json); falta para cualquier edificio.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 19:57 y 19:59 (originalmente 90°, luego el chaflán), 22/11 20:36 (comprobarlo con el edificio contiguo), 25/11 11:50 («ese ángulo de 90 no existe»), 25/11 12:24 («sobre todo el ángulo de 90, quítalo ya»), 26/11 09:55 (la parte de atrás no acaba en esa circunferencia; la línea de atrás es paralela), 26/11 14:53 («no me imagino por qué veo ahí un ángulo de 90 grados»). maqueta_salut/ORDENES.md E2; maqueta_salut/METODO_COMPROBACION.md, puerta 1.

### C27 · Cuerpos desplazados o centrados (6 veces)

- **Qué corrigió:** Se desplazaba lo que estaba centrado y se centraba lo desplazado; el desplazamiento del vuelo de arriba no estaba medido.
- **Fallo de método:** Dar por supuesto que los cuerpos apilados son concéntricos, o copiar un desplazamiento, sin medirlo en dos direcciones.
- **Regla:** Cada desplazamiento entre cuerpos apilados se mide en dos vistas (el frente da el lateral, el costado da el fondo); «centrado» también es una medida.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En el tablero, para cada regla apoya_sobre o mismo_centro: las variables de centro (xc, yc) de la pieza de arriba respecto a la de abajo tienen que estar «cerradas» (dos mecanismos). Una regla mismo_centro sin «comprobada»: true, o con xc/yc «supuesta», sale en la lista. En el volumen, el centro de la silueta de cada pieza en el frontal y en el lateral = el del tablero a ±0,3 m; en cada foto casi de frente, el centro de la silueta de cada cuerpo en la foto frente al del volumen ≤ 2 % de su ancho.
- **De dónde:** conversacion_completa.md (semana del Salut): 21/11 16:54 (la estructura de arriba está desplazada respecto al círculo principal), 22/11 09:35 (el desplazamiento de la visera), 22/11 09:45, 22/11 10:00 («el ventanal está mayoritariamente centrado; lo descentrado es el voladizo; mira cuánto hay a la izquierda y a la derecha»), 28/11 14:02 («la visera está demasiado salida»), 28/11 15:39 (disposición, longitud y posición de la visera). maqueta_salut/REVISION_GENERAL.md H2 y H3; maqueta_salut/RONDA_ABSOLUTA.md («el −0,5 de la banda nunca se midió»).

### C28 · El volumen devuelve sus vistas (6 veces)

- **Qué corrigió:** El 3D no daba, mirado de frente, de lado o desde arriba, lo que estaba dibujado en los alzados y la planta.
- **Fallo de método:** Rehacer el volumen aparte, o sacar los planos del volumen, sin comprobar que vuelve a dar lo trazado.
- **Regla:** Mirado de frente, de lado y desde arriba, el volumen coincide con lo trazado en cada vista.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: proceso/comprobaciones.py → alzados_devueltos (la vista del volumen de cada pieza contra sus contornos trazados; tolerancia 0,30 m más un 1,5 %) y cadena.comprobar (ancho, fondo y alto contra el tablero, holgura de 0,5 m o un 5 %). Falta: añadir la coincidencia de áreas (intersección / unión ≥ 0,97) para que un volumen que «cabe» pero tiene otra forma no pase, y comprobar también las «comprobaciones» de tres_vistas.json (medidas de otra fuente en un sitio dado) con extension().
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:29 («dibuja las plantas e intenta que el volumen coincida con la foto»), 22/11 12:48 («no coincide la planta inferior y la superior»), 25/11 16:51 («incorpora todos los cambios haciendo que todo coincida»), 26/11 15:05 («que toda la planimetría coincida con todas las fotos y luego con el 3D»). mensajes_pablo.txt (producto): 04/12 12:46 (con la planta de cubiertas te darías cuenta de que no coincide en absoluto con el modelo), 06/12 23:41 («tenías los alzados correctos y luego has hecho mal el modelo»). CLAUDE.md regla 2. (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C29 · Una medida, la misma en todas las vistas (6 veces)

- **Qué corrigió:** La misma altura salía distinta en dos secciones o entre la escalera y el forjado; las plantas superior e inferior no casaban.
- **Fallo de método:** Definir la misma medida en dos sitios (o dibujarla a mano en una vista); al cambiar una, la otra se queda atrás.
- **Regla:** Cada medida se define una sola vez y todas las vistas la leen de ahí.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** (1) En tres_vistas: las alturas de las aristas horizontales de la silueta frontal y de la lateral de una pieza son las mismas a ±0,05 m (salvo las marcadas como vistas solo por un lado); el ancho de planta y frontal y el fondo de planta y lateral, también a ±0,05 m. (2) En el tablero, ninguna variable con dos valores fijados a mano distintos. (3) Cada número escrito en la lámina se lee de medidas.json: un número de la lámina que no esté ahí es un fallo.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:04 («esos dos cortes son las mismas plantas: tiene que coincidir»), 22/11 19:38 (secciones que se relacionan mostrando partes que coinciden; plantas con todos los datos), 23/11 01:18 («no estoy seguro de que tus planos, tus cotas y tus alzados coincidan entre ellos»), 25/11 12:24 («la planta 1 es además 5,6: no se ve el corte de la planta 2»), resumen del 27/11 («¿hay alguna manera de evitar que una escalera y un forjado no coincidan?»), 26/11 12:11 (cotas de la planta que estén en las secciones y los alzados). maqueta_salut/ORDENES.md M7.

### C30 · Plano de lugar (6 veces)

- **Qué corrigió:** El plano de lugar estaba dibujado desde una foto actual, con caminos supuestos, sin un recorrido de vehículo que funcione y con símbolos repetidos.
- **Fallo de método:** Dibujar el entorno sin datos contrastados ni lógica de uso.
- **Regla:** El plano de lugar se dibuja sobre la planta de cubiertas comprobada, con lo que dicen las fotos de la época elegida; un recorrido de vehículo empieza y acaba en la vía pública; un solo símbolo de cada clase como referencia.
- **Tipo:** representacion · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** Hoy el producto no hace planos de lugar, así que no hay nada que comprobar. Si llega a hacerlos, es codificable: el plano se genera desde la planta del volumen; cada camino cita una foto de la época elegida o va discontinuo con «?»; el barrido del vehículo no corta ningún edificio y sus extremos tocan la vía pública; como mucho un símbolo de cada clase.
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 11:25 («estás haciendo el entorno tan mal que me da vergüenza»), resumen del 26/11 (plano de lugar «basándote en hechos reales contrastados»), 26/11 22:17 (revisa el camino en verde), 26/11 22:37 (el recorrido de un camión de servicio que pueda maniobrar), 27/11 01:40 (el plano de lugar también está muy mal y lo nuevo nunca se compara con todo), 27/11 02:07 («en un plano de lugar no necesitas dibujar 4 camiones»). maqueta_salut/ORDENES.md L1–L5 y R8.

### C31 · Qué es cada pieza (hecho del Salut) (6 veces)

- **Qué corrigió:** Pablo tuvo que explicar varias veces qué era cada pieza: la rampa pública, el techo inclinado del restaurante, el giro del peto.
- **Fallo de método:** No entender para qué sirve cada forma antes de modelarla.
- **Regla:** Lo general está en otras entradas (C10 «que el edificio se pueda usar»: que lo dicho se pueda usar; C04 «faltan partes y detalle que las fotos enseñan»: que esté). Qué es cada pieza de este edificio es un hecho del Salut.
- **Tipo:** volumen · **Se comprueba sola:** no · **Solo de un edificio:** sí
- **Cómo comprobarla:** Qué uso tiene una superficie no sale solo de la geometría. Ninguna comprobación general lo decide: lo general lo cubren C10 «que el edificio se pueda usar» (si se declara rampa, su pendiente y sus llegadas tienen que servir) y C04 «faltan partes y detalle que las fotos enseñan» (si una foto la enseña, tiene que estar). La interpretación concreta del Salut no se convierte en regla y no se toca el edificio.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 23:11 («¡al techo del restaurante se sube con una rampa!»), 23/11 11:08 («la subida al restaurante se realiza a través de una rampa: ¿cómo no te has enterado?»), 23/11 11:13, 26/11 10:04 (dónde está el giro de 360°), 26/11 10:10 («no digo que suba las dos rampas»), 26/11 10:24 (el techo del restaurante no es una rampa por la que pueda pasar un coche: es una superficie inclinada; la curva abierta y la cerrada).

### C32 · Paralelas, perpendiculares y simetrías vistas (5 veces)

- **Qué corrigió:** No se usaban las relaciones que se ven en las fotos (paralela a la calle o al vecino, perpendicular, simétrica, igual) para fijar direcciones y tamaños.
- **Fallo de método:** Tratar cada línea por separado en vez de atarla a lo que tiene alrededor.
- **Regla:** Las relaciones vistas (paralela, perpendicular, simétrica, igual) se apuntan como hechos y el volumen las cumple.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Hechos «relacion» de fuentes.json (paralela, perpendicular, simetría, igual) y reglas del tablero (igual, mismo_centro, lineal): en la planta del volumen, direcciones declaradas paralelas a ≤ 1°, perpendiculares a 90 ± 1°, piezas simétricas con medidas a ±2 % y eje común a ≤ 0,3 m. Una relación vista en dos fuentes y no cumplida es un fallo; una cumplida que ninguna fuente ha visto no cuenta como prueba.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 20:36 («nuestra línea larga es paralela al edificio contiguo: comprueba si tiene sentido que tenga 90°»), 25/11 11:27 (paralelismo entre la fachada de la planta primera y el bloque de la planta 2), 25/11 11:50 (líneas paralelas; la verde, perpendicular a la fachada del colindante), 26/11 09:55 («la línea de atrás es paralela a la de delante»). mensajes_pablo.txt (producto): 04/12 13:00 («con todas las fotos te habrías dado cuenta de que los edificios son paralelos o iguales»).

### C33 · No pisar un dato comprobado con una lectura suelta (5 veces)

- **Qué corrigió:** Una sola lectura de una foto en perspectiva sustituyó una medida casada con una triangulación de varios puntos (la distancia X), y luego volvió a cambiar.
- **Fallo de método:** Sustituir un dato firme por uno nuevo sin contrastarlo; si no cuadran, elegir en vez de avisar.
- **Regla:** Una lectura nueva que no cabe en un dato ya cerrado es una contradicción: se apunta y se investiga, no se aplica.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En cada vuelta, comparar tablero_estado.json con el de la vuelta anterior: si una variable «cerrada» cambia de rango más que su tolerancia sin que hayan entrado medidas nuevas de dos mecanismos independientes que lo expliquen, falla. Toda medida nueva que no toca el rango cerrado tiene que salir como mina o lectura discordante, no como cambio (el tablero ya anota minas). Triangulaciones y medidas de Google Earth entran con su margen (p. ej. 1,5 %) y el volumen las cumple dentro de él.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 12:41 («en vez de tomar lo de hoy como información complementaria estás cambiando en base a puntos que te inventas»), 25/11 13:51 («a, b y c pueden tener error: 1,5 % es ok»), 26/11 14:57 («la triangulación no se respeta»), 28/11 13:27 («¿puede ser que la X sea otra vez incorrecta?»), 28/11 13:38 («lo has confundido ya varias veces: compruébalo por activa y por pasiva»). maqueta_salut/ORDENES.md M1; maqueta_salut/REPASO_26NOV.md; maqueta_salut/PENDIENTES_LOTE.md (corrección del 25/11).

### C34 · Lo que es recto en las vistas sale recto (5 veces)

- **Qué corrigió:** Una curva que solo se ve en alzado se convertía en curva en planta, y al pasar de una sección a otra el volumen doblaba aristas que son rectas.
- **Fallo de método:** Confundir lo que se ve en una vista con la forma en el espacio, e inventar superficie entre vistas.
- **Regla:** Un borde recto en planta y curvo en alzado es una curva en un plano vertical; una arista recta en dos vistas es recta en el espacio.
- **Tipo:** vistas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada arista de pliegue del volumen (ángulo entre caras > 10°): se proyecta en planta, frontal y lateral; si en dos de las tres su flecha es < 1 % del largo, la arista en el espacio tiene que ser recta (separación máxima de la recta que une sus extremos ≤ 1 % del largo). Y cada trazo de planta recto (bordes.tramos da un solo tramo «recta») tiene que dar un borde recto en el mismo sitio de la silueta en planta del volumen (bordes.comparar_trazo sin diferencias). Ya existe en parte: proceso/comprobaciones.py → barrido_entre_formas (solo avisa de barridos con secciones distintas).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:02 («en la planta no hay ninguna curva: estás entendiendo mal lo que es la elevación de esa curva»), 22/11 12:13, 22/11 12:19 («eso sigue recto en toda la foto y en toda la planta, siempre»), 28/11 12:31 («la curva de la rampa se ve en alzado, pero la rampa es una recta, una diagonal perfecta»), 28/11 12:35. CLAUDE.md regla 2 («entre una vista y otra no se invente superficie»); producto/docs/RELEVO.md §7 («un barrido entre dos secciones distintas dobla las rectas»).

### C35 · Decidir comparando hipótesis (5 veces)

- **Qué corrigió:** Decisiones grandes (dónde va la torre, cómo gira la rampa) se tomaban con una sola idea, sin compararla con otras.
- **Fallo de método:** Elegir sin medir las alternativas contra todas las fotos.
- **Regla:** Ante una duda se plantean las hipótesis posibles, cada una se pone en todas las fotos que la ven y se elige la de menos error, con los números a la vista.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cuando el tablero tiene una mina o dos lecturas incompatibles, el programa genera al menos 2 hipótesis (un valor o un tres_vistas alternativo cada una), calcula para cada una C18 «bordes rectos y curvos en las fotos», C28 «el volumen devuelve sus vistas» y C13 «proporciones entre partes» en todas las fotos, y guarda la tabla en decisiones.json. No se cambia el volumen sin esa tabla; se elige sola si una hipótesis da al menos un 20 % menos de error que las demás; si no, se pregunta con gráfico (C14 «preguntar con gráfico y consecuencias»).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 21:39 («desarrolla una manera de tomar decisiones tan importantes, probadamente»), 23/11 16:45 («aísla el problema, dibújalo de 3 maneras con tres hipótesis y defiende una»), 25/11 13:17 («muestra las posibilidades en foto o dibujo para elegir»), 26/11 10:37 («si no puedes resolverla, hazme una presentación de las teorías»), 26/11 12:47 («formula un grupo de hipótesis y compruébalas»).

### C36 · Descubrir un poco, comprobar, y otra vez (5 veces)

- **Qué corrigió:** Se levantaba todo de golpe y se comprobaba al final, o no se comprobaba.
- **Fallo de método:** Avanzar varios pasos sin contrastar cada uno con lo ya seguro.
- **Regla:** Cada paso nuevo se contrasta con lo ya comprobado antes de dar el siguiente; lo que no pasa se aparta con su motivo.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En diario.json, cada paso que añade o cambia una pieza o medida va seguido de su comprobación contra el tablero (C28 «el volumen devuelve sus vistas», C33 «no pisar un dato comprobado con una lectura suelta»). Una prueba falla si hay dos pasos seguidos sin comprobación entre ellos o si se usa después un paso que no pasó.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 22:52 («ya tienes unos puntos seguros: estudia qué foto sirve para asegurar los siguientes»). mensajes_pablo.txt (producto): 01/12 18:13 («que sea un proceso, no una acción»), 04/12 16:10 (comparar formas de varias fotos y repetirlo las veces necesarias antes de definir la planta), 05/12 07:04 (puntos por pares o tríos entre fotos), 05/12 17:31 («descubrir parcialmente, comprobar, descubrir parcialmente, comprobar… varias veces»). producto/docs/RELEVO.md §0b.

### C37 · Medir con geometría descriptiva (5 veces)

- **Qué corrigió:** Se medía en fotos en perspectiva como si fueran alzados, o con cámaras ajustadas sin comprobar, en vez de llevar cada plano a verdadera magnitud.
- **Fallo de método:** Medir sin método geométrico.
- **Regla:** En una foto en perspectiva solo se mide sobre un plano conocido llevado a verdadera magnitud (abatimiento) o en una foto casi de frente con escala; el volumen sale de las tres vistas.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada medida sacada de una foto lleva «metodo» de una lista cerrada (plano acotado, alzado casi de frente, abatimiento con su rectángulo y su ancho conocido, suelo por círculos, Google Earth); se rechaza una medida en perspectiva sin método o «a ojo». En cada abatimiento (vista con «plano» en tres_vistas), el rectángulo tiene que ser recto en la realidad y su ancho venir de la planta o de Google Earth, no de la misma foto.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 21:39 («de una foto, proyectar un plano, hacer un giro y un levantamiento»), 26/11 11:10 («utiliza la geometría descriptiva clásica: abatimientos en planos que conoces y giros»). mensajes_pablo.txt (producto): 04/12 22:03 («meter cosas en cajas, abatir planos de esas cajas»), 05/12 23:03 («con un alzado lateral, un alzado frontal y una planta de cubiertas no necesito más para sacar un volumen»), 06/12 07:09 («el abatimiento te permite de una perspectiva sacar un alzado»).

### C38 · Maquetas y proyecto frente a lo construido (5 veces)

- **Qué corrigió:** Se tomaban de la maqueta o del proyecto cosas que no se construyeron o que cambiaron en obra.
- **Fallo de método:** Tratar una fuente de proyecto como si fuera lo construido.
- **Regla:** Lo que solo sale de un proyecto o una maqueta no cierra ningún dato ni entra en el volumen firme; si las fotos de lo construido no lo ven donde deberían, se quita.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: en el tablero, las medidas de maqueta o proyecto llevan mecanismo «proyecto:» y no cierran solas (regla R7). Falta: (1) que la pieza que solo tiene apoyo de proyecto se dibuje como dudosa en la lámina y el visor; (2) para cada pieza que solo sale en fuentes de proyecto, mirar si alguna foto de lo construido con cámara la tendría que ver (dentro del encuadre y sin nada delante): si la ve y no está, se quita y se apunta.
- **De dónde:** conversacion_completa.md (semana del Salut): 21/11 16:07 («hay un proyecto antiguo y el construido: queremos el construido»), 22/11 23:25 («una maqueta que es orientativa»), 23/11 07:40 («no te puedes fiar de las escaleras de la maqueta»), 26/11 10:10 («la maqueta longitudinal sí conserva bien ese juego de rampas»), 26/11 10:24 («es una fuente que se planeó y que está en la maqueta, que nunca se llegó a construir»). maqueta_salut/ORDENES.md («la maqueta es solo organización»); tablero.py, regla R7.

### C39 · Elegir la mejor fuente para cada dato (5 veces)

- **Qué corrigió:** Se medía con la foto a mano en vez de con la que mejor daba el dato (un alzado acotado, una foto casi de frente).
- **Fallo de método:** No ordenar las fuentes por lo bien que dan cada dato.
- **Regla:** Cada dato se toma de la fuente que mejor lo da (plano acotado, luego foto casi de frente con escala, luego abatimiento, luego foto oblicua) y la siguiente sirve para comprobar.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: cadena.fuentes_para_vista ordena las fuentes y la cadena elige una y otra «para comprobar». Falta la comprobación: la medida de cada variable que usa el volumen viene de la primera fuente disponible de esa lista, o esa primera fuente también se ha leído; si hay un plano acotado de esa vista y la medida sale de una foto, aviso; si hay dos o más fuentes, la elegida y la de comprobar son distintas.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 17:02 («esa foto está bien para la parte superior porque es casi un alzado; para las primeras plantas esta da menos margen de error»), 23/11 07:40 («hay fotos donde sale la escalera mejor que en otras»), 25/11 11:58 («es casi un alzado: sirve para proporcionar más en detalle»). mensajes_pablo.txt (producto): 05/12 07:40 («no haber seleccionado la imagen con cotas que tenemos: hubiese sido súper rápido»), 05/12 07:52 («en el alzado ya están las partes situadas»). producto/docs/RELEVO.md §7 («se midió en una foto lo que un alzado acotado ya daba»).

### C40 · Cortar el modelo para imprimir (5 veces)

- **Qué corrigió:** La división del modelo en dos piezas no se podía montar, cortaba por donde no debía y dejaba láminas de grosor cero.
- **Fallo de método:** Diseñar la división sin comprobar el montaje ni mirar qué caras coinciden con el corte.
- **Regla:** Un plano de corte no coincide con ninguna cara del modelo; las piezas encajan bajando en vertical; lo más simple que encaje.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Distancia del plano de corte a cualquier cara horizontal del modelo ≥ 0,1 m reales (≥ 0,3 mm a 1:300); intersección de las dos partes = 0; montaje: la parte de arriba baja en vertical sin chocar (su huella barrida hacia abajo no corta a la de abajo salvo en el encaje, con la holgura dicha); holgura medida en el archivo = la indicada (0,1 mm por lado en resina) ±0,02 mm.
- **De dónde:** conversacion_completa.md (semana del Salut): 28/11 10:27 (la llave necesitaba un surco de entrada y un canal: no habría podido bajar), 28/11 12:08 («se ha cortado el modelo donde no resulta bueno»), 28/11 12:16 («dos partes del modelo que coincidan y ya está»), 30/11 17:00 («creo que un encaje sería suficiente»), 30/11 17:49 (las vigas salían «con pelos»: el corte caía justo en su cara de abajo).

### C41 · Corregir sobre la marcha (4 veces)

- **Qué corrigió:** Cada diferencia se corregía en cuanto aparecía, moviendo otras cosas y tapando el error real.
- **Fallo de método:** Corregir antes de tener todas las diferencias apuntadas.
- **Regla:** Primero se pasan todas las comprobaciones y se apuntan todas las diferencias; después se corrige el programa una vez; después se repite todo.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** El comando del proyecto escribe en diario.json, por vuelta, primero la lista completa de diferencias (todas las comprobaciones con sus números) y después los cambios. Una prueba falla si un cambio de tres_vistas.json o del código no cita en el diario las diferencias que lo justifican, o si después del cambio no se ha repetido la tanda completa.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 18:28 («no entiendo por qué vas a corregir cosas del modelo en vez de anotarlas»), 22/11 20:21 («comparar zona por zona y anotar las diferencias, sin corregir sobre la marcha»), 23/11 01:40 («te pones a corregir lo que te he dicho en vez de mejorar el método»), 25/11 10:18 («no cambies todo: a lo mejor los puedes cambiar y comprobar juntos»). maqueta_salut/METODO_VERIFICACION.md.

### C42 · Leer todas las marcas de Pablo (4 veces)

- **Qué corrigió:** Marcas de Pablo sobre fotos y croquis (muros en verde, líneas rojas para quitar) que no se aplicaban o se leían al revés.
- **Fallo de método:** Leer solo parte de lo marcado, o fuera de su contexto.
- **Regla:** Cada marca de Pablo se lee, se asigna a una pieza y a una acción, y no se da la corrección por hecha hasta que todas están aplicadas.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Las capturas que manda Pablo pasan por bordes.trazos_pintados (rojo, azul, verde, amarillo): cada trazo detectado tiene que acabar asignado a una pieza y a una acción (quitar, añadir, recto, curvo, medir) en decisiones.json. Trazos sin asignar > 0 → la corrección no se da por hecha.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 10:14 («en la planta baja hay muros en verde que no has tenido en cuenta»), 25/11 15:17 («ves una referencia pero no entiendes las referencias totales»), 26/11 11:52 (los lucernarios puestos en el edificio colindante por leer mal la marca), 26/11 14:38 («al menos 2 o 3 veces te señalé en línea roja algo que tienes que quitar»). maqueta_salut/ORDENES.md M6.

### C43 · Muros con grosor y ventanas bien dibujadas (4 veces)

- **Qué corrigió:** Plantas con bloques macizos en vez de muros con grosor, y ventanas sin jambas ni carpintería.
- **Fallo de método:** Dibujar volúmenes donde hay que dibujar construcción.
- **Regla:** En planta y sección, los muros cortados llevan su grosor y los huecos se dibujan como en arquitectura.
- **Tipo:** representacion · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** Con los datos de hoy no se puede: el producto solo tiene volúmenes macizos y huecos como rectángulos, sin grosor de muro ni carpintería. Si se añaden (grosor por cara, tipo de hueco), es codificable: muros cortados con doble línea y trama, grosor entre 0,15 y 0,50 m, huecos con jambas y doble línea de vidrio.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:18 («pon anchos de muros, no bloques»), 23/11 07:57 (muros de carga de 30 cm, muro proyectado con dos líneas, ventanas como se dibujan en arquitectura), 25/11 17:08 (rechaza esa representación tan pobre de las ventanas: «piensa en nuestros estándares de calidad de representación»), 26/11 21:54 (detalle de carpintería).

### C44 · Escaleras bien dibujadas y que funcionen (4 veces)

- **Qué corrigió:** Escaleras dibujadas sin peldaños, sin rellanos a la cota de los forjados y sin altura libre.
- **Fallo de método:** Dibujar una escalera que no se puede subir.
- **Regla:** Una escalera tiene rellanos a la cota de cada forjado, paso libre para la cabeza y peldaños iguales, y se dibuja con lo cortado y lo visto.
- **Tipo:** representacion · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** El producto no modela escaleras ni interiores, así que hoy no hay nada que comprobar. Si llega a hacerlo: rellanos a la cota de cada forjado ±0,05 m, paso libre ≥ 2,10 m en toda la escalera, peldaños iguales (contrahuella entre 0,15 y 0,19 m).
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 11:25 («haces un corte por escalera que no tiene escaleras»), resumen del 26/11 (la representación normal de una escalera; el espacio para que pase la cabeza; una parte en sección y otra vista), 26/11 11:52 (no sube hasta la última planta; losa más grande para la curva; los rellanos coinciden con los forjados), 26/11 22:19 (el rellano dentro del cono y una parte para la vuelta). maqueta_salut/ORDENES.md R4.

### C45 · Los croquis dan relaciones, no medidas (4 veces)

- **Qué corrigió:** Se copiaban medidas de los dibujos a mano de Pablo, que solo explicaban cómo se relacionan las partes.
- **Fallo de método:** Tomar un croquis como fuente de medidas.
- **Regla:** Un croquis da relaciones (qué toca con qué, qué es paralelo); sus medidas son supuestos hasta que una foto o una cota las confirme.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Las medidas del tablero cuya fuente es un croquis o dibujo de Pablo entran con «supuesto»: true (no cierran). Sus relaciones entran como reglas con «comprobada»: false hasta que una fuente las vea. Un programa lista las variables del volumen cuyo valor sale solo de un croquis.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 10:00 («no tienes que trasladar el modelo a mis proporciones: entiende el juego y coge las proporciones de las fotos»), 22/11 11:45 («las secciones no están representadas en tamaño, pero sí en forma»), 22/11 19:46 («aunque las proporciones estén mal»), 25/11 12:24 («¿por qué 0,6? mide eso otra vez»: salía del croquis).

### C46 · Buscar también planos, en varios idiomas (4 veces)

- **Qué corrigió:** La búsqueda se limitaba a fotos, en un idioma, y dejaba fuera planos e imágenes acotadas.
- **Fallo de método:** Buscar solo lo fácil.
- **Regla:** Se buscan fotos, planos y documentos, en los idiomas del país del edificio y en inglés, con prioridad a lo que trae medidas.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** El plan de búsqueda lleva idiomas (los del país del edificio más inglés), tipos (fotos, planos, alzados, artículos, maquetas) y fuentes especializadas; al terminar, recuento por tipo e idioma. Falla si no hay ninguna búsqueda de planos o de algún idioma del país, o si una imagen con cotas encontrada no pasa a la selección.
- **De dónde:** mensajes_pablo.txt (producto): 30/11 15:54 (buscar en Instagram, documentales, bancos de imágenes, en ruso, ucraniano e inglés, y en páginas de brutalismo), 30/11 15:55 (criterio de idioma, de fuentes y de prioridad), 30/11 21:18 («también tiene que buscar planos y todo tipo de información relevante»), 05/12 07:40 (la imagen con cotas no se seleccionó).

### C47 · El diagrama de arquitectura manda (4 veces)

- **Qué corrigió:** Se trabajaba fuera de la arquitectura acordada y se dibujaban diagramas nuevos en vez de actualizar el de siempre.
- **Fallo de método:** Perder el rumbo saliéndose del plan común.
- **Regla:** El diagrama de arquitectura manda: cada trabajo dice en qué caja está y se actualiza el mismo diagrama.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada módulo de proceso/ aparece en la tabla de cajas del diagrama (docs/historico/ESTADO_Y_ROADMAP.md §2c); una prueba lista los módulos sin caja y las cajas sin módulo; cada entrada del diario dice su caja.
- **De dónde:** mensajes_pablo.txt (producto): 04/12 12:19 («hasta que no encuentres lo que ya estábamos hablando… no me vuelvas a contactar»), 05/12 16:29 («has hecho un diagrama nuevo; teníamos uno que tienes que recuperar»), 05/12 16:30 («nunca te salgas de este diagrama»), 05/12 18:16 («no veo el auditaje con lo existente, la arquitectura y el proceso»). producto/docs/RELEVO.md §0.

### C48 · La fuente del Salut (4 veces)

- **Qué corrigió:** La fuente del pie de la torre se puso, se quitó y se volvió a poner según lo que Pablo iba viendo; al final se quitó porque estaba mal dibujada.
- **Fallo de método:** Un elemento cuya forma no se lee en ninguna foto se modeló con una figura cualquiera.
- **Regla:** Es un hecho de un solo edificio. Lo general ya está en C38 «maquetas y proyecto frente a lo construido» (lo que sale en la maqueta y no se construyó) y C02 «piezas, huecos y líneas que ninguna foto enseña» (formas inventadas).
- **Tipo:** fuentes · **Se comprueba sola:** no · **Solo de un edificio:** sí
- **Cómo comprobarla:** No hay comprobación general que diga si existió una fuente concreta. Las generales que habrían avisado: C38 «maquetas y proyecto frente a lo construido» (apoyo solo de maqueta) y C02 «piezas, huecos y líneas que ninguna foto enseña» (un círculo sin trazo de ninguna foto). No se toca el edificio.
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 10:24 («es una fuente que se planeó y nunca se llegó a construir»), 26/11 11:10 («en la foto histórica veo la fuente, debajo del pilar»), 26/11 15:19 («una fuente que sí fue realizada»), 27/11 01:40 («quita la fuente porque está mal: un círculo y ya está»). maqueta_salut/ORDENES.md E12 («sin fuente»).

### C49 · Esquinas rectas que salen en diagonal (4 veces)

- **Qué corrigió:** Perfiles que en las fotos acaban en ángulo recto (la base de la torre, el cuello) salían en diagonal o con una losa volada en forma de T.
- **Fallo de método:** Inventar perfiles (losas voladas, fondos inclinados) donde la foto ve un quiebro a 90°; leer como superficie inclinada lo que eran vigas vistas desde abajo.
- **Regla:** El número y el ángulo de las esquinas de un perfil salen de la foto que lo ve de perfil.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En cada foto con cámara que ve el perfil (bordes_fotos.json), bordes.comparar_trazo compara también las esquinas: una esquina de 90° en la foto que en el volumen sale como dos de unos 45° o como un tramo inclinado es una diferencia. En las vistas trazadas, el ángulo entre tramos seguidos de la silueta del volumen en el alzado = el del trazo de la foto ±5°.
- **De dónde:** conversacion_completa.md (semana del Salut): resumen del 23/11 («la parte de abajo acaba en ángulo recto»), 26/11 14:38 («hay una primera planta que se mete más para adentro y acaba en ángulo recto… es algo tan básico que te lo pido desde el principio»), resumen del 27/11 («esta T que formas ahí es un fallo»; «la base del tambor acabando en diagonal algo que es en ángulo recto»), resumen del 27/11 (croquis del arranque de la torre: azul cortado, rojo proyectado). maqueta_salut/ORDENES.md E5; maqueta_salut/RONDA_ABSOLUTA.md §6.

### C50 · Anchos distintos y plantas retranqueadas (3 veces)

- **Qué corrigió:** Cuerpos hechos como un prisma de un solo ancho cuando las fotos ven plantas retranqueadas o anchos distintos.
- **Fallo de método:** Extruir un contorno entero sin mirar si cambia de ancho con la altura.
- **Regla:** Cada cambio de ancho o retranqueo que se ve en una foto es un cambio de pieza en el volumen.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En cada alzado (foto casi de frente o abatida): ancho de la silueta del edificio a la altura de cada planta (cada paso de forjado leído) frente al ancho de la silueta frontal del volumen a esas mismas alturas: diferencia ≤ max(0,3 m; 2 %). Cada esquina de la silueta de la foto donde cambia el ancho tiene su esquina en la silueta del volumen a la misma altura ±0,2 m. Como un alzado no dice qué parte está metida, se cruza con la planta o el lateral (C29 «una medida, la misma en todas las vistas»).
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 14:38 («hay una primera planta que se mete más para adentro y acaba en ángulo recto: es un detalle muy característico»). mensajes_pablo.txt (producto): 06/12 07:09 («la parte inferior del instituto tiene un retranqueo respecto a la superior: los alzados van a ser engañosos»), 06/12 21:57 («el instituto tiene distintos anchos»). (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C51 · Secciones por los sitios que importan (3 veces)

- **Qué corrigió:** Las secciones pasaban por sitios fáciles y no por los que explican el edificio (escalera, cambios de altura).
- **Fallo de método:** Elegir secciones que no comprueban nada.
- **Regla:** Las secciones pasan por los ejes de las piezas principales, por cada cambio de altura y por las filas de huecos.
- **Tipo:** representacion · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Las secciones de la lámina (tres_vistas.seccion) se eligen solas: por el eje de cada pieza principal, por cada cota superior distinta en planta y por cada fila de huecos. Prueba: cada pieza con altura propia la corta al menos una sección, y ninguna sección pasa a menos de 0,3 m de una arista vertical (un corte que roza no explica nada).
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 16:32 («8 secciones significativas, 3 de ellas longitudinales»), 22/11 19:38 («¿las secciones cogen puntos significativos como la caja de escaleras o las alturas complejas?»), 26/11 11:10 («una sección longitudinal que coja el bar como alzado»).

### C52 · Vistas alineadas y cotas compartidas en las láminas (3 veces)

- **Qué corrigió:** Plantas, secciones y alzados sueltos, cada uno a su escala y con sus cotas, sin poder leerlos juntos.
- **Fallo de método:** No alinear las vistas ni compartir las cotas.
- **Regla:** En cada lámina, alzado y sección comparten eje con la planta, y la misma cota tiene el mismo número en todas las vistas.
- **Tipo:** representacion · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En la lámina de tres_vistas: el alzado frontal tiene la misma escala y el mismo eje de anchos que la planta (las aristas verticales caen a ±0,5 mm en el papel) y el lateral comparte el eje de fondos; cada cota escrita en una vista que también se ve en otra aparece con el mismo número.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 10:44 («sección longitudinal, alzado y sección que coincidan y sean fáciles de poner cerca»), 26/11 12:11 («un sistema de cotas que relacionen planta, sección y alzado»), 26/11 12:31 («dibuja las proyecciones en todo»).

### C53 · Entregar láminas antiguas (3 veces)

- **Qué corrigió:** Se enviaban láminas fijas antiguas, con decisiones ya cambiadas, junto a las nuevas.
- **Fallo de método:** Entregables que no salen de los datos de hoy.
- **Regla:** Todo lo que se entrega se genera, en la misma vuelta, desde los datos actuales.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada archivo entregado lleva dentro la huella (suma) de tablero.json y tres_vistas.json con que se hizo; antes de enviarlo se recalcula la huella actual y, si no coincide, no sale. Lo superado va a una carpeta de histórico que el empaquetador no lee.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 15:09 («ya no quiero ver las fotos antiguas: pon esta en todos los planos»), 26/11 09:55 («estás cogiendo un plano antiguo»), 26/11 14:53 (el ángulo de 90° venía de láminas antiguas reenviadas: maqueta_salut/RONDA_ABSOLUTA.md §7). maqueta_salut/METODO_COMPROBACION.md, puerta 5.

### C54 · Dos referencias independientes (3 veces)

- **Qué corrigió:** Medidas dadas por buenas con una sola foto, o comprobadas con la misma foto de la que habían salido.
- **Fallo de método:** Confundir una lectura con una comprobación; comprobar con la misma fuente es circular.
- **Regla:** Una medida solo es buena con dos fuentes independientes (distinto método o fuente); la foto de la que sale un dato no lo comprueba; si una tercera discrepa, se dice.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe: el tablero solo da una variable por «cerrada» con dos mecanismos independientes, y expediente/verificador.py no cuenta las lecturas internas. Falta: un número en cada vuelta (porcentaje de variables que usa el volumen en estado «cerrada»), que las «acotada» de un solo mecanismo y las «supuesta» salgan dudosas en la lámina y el visor, y que las lecturas discordantes se enseñen siempre.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:40 («ya tengo lo que necesito de las fotos: es en sí un fallo de método»), 28/11 15:20 («todo tiene que estar comparado con dos fotos o referencias distintas donde tengan que encajar»), 28/11 15:39. expediente/verificador.py (decisión de Pablo del 01/12: las lecturas «internas», sacadas solo de otras medidas del modelo, no cuentan); maqueta_salut/ORDENES.md M9; maqueta_salut/REVISION_20.md; producto/docs/RELEVO.md §7 («dar por cerrado lo que no lo estaba»).

### C55 · Escalones que no existen (3 veces)

- **Qué corrigió:** Escalones pequeños entre superficies que en las fotos son continuas (rampa y terraza, balcón y habitación).
- **Fallo de método:** Cada pieza con su propia cota, sin atar las que tienen que coincidir.
- **Regla:** Donde dos superficies se juntan sin escalón en las fotos, están a la misma cota y salen del mismo número.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En el volumen, para cada par de caras horizontales que se tocan en planta (a ≤ 0,05 m): diferencia de cota < 0,05 m (continuas) o ≥ 0,15 m con una fuente que la vea (escalón real). Los saltos entre 0,05 y 0,30 m sin fuente salen como «escalón dudoso». En el tablero, las cotas que tienen que coincidir (rampa que llega a una terraza) se atan con una regla «igual».
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:20 («no hay un escalón: ese escalón no existe, ahí coinciden los dos planos»), 23/11 09:38 (rampa y escalera: la rampa llegaba 60 cm por encima de la terraza), 26/11 21:54 («te estás cortando los forjados, que tienen como un escalón»; balcón a la cota de la habitación).

### C56 · De lo grande a lo pequeño (3 veces)

- **Qué corrigió:** Se ponían detalles antes de tener bien el cuerpo en el que van.
- **Fallo de método:** No seguir el orden con el que se dibuja un edificio.
- **Regla:** No se coloca un detalle antes de tener situado su marco.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ya existe el orden: niveles del tablero (volumen fundamental → secundarios → huecos → ventanas → carpinterías) y cadena._orden_de_piezas. Falta la comprobación: ninguna pieza de nivel n+1 (dentro de otra) se traza mientras la que la contiene no tenga «acotadas» o «cerradas» la posición y el tamaño de la cara en que va; el diario lo comprueba vuelta a vuelta.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 12:54 (primero plantas, secciones y alzados, y luego el volumen), 22/11 17:14 (empezar por las zonas clave: no es lo mismo empezar por un sitio que por otro). mensajes_pablo.txt (producto): 05/12 07:13 («primero el volumen fundamental, luego los secundarios, luego huecos y salientes, luego ventanas y luego carpinterías»).

### C57 · La época de cada foto (3 veces)

- **Qué corrigió:** Se mezclaban en el mismo modelo cosas de 1984 y cosas añadidas después (vallas, reformas, rótulos).
- **Fallo de método:** No apuntar de qué año es cada fuente.
- **Regla:** Cada fuente lleva su año; se modela la época elegida y lo de otra época solo apoya si coincide.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada imagen de fuentes.json lleva «año» (si falta, «por clasificar», y no cierra nada). Ya existe en el tablero: medidas con su época, y las de otra época solo se adoptan si no hay nada, no cierran y, si no coinciden, se apuntan como cambio. Falta: un programa que liste las variables cerradas solo con fuentes de otra época y las piezas cuyo trazo sale de una foto de otra época.
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 11:10 (los alrededores «como estaba histórico»), 26/11 14:20 («la foto histórica responde más al concepto original; luego se pusieron vallas»), 27/11 01:47 («el plano de lugar cógelo de la histórica»). maqueta_salut/PASADA_1.md (lo de +4,5 es reforma actual); maqueta_salut/REVISION_GENERAL.md H4 (rótulo añadido después); maqueta_salut/ORDENES.md M9 y L4.

### C58 · Entre 30 y 50 fotos buenas (3 veces)

- **Qué corrigió:** El buscador juntaba cientos de fotos parecidas en vez de una selección corta y variada.
- **Fallo de método:** Medir el buscador por cantidad y no por cobertura.
- **Regla:** Entre 30 y 50 fotos buenas, de todos los lados y de fuentes distintas.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En la selección (seleccion.json): entre 30 y 50 fotos (o todas si hay menos); al menos una por cada lado del edificio con candidatas (frente, costado, detrás, desde arriba); ninguna fuente (web o autor) con más del 30 % de las elegidas; sin repetidas («misma_que»).
- **De dónde:** mensajes_pablo.txt (producto): 01/12 14:28 («¿quién quiere 700 fotos? entre 30 y 50 muy buenas, de distintos ángulos y fuentes»), 04/12 16:29 («una estructura flexible y adaptable»), 04/12 16:30 («¿por qué dices 700 si hemos acotado el agente a 30-50?»).

### C59 · Una pantalla que sirva para cualquier edificio (3 veces)

- **Qué corrigió:** La pantalla no servía para empezar un edificio nuevo y era difícil de entender.
- **Fallo de método:** Diseñar la pantalla para el caso en curso.
- **Regla:** La pantalla sirve para cualquier edificio y se entiende sin explicaciones.
- **Tipo:** representacion · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** Que se entienda lo dice quien la usa; no lo puede decir un programa. Lo comprobable es parcial: que funciona con un edificio nuevo sin tocar código (abrir un caso vacío y seguir los pasos) y que no enseña códigos internos (C21 «hablar claro»).
- **De dónde:** mensajes_pablo.txt (producto): 30/11 21:17 («es una interfaz muy rara: con el nuevo edificio no serviría para nada»), 01/12 18:27 («tiene que tener un modo muy distinto de interactuar»), 04/12 12:46 («el usuario tiene una interfaz absolutamente complicada»).

### C60 · Situar las fotos con lo que no se repite (3 veces)

- **Qué corrigió:** La dirección desde la que estaba hecha una foto se fijó mal porque solo se usaron elementos que se repiten.
- **Fallo de método:** Situar una foto o girar una pieza con referencias periódicas, que encajan con cualquier giro múltiplo del paso.
- **Regla:** La orientación de una foto o de una pieza se fija con al menos un elemento que no se repite.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Al situar una foto o girar una pieza con elementos repetidos de paso p, el ajuste busca todas las soluciones con un error parecido (dentro de un 10 %) separadas por p. Si hay más de una, exige un elemento único marcado en los trazos o en los hechos (una escalera, un rótulo, una puerta) que deje solo una; si no lo hay, la orientación queda «dudosa» y no se mide con ella. Además, el orden de izquierda a derecha de las piezas en la foto tiene que ser el del volumen visto desde esa dirección.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 15:17 (fijar la vista con las letras, la escalera y el total de muros, no con una sola referencia), 26/11 09:48 («la foto está hecha desde un dron, desde el lado de la plaza, con la escalera a la derecha»), 26/11 14:10 («mira la posición de las letras, la relación de la claraboya y la escalera, la caída del agua»). maqueta_salut/METODO_GENERATRICES.md (la dirección de vista de una foto estaba mal porque los muros se repiten cada 18,9°).

### C61 · Rótulos que se pisan o se salen (3 veces)

- **Qué corrigió:** Láminas con rótulos que se pisaban, que caían sobre líneas o que se salían del dibujo o de la hoja.
- **Fallo de método:** Comprobar la geometría y no el dibujo.
- **Regla:** Ninguna lámina sale con rótulos que se pisan, sobre líneas sin halo, cortados por el marco o fuera de su dibujo o de la hoja.
- **Tipo:** representacion · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Llevar al producto maqueta_salut/calidad_grafica.py (se ejecuta al guardar cada hoja): rótulos que se pisan, sobre líneas sin halo, cortados por el marco, fuera de su dibujo o fuera de la hoja = 0 en cada lámina que se enseña.
- **De dónde:** conversacion_completa.md (semana del Salut): 26/11 11:25 («la representación en plano me da vergüenza»), 26/11 22:37 («mejora mucho esa representación»), 27/11 02:17 («deberías tener una representación gráfica extraordinaria; metes errores que deberías tener corregidísimos»). maqueta_salut/ORDENES.md R10; maqueta_salut/calidad_grafica.py y maqueta_salut/CALIDAD_GRAFICA.md.

### C62 · Números sin origen (2 veces)

- **Qué corrigió:** Números del modelo que nadie había medido ni podía justificar.
- **Fallo de método:** Poner valores sin fuente y tratarlos como medidos.
- **Regla:** Cada número del volumen tiene fuente, método y margen; lo que no lo tiene es un supuesto y se dibuja como dudoso.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada variable que usa el volumen (lo que tres_vistas lleva al tablero y las medidas de sus piezas): al menos una medida con «fuente» y «metodo» no vacíos y no «supuesto»; si solo tiene supuestos, la pieza va dudosa en la lámina y en el visor. Números sin origen = 0 para dar algo por cerrado.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:40 («¿y en base a qué coges esas cotas?»), 25/11 12:24 («¿por qué 0,6? ¿por qué no más?»; «justifícame por qué X vale eso»; «¿de dónde te sacas esa medida para la base del tambor?»). maqueta_salut/RONDA_ABSOLUTA.md (el −0,5 de la banda «nunca se midió»); producto/docs/RELEVO.md §2 («nunca un número inventado»).

### C63 · Piezas sueltas y malla rota (2 veces)

- **Qué corrigió:** Archivos 3D con piezas sueltas (letras flotando, lamas separadas del cuerpo) y caras de grosor cero.
- **Fallo de método:** Exportar sin comprobar la malla.
- **Regla:** Ningún archivo 3D sale sin ser cerrado, de un solo cuerpo por parte y sin láminas de grosor cero.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Sobre cada STL (maqueta_salut/stl_limpio.py → comprobar ya lo hace allí; falta en el producto): estanco, 0 aristas no manifold, 0 aristas abiertas, número de cuerpos = número de partes declaradas, ningún cuerpo de menos del 0,1 % del volumen total, volumen igual al del modelo ±0,5 %; en los cortes, el área de la sección justo por encima y por debajo no salta más de un 5 %.
- **De dónde:** conversacion_completa.md (semana del Salut): 28/11 12:16 («vamos a tener tantas piezas sueltas en ningún lado»), 30/11 17:49 («las vigas aparecen como una parte que se queda dentro de la parte baja, como con pelos»). Resumen del 30/11 (los pelos se veían en los renders y se dieron por buenos); maqueta_salut/ORDENES.md D3.

### C64 · Fotos deformadas y cámaras sin comprobar (2 veces)

- **Qué corrigió:** Se medía con fotos de pantalla o escaneos deformados como si fueran fieles, y con cámaras ajustadas a los mismos puntos que luego se comprobaban.
- **Fallo de método:** No probar la foto ni la cámara antes de medir con ellas.
- **Regla:** Cada foto se prueba antes de medir (escalas iguales en sus dos direcciones) y cada cámara se comprueba con puntos que no se usaron para situarla; si falla, la foto solo vale para cocientes dentro de una fila.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada foto: dos escalas independientes (la vertical por un paso repetido, la horizontal por un ancho conocido); si difieren más de un 3 %, «foto deformada» y sus lecturas solo entran como cocientes en la misma fila. Para cada cámara (bordes_fotos.json, camaras.json): se guarda qué puntos la situaron, y el error en puntos de control que no entraron tiene que ser ≤ 4 px (o ≤ 1 % del ancho del edificio en la foto); si no, la foto no se usa para comprobar bordes.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 15:26 («esas dos imágenes tienen tantas diferencias que no se deben al ángulo o la posición de la cámara»), 26/11 11:10 («las cámaras están mal puestas: coge proporciones de partes conocidas»). maqueta_salut/REVISION_GENERAL.md H1 (una foto de pantalla salía un 9–10 % más estrecha arriba); maqueta_salut/REVISION_20.md (una foto escaneada de 1984, deformada); maqueta_salut/METODO_VERIFICACION.md («lo que se verifica no entra en la calibración»).

### C65 · Una foto solo mide lo que ve de perfil (2 veces)

- **Qué corrigió:** Una cubierta inclinada se dio por plana porque se miró en una foto que la veía de canto.
- **Fallo de método:** Leer una pendiente o una profundidad en una foto que no puede verla.
- **Regla:** Una medida a lo largo de un eje solo vale si la vista ve ese eje (planta: ancho y fondo; frontal: ancho y alto; lateral: fondo y alto).
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada medida del tablero lleva su eje y la vista de la que sale; con los ejes de cada vista de tres_vistas (planta X e Y, frontal X y Z, lateral Y y Z) se rechaza la medida cuyo eje no está en su vista (p. ej. una pendiente en fondo leída en un frontal). En fotos oblicuas, el ángulo entre el eje medido y el plano de la imagen tiene que ser menor de 60°; si no, la medida no cierra.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:59 («aquí las verticales no se fugan, se fugan las horizontales: lo que entra y sale del muro solo lo ves en esta foto»), 25/11 16:03 («¿remate horizontal? acaba en inclinación para que corra el agua»). maqueta_salut/METODO_GENERATRICES.md («una foto solo mide lo que tiene de perfil»).

### C66 · Cuerpos redondos en perspectiva (2 veces)

- **Qué corrigió:** Las alturas de los cuerpos redondos se leían en cualquier punto de la foto y los cilindros desplazados se medían con un solo origen.
- **Fallo de método:** Medir un cuerpo redondo como si fuera plano.
- **Regla:** En un cuerpo redondo las alturas se leen en el centro de su silueta, cada cilindro con su propio centro.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Las lecturas de altura de piezas redondas guardan la columna de la foto en la que se midieron; |columna − centro de la silueta de esa pieza| ≤ 5 % de su ancho; si se leyó en el borde, se rechaza. Si varios cuerpos redondos no son concéntricos, cada uno se mide con su propio centro.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 14:04 («al ser un cilindro solo hay una vertical que es mejor tomar como real; hay 3 orígenes, uno por cilindro»), 25/11 15:42 («el cilindro de las letras tiene un poco de perspectiva; perspectivas encubiertas al ser un cilindro»). maqueta_salut/METODO_GENERATRICES.md.

### C67 · Lo que va encima tiene que caber en lo de abajo (2 veces)

- **Qué corrigió:** Una pieza puesta encima de otra quedaba con parte de su base en el aire.
- **Fallo de método:** Colocar piezas apiladas sin comprobar que la de arriba apoya en la de abajo.
- **Regla:** Una pieza que apoya sobre otra tiene su huella dentro de la cara de arriba de la de abajo, salvo un vuelo medido.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada regla apoya_sobre del tablero (y cada pieza de tres_vistas que esté encima de otra): la huella en planta de la de arriba, a la cota de apoyo, dentro de la cara superior de la de abajo con 0,1 m de tolerancia; lo que sobresalga tiene que ser un vuelo con medida propia. Con esto se detectaría la R12 de casos/salut/regresiones.md.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 12:24 (proporciones de lo que está encima del tambor y de la pirámide), 28/11 13:27 («la pirámide cae fuera del espacio inferior»). casos/salut/regresiones.md, R12 (no se detecta).

### C68 · Toldos, coches y árboles no son edificio (2 veces)

- **Qué corrigió:** Toldos y sombras se tomaron por partes del edificio (un muro, un pie cónico, un recoveco).
- **Fallo de método:** No separar lo que es edificio de lo que está delante.
- **Regla:** Toldos, sombrillas, coches, árboles, vallas y rótulos no son edificio.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** En cada foto, las zonas de objetos pasajeros (marcadas por el lector; el modelo de fachadas entrenado no tiene esas clases) se apartan: ningún trazo de tres_vistas ni borde de bordes_fotos.json puede tener más del 20 % de sus puntos dentro de ellas; si lo tiene, ese trazo no define ninguna pieza.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 19:57 y 19:59 («¿confundes un toldo con un muro?»). Resumen del 23/11 (el «cono» del pie de la columna era un toldo); maqueta_salut/RONDA_ABSOLUTA.md §8 (el recoveco de la fachada salía de unos toldos); maqueta_salut/METODO_VERIFICACION.md (árboles, verjas y coches dan bordes falsos).

### C69 · Cada medida con su margen (2 veces)

- **Qué corrigió:** Se trataban las medidas como exactas, o todas con el mismo margen.
- **Fallo de método:** No decir cuánto se sabe de cada número.
- **Regla:** Cada lectura lleva el margen que sale de cómo se leyó (píxeles por escala, error de la escala), no uno fijo.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Toda medida del tablero lleva «margen» o «min» y «max»; se rechaza la que usa el margen por defecto del tablero (1 % o 0,05 m) sin decir de dónde sale. En las lecturas de foto, margen ≥ error de marcado en píxeles × metros por píxel + error de la escala.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 23:35 («si tuviese un rango de números estaría en el rango y está bien: no es un método exacto, pero acaba en uno por probabilidades»). mensajes_pablo.txt (producto): 01/12 18:28 («falta que cada lectura traiga su propio margen, no la tolerancia de la medida»).

### C70 · No pararse por una foto que falta (2 veces)

- **Qué corrigió:** El trabajo se paraba por una foto que no existe.
- **Fallo de método:** Tratar cada dato como un paso obligatorio en vez de como una casilla más del conjunto.
- **Regla:** Lo que no se sabe queda abierto y el resto sigue; las incógnitas se cierran cuando encajan las de alrededor.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** El comando del proyecto siempre termina con un volumen parcial y la lista de lo que sigue sin saberse. Prueba: a un edificio inventado se le quita una foto y tiene que seguir saliendo el resto, con las mismas medidas en las variables que no dependían de esa foto.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 17:48 («esa imagen no la tengo: no te puede parar; déjala como incógnita y ya coincidirá, como en el buscaminas»), 22/11 17:54 («una planta y una sección pueden coincidir entre ellas y estar mal con una imagen: es un conjunto»).

### C71 · Lo pegado a una superficie curva sigue la curva (2 veces)

- **Qué corrigió:** Unas letras que siguen la curva de un cilindro se pusieron en un plano recto, y luego flotando separadas de él.
- **Fallo de método:** Pegar elementos a una superficie curva como si fuera plana.
- **Regla:** Lo que va pegado a una superficie curva sigue la curva y la toca.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada pieza que va en la cara de otra redonda: todos sus puntos de apoyo a la distancia del eje igual al radio de la madre ±0,1 m. Una pieza plana pegada a un cilindro (separación de más de 0,1 m en algún punto) o separada de él es un fallo.
- **De dónde:** conversacion_completa.md (semana del Salut): 22/11 10:15 («si vas a poner las letras, ponlas circulares alrededor del hotel: están rectas»), 27/11 01:40 («letras en volumen, arriba»). maqueta_salut/REVISION_GENERAL.md punto 4 (dicho el 22/11 y sin hacer el 26/11); maqueta_salut/RONDA_ABSOLUTA.md §14 (las letras flotaban 1,3 m).

### C72 · Resultados que no llegan al volumen (2 veces)

- **Qué corrigió:** Resultados calculados (círculos, lecturas) que no llegaban ni al volumen ni a la pantalla, y piezas del programa que trabajaban cada una por su lado.
- **Fallo de método:** Construir partes sin unirlas a la cadena.
- **Regla:** Todo lo que se calcula llega al tablero, al volumen y a la pantalla, o se dice por qué no.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada archivo de lecturas del caso (*_lecturas.json, abatimientos, alzados…) entra entero en el tablero: cada lectura aparece como medida (por su id) o en no_se_puede.json con su motivo. Lecturas huérfanas = 0. Y lo que el tablero sabe se ve en el volumen que enseña el visor (C28 «el volumen devuelve sus vistas»).
- **De dónde:** mensajes_pablo.txt (producto): 02/12 10:00 («si se han calculado los círculos, en la interfaz no está incorporado y tengo un 3D que no es lo que debería»), 06/12 21:34 («tienes que encajar todas las partes: abatimientos, buscaminas, los tres planos, cómo elegir las fotos… juntas, por separado o en cadena»). producto/docs/RELEVO.md §0 (un motor construido sin unir a nada). (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

### C73 · El producto es el volumen medible (2 veces)

- **Qué corrigió:** Se presentaba el agente buscador como si fuera el producto.
- **Fallo de método:** Perder de vista qué se entrega.
- **Regla:** El producto es el volumen medible (y sus planos); todo lo demás está a su servicio.
- **Tipo:** proceso · **Se comprueba sola:** no · **Solo de un edificio:** no
- **Cómo comprobarla:** Es una definición del producto, no un fallo medible. Se nota en que todas las comprobaciones acaban en el volumen (C28 «el volumen devuelve sus vistas», examen).
- **De dónde:** mensajes_pablo.txt (producto): 01/12 14:36 («el producto no es un agente: es una composición 3D en STL que el usuario pueda medir y reconstruir»), 01/12 14:54 («¿podría buscar un edificio y que el producto recogiese las fotos e hiciese el STL con un visor para medir y comprobar?»).

### C74 · Que no contradiga no es que confirme (2 veces)

- **Qué corrigió:** Una foto que no podía decir nada de una forma se contó como prueba de esa forma.
- **Fallo de método:** Confundir «no lo contradice» con «lo confirma».
- **Regla:** Una fuente solo apoya una medida si de verdad puede medirla (la ve, de perfil y con finura suficiente).
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Una medida solo cuenta como apoyo si su margen es menor que un tercio de la tolerancia de la variable y la pieza se ve sin nada delante en esa fuente; si no, la variable queda «acotada». El tablero ya distingue una relación «compatible» (cabe, pero con márgenes demasiado anchos) de una «comprobada»: lo mismo para las medidas.
- **De dónde:** conversacion_completa.md (semana del Salut): 23/11 01:29 y 01:40 (¿qué se está comprobando, si hay una curva clarísima en esa fachada?). maqueta_salut/PASADA_9.md y maqueta_salut/METODO_VERIFICACION.md («si una foto no contradecía una idea, la daba por confirmada»; «un rango de una cota no es una comprobación»).

### C75 · Lo transparente no es macizo (1 vez)

- **Qué corrigió:** Una barandilla modelada maciza cambiaba la silueta de la pieza aunque la cota medida fuera buena.
- **Fallo de método:** Comprobar cotas sueltas y no la silueta.
- **Regla:** Se compara la silueta de cada pieza, no solo su cota; lo transparente (barandillas, vidrio) no cuenta como macizo.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada pieza: alto de su silueta en el alzado del volumen = alto medido en la foto ±0,1 m. Las piezas marcadas como transparentes (barandillas) no se suman a la silueta maciza al comparar, o se modelan abiertas.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 15:26 («la visera está mal de alto»: la barandilla estaba hecha como un muro macizo y la visera salía de 2,9 m en vez de 1,89). maqueta_salut/METODO_GENERATRICES.md («un elemento transparente en la foto no puede ser macizo en el modelo»).

### C76 · Alzados dibujados, no imágenes del 3D (1 vez)

- **Qué corrigió:** Un alzado era una imagen del 3D, con los triángulos de la malla a la vista, en vez de un dibujo.
- **Fallo de método:** Entregar un render como si fuera un plano.
- **Regla:** Los alzados se dibujan con líneas (siluetas y aristas de verdad), nunca como imagen del 3D.
- **Tipo:** representacion · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Los alzados de la lámina salen de las siluetas y de las aristas de pliegue (ángulo entre caras > 10°); ninguna arista del facetado (< 10°) se dibuja, y no hay imágenes rasterizadas en la capa de los alzados.
- **De dónde:** conversacion_completa.md (semana del Salut): 25/11 12:24 («el alzado es como si hubieras hecho una foto al bloque, con los triángulos saliendo por el lado: representa el alzado bien hecho»).

### C77 · Formas geométricas, no piezas a medida (1 vez)

- **Qué corrigió:** Se hacían piezas a medida de un edificio (una «concha») en vez de reconocer formas geométricas conocidas.
- **Fallo de método:** Modelar cada curva a mano en vez de con formas generales.
- **Regla:** Las piezas curvas se reconocen como formas conocidas (cilindro, cono, revolución, paraboloide…) y se elige la que mejor explica las vistas.
- **Tipo:** volumen · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Para cada pieza curva: ajustar las formas de una biblioteca a sus trazos en las tres vistas (error medio en metros) y guardar el resultado; si la pieza está hecha a mano (trazos «construido» o barrido libre) y una forma de la biblioteca da menos error, aviso. Hoy cadena.modo_de_volumen todavía decide con la forma «concha»: la prueba de generalidad podría vigilar también nombres de formas de un solo edificio.
- **De dónde:** mensajes_pablo.txt (producto): 01/12 17:36 («haz un programa que entienda de matemáticas y reconozca formas: los paraboloides hiperbólicos pueden ser cubiertas y puentes; no es que quiera conchas, quiero formas»).

### C78 · Fotos de otros edificios (1 vez)

- **Qué corrigió:** El buscador traía fotos de otros edificios.
- **Fallo de método:** No comprobar que cada foto es del edificio.
- **Regla:** Ninguna foto entra sin estar comprobado que es del edificio.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Ninguna imagen entra en la cadena sin es_el_edificio = «si», dado por dos lectores (el curador y una lectura visual) o por emparejar rasgos con una foto ancla del edificio; las «no» y «duda» quedan fuera. Prueba: 0 imágenes usadas con es_el_edificio distinto de «si».
- **De dónde:** mensajes_pablo.txt (producto): 01/12 13:11 («que te pongas a buscar fotos y salgan otros edificios: imagina el caos que metes»).

### C79 · Que funcione sin vídeo (1 vez)

- **Qué corrigió:** El método se apoyaba en el vídeo, que la mayoría de los edificios no tendrán.
- **Fallo de método:** Depender de una fuente que no siempre existe.
- **Regla:** El método tiene que funcionar sin vídeo.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Las pruebas de punta a punta (edificio inventado y los tres de desarrollo) se pasan también sin ningún vídeo y tienen que dar volumen y comprobaciones; si un caso solo funciona con vídeo, falla.
- **De dónde:** mensajes_pablo.txt (producto): 05/12 19:43 («entiende que no siempre vamos a tener vídeo»).

### C80 · Medir el archivo que se entrega (1 vez)

- **Qué corrigió:** Se daba por buena la escala del archivo final sin medirlo.
- **Fallo de método:** Comprobar el modelo y no lo que se entrega.
- **Regla:** Se mide el archivo que se entrega, no el modelo del que sale.
- **Tipo:** medidas · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Del STL entregado: alto total y ancho, fondo y alto de cada pieza (por cortes) × escala = las medidas del tablero ±0,1 mm; si no, no sale.
- **De dónde:** maqueta_salut/ORDENES.md D5 (orden de Pablo del 04/12 en la sesión del Salut): antes de entregar, el propio archivo se mide contra el cuadro de cotas × 1000/300 (maqueta_salut/comprobar_medidas.py → MEDIDAS_1-300.md).

### C81 · Preparar bien el material (1 vez)

- **Qué corrigió:** Fotos recortadas de más, una cámara distinta para cada fotograma de una misma toma y planos de cosas distintas mezclados.
- **Fallo de método:** Preparar mal el material antes de medir.
- **Regla:** Las fotos se usan enteras (o con su recorte apuntado), los fotogramas de una toma comparten cámara y no se mezclan planos de cosas distintas.
- **Tipo:** fuentes · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Cada vista de tres_vistas guarda el tamaño de la foto original y el recorte; una vista abatida sin alto exige que «tamano» sea el de la foto original (el alto sale de la perspectiva, que depende del centro de la imagen): si no coincide, falla. Los fotogramas de una misma toma comparten una sola cámara.
- **De dónde:** producto/docs/RELEVO.md §7 («preparar mal el material: recortar de más, una cámara por fotograma, mezclar planos»; lo encontró una auditoría, no lo dijo Pablo). mensajes_pablo.txt (producto): 05/12 14:48 («es verdad que era el tamaño»).

### C82 · Retirar herramientas que hacían falta (1 vez)

- **Qué corrigió:** Se retiraron herramientas que hacían falta (medir el suelo con circunferencias, comparar tramos con los bordes).
- **Fallo de método:** Quitar partes del programa sin probar qué se pierde.
- **Regla:** No se retira una herramienta sin probar antes que nada empeora sin ella.
- **Tipo:** proceso · **Se comprueba sola:** sí · **Solo de un edificio:** no
- **Cómo comprobarla:** Antes de retirar un módulo se pasan el examen y todas las comprobaciones con él y sin él: si algún número empeora o alguna comprobación deja de poder hacerse, no se retira. Lo retirado se apunta con el motivo y el número que lo justificó.
- **De dónde:** mensajes_pablo.txt (producto): 06/12 22:24 («puedes hacer una circunferencia y saber lo que es un metro… revisa el código, que te tengo que dar una instrucción simple que no tienes asimilada como método»). producto/docs/RELEVO.md §7 (la cámara por circunferencia y la comparación de tramos se retiraron el 06/12 y eran justo lo que faltaba). (Lo posterior al 06/12 07:10 no está en mensajes_pablo.txt: sale del historial de la sesión.)

## Lo que Pablo pidió y no es una corrección (fuera del catálogo)

Encargos y órdenes que no corrigen un error, para que no se confundan con lo anterior:

- Planos en PDF para imprimir (A4 de 15 hojas como mucho, A3 con fotos) y la carpeta de dibujos explicativos.
- Leyendas de los planos en ucraniano (26/11).
- La maqueta desmontable, los cuatro modelos y la versión para molde de silicona y hormigón (27–28/11); la holgura de 0,1 mm por lado en resina.
- Interiores supuestos solo en planos (núcleo, pasillo de 1,20, muros radiales, balcones de 1,20), autorizados el 26/11 después de prohibir los inventados.
- Proveedores de moldes: escribir por correo sin pedir permiso cada vez, no comprar nunca, instrucciones claras de una acción por línea (ORDENES.md C1–C3).
- Fotos y vídeos de terceros nunca en el repositorio; sin búsquedas de pago sin su permiso; no tocar el entorno (RELEVO.md §2).
- Funciones pedidas para el producto: subir fotos a mano, guardar fotos y trabajos por proyecto, un visor de STL, el modelo entrenado en Hugging Face, el buscador de fotos.
