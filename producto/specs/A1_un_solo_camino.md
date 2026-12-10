# A1 · Un solo camino, de punta a punta

**Para qué.** Lo que falla de base no es una pieza: es que las piezas no forman un programa. Hoy:

- **El agente que busca las fotos** deja su resultado (manifest.json) donde nadie lo lee. Las fuentes de cada edificio se escriben a mano (`expediente/fuentes_<caso>.py`).
- **El algoritmo entrenado** no está en el camino del volumen (ver A3).
- **El guion de cada edificio** (`casos/<edificio>/trazar_tres_vistas.py`) está escrito a mano: apunta píxeles y además hace las cuentas (focales, distancias, cámaras, metros). Cada edificio tiene su guion; no hay un programa que pase de las fotos al volumen.
- **Las medidas de Google** se pegan a mano desde el chat. El Salut ni siquiera tiene google_earth.json.
- **Dos programas escriben el mismo archivo.** Al regenerar el del Instituto se pierden 402 trazos.
- **La puerta lee archivos caducados.** Por ejemplo, el cadena.json del Salut es anterior a su tres_vistas.json.
- **El visor se publica sin mirar la puerta.**
- **Conviven dos arquitecturas.** El bucle antiguo (tablero, buscaminas, jugadas, encargos) sigue vivo junto al camino nuevo, y la puerta los mezcla.

Por eso cada arreglo en una pieza no mejora el producto: entre pieza y pieza hay trabajo a mano, y ahí se pierde lo que una pieza sabe.

## El camino

Ocho etapas, en este orden. Cada una lee unos archivos y escribe otros, y ningún archivo lo escriben dos etapas.

| Etapa | Qué hace | Lee | Escribe |
|---|---|---|---|
| buscar | El agente busca el edificio (fotos, planos, textos) | encargo.json | busqueda.json, imagenes/ |
| clasificar | De cada imagen: si es el edificio, qué tipo es, desde qué lado y qué piezas se ven | busqueda.json | fuentes.json |
| leer | El algoritmo entrenado propone; el lector confirma las marcas | fuentes.json, marcas.json | lectura.json |
| medir | Escalas (Google), cámaras y medidas con su margen | lectura.json, google_earth.json | tres_vistas.json |
| construir | El volumen por piezas | tres_vistas.json | volumen/ |
| comprobar | Las comprobaciones del volumen y la puerta | tres_vistas.json, volumen/ | comprobaciones.json, puerta.json |
| examinar | Solo si hay respuesta conocida, que vive aparte, en examen/<edificio>/ | volumen/ | examen/<edificio>/resultado.json |
| entregar | Láminas, archivo 3D y visor, solo con la puerta en verde para esa misma huella | puerta.json, volumen/, tres_vistas.json | entrega/ |

## Qué tiene que pasar

1. **Un programa.** `proceso/camino.py` declara las etapas (`ETAPAS`) y las hace en orden: `python -m proceso.camino casos/<edificio>`.
2. **Personas solo en dos sitios.** Pablo pone el encargo (el nombre del edificio) y las medidas de Google; el lector confirma las marcas (`ENTRADAS_DE_PERSONAS`). Todo lo demás lo hace el programa: ni guiones por edificio ni archivos escritos a mano.
3. **Huellas.** `camino.json` guarda, de cada etapa, la huella de lo que leyó y de lo que escribió. Si cambia una entrada, se rehace solo lo que depende de ella. Un archivo tocado a mano (su huella no es la que dejó su etapa) no se entrega, y el camino lo dice: «se ha tocado a mano».
4. **Un dueño por archivo.** Cada archivo lo escribe una sola etapa. Si otra lo toca, el camino se para.
5. **Lo que falta se dice.** Si falta algo de una persona, el camino se para en esa etapa y dice exactamente qué falta (por ejemplo, «marcar F1, F2, F3 y el satélite»). Nunca pide más fotos para tapar un fallo del programa (CLAUDE.md, regla 3).
6. **Los tres edificios por el mismo camino.** Salut, Crematorio e Instituto pasan por él, sin un guion cada uno.

## Cómo se comprueba (`specs/pruebas/test_A1_camino.py`)

El caso de punta a punta (`escena_camino.py`) usa el edificio inventado de E8 (una torre con visera corrida y un cuerpo bajo). Al principio, su carpeta solo tiene cuatro cosas:

- el encargo;
- una búsqueda guardada, para probar sin red, con 3 fotos, un satélite y una foto de **otro** edificio;
- la medida de Google;
- las marcas del lector.

| Prueba | Escenario → se espera |
|---|---|
| A1.1 las etapas | Las ocho, en orden, cada una con lo que lee y escribe |
| A1.4 un dueño por archivo | Ningún archivo en dos etapas; las personas, solo encargo, Google y marcas |
| A1.2 de punta a punta | Sin tocar nada por medio: el agente descarta el otro edificio; el archivo 3D entregado se parece a la verdad en al menos un 90 %; puerta en verde; entrega con archivo 3D y lámina; huellas de cada etapa; todo archivo nuevo tiene su etapa |
| A1.3 cambiar una entrada | El lector mueve una marca → buscar y clasificar siguen al día; de leer a entregar se rehacen |
| A1.3 tocado a mano | Se cambia el tres_vistas.json a mano → no se entrega, y dice «a mano» |
| A1.6 lo que falta | Sin marcas → se para en «leer», dice qué imágenes marcar y no pide fotos |
| A1.7 los edificios reales | Salut, Crematorio e Instituto, de construir a comprobar, por el camino |

**Hoy:** fallan las 9. No existe ningún camino: cada paso se hace a mano.

**Relación con los demás specs:**
- E1 (la puerta) y E7 (el examen) son dos etapas de este camino.
- E8 es la mitad de abajo de este camino (de las marcas al volumen).
- A2 (el agente) y A3 (el algoritmo) son las etapas de arriba.
