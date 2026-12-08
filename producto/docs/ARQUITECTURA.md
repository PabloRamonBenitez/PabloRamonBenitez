# Cómo es el producto: las piezas y cómo se hablan

**Este documento se carga solo al empezar cada sesión** (CLAUDE.md lo importa).
- Dice cómo es el producto **hoy**, no cómo debería ser. Lo que debería ser está en los specs (`specs/README.md`).
- Está escrito a mano el 07/12/2026, leyendo el código. Cuando exista el camino (spec A1), saldrá del código y una prueba lo vigilará (A5).
- Si algo de aquí no cuadra con el código, manda el código, y esto se corrige en el mismo cambio que lo descubre.
- **Lo leen también los lectores a ciegas,** porque CLAUDE.md llega a cada agente. Por eso aquí no van cifras de la maqueta ni resultados del examen, y no se añaden.

Las rutas son desde `producto/`, salvo `CLAUDE.md` y `maqueta_salut/`, que están en la raíz del repositorio.

**Las etapas, tal como las declara `proceso/camino.py`** (qué escribe cada una): buscar (`busqueda.json`, `imagenes/`) → clasificar (`fuentes.json`) → leer (`lectura.json`) → medir (`tres_vistas.json`) → construir (`volumen/`) → comprobar (`comprobaciones.json`, `puerta.json`) → examinar (`examen_resultado.json`) → entregar (`entrega/`). Si cambian en el código, se copia aquí la línea que da `python -c "from proceso.camino import mapa; print(mapa())"` (una prueba lo vigila).

## 1. Qué es el producto

**Un método, no un edificio.** Del nombre de un edificio y de sus fuentes sale su volumen en 3D (archivos STL), y un programa lo comprueba antes de que lo vea Pablo. Las fuentes son:
- fotos, sobre todo históricas;
- vistas de satélite;
- planos;
- medidas de Pablo en Google Earth.

Hay tres edificios de prueba, todos en Kyiv. Ningún programa general puede llevar el nombre de un edificio.

| Edificio | Carpeta | Para qué sirve |
|---|---|---|
| Hotel Salut | `casos/salut/` | Tiene respuesta conocida: la maqueta de Pablo (`maqueta_salut/`). Es el examen del método |
| Crematorio | `casos/crematorio/` | Formas curvas (velas, conchas); fotos de Wikimedia; 6 vídeos de dron de Pablo |
| Instituto de Información Científica | `casos/instituto/` | Un plano acotado (alzado) y medidas de Google |

## 2. El camino de hoy, etapa por etapa

Desde el 07/12 hay un programa que hace las ocho etapas, `python -m proceso.camino` (A1): con el edificio inventado de las pruebas va del encargo al archivo 3D entregado, sin tocar nada a mano. **Los tres edificios reales todavía no**: no tienen su `marcas.json` (las marcas del lector viven dentro de su guion), así que entran por «construir». Lo que sigue es cómo se hace hoy con ellos; cada flecha marcada «a mano» es un sitio donde se pierde lo que una pieza sabe.

```
 PABLO: «este edificio»                              PABLO: medidas en Google Earth
     │                                                    │ (a mano, desde el chat)
 1 BUSCAR      curador/ ──► manifest.json fuera del repo ─ ✗ nadie lo lee
     │ a mano: expediente/fuentes_<edificio>.py
     ▼
     casos/<edificio>/fuentes.json
     │
 2 CLASIFICAR  a mano (Claude): si es el edificio, desde qué lado, qué piezas se ven
     │
 3 LEER        un LECTOR (agente Claude, a ciegas de la maqueta) mira las fotos
     │         y apunta píxeles dentro de casos/<edificio>/trazar_tres_vistas.py
     │         el algoritmo entrenado propone forjados y filas (proceso/algoritmo.py, proponer_marcas); todavía nadie lo llama solo
     ▼
 4 MEDIR       hoy, el guion de cada edificio hace las cuentas; proceso/medir.py ya lo hace solo desde marcas.json (probado con el edificio inventado de E8)
     │         python casos/<edificio>/trazar_tres_vistas.py  ──►  casos/<edificio>/tres_vistas.json
     ▼
 5 CONSTRUIR   proceso/tres_vistas.py: piezas → volumen (en memoria; STL solo si se pide, en una carpeta de salida)
     ▼
 6 COMPROBAR   python -m proceso.puerta ──► proceso/comprobaciones.py (las del volumen) ──► comprobaciones.json + puerta.json (con la huella)
     ▼
 7 EXAMINAR    solo el Salut: proceso/examen.py, el volumen contra la maqueta ──► examen/salut/examen_resultado.json + examen_historial.json
     ▼
 8 ENTREGAR    pantalla/empaquetar_stl.py ──► pantalla/visor_stl.html, publicado como página
               solo con la puerta en verde para esa misma huella (puerta.json)
```

