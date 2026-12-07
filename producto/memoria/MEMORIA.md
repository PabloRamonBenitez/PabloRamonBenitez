# Memoria del proyecto

Sale de `memoria/memoria.json` con `python -m proceso.memoria`. **No se edita a mano:** se cambia memoria.json y se rehace.

La memoria escrita del proyecto (spec M). La página que se lee, memoria/MEMORIA.md, sale de aquí con «python -m proceso.memoria». Se escribe en el mismo cambio que aplica una decisión, una lección, un aporte o una respuesta de Pablo. No lleva cifras de la maqueta ni del examen: la lee también un lector a ciegas.

## Intención: lo que quiere Pablo, en sus palabras

- **07/12/2026** (Pablo): «Estoy pasando contigo el mismo proceso que con el Hotel Salut; en vez de hacer un método estoy corrigiendo un edificio.» → Un método que valga para cualquier edificio, no corregir un edificio a mano. Cada error que señala se convierte en una comprobación general.
- **06/12/2026** (Pablo): «Con un alzado lateral, un alzado frontal y una planta de cubiertas, yo no necesito más como arquitecto para sacar un volumen.» → El volumen sale de tres vistas (planta de cubiertas y dos alzados), por piezas y de lo grande a lo pequeño.
- **06/12/2026** (Pablo): «¿Para qué vas a comprobar el tamaño con una persona si tienes cotas…?» → Donde hay metros de Google Earth, la escala sale de ahí; personas y coches solo si no hay ninguna medida en metros.
- **05/12/2026** (Pablo): «Tú tienes que hacer tu trabajo.» → Medir con lo que hay: no se piden planos ni fotos de archivo para tapar un fallo del programa.
- **07/12/2026** (Pablo): «Pablo no es el control de calidad.» → No se le enseña nada que no haya pasado antes la puerta (examen y comprobaciones); lo que no pase se le dice con el número y el sitio.
- **01/12/2026** (Pablo): «El producto no es un agente.» → El producto es el método que va del nombre del edificio a su volumen 3D comprobado; el agente solo busca las fuentes.
- **07/12/2026** (Pablo): «Es como si cada vez empezásemos de cero.» → Que la intención y lo aprendido no se pierdan entre sesiones: una memoria escrita en el repositorio que se lee al empezar.
- **07/12/2026** (Pablo): «Haz un prompt para que opus funcione como product owner, diseñador ux/ui, arquitecto, usuario, programador y tester y arregle al máximo el producto.» → Implementar los specs, uno a uno, con números de antes y después (memoria/ENCARGO_EQUIPO.md).

## Decisiones

