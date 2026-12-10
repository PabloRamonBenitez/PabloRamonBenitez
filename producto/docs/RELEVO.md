# Relevo: cómo seguir este trabajo

> **Desfasado desde el 07/12/2026.** Cómo es el producto hoy está en `docs/ARQUITECTURA.md`, que se carga solo en cada sesión. De este documento solo sigue en pie el apartado 2, las reglas de Pablo. El «diagrama manda» del apartado 0 y los «dos motores» del apartado 4 ya no mandan: el motor de forma está congelado desde el 06/12 y el tablero es legado.

Para quien continúe (otra sesión, otro modelo). Léelo entero antes de tocar nada. Fecha: 05/12/2026.

## 0. El diagrama manda

El **diagrama de arquitectura** (`docs/historico/MAPA_PRODUCTO_05DIC.html`, imagen en `docs/historico/ARQUITECTURA.png`) es la referencia principal. Antes de
empezar cualquier trabajo, di en qué caja o flecha del diagrama está. Si no está en ninguna, para y pregunta a Pablo. Al acabar cada
bloque, copia el diagrama con la fecha nueva y actualiza el color de las cajas; nunca dibujes otro distinto. El estado caja por caja y la
auditoría de cuánto nos desviamos están en `docs/historico/ESTADO_Y_ROADMAP.md`, sección 2c. **Salirse del diagrama es como se pierde el rumbo:**
ya pasó (lectores de más, un motor de forma construido sin unir a nada, la pantalla y el buscador parados).

## 0a. Antes de enseñar nada: la puerta (desde el 07/12)

Pablo no es el control de calidad (CLAUDE.md en la raíz). Antes de enseñarle un volumen, una lámina o una comparación:
`python -m proceso.puerta` (desde producto/). Pasa el EXAMEN de cada edificio con respuesta conocida (proceso/examen.py: el Salut contra
la maqueta hecha a mano; el número es el solape, y aprueba con 85 %, distancia media ≤ 0,5 m y alto a ±2 %) y las COMPROBACIONES de
todos (proceso/comprobaciones.py: el volumen devuelve sus alzados, no se inventa superficie entre vistas, formas inventadas, bordes de
las fotos, escala de Google y no de personas). Lo que no pase se dice con el número y el sitio. Cada error que señale Pablo se convierte
en una comprobación más (proceso/correcciones.json dice de dónde sale cada una). Si en tres intentos el examen no mejora, se para.

## 0b. Descubrir un poco, comprobar, y otra vez

Regla de método de Pablo (05/12): nada de levantarlo todo y comprobar al final. Cada pieza nueva avanza un paso pequeño, lo contrasta
con lo ya comprobado y con el tablero, y solo entonces da el siguiente; lo que no pasa se aparta con su motivo y se reintenta después.
El tablero ya trabaja así (`proceso.proyecto --que-toca`); el motor de forma, desde `forma.crecer`. Cualquier pieza nueva, igual.

## 1. Qué es el producto, en dos frases

Se dice el nombre de un edificio y se obtienen sus planos (planta, sección, alzado) y un volumen 3D fiel y medible, sacado de fotos,
vídeos y planos. **No se resuelve un edificio: se construye un método que valga para cualquiera.** Los edificios son casos de prueba.

## 2. Reglas de Pablo que siguen en pie (no se negocian)

- **Método, no ejemplo.** Cada pieza se prueba primero con un edificio INVENTADO del que se conoce la respuesta, y luego se pasa por los
  tres de desarrollo sin tocar el código entre uno y otro. Ningún nombre de edificio en el código general (hay una prueba que lo vigila).
- **Honestidad con los números.** Lo que no se sabe se dice. Lo dudoso se dibuja como dudoso. Nunca un número inventado.
- **Medir con lo que hay; nunca pedir planos ni fotos de archivo** (Pablo, 05/12 por la noche: «tú tienes que hacer tu trabajo»). Si en
  una foto sale una persona, un coche o una furgoneta, se mide con ellos (se reconoce el modelo si se puede). Y Google Earth existe
  siempre, para cualquier edificio: lo que no se puede medir en las fotos se pide medirlo ahí, diciendo exactamente qué. El modelo del
  Salut ya está hecho: no se le piden fotos viejas.