| Etapa | Qué pieza lo hace | Lee | Escribe | Cómo se lanza | Estado |
|---|---|---|---|---|---|
| 1 Buscar | `curador/para_el_metodo.py` en el camino; el agente entero (`curador/`) busca con red | `encargo.json` y una búsqueda guardada | `busqueda.json` (0 de pago; una consulta por cada petición del método) | `python -m proceso.camino casos/<edificio> --busqueda RUTA` | En el camino desde el 07/12 (A2). Los edificios reales siguen con sus fuentes escritas a mano (`expediente/fuentes_crematorio.py`, `expediente/fuentes_instituto.py`); su calidad con fotos reales falta por medir (A2.6) |
| 2 Clasificar | `curador/para_el_metodo.py` | `busqueda.json` | `fuentes.json` formato 2 | dentro del camino | Programa (A2): si es el edificio con su prueba, tipo, vista, rumbo solo con la posición de la cámara |
| 3 Leer | un lector (agente Claude); el algoritmo propone (`proceso/algoritmo.py`) | las fotos y `fuentes.json` | `marcas.json` → `lectura.json` | un encargo al lector | A mano, como pide el método: el lector confirma. Si faltan marcas, el camino dice qué imágenes marcar |
| 4 Medir | `proceso/medir.py` (en el camino); hoy, en los edificios reales, el guion de cada edificio | `lectura.json` y `google_earth.json` | `tres_vistas.json` | dentro del camino; o `python casos/<edificio>/trazar_tres_vistas.py [--salida RUTA]` | Programa con el edificio inventado (E8). Los reales siguen con su guion, que hace cuentas (E7.1) |
| 5 Construir | `proceso/tres_vistas.py` | `tres_vistas.json` | volumen en memoria; con la orden, `total.stl`, un STL por pieza, `medidas.json` y una lámina, en la carpeta que se le diga; escribe también `tres_vistas_lecturas.json` | `python -m proceso.tres_vistas volumen casos/<edificio>/tres_vistas.json SALIDA [--fotos CARPETA]` | Vivo. Es el único generador que manda |
| 6 Comprobar | `proceso/puerta.py` → `proceso/comprobaciones.py` | `tres_vistas.json`; para el informe aparte, `tablero.json`, `cadena.json` y `bordes_fotos.json` | `comprobaciones.json`, `puerta.json` (con la huella del `tres_vistas.json` mirado) | `python -m proceso.puerta [casos/<edificio>]` | Vivo. Desde E1 (07/12) cuenta lo que mira (`examinados`), mirar nada o romperse es fallar, exige que alguna fuente compare cada pieza (una foto con cámara que la ve o, si ninguna la ve, un alzado que dice de qué fuente sale; las demás fotos que la ven quedan como aviso, D13), juzga las comprobaciones del documento y no carga el legado. Lo del proceso antiguo (tablero, cadena) va aparte (`informe_del_proceso`) y no bloquea |
| 7 Examinar | `proceso/examen.py` (lo llama la puerta; en el camino, su propia etapa) | `tres_vistas.json`, y la maqueta que dice `examen/salut/examen.json` (`maqueta_salut/Salut_completo.stl`, 1:300) | `examen/salut/examen_resultado.json`, `examen/salut/examen_historial.json` (aparte de las fuentes desde el 07/12, E7.3) | dentro de la puerta, o `python -m proceso.examen casos/salut` | Vivo. Tres vueltas del lector a ciegas el 07/12 dieron el mismo número y se paró esa línea (regla 5; se le dijo a Pablo). Con la cuenta de E7 (un intento solo cuenta si cambia el volumen) la puerta no imprime «parar»: las tres vueltas fueron el mismo volumen |
| 8 Entregar | `pantalla/empaquetar_stl.py` + `pantalla/visor_stl.html` (el visor de Pablo) | `puerta.json` y `tres_vistas.json` (construye el volumen) | una carpeta con el visor y los modelos | `python -m pantalla.empaquetar_stl SALIDA --tres-vistas casos/<edificio>` | Vivo. Se niega sin la puerta en verde para ese mismo volumen (E1) |