- **D01 · 06/12/2026 · vigente.** Se congelan el motor de forma (forma, levantar_forma, situar, sombras) y la fotogrametría del vídeo. *Por qué:* Daban resultados falsos sin avisar y no estaban unidos a nada. *Se descartó:* Seguir arreglándolos. *Se queda:* Su código sigue funcionando para no romper nada; las lecciones de las cámaras pasan a proceso/camara.py. *Afecta a:* legado/proceso_antiguo/forma.py, legado/proceso_antiguo/levantar_forma.py, legado/proceso_antiguo/situar.py, legado/proceso_antiguo/sombras.py, legado/proceso_antiguo/fotogrametria.py.
- **D02 · 06/12/2026 · vigente.** El camino que manda es el de las tres vistas (proceso/tres_vistas.py); el bucle del tablero queda como legado. *Por qué:* El método de Pablo son tres vistas; el tablero es contabilidad y no sacaba el volumen. *Se descartó:* El buscaminas como centro del producto (RELEVO del 05/12). *Se queda:* Sus pruebas y los archivos que todavía lee la puerta, hasta que E1 y A4 los separen. *Afecta a:* legado/proceso_antiguo/tablero.py, legado/proceso_antiguo/buscaminas.py, legado/proceso_antiguo/jugadas.py, legado/proceso_antiguo/al_tablero.py, legado/proceso_antiguo/proyecto.py.
- **D03 · 07/12/2026 · vigente.** Se trabaja con specs y pruebas antes del programa; las pruebas no se tocan para que pasen. *Por qué:* Pablo: «escribe los specs y tests, los revisaré». El 07/12 aprobó que se implementen. *Se descartó:* Arreglar edificio a edificio. *Afecta a:* specs/.
- **D04 · 07/12/2026 · vigente.** Lo que no puede ir al repositorio público va al Drive de Pablo («Producto edificios 3D»), apuntado con su huella en memoria/aportes/huellas.txt. *Por qué:* El repositorio es público; las fotos de terceros, los vídeos y sus mensajes enteros no pueden estar en él. *Se descartó:* Dejarlo en las subidas de la sesión o en la carpeta temporal, que se borran. *Afecta a:* memoria/aportes/.
- **D05 · 07/12/2026 · vigente.** Su especificación del agente y archiscan van al repositorio, en memoria/aportes/ (archiscan comprimido). *Por qué:* Pablo dijo «sí». Comprimido para que sus propias instrucciones a asistentes no se lean como reglas del proyecto. *Afecta a:* memoria/aportes/archiscan-plan-flow.zip, memoria/aportes/edificio_3d_dataset_agent_spec.md.
- **D06 · 07/12/2026 · vigente.** El examen compara con la maqueta tal como está, y la regla de los tres intentos se cuenta como dice E7: tres seguidos sin mejorar al mejor de antes. *Por qué:* Pablo dejó las dos preguntas para después («lo vemos después») y aprobó implementar; no bloquean. *Afecta a:* proceso/examen.py.
- **D07 · 07/12/2026 · vigente.** En docs/ solo quedan los documentos vivos; los informes, mapas y auditorías de días pasados van a docs/historico/. *Por qué:* Había unos 24 documentos de estado que se contradecían; cuatro decían ser la referencia (spec M, punto 7). *Se descartó:* Borrarlos: quedan en el histórico para consulta. *Afecta a:* docs/historico/.
- **D08 · 07/12/2026 · vigente.** experimentos/ se lleva a legado/: el buscador anterior, el render sintético, el triaje con CLIP, el contador por bandas y el asistente de dos clics. *Por qué:* Nadie los usa (ARQUITECTURA, apartado 3) y citaban carpetas temporales que ya no existen. *Se queda:* Lo aprendido del buscador pasó al agente (curador/). *Afecta a:* legado/experimentos.
- **D09 · 07/12/2026 · vigente.** La puerta solo mira el volumen: lo del proceso antiguo (tablero, cadena, bordes a ojo) va en un informe aparte que no bloquea, y comprobaciones.json solo lo escribe la puerta. *Por qué:* Spec E1: 8 de las 11 fallas del Salut venían del tablero antiguo, no del volumen; y dos programas escribían el mismo archivo. *Se descartó:* Borrar esas comprobaciones: siguen en el informe del proceso; las que necesitan el legado (peticiones a Pablo, textos para Pablo) solo con «python -m proceso.comprobaciones --con-legado». *Afecta a:* proceso/puerta.py, proceso/comprobaciones.py.
- **D10 · 07/12/2026 · vigente.** Un intento del examen solo cuenta si cambia el volumen construido (huella de la malla), y la regla de los tres intentos es una función, examen.hay_que_parar. *Por qué:* Spec E7: dos de los tres intentos del 07/12 no cambiaron el volumen y contaron igual. *Se queda:* La línea del lector a ciegas sigue parada: se le dijo a Pablo el 07/12 y no ha cambiado nada que la reabra. *Afecta a:* proceso/examen.py.
- **D12 · 07/12/2026 · vigente.** Un solo modelo del algoritmo, registrado en modelos/registro.json con su huella; se quitan las tres copias de entrenamiento/ckpt*/ (una repetida, la v2 y la entrenada con imágenes de la maqueta). *Por qué:* Spec A3.5 (aprobado por Pablo el 07/12). La copia entrenada con la maqueta no puede usarse sin contaminar el examen. *Se descartó:* Mantenerlas en el árbol: siguen en el historial de git (commit d3dde43) por si hacen falta. *Afecta a:* entrenamiento/, modelos/registro.json.
- **D11 · 07/12/2026 · vigente.** El bucle antiguo del tablero y lo congelado (20 módulos de proceso/) van a legado/proceso_antiguo/, y sus pruebas a legado/pruebas/; las pruebas del camino no las corren (se lanzan con «python -m pytest legado»). *Por qué:* Spec A4: dos bucles vivos a la vez; la mitad del tiempo de las pruebas era del legado. *Se descartó:* Borrarlo: sigue funcionando y la cadena y el visor antiguo todavía lo usan. *Se queda:* Todo su código y sus pruebas, que siguen pasando. Lo que todavía lo llama (cadena.py, el visor del tablero) lo importa por su nombre nuevo. *Afecta a:* legado/proceso_antiguo, legado/pruebas, legado/__init__.py.
- **D13 · 07/12/2026 · vigente.** Cada pieza tiene que compararse con un borde medido en al menos una foto con cámara que la ve; cada foto que la ve y no la mide es un aviso, no una falla. *Por qué:* Choque entre specs: E1.3 pedía un borde en cada foto que la ve, y en E8 el lector no marca el cuerpo bajo en F2 ni el tambor en F3 aunque se ven, y E8.1 pide la puerta en verde. La cobertura de todas las fotos la sigue pidiendo cobertura_de_fotos (C01). *Afecta a:* proceso/comprobaciones.py.
- **D14 · 07/12/2026 · vigente.** Para el veredicto de una foto contra el volumen manda E5 (el 2 % del tramo desde el cero, igual en anillos_de_fotos y en lo_que_se_ve); el margen ensanchado por que la foto pueda estar estirada o recortada (E3) se calcula y se dice, pero no ablanda el veredicto. *Por qué:* Con el margen de E3, un error del 4 % en altura cabía y no fallaba (E5.4). *Afecta a:* proceso/comprobaciones.py, proceso/tres_vistas.py.
- **D15 · 07/12/2026 · vigente.** El examen es su propia etapa del camino (examinar): la puerta del camino no lo pasa (puerta.pasar(examen=False)); «python -m proceso.puerta» sigue pasándolo todo. *Por qué:* Un dueño por archivo (A1.4): examen_resultado.json lo escribe solo la etapa examinar. *Afecta a:* proceso/puerta.py, proceso/examen.py, proceso/camino.py.
- **D16 · 07/12/2026 · vigente.** tres_vistas.json pasa a formato 2 con esquema (proceso/esquema.py): cada escala y cada cero dicen de dónde salen (google:, plano:, satelite:, vista:), los supuestos van declarados con su rango y se miden en sus extremos; los tres edificios se regeneraron con su guion (--salida) sin cambiar su volumen. *Por qué:* Spec E6: la procedencia y los supuestos eran texto; una foto que tomaba su cero de otra contaba como independiente. *Se descartó:* Inventar rangos que no están en los guiones ni en sus notas: el frente del cuerpo bajo del Salut, el retranqueo de la caja alta y dos supuestos de la cámara de F70 siguen sin rango. *Se queda:* Las piezas conservan «tablero» junto a «parte» para la cadena antigua. Los 402 huecos del Instituto van a detalles.json para que regenerar no los pierda. El Salut tiene ya su google_earth.json (la visera). *Afecta a:* proceso/esquema.py, casos/.
- **D17 · 07/12/2026 · vigente.** Lo que sale de la maqueta del Salut y del examen (examen.json, resultado, historial, el expediente y el tablero sacados de la maqueta) vive en examen/salut/, no junto a sus fuentes en casos/salut/. *Por qué:* Spec E7.3: un lector «a ciegas» tenía la respuesta al lado. *Se queda:* El expediente y el tablero antiguos siguen funcionando, leídos desde examen/salut/. *Afecta a:* examen/salut, proceso/examen.py.
- **D18 · 07/12/2026 · vigente.** E7.1 (los guiones de los edificios no hacen cuentas) queda pendiente: no se mueven sus cuentas a funciones con otro nombre para pasar la prueba. *Por qué:* Lo que pide de verdad es que cada edificio entre por marcas.json y proceso/medir.py, como el inventado de E8. Para eso hace falta (1) que un lector vuelva a marcar las fotos reales en ese formato, con las fotos a mano (están en el Drive de Pablo; desde un contenedor solo bajan a través de la conversación), y (2) que medir.py sepa de piezas que no son redondas (E10, sin spec todavía) para el Crematorio y el Instituto. El Salut, que es una torre redonda como el inventado, es el primero. *Se descartó:* Pasar las cuentas de cada guion a funciones de proceso/ con su mismo cálculo: cumpliría la letra de la prueba y no el método. *Afecta a:* casos/.

