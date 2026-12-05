# Relevo: cómo seguir este trabajo

Para quien continúe (otra sesión, otro modelo). Léelo entero antes de tocar nada. Fecha: 05/12/2026.

## 0. El diagrama manda

El **diagrama de arquitectura** (`docs/MAPA_PRODUCTO_05DIC.html`, imagen en `docs/ARQUITECTURA.png`) es la referencia principal. Antes de
empezar cualquier trabajo, di en qué caja o flecha del diagrama está. Si no está en ninguna, para y pregunta a Pablo. Al acabar cada
bloque, copia el diagrama con la fecha nueva y actualiza el color de las cajas; nunca dibujes otro distinto. El estado caja por caja y la
auditoría de cuánto nos desviamos están en `docs/ESTADO_Y_ROADMAP.md`, sección 2c. **Salirse del diagrama es como se pierde el rumbo:**
ya pasó (lectores de más, un motor de forma construido sin unir a nada, la pantalla y el buscador parados).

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
- **Hablar claro, en español, sin jerga ni códigos** en lo que lee Pablo ni en la pantalla.
- **Revisar la documentación antes y después** de cada tanda de trabajo.
- Fotos y vídeos de terceros: NUNCA al repositorio (es público). Solo en la carpeta de trabajo de la sesión o en artefactos privados.
- No descargar vídeos ni rascar Instagram o Google Imágenes. No lanzar búsquedas web de pago sin que Pablo lo diga. No tocar el entorno
  (lo denegó). No abrir PR si no lo pide. Nada de claves en archivos.
- Rama `ccr-3578fcb9-cjje54`; otra sesión también sube a ella: `git pull --rebase` antes de subir. Un commit por punto, con las pruebas pasando.
- `maqueta_salut/` es de solo lectura.

## 3. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| **Diagrama de arquitectura: la referencia principal** | `docs/MAPA_PRODUCTO_05DIC.html` (imagen en `docs/ARQUITECTURA.png`). Se actualiza copiando el anterior; nunca se dibuja otro |
| **Estado caja por caja y lo siguiente (la única lista de «lo siguiente»)** | `docs/ESTADO_Y_ROADMAP.md`, sección 2c |
| Referencia del producto (larga; fíate antes del código) | `docs/DOCUMENTACION_PRODUCTO.md` |
| Diario de todo lo hecho, punto a punto, con lo que falló | `docs/COLA_DE_TRABAJO.md` |
| Auditorías: tablero (1.ª), motor de forma por dentro (2.ª), encaje con la arquitectura y código (3.ª), con el estado de cada hallazgo | `docs/AUDITORIA_2026-12-05.md`, `docs/AUDITORIA_2_2026-12-05.md`, `docs/AUDITORIA_3_2026-12-05.md` |
| Un comando por proyecto | `python -m proceso.proyecto casos/<x> [imágenes] [salida] [--forma <carpeta de trabajo>] [--video <archivos>]`; `--que-toca`; `--comprobar` |
| Pruebas (unas 250; tardan ~4 min, una de ellas coloca cámaras de verdad) | `python -m pytest -q curador/tests proceso/tests expediente/tests representador/tests pantalla` desde `producto/` |

## 4. La arquitectura, en una idea

Hay **dos motores**, unidos por una flecha en los dos sentidos, y un reparto de trabajo.

- **El tablero** (`proceso/tablero.py`): guarda lo que se sabe de cada pieza del edificio en cada eje, como rango con su fuente. Cierra un
  dato con dos fuentes de verdad independientes, marca lo que se contradice, trabaja de lo grande a lo pequeño (volumen → huecos →
  ventanas) y dice qué falta. De él salen planos y un volumen de piezas simples. Da **escala, verdad y planos**.
- **El motor de forma** (`proceso/fotogrametria.py`: vídeo → tomas → fotos → cámaras; `proceso/forma.py`: superficie, malla, de pie,
  medir, crecer por pasos): saca la **superficie real** de un vídeo o de una serie de fotos seguidas. Da la forma, sin escala.