**Lo que hay que saber para no equivocarse:**
- **La fuente de verdad del volumen es `tres_vistas.json`.** El volumen no se guarda en el repositorio: la puerta, el examen y el visor lo construyen cada vez desde ese archivo. `casos/crematorio/crematorio_v0.stl` es antiguo y nadie lo usa.
- **El guion de cada edificio es a la vez lector y calculadora.** Si un lector cambia una marca, hay que volver a lanzar el guion para que cambie `tres_vistas.json`.
- **La puerta y el examen no necesitan las fotos:** trabajan con los píxeles apuntados. Las fotos solo hacen falta para leer (marcar) y para dibujar el volumen encima (`--fotos`).

## 3. Las piezas (carpetas de `producto/`)

### `proceso/`: el método (21 módulos; el bucle antiguo, en `legado/proceso_antiguo/`)

Lo usan todos; depende de `expediente/` y `representador/`, que son antiguos. Dentro conviven cinco grupos.

**El camino vivo: las tres vistas.**

| Módulo | Qué hace |
|---|---|
| `proceso/tres_vistas.py` | Planta + alzado frontal + alzado lateral → volumen, pieza a pieza (barrido, intersección, extrusión, cono, hueco). Es la operación principal |
| `legado/proceso_antiguo/alzado.py` | Leer una foto como un alzado |
| `proceso/abatir.py` | Geometría descriptiva: abatir una cara y medir sobre ella |
| `proceso/planta_cubiertas.py` | Planta de cubiertas desde una vista de arriba |
| `proceso/vista_arriba.py` | Mosaico de satélite con su escala, y la huella del mapa abierto |
| `proceso/leer_plano.py` | Leer un plano acotado: cotas, niveles y escala |
| `proceso/detalles.py` | Huecos, ventanas y puertas sobre un alzado, con el algoritmo entrenado |
| `proceso/bordes.py` | Si un borde es recto o curvo, y dónde hay esquinas |
| `proceso/medir.py` | MEDIR sin guion (E8): de las marcas del lector (`marcas.json`: píxeles, qué pieza y qué borde) al `tres_vistas.json`. Escala del satélite por una medida de Google, cámara de cada foto por sus anillos, cotas por mediana entre fotos, el borde que nadie mide donde apoya, la altura de un prisma abatiendo sus aristas. Los tres edificios reales todavía no tienen su `marcas.json` |
| `proceso/algoritmo.py` | El algoritmo entrenado dentro del camino (A3): lee una fachada enderezada, cuenta plantas, paso y huecos, y dice «no aplica» cuando no puede; `proponer_marcas` |
| `legado/proceso_antiguo/entre_fotos.py` | El mismo punto en varias fotos |

**Cámaras de las fotos.** Sirven para poner el volumen donde lo ve una foto y comparar borde con borde. Desde el 07/12 (A4) hay **una sola cámara**, `Camara` en `proceso/camara.py`, que se crea `desde_P`, `desde_parametros`, `desde_anillos` o `desde_distancia`; ningún otro módulo de `proceso/` define funciones de proyectar (las de los anillos viven también en `proceso/camara.py`). Unirlas no movió ningún píxel (las cámaras doradas de A4.2).