## Conocimiento: lo aprendido, y la prueba que lo vigila

- Lo que se ve desde abajo (visera, remate, peto) da en la foto su borde de delante, no el del eje: cada trazo se compara con el borde que se VE desde la cámara, y lo tapado se tapa. *Vigila:* `lo_que_se_ve`. *De dónde:* Semana del Salut (22–28/11) y examen del 07/12 (X1).
- Un origen por cilindro: cada cuerpo redondo mide su altura desde su propio arranque, no desde un cero común puesto a ojo. *Vigila:* `anillos_de_fotos`. *De dónde:* Semana del Salut.
- Dos referencias por medida: una medida que solo se comprueba con la misma foto de la que sale no está comprobada; hace falta otra foto, desde otro sitio y con su propia escala. *Vigila:* `fotos_independientes test_E1_4_comparar_con_su_propia_fuente_falla`. *De dónde:* Semana del Salut y examen del 07/12 (X2).
- Cada medida a su profundidad: un trazo en un plano que está más cerca o más lejos que la escala da una altura falsa (el error de los pisos medidos en el frente). *Vigila:* `test_E4_2_con_el_fondo_de_cada_cosa_la_torre_mide_30_m`. *De dónde:* Fotos del Salut medidas con perspectiva (07/12), spec E4.
- Un final cortado por el borde de la foto no está medido. *Vigila:* `trazos_en_el_borde`. *De dónde:* Examen del Salut, 07/12 (X3).
- Si más de un 10 % del volumen cuelga de supuestos (fondos, corrimientos), el volumen no se puede enseñar. *Vigila:* `supuestos_que_pesan`. *De dónde:* Examen del Salut, 07/12 (X4).
- La cámara se saca de circunferencias del suelo o de un cuerpo redondo de radio conocido (anillos); no se pone a ojo. *Vigila:* `anillos_de_fotos test_E2_2_torre_fuera_del_centro_de_la_foto`. *De dónde:* Pablo, 01/12 y 06/12: «te tengo que dar una instrucción de simple que no lo tienes ya asimilado».
- La escala sale de Google Earth; personas y coches solo cuando no hay ninguna medida en metros. *Vigila:* `escala_con_objetos`. *De dónde:* Pablo, 06/12.
- Una comprobación que no ha mirado nada, o que se rompe, no aprueba: falla. *Vigila:* `test_E1_1_mirar_nada_es_falla test_E1_2_romperse_es_falla`. *De dónde:* Spec E1, 07/12.
- Ningún programa general lleva el nombre de un edificio. *Vigila:* `test_ningun_codigo_generico_nombra_un_edificio`. *De dónde:* Pablo: «es un método, no un edificio» (12 veces).
- Cada pieza la tiene que comparar alguna fuente: un borde medido en al menos una foto con cámara que la ve (las demás, aviso: D13) o, si no la ve ninguna, un alzado que dice de qué fuente sale; marcar sus trazos como «construido» no la libra. *Vigila:* `test_E1_3_pieza_sin_ningun_borde_comparado_falla test_una_pieza_que_ninguna_fuente_compara_no_pasa_la_puerta`. *De dónde:* Spec E1: en el Salut, los 19 trazos que dan forma a sus piezas estaban marcados «construido» y no se comparaban.
- Las comprobaciones que trae el propio documento se juzgan: fuera de máx(0,30 m; 2 %) fallan, y comparar con la misma fuente de la que sale la medida no comprueba nada. *Vigila:* `comprobaciones_del_documento test_E1_4_comparar_con_su_propia_fuente_falla`. *De dónde:* Spec E1.
- El algoritmo entrenado ve bien las ventanas solo con 10–26 px de alto: la foto se escala antes de leerla, las plantas se cuentan ajustando una rejilla a las filas y, sin ventanas o con la cara sin enderezar, dice «no aplica» en vez de dar un número. *Vigila:* `test_A3_2_en_rejillas_dentro_del_rango_cuenta_bien test_A3_3_fuera_de_su_rango_dice_que_no_aplica`. *De dónde:* Spec A3, 07/12.
- Un anillo visto casi de canto (el pie de un fuste desde abajo) no fija su radio y estropea la cámara: su radio lo dan las otras fotos o el satélite, y una foto solo aporta los radios que fija con margen pequeño. *Vigila:* `test_E8_1_con_datos_buenos_sale_el_edificio`. *De dónde:* Spec E8, 07/12.
- Con un anillo corrido (una visera) puede haber dos cámaras que ven lo mismo; dar a la foto los radios que ya se saben (satélite con la escala de Google) quita la ambigüedad del rumbo. *Vigila:* `test_E8_1_con_datos_buenos_sale_el_edificio test_E2_5_un_ajuste_con_rumbo_libre_tarda_poco`. *De dónde:* Spec E8, 07/12.
- El estiramiento de una foto no se supone: se mide con una forma conocida marcada en ella; si no, va al margen. *Vigila:* `foto_deformada test_E3_1_un_estiramiento_escrito_a_mano_falla`. *De dónde:* Spec E3; el error de los pisos empezó por dar por deformada una captura sin medirlo.
- Un trazo pasa contra el volumen si el 90 % de sus puntos caen en el margen (no por la media), solo contra los bordes de su pieza, y los puntos que situaron la cámara no cuentan como prueba. *Vigila:* `test_E5_1_pasa_si_el_noventa_por_ciento_de_los_puntos_cae_en_el_margen test_E5_3_los_puntos_con_los_que_se_situa_la_camara_no_cuentan_como_prueba`. *De dónde:* Spec E5.
- Una foto que toma su cero o su escala de otra no la comprueba: la independencia se decide por la procedencia escrita en el documento, no por el nombre de la foto. *Vigila:* `test_E6_3_una_foto_que_toma_el_cero_de_otra_no_la_comprueba fotos_independientes`. *De dónde:* Spec E6.
- Una revisión con ojos limpios encontró que la puerta podía ponerse en verde sin comparar nada (vistas «en metros» sin fuente), que el camino entregaba con el examen suspendido y que la salida no se entendía: hay que hacer de Pablo con alguien que no haya programado lo que mira. *Vigila:* `test_una_pieza_que_ninguna_fuente_compara_no_pasa_la_puerta`. *De dónde:* Revisión del 07/12 por la tarde.