- **Hablar claro, en español, sin jerga ni códigos** en lo que lee Pablo ni en la pantalla.
- **Revisar la documentación antes y después** de cada tanda de trabajo.
- Fotos y vídeos de terceros: NUNCA al repositorio (es público). Solo en la carpeta de trabajo de la sesión o en artefactos privados.
- No descargar vídeos ni rascar Instagram o Google Imágenes. No lanzar búsquedas web de pago sin que Pablo lo diga. No tocar el entorno
  (lo denegó). No abrir PR si no lo pide. Nada de claves en archivos.
- Rama `ccr-3578fcb9-cjje54`; otra sesión también sube a ella: `git pull --rebase` antes de subir. Un commit por punto, con las pruebas pasando.
- `maqueta_salut/` es de solo lectura.

## 2b. La visión de conjunto (auditoría del 06/12)

**Aprobado por Pablo (06/12):** retirar y congelar lo que propone la auditoría (punto 7) y cambiar el código para mejorar el producto. Encargo completo: `docs/historico/PROMPT_REVISION_COMPLETA.md`.

**Regla de Pablo (06/12): donde hay metros de Google Earth, la escala sale de ahí.** Personas, coches y furgonetas solo se usan cuando no hay ninguna medida en metros; no se usan para «comprobar» lo que ya tiene cota.

`docs/historico/AUDITORIA_5_2026-12-06.md`. Lo esencial: **el producto son dibujos de arquitecto (planta de cubiertas, alzado frontal, alzado
lateral) y el volumen que sale de ellos**; el tablero es la contabilidad que va debajo. El método de Pablo: «con un alzado lateral, un
alzado frontal y una planta de cubiertas, yo no necesito más como arquitecto para sacar un volumen», por piezas y de lo grande a lo
pequeño; el abatimiento convierte una perspectiva en alzado; el buscaminas coloca después los detalles. Se trabaja como él pide: «darte
una foto, pedirte un alzado… y pedirte un volumen».

**Regla:** antes de hacer algo nuevo, mirar si ya existe en `maqueta_salut/` (130 programas: alzados desde foto, fotos superpuestas al
modelo, normas de representación) o en la galería de artefactos de Pablo. El visor ya existía y se rehízo peor.