| Módulo | Qué hace |
|---|---|
| `proceso/camara.py` | La cámara única (`Camara`, A4) y la cámara sacada de circunferencias del suelo (los anillos medidos en Google) |
| `proceso/revolucion.py` | Cámara sacada de un cuerpo redondo: puntos cualesquiera del borde de cada anillo, límites físicos (una cámara imposible se rechaza), margen sacado del propio ajuste (E2); el estiramiento solo con una forma conocida y, si no, al margen con el recorte posible (E3) |
| `proceso/comparar_foto.py` | Compara el volumen con una foto, borde con borde, en la misma cámara |
| `proceso/vista3d.py` | El volumen visto como en una foto |

**Comprobar y decidir.**

| Módulo | Qué hace |
|---|---|
| `proceso/puerta.py` | Pasa las comprobaciones y el examen, y dice qué se puede enseñar |
| `proceso/comprobaciones.py` | Las comprobaciones del volumen (unas 30), entre ellas:<br>• el volumen devuelve sus alzados;<br>• no se inventa superficie;<br>• formas inventadas;<br>• bordes de las fotos;<br>• escala con objetos;<br>• trazos en el borde de la foto;<br>• supuestos que pesan;<br>• fotos independientes;<br>• peticiones a Pablo… |
| `proceso/examen.py` | El volumen del método contra una respuesta conocida, reducido a un número |
| `proceso/esquema.py` | El formato 2 de `tres_vistas.json` y de `fuentes.json` (E6): de dónde sale cada escala y cada cero, supuestos con su rango. La puerta lo valida en formato 2 |
| `proceso/cadena.py` | Qué método usar para cada pieza, con qué fuente y en qué orden; escribe `cadena.json` |
| `legado/proceso_antiguo/seleccion.py`, `legado/proceso_antiguo/fuentes.py` | Qué fuente da cada dato |
| `legado/proceso_antiguo/que_le_queda.py` | Qué le queda a un edificio, con números |
| `proceso/camino.py` | El camino (A1): declara las ocho etapas (`ETAPAS`) y las hace en orden (`python -m proceso.camino casos/<edificio> [--busqueda RUTA] [--desde E] [--hasta E]`), con la huella de lo que lee y escribe cada una en `camino.json`; se para y dice qué falta (de una persona: marcas, Google, encargo), y no entrega un archivo tocado a mano. `--estado` dice dónde está cada etapa sin cambiar nada (A5). Los tres edificios reales todavía entran por `construir`: les falta su `marcas.json` |
| `proceso/memoria.py` | La memoria del proyecto: rehace `memoria/MEMORIA.md` y, con `--arranque`, enseña lo que hay que saber al empezar |

**El bucle antiguo del tablero, en `legado/proceso_antiguo/` desde el 07/12 (A4, decisión D11).** Ya no manda; sus pruebas, en `legado/pruebas/`, se lanzan aparte (`python -m pytest legado`). La puerta no lo carga (E1); la cadena y el visor del tablero lo importan por su nombre nuevo. También están ahí `alzado.py`, `entre_fotos.py`, `seleccion.py` y `fuentes.py`, que el spec A4 cuenta como legado.

| Módulo | Qué hace |
|---|---|
| `legado/proceso_antiguo/proyecto.py` | Un comando por proyecto, que lo encadena todo |
| `legado/proceso_antiguo/al_tablero.py` | Lleva las fuentes al tablero |
| `legado/proceso_antiguo/tablero.py` | Piezas × ejes, con rangos y fuentes |
| `legado/proceso_antiguo/buscaminas.py` | La siguiente jugada para cada dato |
| `legado/proceso_antiguo/jugadas.py` | De lo que falta a una petición |
| `legado/proceso_antiguo/planos_tablero.py`, `legado/proceso_antiguo/modelo3d.py`, `legado/proceso_antiguo/tallar.py` | Planos, volumen y siluetas sacados del tablero |
| `legado/proceso_antiguo/inventario_planta.py`, `legado/proceso_antiguo/leer_cajas.py` | Lecturas para el tablero |