## Componentes

| Pieza | Qué es | Estado | Dónde | Calidad medida |
|---|---|---|---|---|
| etapa «buscar» | El agente como etapa del camino: repite una búsqueda guardada (sin red, sin pago) y deja busqueda.json, con una consulta por cada petición del método | vivo | `curador/para_el_metodo.py` | `curador/datos/crematorio_estado.json` |
| etapa «clasificar» | De cada imagen: si es el edificio (por la distancia y el título, con su prueba), tipo, vista, rumbo si trae la posición de la cámara (nunca adivinado) y para qué vista sirve → fuentes.json formato 2 | vivo | `curador/para_el_metodo.py` | — |
| etapa «leer» | El algoritmo entrenado propone forjados y filas (proceso/algoritmo.py, proponer_marcas) y el lector confirma | vivo | `proceso/algoritmo.py` | — |
| etapa «medir» | De las marcas del lector a tres_vistas.json, sin cuentas a mano: escala de Google, cámaras por anillos, cotas por mediana entre fotos | vivo | `proceso/medir.py` | — |
| etapa «construir» | Tres vistas → volumen por piezas | vivo | `proceso/tres_vistas.py` | — |
| etapa «comprobar» | Las comprobaciones del volumen y la puerta | vivo | `proceso/puerta.py` | — |
| etapa «examinar» | El volumen del método contra una respuesta conocida | vivo | `proceso/examen.py` | — |
| etapa «entregar» | El visor de Pablo y el empaquetado de los modelos | vivo | `pantalla/` | — |
| casos | Los datos de cada edificio de prueba (Salut, Crematorio, Instituto) | vivo | `casos/` | — |
| curador | El agente: sitúa, recoge, filtra, verifica y elige 30–50 fotos por sectores | vivo | `curador/` | 91 fotos del Crematorio: acierta el 87 % de las que da por buenas, encuentra el 71 %, acierta la vista en el 45 % |
| docs | Documentos vivos (ARQUITECTURA, correcciones, RELEVO apartado 2) y el histórico | vivo | `docs/` | — |
| dosier | Fichas de texto de dos edificios | legado | `dosier/` | — |
| entrenamiento | Cómo se entrenó y midió el algoritmo (SegFormer B0 sobre fachadas CMP) | vivo | `entrenamiento/` | `entrenamiento/resultados_test.json` |
| expediente | El formato antiguo del edificio y las fuentes escritas a mano por edificio | legado | `expediente/` | — |
| fotos_salut | Lista de las fotos del Salut y lecturas a mano (las fotos están fuera, en privado) | legado | `fotos_salut/` | — |
| herramientas | Un segundo visor y utilidades de render (sobra: un solo visor, A4) | legado | `herramientas/` | — |
| legado | Lo muerto o congelado, con su decisión: el bucle antiguo del tablero (proceso_antiguo/, D01, D02 y D11) y los experimentos (D08) | archivado | `legado/` | — |
| memoria | Esta memoria, la auditoría, el encargo y los aportes de Pablo | vivo | `memoria/` | — |
| modelos | El algoritmo entrenado: SegFormer B0 (ventana, puerta, balcón, cornisa…), sin red | vivo | `modelos/segformer_b0_cmp/` | CMP: coincidencia media 0,462, ventana 0,595; rejillas dibujadas: plantas y paso exactos en 17 de 17; dice «no aplica» sin ventanas, con ventanas diminutas o la cara sin enderezar (A3). Sin medir con fotos reales. |
| pantalla | El visor de Pablo y su empaquetador | vivo | `pantalla/` | — |
| proceso | El método: tres vistas, cámaras, comprobaciones, puerta, examen y camino | vivo | `proceso/` | `proceso/tests` |
| representador | Generador de volumen antiguo (expediente; huella × altura) | legado | `representador/` | — |
| specs | Los 14 specs y sus pruebas: la definición de «hecho» | vivo | `specs/` | `specs/pruebas` |
| volumen | Generador de volumen antiguo y el modelo verificado del Salut | legado | `volumen/` | — |
| evaluaciones | Cómo se mide la calidad de las piezas vivas (hoy el algoritmo entrenado: CMP y rejillas dibujadas) | vivo | `evaluaciones/` | `evaluaciones/algoritmo.json` |
| camino | El camino: hace las ocho etapas en orden, con la huella de lo que lee y escribe cada una (camino.json); dice qué falta y qué se ha tocado a mano; «--estado» responde «¿dónde estamos?» sin cambiar nada | vivo | `proceso/camino.py` | `specs/pruebas/test_A1_camino.py` |
| examen | La respuesta del examen y lo sacado de la maqueta, aparte de las fuentes de cada edificio (examen/<edificio>/: examen.json, resultado, historial y el expediente antiguo). Un lector a ciegas no la abre | vivo | `examen/` | `examen/salut/examen_historial.json` |