- **La flecha** (`proceso/levantar_forma.py`): el tablero le da a la forma lo que sabe (alto del conjunto, largo y ancho en planta); la
  forma toma la escala de lo mejor conocido, contrasta lo demás y, si algo corresponde a una variable, entra en el tablero como medida
  con su fuente (el vídeo) y apoyada en la medida que le dio la escala. Si no cuadra, no entra nada y se pide resolver.
- **Agente y algoritmo**: el algoritmo decide qué hace falta y lo pide como encargo concreto; un modelo que mira la foto (o una persona)
  solo clasifica o señala; el algoritmo afina, mide, comprueba y acepta o rechaza.

## 5. Estado real, sin adornos

**Funciona con material real:** tablero; planos y volumen simple desde el tablero; lector de planos acotados; medir un volumen en caja visto
en esquina (una lectura buena); medir cuerpos redondos por su contorno (una lectura, cuadra con lo confirmado); clasificar fuentes con un
modelo; selector de fuentes; la pasada (`--que-toca`); del vídeo a las tomas y a las cámaras; superficie y malla de las tomas del vídeo.

**Funciona con edificio inventado, de punta a punta:** el motor de forma dentro del comando del proyecto: un vídeo inventado de dos tomas
→ cámaras → crecer por pasos comprobando contra el tablero → la forma cierra en el tablero un alto que solo daba un alzado.

**Funciona solo con edificio inventado:** situar una pieza respecto a otra; alturas por sombra; el mismo punto en varias fotos; círculos
planos como referencia; tallar con siluetas (camino secundario, sin uso).

**Con el vídeo real del segundo edificio:** Por el comando del proyecto, 6 trozos y 20 tomas. Entran 2: la toma lateral larga (núcleo) y otra que coincide con ella un 95 % (dibujo, 93 %). Las dos tomas a plomo se apartan (su superficie solo coincide un 38–40 % con la ya levantada); tres tomas de otros trozos no se pueden colocar respecto al núcleo (casi no tienen puntos en común con él); las otras trece no dan superficie ni apoyadas en las fotos aceptadas (vuelos de frente y giros sin desplazarse). La forma queda de pie con una vertical fiable, pero lo que entra solo da 48° de vuelta alrededor del edificio, así que su largo y su ancho solo valen como «como mucho». Y no se puede contrastar: el tablero no sabe la cota superior de ninguna pieza (todas son supuestos, porque la cota de la plaza lo es). Para contrastarla hacen falta cotas firmes de plaza y plataforma, o medir las piezas dentro de la forma (punto 3 de «lo siguiente»).

**Ningún edificio está resuelto de punta a punta.**

## 6. Lo siguiente, por orden

La lista buena, dicha con las cajas del diagrama, está en `ESTADO_Y_ROADMAP.md` sección 2c. Aquí, el detalle técnico de sus tres primeros puntos:

1. **De la malla a los planos** (caja PLANOS Y VOLUMEN): `forma.corte` ya corta la malla; falta elegir los cortes (planta a varias
   alturas, secciones por los ejes del edificio), limpiar los trozos sueltos y dibujarlos con el mismo criterio de trazo que
   `proceso/planos_tablero.py`, en metros con la escala que da `levantar_forma`. Prueba primero con la cúpula inventada de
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

## 8. Lo que Pablo tiene pendiente de decidir o aportar

- El vídeo original del dron del segundo edificio (no la grabación de pantalla): mejoraría mucho la forma.
- En el tercer edificio: desde qué lado está tomada la foto aérea de época (la torre sale a la derecha del disco, y en el alzado a la
  izquierda); y si el disco apoya sobre el bloque o está encajado 3 m.
- Si se lanza el buscador con las peticiones del tablero (consume cuota de pago).
- Límite honrado ya dicho: de un edificio demolido con solo fotos de archivo sueltas saldrá un volumen acotado con márgenes (tablero),
  no una superficie medida (motor de forma), salvo que aparezca vídeo o una serie de fotos seguidas.