**Congelado el 06/12, con el visto bueno de Pablo (en `legado/proceso_antiguo/` desde el 07/12).** No se toca ni se enseña; sigue funcionando para no romper nada.
- `legado/proceso_antiguo/forma.py`, `legado/proceso_antiguo/levantar_forma.py`, `legado/proceso_antiguo/situar.py` y `legado/proceso_antiguo/sombras.py`.
- `legado/proceso_antiguo/fotogrametria.py`: del vídeo a las cámaras, con COLMAP. Solo lo usan piezas congeladas, porque daba resultados falsos sin avisar.

### El resto de carpetas

| Carpeta | Qué es | Estado | Cómo se conecta |
|---|---|---|---|
| `curador/` (17 módulos; `curador/para_el_metodo.py` es su entrada al camino: buscar y clasificar) | El agente que busca fotos, planos y textos. Hace cinco fases:<br>• sitúa el edificio (Wikidata, Nominatim);<br>• recoge de Commons, PastVu, Flickr y otras;<br>• filtra (borrosas, repetidas, CLIP);<br>• verifica por puntos;<br>• elige 30–50 fotos por sectores. | `curador/para_el_metodo.py` es parte del camino (buscar y clasificar, A2). El agente entero, con red, sigue fuera: deja una búsqueda guardada que el camino repite. Calidad medida antes con 91 fotos del Crematorio: 87 % de las que da por buenas, 71 % encontradas, 45 % de vistas acertadas (A2.6 la vuelve a medir) | El camino llama a `para_el_metodo` |
| `modelos/segformer_b1_fachadas/` + `entrenamiento/` + `evaluaciones/` | El algoritmo entrenado: SegFormer B1 sobre 506 fachadas de CMP (desde el 08/12; antes B0), que reconoce ventana, puerta, balcón, cornisa… Funciona sin red. Un solo modelo, registrado en `modelos/registro.json` | Dentro de la puerta (A3): `proceso/algoritmo.py` cuenta plantas y dice «no aplica»; calidad en `evaluaciones/algoritmo.json` (CMP: 0,539 de media, 0,691 ventana; y un examen con fotos reales que no se usan para entrenar) | `proceso/algoritmo.py` y la comprobación `plantas_de_las_fotos`; `proponer_marcas` para el lector |
| `pantalla/` | `pantalla/mesa_del_edificio.html`, la interfaz (la Mesa): cuatro visores que se colocan a voluntad (planta sobre el satélite, alzado y perspectiva con las fotos, y el 3D que hace el sistema), dibujo sobre todas las fotos, escala a mano y medidas en metros; guarda lo que hace el usuario en la base de datos de su página (colección `edificios`). Su prueba: `pantalla/prueba_mesa.js`. `pantalla/visor_stl.html`, el visor de Pablo, y `pantalla/empaquetar_stl.py`, vivos. `pantalla/empaquetar.py`, la pantalla antigua, está congelado | Vivo | Recibe el volumen de `tres_vistas.json`, solo con la puerta en verde |
| `expediente/` | El formato antiguo del edificio y las fuentes escritas a mano por edificio. También el expediente del Salut sacado de la maqueta sin escribir en ella, y el comprobador de dos referencias | Antiguo; las fuentes a mano siguen en uso | Lo importan `proceso/` y `representador/` |
| `representador/`, `volumen/` | Generadores de volumen antiguos (del expediente; huella × altura) y el modelo verificado del Salut | Muertos (A4 pide archivarlos) | `proceso/` todavía importa `representador/` |
| `legado/experimentos/` | El buscador anterior, el render sintético del Salut, el triaje con CLIP, el contador por bandas y el asistente de dos clics | Archivado el 07/12 (decisión D08 de la memoria) | Nada |
| `herramientas/` | Un segundo visor (`herramientas/visor_stl.html`) y utilidades de render | Sobra (A4: un solo visor) | Nada |
| `dosier/` | Fichas de texto de dos edificios | Antiguo | Nada |
| `casos/` | Los datos de cada edificio (apartado 4) | Vivo | Lo leen y escriben casi todos |
| `specs/` | Los 14 specs y sus 118 pruebas: la definición de «hecho». Aprobados por Pablo el 07/12 | Vivo | No toca el programa |
| `memoria/` | La memoria del proyecto (`memoria/memoria.json`, en seis partes: intención, decisiones, conocimiento, componentes, aportes y preguntas; la página `memoria/MEMORIA.md` sale de ella con `python -m proceso.memoria`), el trabajo en curso (`memoria/PROGRESO.md`), la auditoría, el encargo y `memoria/aportes/`: lo que ha dado Pablo y las huellas de lo que está en su Drive | Vivo | El arranque del repositorio (`.claude/settings.json`, «SessionStart») enseña la memoria al empezar cada sesión |
| `docs/` | Documentos (apartado 9) | — | — |