## Aportes de Pablo, y dónde están a salvo

- **01/12/2026** · Su especificación del agente que busca las fotos (30–50 por edificio, por vistas): `producto/memoria/aportes/edificio_3d_dataset_agent_spec.md`
- **04/12/2026** · archiscan: su tratamiento de los planos: `producto/memoria/aportes/archiscan-plan-flow.zip`
- **01/12/2026** · La conversación completa de la semana del Salut: Drive de Pablo, Producto edificios 3D / 03 Aportes de Pablo (huella `ca694485a16ca486`)
- **06/12/2026** · Su visor STL y su empaquetador: `producto/pantalla/visor_stl.html`
- **07/12/2026** · El documento sobre LingBot-Map (lectura en el repositorio; el PDF en Drive): `producto/memoria/aportes/LINGBOT_MAP.md`
- **07/12/2026** · Sus mensajes de esta sesión, sin claves: Drive de Pablo, Producto edificios 3D / 03 Aportes de Pablo (huella `abb702a334ab2f9f`)
- **07/12/2026** · Las fotos de cada edificio, sus capturas y los 6 vídeos del dron del Crematorio (en trozos): Drive de Pablo, Producto edificios 3D / 03 Aportes de Pablo y 04 Fotos por edificio (huella `producto/memoria`)
- **05/12/2026** · Sus medidas de Google Earth del Crematorio y del Instituto: `producto/casos/crematorio/google_earth.json`
- **28/11/2026** · La maqueta del Salut, la respuesta del examen (solo lectura): `maqueta_salut`