## 3. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| **Diagrama de arquitectura: la referencia principal** | `docs/historico/MAPA_PRODUCTO_06DIC.html` (imagen en `docs/historico/ARQUITECTURA.png`). Se actualiza copiando el anterior; nunca se dibuja otro |
| **Estado caja por caja y lo siguiente (la única lista de «lo siguiente»)** | `docs/historico/ESTADO_Y_ROADMAP.md`, sección 2c |
| Referencia del producto (larga; fíate antes del código) | `docs/DOCUMENTACION_PRODUCTO.md` |
| Diario de todo lo hecho, punto a punto, con lo que falló | `docs/historico/COLA_DE_TRABAJO.md` |
| Auditorías: tablero (1.ª), motor de forma por dentro (2.ª), encaje con la arquitectura y código (3.ª), buscaminas sin vídeo y abatimientos (4.ª), con el estado de cada hallazgo | `docs/historico/AUDITORIA_2026-12-05.md`, `docs/historico/AUDITORIA_2_2026-12-05.md`, `docs/historico/AUDITORIA_3_2026-12-05.md`, `docs/historico/AUDITORIA_4_2026-12-05.md` |
| **El cerebro del buscaminas** (qué toca para cada dato; de ahí salen la pasada, las peticiones y los encargos) | `legado/proceso_antiguo/buscaminas.py` |
| Un comando por proyecto | `python -m proceso.proyecto casos/<x> [imágenes] [salida] [--forma <carpeta de trabajo>] [--video <archivos>]`; `--que-toca`; `--comprobar`; `--si-hay-cambios` (lanza la vuelta solo si ha llegado algo); `--vigilar [segundos]` (se queda mirando y la lanza cada vez que llega algo) |
| **El suelo por sus circunferencias** (dos circunferencias concéntricas del suelo de radio conocido, vistas como elipses en una foto o un fotograma, dan los metros sobre el suelo sin saber nada de la cámara) | `proceso/abatir.py: plano_por_circulos`; en tres vistas, una vista con `"suelo": {"circulos": [...]}`. En el Crematorio, la plataforma: 23,46 m el borde de fuera y 21,0 m el de dentro de la banda clara (medidos en la captura de Google) |
| **La cadena de mando** (qué fuente y qué método para cada vista de cada pieza, el modo de volumen, de lo grande a lo pequeño, y la comprobación con el tablero; se lanza en cada vuelta del proyecto) | `proceso/cadena.py` → `casos/<edificio>/cadena.json`; `python -m proceso.cadena casos/<edificio>` la cuenta en palabras |
| **Tres vistas → volumen** (la operación principal; órdenes `volumen`, `vista`, `extruir`, `contorno`; abatimiento, huecos, piezas situadas, copias, sección. Casos: `casos/crematorio/` y `casos/instituto/`, cada uno con su `trazar_tres_vistas.py`; planta de cubiertas + alzado frontal + alzado lateral, por piezas) | `proceso/tres_vistas.py`; los trazos de cada edificio en `casos/<edificio>/tres_vistas.json`. Saca la lámina acotada, un STL por pieza, las comprobaciones con otras fuentes y, con `--fotos`, el volumen dibujado sobre cada foto. Lo que mide entra en el tablero por `tres_vistas_lecturas.json`. Al visor: `python -m pantalla.empaquetar_stl SALIDA --tres-vistas casos/<edificio>` |
| **Leer una foto como un alzado** (el método de Pablo: planta + alzado frontal + alzado lateral, que comparten medidas) | `legado/proceso_antiguo/alzado.py`; encargo «leer_alzado», respuesta en `alzados.json`. El buscaminas lo propone solo cuando hay una foto de frente o de lado y la planta da la medida que hace de escala |
| **El 3D por piezas, con su estado** (el que enseña el visor; las piezas giradas, giradas) | `python -m proceso.modelo3d casos/<x> [SALIDA.stl]` |
| **Qué le queda a un edificio** (números y, pieza a pieza, lo siguiente y quién puede conseguirlo) | `python -m proceso.que_le_queda casos/<x>` |
| **El visor STL** (el del proyecto del Salut, incorporado tal cual; la lista de modelos y la unidad vienen de los datos) | `pantalla/visor_stl.html`; se empaqueta con `python -m pantalla.empaquetar_stl SALIDA --tablero casos/<x> … --stl …`. Publicado (privado): https://claude.ai/artifact/GnGzMGbqNaVDVfRFpCcpDE. **Antes de hacer algo nuevo, mirar si ya existe en `maqueta_salut/`** (el visor estaba ahí y se rehízo peor) |
| Diseño por decidir: piezas giradas y plantas de polígono | `docs/historico/DISENO_PIEZAS_GIRADAS.md` |
| Retirado el 06/12 (está en la historia de git): la cámara por círculos del suelo y por trozos de arco, el ciclo antiguo, la comparación de vistas antigua y la planta por hechos. Congelados: el motor de vídeo (`legado/proceso_antiguo/forma.py`, `legado/proceso_antiguo/levantar_forma.py`), la pantalla antigua (`pantalla/empaquetar.py`), situar por una caja (`legado/proceso_antiguo/situar.py`) y las sombras (`legado/proceso_antiguo/sombras.py`) | — |
| Contestar un encargo | En el archivo que dice el propio encargo (`responde_en`), con la forma de `respuesta`; si ahí no se puede, en `no_se_puede.json` con el motivo. Las imágenes, fuera del repositorio |
| Pruebas (287; tardan unos 3 min, una de ellas coloca cámaras de verdad) | `python -m pytest -q curador/tests proceso/tests expediente/tests representador/tests pantalla` desde `producto/` |

## 4. La arquitectura, en una idea

Hay **dos motores**, unidos por una flecha en los dos sentidos, y un reparto de trabajo.

- **El tablero** (`legado/proceso_antiguo/tablero.py`): guarda lo que se sabe de cada pieza del edificio en cada eje, como rango con su fuente. Cierra un
  dato con dos fuentes de verdad independientes, marca lo que se contradice, trabaja de lo grande a lo pequeño (volumen → huecos →
  ventanas) y dice qué falta. De él salen planos y un volumen de piezas simples. Da **escala, verdad y planos**.
- **El motor de forma** (`legado/proceso_antiguo/fotogrametria.py`: vídeo → tomas → fotos → cámaras; `legado/proceso_antiguo/forma.py`: superficie, malla, de pie,
  medir, crecer por pasos): saca la **superficie real** de un vídeo o de una serie de fotos seguidas. Da la forma, sin escala.