## 4. Los datos de un edificio (`casos/<edificio>/`)

Cada archivo debería tener un solo dueño. `comprobaciones.json` ya lo tiene (la puerta, desde el 07/12). Todavía no: `proceso/cadena.py` y `legado/proceso_antiguo/proyecto.py` escriben los dos `cadena.json` (A1.4).

| Para qué | Archivos | Quién los escribe |
|---|---|---|
| Lo que da una persona | `google_earth.json` (medidas de Pablo; los tres edificios lo tienen desde E6), `edificio.json`, y las marcas del lector, hoy dentro de `trazar_tres_vistas.py` | Pablo y el lector |
| El camino vivo | `trazar_tres_vistas.py` → `tres_vistas.json` (la fuente de verdad) → `tres_vistas_lecturas.json` | el guion; `proceso/tres_vistas.py` |
| Cámaras y bordes | `anillos.json`, `anillos_lecturas.json` (cámara por anillos), `bordes_fotos.json` (bordes marcados en las fotos, para comparar borde con borde) | lector; `proceso/revolucion.py` |
| Vistas de arriba y planos | `vistas_arriba.json` (+ `_lecturas`), `planta_cubiertas.json`, `planos.json`, `cotas.json` | `proceso/vista_arriba.py`, `proceso/planta_cubiertas.py`, lector |
| Comprobar y examinar | `comprobaciones.json`, `puerta.json`; el examen, aparte, en `examen/<edificio>/` (`examen.json`, resultado e historial) | la puerta, `proceso/examen.py` |
| Fuentes | `fuentes.json`, `clasificacion.json`, `textos.json` | `expediente/fuentes_<edificio>.py` y a mano |
| El bucle antiguo | `tablero.json`, `tablero_estado.json`, `tablero_base.json`, `jugadas.json`, `encargos.json`, `forma.json`, `forma_lecturas.json`, `cajas.json`, `abatimientos.json`, `objetos.json`, `seleccion.json`, `diario.json`, `no_se_puede.json`, `planos_tablero.json`, `preguntas.json`, `evidencias.json`, `lecturas.json`, `magnitudes.json`… | `legado/proceso_antiguo/proyecto.py` y compañía |
| Sin dueño (ningún programa los nombra) | `comparacion_vistas.json`, `fisicos.json`, `plano_alzado_principal.json`, `crematorio_v0.stl` | — |

**Lo sacado de la maqueta del Salut** (el expediente, el tablero, la cadena y el examen) vive desde el 07/12 en `examen/salut/` (E7.3, decisión D17): en `casos/salut/` solo quedan sus fuentes, su guion y lo que escribe la puerta. Cada etapa del camino deja la huella de lo que leyó (`camino.json`), así que un archivo caducado o tocado a mano se ve.

**Las fotos nunca están en el repositorio,** porque es público:
- las de cada edificio están en el Drive de Pablo, en «04 Fotos por edificio»;
- las del Crematorio se bajan otra vez de Wikimedia con `casos/crematorio/fuentes.json`;
- `memoria/aportes/huellas.txt` da la huella de cada copia.

## 5. Cómo se hablan las piezas: las costuras