## Preguntas a Pablo

- **07/12/2026 · pendiente.** ¿Se cambia la altura de los pisos de la maqueta del Salut, que no coincide con la que dan las fotos medidas con perspectiva? (Pablo: «lo vemos después». Mientras, el examen compara con la maqueta tal como está (D06).)
- **07/12/2026 · pendiente.** ¿Cómo se cuentan los tres intentos de la regla 5? (Pablo: «lo vemos después». Mientras, como dice E7: tres seguidos sin mejorar al mejor de antes (D06).)
- **07/12/2026 · respondida.** ¿Visto bueno para llevar todo a la rama principal? → «Tienes mi visto bueno», con una petición de cambios que él revisa (la #1).
- **07/12/2026 · respondida.** ¿Dónde se guarda lo que no puede ir a un repositorio público? → En su Drive, en carpetas: «Producto edificios 3D».
- **07/12/2026 · respondida.** ¿Pueden ir al repositorio su especificación del agente y archiscan? → «Sí».
- **07/12/2026 · respondida.** ¿Se quedan en maqueta_salut/ las láminas hechas con fotos de terceros? → «Me da un poco igual»: se quedan.
- **07/12/2026 · pendiente.** ¿Basta con que cada pieza se compare con al menos una foto que la ve (y las demás fotos que la ven, aviso), o tiene que compararse en todas? (Decisión D13 mientras tanto.)
- **07/12/2026 · pendiente.** Para el Salut: ¿qué margen tienen el frente del cuerpo bajo (5 m por delante del eje), el retranqueo de 3 m de la caja alta y los dos supuestos de la cámara de F70? Hoy no tienen rango y no se pueden medir en sus extremos. (Antes de preguntar, buscar en sus mensajes y capturas (regla 4).)

## Documentos vivos

- `docs/ARQUITECTURA.md`
- `docs/CORRECCIONES_PABLO.md`
- `docs/RELEVO.md`
- `docs/DOCUMENTACION_PRODUCTO.md`
