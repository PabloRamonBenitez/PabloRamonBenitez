# Progreso del encargo del equipo (memoria/ENCARGO_EQUIPO.md)

Se relee al empezar y después de cada resumen. Lo que no esté aquí o en `memoria/memoria.json` se pierde en el siguiente resumen.

## Punto de partida (07/12/2026, antes de tocar nada)

- **Pruebas del producto:** 320 (312 pasan y 8 se saltan) en 1 min 51 s, con las librerías instaladas. En un contenedor nuevo hay que instalar antes numpy, scipy, opencv-python-headless, shapely, trimesh, manifold3d, matplotlib, requests, imagehash, openpyxl, pymupdf, torch, transformers y open3d (este último pide libegl1 y libgl1).
- **Pruebas de los specs:** 118; fallan 109, en 6 min 35 s (lo que decía el README).
- **La puerta:** ningún edificio se puede enseñar. Salut 11 fallos, Crematorio 13, Instituto 6 (de sus `comprobaciones.json`).
- **El examen del Salut:** el número está en `casos/salut/examen_historial.json` (no se copia aquí: esto lo puede leer un lector a ciegas). Tres vueltas sin mejorar: línea parada (regla 5).

## Orden y estado

| Spec | Qué le da a Pablo | Estado | Pruebas antes → después |
|---|---|---|---|
| M (sin M1) | Una sesión nueva sabe lo que quiere y lo que se decidió, sin que lo repita | **Aceptado** 07/12 | 0/12 → 11/12 (M1 espera a que Pablo una la petición #1) |
| E1 | La puerta solo dice «se puede enseñar» si de verdad lo ha mirado todo | **Aceptado** 07/12 | 4/17 → 17/17. Puerta: Salut 11 → 30 motivos, Crematorio 13 → 15, Instituto 6 → 6 (sale más rojo; el volumen no cambia). Examen: igual (mismo volumen) |
| A4 | Una sola cámara y el legado aparte | **Aceptado** 07/12 | 3/6 → 6/6 |
| E2 | La cámara por anillos, bien hecha | **Aceptado** 07/12 | 1/10 → 10/10 |
| A3 | El algoritmo entrenado dentro del camino | **Aceptado** 07/12 | 0/11 → 11/11 |
| E3, E4, E5 | El método mide bien | **Aceptados** 07/12 | E3 0/4 → 4/4; E4 0/3 → 3/3; E5 1/7 → 7/7. Puerta: Salut 30 → 35 motivos (5 de lo_que_se_ve), Crematorio 16, Instituto 7 |
| E7 | Un intento solo cuenta si cambia el volumen; la regla de los tres, una función; la respuesta aparte | En parte: falta E7.1 (los guiones de los tres edificios hacen cuentas: hay que pasarlos a marcas.json + medir.py) | 1/10 → 7/10 |
| E6 | Procedencia y supuestos con datos | **Aceptado** 07/12 (ayudante) | 0/14 → 14/14. Volúmenes iguales; puerta: Crematorio 16 → 17, Salut 23 (cambian dos motivos), Instituto 7 |
| E8 | El programa solo, desde las marcas del lector | **Aceptado** 07/12 (en el edificio inventado; los reales aún sin marcas.json) | 0/4 → 4/4. Solape 99 %, puerta en verde; con cada dato estropeado, en rojo con su motivo |
| A1 | Un solo camino | **Aceptado** 07/12 | 0/9 → 9/9 (de punta a punta con el edificio inventado) |
| A2 | El agente dentro del camino | Casi: A2.6 sin pasar por el lado con posición de cámara (0,50 de 0,90; D19, pregunta a Pablo) | 0/6 → 5/6. Precisión 1,00, recuperación 0,67, vista 0,95 con 91 fotos reales |
| A5 | El mapa sale del código | **Aceptado** 07/12 | 0/5 → 5/5 |

## Diario

- 07/12 · M: memoria.json en seis partes, MEMORIA.md que sale de ella (`python -m proceso.memoria`), arranque del repositorio (`.claude/settings.json`), CLAUDE.md regla 6 (leer la memoria tras un resumen), docs/ con solo los vivos (lo demás en docs/historico/), experimentos/ a legado/, y ningún archivo vivo cita carpetas que se borran (el agente guarda su caché junto a su salida).
- 07/12 · E1 aceptado: examinados por comprobación, romperse y mirar nada son fallas, `piezas_comparadas_con_fotos` y `comprobaciones_del_documento` nuevas, «parte» o «tablero» igual, puerta.json con la huella y el visor se niega sin la puerta en verde, lo del tablero aparte (D09). Pruebas del producto: 313 + 8 saltadas.
- 07/12 · E7.2 y E7.4: huella del volumen y `examen.hay_que_parar` (D10).
- 07/12 · E2, A3, E3, E5 (ayudantes en copias aparte) y E4, E8 (medir.py), A4.1 y A4.4 hechos. Decisiones D11–D14. Specs: 109 → 39 fallos. Producto: 156 + 3 saltadas (las 164 del legado corren con `python -m pytest legado`).
- Lección de git: con commits de unión, no `pull --rebase` (los aplana); comprobar antes si el remoto va por delante.
- 07/12 · A1, A2 (salvo A2.6), A4.3, A5 (salvo A5.3), E6 (ayudante) y E7.3. Specs: 112 de 118. Página de estado y petición #1 al día (15:37).
- 07/12 · Revisión con ojos limpios (tester y usuario): la puerta podía ponerse en verde sin comparar nada, el camino entregaba con el examen suspendido y la salida no se entendía. Arreglado con comprobaciones generales y una prueba nueva; «En corto» en la puerta.
- 07/12 · A2.6 medido (D19), A5 completo. **Specs: 113 de 118.** Producto: 157 + 3 saltadas; legado 164 + 5.

## Cierre del 07/12

Lo que queda y por qué:
- **M1:** que Pablo una la petición de cambios #1.
- **A2.6:** el lado de la foto con solo la posición de la cámara no llega (0,50 de 0,90). Pregunta a Pablo (D19).
- **E7.1 (×3):** pasar los tres edificios reales a marcas.json y al camino. Hace falta un lector con las fotos reales (en el Drive de Pablo) y, para el Crematorio y el Instituto, que medir.py sepa de piezas no redondas (E10). El Salut, torre redonda como el inventado, va primero (D18).
- **El examen del Salut** no ha cambiado: el volumen es el mismo. Mejorará cuando el Salut entre por medir.py.

## 08/12 — algoritmo
- Unido el B1 (D23). En fotos reales: ventana ECP 0,316→0,396, TMBuD ventana 0,414→0,468, puerta 0,257→0,350; CMP 0,539. Contar plantas: exactas 0,288→0,301, ±1 0,65→0,58; ventanas exactas 0,067 igual. Línea de contar parada por la regla 5 y dicho a Pablo.
- `test_generalidad` fallaba porque la prueba de la Mesa (`pantalla/preparar_prueba_mesa.py`, `pantalla/prueba_mesa.js`) nombraba edificios reales. Arreglado el 08/12 por la sesión de la Mesa: sus edificios inventados son «Edificio A» y «Edificio B»; la prueba (113 comprobaciones) sigue pasando.

## 09/12 — algoritmo, ronda 2 (D24, D25)
- Pablo (09/12): «El algoritmo se tiene que entrenar». El equipo probó dos ideas: un contador entrenado sobre los mapas del B1 (plantas ±1 0,577 → 0,638; exactas 0,301 → 0,294) y enderezar la perspectiva (sin mejora, queda sin usar). Las dos, paradas por la regla 5.
- El equipo pidió las etiquetas de la Mesa (ventanas y puertas marcadas sobre fotos reales). **No hay:** la colección `edificios` tiene 2 documentos con 1 foto de alzado cada uno y 0 huecos, 0 piezas, 0 plantas (leído el 09/12 a las 07:00). Pablo aún no ha usado la herramienta Hueco.
- **Bloqueo (09/12, desde las 05:00):** los mensajes entre sesiones piden el permiso de Pablo en vivo. El envío del equipo hacia aquí (su informe de la ronda 2 y esa petición) está esperando su aprobación en la sesión «Equipo Opus», y mi respuesta (no hay etiquetas; opciones: un lector marca N fotos de los casos, o datos públicos) no llegó a enviarse porque su petición de permiso se cerró. Si aparece «Enviar mensaje» pendiente: mirar el registro del equipo (`list_events`, tipos `assistant` y `control_request`) para leer lo que quiere decir, y contestar.

## 09/12 — plantas de menos (D26)
- El contador se quedaba corto siempre (ECP: −2 en 34 fachadas, −1 en 43). Causa: contaba filas de ventanas, no niveles. Ahora cuenta también la planta baja (local, puerta, escaparate) y la de cubierta (buhardillas), y el paso no depende de la escala dada.
- Prueba con fotos reales: **plantas exactas 0,294 → 0,528, ±1 0,638 → 0,828** (ECP 0,135 → 0,538; CMP prueba 0,593 → 0,508). Ventanas sin cambio (exactas 0,067, error 0,211). Dice que no 308/309; CMP 0,539. Dos intentos de tres.
- En desarrollo (CMP validación) no se ve la mejora (0,55 → 0,50): sus filas perdidas se reparten arriba, abajo y en medio. La escala no era la causa (el examen da m_por_px a todas las fachadas que cuenta).
- Siguiente línea, si hace falta: entrenar el segmentador con ADE20K (fotos de calle de muchas ciudades); hay copias en Hugging Face (p. ej. 1aurent/ADE20K, licencia BSD en su ficha; la de ADE20K original, uso de investigación); las fotos, fuera del repositorio.

## 09/12 — confirmar contar (D27)
- Juego nuevo, fijado antes de medir: escenas urbanas de la validación de ADE20K completo (226 escenas, 142 con dos filas de ventanas o más), ventanas = partes de un edificio. Medido una vez.
- **Plantas exactas 0,113 (±1 0,211)**, frente a 0,528 en el examen: **no se confirma**. 132 de 142 son fotos de calle en perspectiva con varios edificios: dice «no aplica» en 65 y, de las que lee, acierta el 0,20, con errores hacia los dos lados (−2 en 10, +2 en 19). Ventanas exactas 0,063.
- Lectura: el algoritmo cuenta fachadas enderezadas de un edificio; en fotos de calle no. Enderezar (D25) no mejoró la segmentación, pero aquí haría falta para contar.

## 09/12 — ventanas de menos (D28)
- En CMP validación el error de ventanas tiene signo: de menos en 28 de 40 fachadas. Causa: el segmentador no ve 176 ventanas (las toma por fachada 93, fondo 32, persiana 14…) y junta 111 de dos en dos. En LabelMeFacade va a los dos lados (15 de menos, 19 de más; 280 huecos sin ventana).
- Bajar el umbral de ventana o partir más las manchas no lo mueve (±1 0,20 → 0,175–0,225; error 0,174 → 0,168–0,20). No se cambia nada; el arreglo es que el segmentador vea más (ADE20K, D29).

## 09/12 — ADE20K para el segmentador (D29), intento 1 de 3
- 1805 fotos urbanas de ADE20K (parte de entrenamiento; la de validación es el juego de confirmar), con ventanas, puertas y balcones como partes del edificio. Fotos fuera del repositorio; licencia apuntada en entrenamiento/datos_ade.py.
- B1 vigente afinado 12 épocas con CMP + ADE (2,5 h). Desarrollo: LabelMeFacade ventana 0,272 → 0,362, puerta 0,155 → 0,222; CMP validación 0,518 → 0,513.
- Prueba con fotos reales: **plantas exactas 0,528 → 0,429**, ECP ventana 0,396 → 0,369, CMP 0,539 → 0,523; TMBuD puerta 0,350 → 0,357, media 0,572 → 0,649. **No se registra.** Siguiente intento posible: menos ADE (1:1 con CMP).

## 09/12 — ADE20K intentos 2 y 3 (D30): línea parada
- Meta: que el segmentador deje de perder ventanas (en CMP validación, 176 sin ver y 111 juntadas de 1.156).
- Mezcla 1:1 con CMP: 178 sin ver y 103 juntadas. Solo edificio y sus partes: 170 y 110. En LabelMeFacade, 217 sin ver → 260 y 232. Suben los píxeles de ventana y puerta en fotos de calle (0,272 → 0,31; 0,155 → 0,20), pero no se ven más ventanas.
- Tres intentos sin mejora: se para la línea (regla 5). Sigue el modelo registrado. No se midió en el examen.

## 09/12 — confirmación limpia de contar (D31)
- 140 fachadas de un edificio, recortadas y enderezadas, de ADE20K validación; protocolo fijado antes; medido una vez.
- **Plantas exactas 0,079 (±1 0,257)**; solo lee 47 de 140 (de esas, 0,234 exactas; −1 en 14, +1 en 11). Ventanas exactas 0,057. **No confirma el 0,528 del examen.**

## 09/12 — para la sesión principal (memoria)
- Fallaban dos pruebas de la memoria por cambios del Instituto (M2_3 y M2_4). Arreglado el 09/12: la lección cita `test_maqueta_instituto_pasa_su_comprobador` y las fotos están en Drive con su huella. M1 (la rama principal) falla aparte.
- Fallan dos pruebas de la memoria por cambios del Instituto: M2_3 (la lección «Para sacar y comprobar una planta…» cita `maqueta_instituto/comprobar.py`, que no es una prueba ni una comprobación) y M4 (el aporte «Tres fotos del Instituto por detrás…» no tiene `fuera` con su huella). No se tocan desde la línea del algoritmo.

## 09/12 — «no aplica» en fachadas limpias (D32)
- Desarrollo (109 fachadas de ADE20K entrenamiento, recortadas y enderezadas): dice que no en 69, por filas inclinadas 32, dos filas de tres huecos 22, detalle 7, sin huecos 8.
- Cambio general: con 4 huecos alineados en columnas basta (lee 40 → 49; exactas 0,147 → 0,183; CMP val 0,425 → 0,45; trozos sin huecos 68 → 65 de 73). Corregir la inclinación cuenta peor: apagado.

## 09/12 — contar desde la imagen (D33)
- Cabeza sobre el codificador del B1, entrenada con fachadas de ADE20K entrenamiento + CMP + LabelMeFacade (y trozos sin ventanas como 0). Tres intentos elegidos en desarrollo; se usa cuando las reglas dicen que no por inclinación o pocas filas.
- Desarrollo: ADE apartada 0,166 → 0,318; CMP val 0,45 → 0,525 (±1 0,90); LabelMe 0,205 → 0,359; trozos sin huecos 65 → 60 de 73.
- **Examen: plantas exactas 0,528 → 0,540 (±1 0,859); lee 161/163; dice que no 304/309. Confirmación limpia (última medida): 0,079 → 0,25 (±1 0,607), lee 108/140.** Ventanas sin cambio (0,067).

## 09/12 — ronda 2 de contar plantas (D34, D35)
- Confirmación nueva fijada antes de entrenar: un cuarto de las fotos de ADE20K entrenamiento 6, 8 y 9 (por la huella del nombre), 212 fachadas. Las partes 0–5 no tienen fachadas.
- Intento 1, cabeza congelada sin esas fotos: elegida. Intento 2, afinar el codificador en multitarea: descartado (rompe una rejilla del spec, A3.2). Intento 3, ventanas desde la cabeza: no se entrenó (ya cuenta peor que las manchas).
- **Confirmación nueva (una medida): plantas exactas 0,354, ±1 0,646, lee 183/212.** Examen: 0,540 (±1 0,853), dice que no 304/309. Ventanas exactas 0,067 sin cambio. Modelo versión 5.