| De → a | Cómo pasa hoy | Qué se pierde | Spec |
|---|---|---|---|
| Pablo → encargo | En el chat | — | A1 |
| Agente → fuentes | **A mano.** `manifest.json` queda fuera, en inglés; las fuentes se reescriben a mano | Lo que el agente sabe: rumbo, sector, verificación | A2 |
| Fuentes → clasificación | **A mano** (Claude) | Repetible, medible | A2 |
| Algoritmo → lector | **No hay conexión** | Plantas, forjados, filas de huecos | A3 |
| Fotos → marcas | Un lector (agente) apunta píxeles en el guion, a ciegas de la maqueta | El porqué de cada marca, si no lo escribe | E8, E11 |
| Google → guion | Pablo da `google_earth.json`; cada escala lo cita por su nombre («google:…») desde E6 | — | E6 |
| Marcas → `tres_vistas.json` | El guion hace las cuentas de cámaras, focales y metros, a mano y distinto en cada edificio | Que sea un método y no tres guiones | E8 |
| `tres_vistas.json` → volumen | **Programa** (`proceso/tres_vistas.py`) | — | — |
| Volumen → comprobaciones y examen | **Programa** (la puerta). Solo mira el volumen y dice cuánto ha mirado; lo del bucle antiguo va aparte | — | E1 |
| Comprobaciones → Pablo | La puerta dice «se puede enseñar» o «no se puede», con el número y el sitio | — | E1 |
| Puerta → visor | **Programa:** `puerta.json` guarda la huella; el empaquetado se niega si no está en verde para ese volumen | — | E1 |
| Examen → regla de los tres intentos | **Programa** (`examen.apuntar` y `examen.hay_que_parar`). Un intento solo cuenta si cambia el volumen construido (su huella) | — | E7 |

## 6. Cómo se comprueba antes de enseñar nada

- **La puerta** (desde `producto/`): `python -m proceso.puerta` (unos 2 minutos). Su primera línea por edificio, «En corto», lo dice en palabras; debajo va el detalle.
  - Pasa por cada edificio con `tres_vistas.json`: las comprobaciones del volumen y, si hay `examen.json`, el examen.
  - Sale con error si algo falla. Escribe `comprobaciones.json` (es su único dueño: `python -m proceso.comprobaciones` solo enseña), `puerta.json` y `examen_resultado.json`.
- **El examen** aprueba con un solape de al menos el 85 %, una distancia media de 0,5 m como mucho y la altura a ±2 %.
  - El Salut no aprueba hoy, y dio el mismo número en tres vueltas del lector a ciegas (07/12): esa línea se paró y se le dijo a Pablo (regla 5). Las tres vueltas fueron el mismo volumen, así que con la cuenta de E7 son un solo intento.
  - El número está en `examen/salut/examen_historial.json`. Un lector a ciegas no abre `examen/`.
- **Las pruebas del producto:** `python -m pytest -q --ignore=specs`. Pasan 157 y 3 se saltan, en algo más de 1 minuto; las 164 del legado van aparte (`python -m pytest legado`). Entre ellas está `proceso/tests/test_lo_que_se_carga_solo.py`, que vigila lo que se carga solo al empezar cada sesión.
- **Las pruebas de los specs:** `python -m pytest specs -q`. Son 118; el 07/12 por la mañana fallaban 109; lo que falta está en `memoria/PROGRESO.md`.
- **La puerta dice la verdad (E1, 07/12):** cuenta lo que mira; si mira nada o una comprobación se rompe, falla; cada pieza tiene que compararla alguna fuente: un borde medido en al menos una foto con cámara que la ve (las demás, aviso: D13) o, si no la ve ninguna, un alzado que dice de qué fuente sale; las comprobaciones que trae el documento se juzgan (máx(0,30 m; 2 %), y no con su propia fuente); y el visor no se empaqueta sin la puerta en verde para ese volumen.

## 7. Dónde interviene una persona hoy

- **Pablo:**
  - dice el edificio y da las medidas de Google Earth;
  - aporta fotos, vídeos y planos;
  - decide.

  Las 82 correcciones que ha hecho están en `docs/CORRECCIONES_PABLO.md`, y 30 tienen comprobación automática.
