# E6 · Procedencia y supuestos con datos, no con texto

**Para qué.** Hoy muchas reglas se deciden leyendo textos libres, y cada edificio usa su propio formato:

- **Fotos independientes.** Si una foto es independiente de otra se decide buscando nombres en notas (`proceso/comprobaciones.py:224–229`). Así cuentan como independientes dos que no lo son:
  - F14, que toma su cero del volumen que sale de F70;
  - el lateral del Crematorio, anclado a una medida «que da el alzado frontal».
- **Supuestos.** Se buscan por el nombre de la clave. No se ven:
  - «alto_supuesto» de las gradas del Crematorio (335 m³);
  - los huecos;
  - los dos supuestos que mueven la cámara del Salut (el centro de la imagen y el plano de las fachadas).
- **Formatos.** El Salut marca las piezas con «parte» y los otros con «tablero». El Salut no tiene google_earth.json.
- **Dos programas escriben el mismo archivo.** Al regenerar el del Instituto se pierden 402 trazos de detalle.

## Qué tiene que pasar

1. **Un esquema con versión** (`proceso/esquema.py`, formato 2), que la puerta valida:
   - las piezas dicen su parte con «parte»;
   - cada vista dice de dónde sale su escala: «google:<id>», «plano:<id>» o «vista:<nombre>»;
   - las medidas de Google están en google_earth.json con un identificador, y se citan por él.
2. **Procedencia con estructura.** La escala {"de": …}, el cero {"de": …} y la cámara {"situada_con": […]}.
3. **Independencia por procedencia.** Una foto es independiente de otra solo si se cumplen las dos cosas:
   - ni su escala, ni su cero, ni su cámara dependen de la otra, siguiendo la cadena de procedencias;
   - está hecha desde otro sitio.
4. **Los supuestos se declaran.** Cada uno tiene nombre, valor, rango y por qué: "supuestos": {"fondo_alas": {"valor": 10, "rango": [8, 14], "por_que": "…"}}. Donde se usa, va {"supuesto": "fondo_alas"} en vez del número.
   - `supuestos_que_pesan` reconstruye el volumen en los dos extremos de cada rango y dice cuánto cambia. Si cambia más del 10 % del total, falla.
   - Una clave con «supuest» en el nombre que no esté declarada así falla: «supuesto sin declarar».
5. **Regenerar da lo mismo.** `python casos/<edificio>/trazar_tres_vistas.py --salida RUTA` escribe solo ahí, y sale igual que el tres_vistas.json guardado. Los detalles van en su propio archivo.

## Cómo se comprueba (`specs/pruebas/test_E6_procedencia.py`)

| Prueba | Escenario → se espera |
|---|---|
| E6.1 los tres edificios | El tres_vistas.json de Salut, Crematorio e Instituto pasa el esquema sin errores |
| E6.1 un documento bien hecho | Pasa el esquema |
| E6.1 lo que falta | Sin «parte», escala sin «de», una medida de Google que no existe, sin «formato» → un error que lo nombra |
| E6.3 cero prestado | La foto B, con su propia escala, toma el cero de la foto A → no comprueba a A, y A falla por estar sola |
| E6.4 supuesto con rango | Fondo de la caja supuesto (10 m, entre 8 y 14) → falla nombrándolo, con un cambio de volumen del 60 % |
| E6.4 sin declarar | «alto_supuesto»: 2,0 → falla «supuesto sin declarar» |
| E6.5 regenerar | El guion de cada edificio, en una copia aparte, con «--salida» → escribe solo ahí, y lo mismo que lo guardado |

**Hoy:** fallan las 14.