- **La flecha** (`legado/proceso_antiguo/levantar_forma.py`): el tablero le da a la forma lo que sabe (alto del conjunto, largo y ancho en planta); la
  forma toma la escala de lo mejor conocido, contrasta lo demás y, si algo corresponde a una variable, entra en el tablero como medida
  con su fuente (el vídeo) y apoyada en la medida que le dio la escala. Si no cuadra, no entra nada y se pide resolver.
- **Agente y algoritmo**: el algoritmo decide qué hace falta y lo pide como encargo concreto; un modelo que mira la foto (o una persona)
  solo clasifica o señala; el algoritmo afina, mide, comprueba y acepta o rechaza.
- **El buscaminas, sin vídeo** (el camino principal; el vídeo no siempre estará): fuentes → lectores → tablero → `buscaminas.py` decide la
  siguiente jugada de cada dato → encargo al agente (`encargos.json`) o petición al buscador (`jugadas.json`) → la respuesta, en el archivo
  de su herramienta → otra vuelta del comando del proyecto → `diario.json`. Hoy **se contesta a mano**; la vuelta se lanza sola al llegar la respuesta (`--vigilar`). La tabla paso
  a paso está en `ESTADO_Y_ROADMAP.md`, sección 2c.

## 5. Estado real, sin adornos

**Funciona con material real:** tablero; planos y volumen simple desde el tablero; lector de planos acotados; medir un volumen en caja visto
en esquina (una lectura buena); medir cuerpos redondos por su contorno (una lectura, cuadra con lo confirmado); abatir una fachada (una
lectura en el tercer edificio, que entra al tablero y destapa una contradicción); clasificar fuentes con un modelo; selector de fuentes;
el buscaminas (pasada, peticiones y encargos, con diario) en los tres edificios; del vídeo a las tomas y a las cámaras; superficie y malla
de las tomas del vídeo.

**Funciona con edificio inventado, de punta a punta, sin vídeo:** la pasada propone abatir, el encargo dice qué señalar, la respuesta
entra al tablero y el diario lo cuenta; una clasificación contestada entra en la lista de fuentes en la vuelta siguiente.

**Funciona con edificio inventado, de punta a punta:** el motor de forma dentro del comando del proyecto: un vídeo inventado de dos tomas
→ cámaras → crecer por pasos comprobando contra el tablero → la forma cierra en el tablero un alto que solo daba un alzado.

**Funciona solo con edificio inventado:** situar una pieza respecto a otra; alturas por sombra; el mismo punto en varias fotos; círculos
planos como referencia; tallar con siluetas (camino secundario, sin uso).

**Con el vídeo real del segundo edificio:** Por el comando del proyecto, 6 trozos y 20 tomas. Entran 2: la toma lateral larga (núcleo) y otra que coincide con ella un 95 % (dibujo, 93 %). Las dos tomas a plomo se apartan (su superficie solo coincide un 38–40 % con la ya levantada); tres tomas de otros trozos no se pueden colocar respecto al núcleo (casi no tienen puntos en común con él); las otras trece no dan superficie ni apoyadas en las fotos aceptadas (vuelos de frente y giros sin desplazarse). La forma queda de pie con una vertical fiable, pero lo que entra solo da 48° de vuelta alrededor del edificio, así que su largo y su ancho solo valen como «como mucho». Y no se puede contrastar: el tablero no sabe la cota superior de ninguna pieza (todas son supuestos, porque la cota de la plaza lo es). Para contrastarla hacen falta cotas firmes de plaza y plataforma, o medir las piezas dentro de la forma (punto 3 de «lo siguiente»).

**Ningún edificio está resuelto de punta a punta.**

## 6. Lo siguiente, por orden

La lista buena, dicha con las cajas del diagrama, está en `ESTADO_Y_ROADMAP.md` sección 2c. Su primer punto es cerrar el ciclo sin vídeo con
material real: contestar los encargos que ya hay (`casos/<x>/encargos.json`: cada uno dice la imagen, qué señalar, el archivo y la forma de
la respuesta), relanzar `python -m proceso.proyecto casos/<x>` y leer el diario; y que el comando se relance solo al llegar una respuesta.
Aquí, el detalle técnico de los puntos que dependen del vídeo:

1. **De la malla a los planos** (caja PLANOS Y VOLUMEN): `forma.corte` ya corta la malla; falta elegir los cortes (planta a varias
   alturas, secciones por los ejes del edificio), limpiar los trozos sueltos y dibujarlos con el mismo criterio de trazo que
   `legado/proceso_antiguo/planos_tablero.py`, en metros con la escala que da `levantar_forma`. Prueba primero con la cúpula inventada de
   `test_levantar_forma.py` (sus cortes se conocen: círculos).