- **Un lector (agente Claude):** marca las fotos. Nunca ve `maqueta_salut/` ni `examen/` (la respuesta y lo sacado de la maqueta).
- **Claude, a mano:**
  - escribe las fuentes de cada edificio;
  - clasifica las fotos;
  - escribe el guion de cada edificio, cuentas incluidas.

  Es lo que tiene que desaparecer (A1, E8).
- **La meta (A1):** personas solo en dos sitios, las medidas de Google y las marcas del lector.

## 8. Hacia dónde va (specs, pendientes de la revisión de Pablo)

No se toca el programa hasta que Pablo revise y apruebe los specs (`specs/README.md`). La meta es **un solo camino**:
- `python -m proceso.camino casos/<edificio>` hará las ocho etapas en orden;
- cada archivo tendrá un dueño;
- `camino.json` guardará la huella de lo que usó cada etapa;
- si falta algo, dirá exactamente qué.

| Etapa | Spec que la arregla |
|---|---|
| Buscar y clasificar | A2: el agente entrega `fuentes.json` (formato 2) al método |
| Leer | A3: el algoritmo propone y el lector confirma. E11: los bordes se leen solos |
| Medir | Hechos el 07/12: E2, E3, E4 y E8 en el edificio inventado. Pendientes: E6 (de dónde sale cada número) y pasar los tres edificios reales a marcas.json |
| Construir | A4: una sola cámara y un solo generador |
| Comprobar | Hechos el 07/12: E1 y E5 (cada trazo, el 90 % de sus puntos en el margen, solo contra su pieza, y recto contra curvo) |
| Examinar | E7 (el examen mide el método) y E8 (examen con un edificio inventado) |
| Entregar | E1: solo con la puerta en verde |
| Todo el camino | A1 (un programa), A5 (este mapa sale del código), M (la memoria) |

Siguen abiertas dos preguntas de Pablo: la altura de los pisos de la maqueta y cómo contar los tres intentos. Las dos están en `specs/README.md`, en «Sin decidir», y un lector a ciegas no las lee.

## 9. Documentos: cuál manda

**Mandan:**
- `CLAUDE.md`: las reglas;
- este documento: cómo es el producto;
- `specs/README.md`: lo que se va a hacer;
- `memoria/MEMORIA.md` (de `memoria/memoria.json`): intención, decisiones, conocimiento, componentes, aportes y preguntas;
- `memoria/AUDITORIA_MEMORIA.md`;
- `memoria/aportes/LEEME.md`: lo que ha dado Pablo y dónde está;
- `docs/CORRECCIONES_PABLO.md`.

**Desfasados: no fiarse.**
- `docs/RELEVO.md`. Solo vale su apartado 2, las reglas de Pablo que siguen en pie. Su «el diagrama manda» apunta a un mapa del 05/12 que pone en el centro el tablero y el motor de forma, y los dos ya no mandan.
- `docs/DOCUMENTACION_PRODUCTO.md` y `LEEME.md`.
- Todo `docs/historico/` (desde el 07/12, decisión D07): los mapas, las auditorías de los días 05 y 06/12, la hoja de ruta, la cola de trabajo y los informes de días pasados. En `docs/` solo quedan los documentos vivos que lista la memoria.

Todo esto está copiado en el Drive de Pablo («Producto edificios 3D»), pero **manda el repositorio**.

## 10. Reglas de datos que no se rompen

- **`maqueta_salut/` es de solo lectura.** Es la respuesta del examen.
  - Lleva láminas hechas con fotos de terceros. Pablo decidió el 07/12 que se queden («me da un poco igual»).
- **El repositorio es público.**
  - Nunca entran fotos ni vídeos de terceros.
  - Nunca entran claves. SerpAPI y Hugging Face van solo por variable de entorno, y no se hacen búsquedas de pago.
- **Nada importante vive solo en carpetas que se borran** (la carpeta temporal, las cachés, las subidas de una sesión). Va al repositorio o, si no puede ser público, al Drive de Pablo con su huella.
- **El agente nunca envía correos ni inventa direcciones.**
