# A2 · El agente busca y clasifica para el método

**Para qué.** «Yo le tengo que decir un edificio y el agente tiene que encontrar la mejor información» (Pablo, 01/12). También: «entre 30 y 50 fotos que sean muy buenas, que tengan distintos ángulos, que vengan de distintas fuentes», «cómo que salen otros edificios. Tú imagínate el caos que metes», «el buscador busca esas vistas» (planta, alzado frontal, alzado lateral) y «sin búsquedas de pago».

**Lo que hay hoy.** El agente existe (`curador/`, 16 archivos):

- Sitúa el edificio con Nominatim y Wikidata.
- Busca en Commons, PastVu, Flickr, Wikipedia, OpenAerialMap y Europeana; con clave de pago, también en Google Imágenes y en búsqueda inversa.
- Filtra: quita las borrosas y las repetidas, y decide con un modelo que no está entrenado para esto (CLIP) si la foto parece el edificio.
- Verifica comparando puntos con la foto oficial.
- Elige hasta 50 fotos repartidas por sectores.

Pero no forma parte del producto:

- **Lo que produce no lo lee nadie.** Su manifest.json se queda fuera del repositorio, en inglés. Las fuentes de cada edificio se escriben a mano (`expediente/fuentes_<caso>.py`).
- **No decide lo que el método necesita.** Lo que no decide (desde qué lado está la foto, qué piezas se ven, qué vista sirve, si es la misma imagen que otra) lo rellena Claude a mano.
- **Se ha ejecutado una sola vez, con el Crematorio (01/12).** Salieron 658 candidatas, el 80 % de búsqueda de pago, y la ejecución no llegó a escribir su resultado.
- **Su calidad, medida contra la lectura de Claude de 91 fotos del Crematorio:**
  - acertó el 87 % de las que dio por buenas: 6 de 47 eran de otro sitio;
  - encontró el 71 % de las del edificio;
  - acertó la vista en el 45 %;
  - solo el 7 % de las candidatas trae la posición de la cámara.
- **Fallos dentro:**
  - la verificación compara con las 12 primeras;
  - los parecidos que calcula se tiran;
  - la caché lleva la clave de pago, así que no se puede repetir sin ella;
  - Lens ya no devuelve nada.
- **Lo que el método pide no le llega.** Un ejemplo: una foto del lado norte de una pieza. Además, lo que encuentra no queda ligado a la petición.

## Qué tiene que pasar

1. **Es las etapas «buscar» y «clasificar» del camino (A1).** Lee `encargo.json` (y `peticiones.json`, lo que pide el método) y escribe:
   - `busqueda.json`, con las consultas hechas, por idioma y tipo, y las búsquedas de pago usadas: 0 por defecto;
   - `busqueda_guardada.json`, con las respuestas tal cual, para repetir sin red;
   - `lugar.json`: Wikidata, centro, nombres e idiomas, y la huella de OpenStreetMap marcada como no validada;
   - `fuentes.json`.

   El buscador anterior se archiva.
2. **`fuentes.json` (formato 2, en español).** De cada imagen dice:
   - archivo, con su huella;
   - url, fuente, autor, licencia y año;
   - si es el edificio (si / no / entorno / dudoso) y con qué prueba;
   - tipo (foto / satélite / plano / alzado / dibujo) y vista (calle / oblicua / aérea / cenital);
   - el rumbo de la cámara, o nada si no se sabe: nunca adivinado;
   - para qué vista sirve (planta / frontal / lateral);
   - si es la misma imagen que otra;
   - si un dibujo está acotado;
   - quién la clasificó (agente y versión).
3. **Sin red y sin pago, repetible.** Con la misma búsqueda guardada da lo mismo, y no gasta en búsquedas de pago salvo que se pida expresamente.
4. **Lo que falta vuelve al agente.** Las peticiones del método (pieza, lado, qué debe verse) se convierten en consultas ligadas a cada petición.
5. **Su calidad se mide con fotos reales y se guarda.** `evaluaciones/agente.json` guarda la última medida, hecha con el código de hoy (misma huella de `curador/`). Si el agente cambia, hay que volver a medir. Las fotos son de terceros y viven fuera del repositorio. El mínimo:
   - precisión de «si» ≥ 0,97 (ninguna o casi ninguna foto ajena dada por buena);
   - recuperación ≥ 0,60;
   - vista ≥ 0,85.

   El lado de la foto (con posición de cámara, ≥ 0,90) se pedía aquí y **lo retiró Pablo el 07/12** («no entiendo para qué hay que sacar la orientación»; decisión D20 de la memoria). El volumen no lo necesita: el lector dice qué muestra cada foto al marcarla.

## Cómo se comprueba (`specs/pruebas/test_A2_agente.py`)

Con el caso inventado de A1: tres fotos (F1 y F2 con la posición de la cámara, F3 sin ella), el satélite y una torre de otra ciudad.

| Prueba | Escenario → se espera |
|---|---|
| A2.1 lo que entrega | fuentes.json formato 2 con todos los campos, y el esquema lo da por bueno |
| A2.2 el otro edificio | La torre de otra ciudad → «no», con su prueba; las demás → «si» |
| A2.3 rumbo | F1 270° y F2 315° (±10°); F3 sin rumbo (no se inventa); satélite «cenital», útil para la planta |
| A2.4 sin pago y repetible | Dos pasadas con la misma búsqueda → el mismo fuentes.json; 0 búsquedas de pago |
| A2.5 peticiones | El método pide el lado norte del cuerpo bajo → una consulta ligada a esa petición |
| A2.6 calidad con fotos reales | evaluaciones/agente.json al día y por encima de los mínimos |

**Hoy:** fallan las 6.