2. **La pantalla** (caja PANTALLA): enseñar la malla en metros (`levantar_forma.guardar_malla` ya la escribe) junto al volumen del tablero,
   y lo que dice `forma_lecturas.json` (contraste, tomas apartadas). Y la lista de proyectos en su mínimo (etapa P).
3. **Piezas dentro de la forma** (caja LECTORES, encargo al agente): que el agente señale cada pieza sobre la planta de la forma; con eso la
   forma da medidas de cada pieza (no solo del conjunto) y el tablero puede contrastarlas una a una. Es lo que necesita el segundo
   edificio, cuyas cotas son hoy solo supuestos.

## 7. Errores que ya se cometieron (para no repetirlos)

- **Resolver un edificio en vez de hacer método.** Pablo lo corrigió muchas veces.
- **Concluir sin comprobar.** «El hormigón no da puntos», «la densa no corre sin tarjeta gráfica», «he unido los dos trozos»: las tres
  eran falsas. Antes de decir que algo no se puede, probar otra vía; antes de decir que algo ha salido, dibujarlo y mirarlo.
- **No elegir la mejor fuente.** Se midió en una foto lo que un alzado acotado ya daba. Preguntar siempre qué fuente da el dato antes y mejor.
- **Preparar mal el material.** Recortar de más, una cámara por fotograma, mezclar planos. El material manda más que el algoritmo.
- **Dar por cerrado lo que no lo estaba.** La primera auditoría bajó los datos cerrados del primer edificio de 19 a 10.
- **Las auditorías independientes encuentran lo que el autor no ve.** Las dos lo hicieron. Encargar una tras cada bloque grande.
- **Mirar dos imágenes una al lado de la otra y decir «se parecen».** No se ve que un borde es recto y el otro curvo. Hay que poner el
  volumen en la cámara de la foto y leer los bordes uno a uno (proceso/bordes.py, proceso/comparar_foto.py). Una recta en el espacio
  sale recta en cualquier foto: si en el volumen sale curva, el volumen está mal (AUDITORIA_5 §10).
- **Inventar una forma y no decirlo en cada vuelta.** Un trazo «construido» no se dibuja sobre su foto y nada lo comprueba; la cadena
  ahora lo dice pieza a pieza. Un barrido entre dos secciones distintas dobla las rectas: para una concha con un borde recto, `cono`.
- **Retirar herramientas sin probar si hacían falta.** La cámara por circunferencia y la comparación de tramos con los bordes se
  retiraron el 06/12 y eran justo lo que faltaba; la cámara está recuperada en proceso/camara.py.
- **Comprobar con una foto que depende de la primera.** El primer Salut a ciegas (60 %) sacó todas las alturas de una postal. La «otra
  foto» tomaba la escala de esa postal y estaba hecha desde el mismo sitio, así que nada podía fallar. Además, el volumen se dibujaba
  sobre la foto pieza a pieza, entero, sin tapar lo que tapan un peto o una visera. Ahora lo dicen `fotos_independientes` y `lo_que_se_ve`
  (docs/CORRECCIONES_PABLO.md, X1–X4). Un examen que suspende sin que falle ninguna comprobación quiere decir que faltan comprobaciones.

## 8. Lo que Pablo tiene pendiente de decidir o aportar

- El vídeo original del dron del segundo edificio (no la grabación de pantalla): mejoraría mucho la forma.
- En el tercer edificio: desde qué lado está tomada la foto aérea de época (la torre sale a la derecha del disco, y en el alzado a la
  izquierda); y si el disco apoya sobre el bloque o está encajado 3 m.
- Si se lanza el buscador con las peticiones del tablero (consume cuota de pago).
- En el primer edificio: las cuatro relaciones «apoya sobre» de la torre (remate sobre visera, visera sobre banda…) que asignó Claude al
  leer las fotos, sin medir (`examen/salut/zonas.json`, «juntas»). Si Pablo las da por buenas, entran como relaciones declaradas y tres
  supuestos pasan a medidos.
- Límite honrado ya dicho: de un edificio demolido con solo fotos de archivo sueltas saldrá un volumen acotado con márgenes (tablero),
  no una superficie medida (motor de forma), salvo que aparezca vídeo o una serie de fotos seguidas.
