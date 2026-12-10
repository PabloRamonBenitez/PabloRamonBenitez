# Formato del expediente del edificio (versión 1)

El expediente es la memoria del producto: todo lo que se sabe de un edificio, de dónde sale y en qué estado está. Ninguna pieza (buscador, medidor, representador, comprobador, pantalla) habla con otra directamente: todas leen y escriben aquí. Así, lo que se decide no se olvida aunque cambie la conversación o el modelo de IA.

Un expediente es una carpeta con archivos JSON de formato fijo. Va en el repositorio solo si no contiene fotos ni datos privados: las fotos se citan por su identificador y su fuente, nunca se copian.

## Archivos

| Archivo | Qué guarda | Quién escribe |
|---|---|---|
| `edificio.json` | Qué edificio, qué versión se representa, unidades | Usuario / buscador |
| `evidencias.json` | Cada foto, satélite, plano, maqueta o medida del usuario, con su tipo, fuente, fecha y lecturas en bruto | Buscador, usuario |
| `cotas.json` | Cada medida del modelo: valor, unidad, tolerancia, parte del edificio | Representador |
| `lecturas.json` | Cada referencia que apoya o contradice una cota: valor medido, de qué evidencias sale y con qué método | Medidor, usuario |
| `ordenes.json` | Las órdenes y decisiones del usuario, con fecha y cómo se comprueban | Usuario, orquestador |
| `magnitudes.json` | Valores sacados del modelo para comprobar decisiones (ángulos, triangulación, número de aletas…) | Exportador del modelo |
| `decisiones.json` | Decisiones cerradas del usuario con su comprobación automática, o «en duda» si otra posterior la contradice | Usuario, orquestador |
| `camaras.json` | Cámaras aproximadas de algunas fotos, para ver el modelo desde un punto parecido. **Orientativas, no verifican** (orden M5) | Importador |
| `zonas.json` | Las zonas del edificio, las fotos (columnas) y las juntas entre zonas. Cada zona dice qué medidas la afectan | Representador, usuario |
| `matriz.json` | Qué se ha contrastado de cada zona en cada foto, y con qué valores de medida | Comprobador, usuario |
| `revision.md` | La tabla de dos referencias | **Generado** por el comprobador; no se edita a mano |
| `matriz.md` | La matriz zonas × fotos con el estado de hoy | **Generado**; no se edita a mano |

Previstos para los pasos siguientes (no existen todavía): `dudas.json` (paso 3 pendiente) y `modelo` (paso 5).

**Observaciones** (las marcas del usuario sobre una foto): hoy viven en la base de datos de la pantalla publicada, colección `observaciones`, con `zona`, `foto`, `tipo` (`rect`, `linea`, `punto`, `medida`), `pts` (coordenadas de 0 a 1 sobre la foto), `texto`, `estado` (`abierta` o `resuelta`), `creada` y, si es una medida, `medida`. **Todavía no hay forma de traerlas al expediente**; se leen con la herramienta de datos del artefacto.

## Campos

Todos los archivos llevan `"formato": 1` y una lista con su nombre (`evidencias`, `cotas`, …). Los identificadores son únicos dentro del expediente.

**edificio.json**: `id`, `nombre`, `ciudad`, `version` (qué se representa, p. ej. «construido en 1984, no el proyecto de 18 plantas»), `unidad_longitud` (`m`).

**evidencias.json**, cada elemento:
- `id`: como se cita (`F09`, `Alamy`, `satélite F61`, `usuario 28/11`).
- `tipo`: `foto`, `satelite`, `mapa`, `plano`, `maqueta`, `usuario`.
- `fuente`, `fecha`: `null` si no se sabe. **No se inventan.**
- `en_bruto`: las lecturas originales (píxeles, escala de la propia foto), si las hay.

**cotas.json**, cada elemento:
- `id`, `n` (orden), `parte` (Torre, Base, Ala larga…), `nombre`.
- `valor` (lo que tiene el modelo), `unidad` (`m`, `n` para recuentos, `cociente` para proporciones), `tolerancia` (misma unidad).
- `nota`: texto libre.

**lecturas.json**, cada elemento:
- `id`, `cota` (id de la cota a la que se refiere).
- `valor`: lo que dice esta referencia, en la unidad de la cota.
- `evidencias`: lista de ids de evidencias de las que sale (una lectura puede combinar dos fotos).
- `etiqueta`: como se muestra al usuario (`F09 (escala: columna)`).
- `metodo`: cómo se obtuvo, si se sabe.
- `base`: de qué depende el valor. `literal` (un número leído y escrito tal cual), `escala_modelo` (lectura de foto pasada a metros con otra medida del modelo: si esa cambia, esta deja de valer) o `interna` (calculada solo con otras medidas del modelo: no es una referencia).

**ordenes.json**, cada elemento: `id` (M1, R4, E8…), `grupo`, `texto`, `fechas`, `control` (`A` automática, `F` foto, `M` revisión manual, combinables) y `herramienta` (el script que la comprueba, si lo hay).

**magnitudes.json**, cada elemento: `id`, `nombre`, `valor`, `unidad`, `origen`.

**decisiones.json**, cada elemento: `id`, `orden` (la de ORDENES.md), `texto`, `magnitud`, `op` (`==`, `<=`, `>=`, `<`, `>`), `valor`, `tolerancia`, `vigente`. Una decisión no vigente lleva `nota` con la decisión posterior que la contradice; no se comprueba hasta que el usuario decida.

**camaras.json**, cada elemento: `id`, `evidencia` (la foto), `az`, `el`, `dist`, `tx`, `ty`, `tz`, `fov` (horizontal, grados), `roll`, `error_px` (error del ajuste), `usable` (verdadero si es al menos orientativa), `origen`, `nota`.

**zonas.json**: `zonas` (`id`, `nombre`, `grupo`, `cotas`: ids de las medidas que la afectan), `columnas` (`id`, `evidencias`, `para_que`) y `juntas` (`id`, `zonas`: las dos zonas que se tocan, `limite`).

**matriz.json**: `fecha_base`, `cotas_base` (valor de cada medida en esa fecha), `conflictos` y `celdas`. Cada celda: `zona`, `columna`, `estado`, `nota` y `con` (el valor de cada medida de su zona **cuando se contrastó**).

## La matriz viva

Estados de celda: **OK** contrastada (medida o superposición) · **≈** coincide en forma, medida aproximada · **NO** conflicto abierto · **?** caducada o sin contrastar con el modelo actual · **–** la zona no se ve en esa foto.

Nadie pone «?» a mano. Una celda guarda con qué valores se contrastó (`con`). Si alguna de las medidas de su zona vale hoy otra cosa, su estado vivo es «?» hasta que se vuelva a contrastar (`matriz.contrastar`). Las celdas «–» nunca caducan. Una zona sin ninguna medida vinculada tampoco caduca sola; la lista de esas zonas sale en `matriz.md`.

## La regla del comprobador (dos referencias)

Para cada cota se miran sus lecturas:

1. Se cuentan las lecturas **independientes**: dos lecturas lo son si no comparten ninguna evidencia.
2. Menos de 2 independientes → **FALTA 2ª REF.**
3. Todas dentro de la tolerancia → **OK**.
4. Al menos 2 dentro y alguna fuera → **OK · X discordante** (se señala la que discrepa).
5. Menos de 2 dentro → **NO ENCAJA**.
6. Con una sola referencia independiente: si esa referencia contradice el modelo, **NO ENCAJA** (no «falta»).

**Decisiones cerradas:** cada una se comprueba contra su magnitud del modelo. La revisión las lista con su estado.

**Regresiones:** `python -m expediente.regresiones_salut` reintroduce en una copia del modelo 12 errores ya corregidos del Salut y comprueba cuáles detecta (`casos/salut/regresiones.md`).

**Las lecturas `interna` no cuentan** (decisión de Pablo, 01/12/2026): una referencia calculada con el propio modelo no confirma nada. En el Salut: 35 OK y 5 con una sola referencia (medidas 34, 35, 37, 38 y 40). Con la regla anterior, la de `revision_20.py`, salían 39 OK y 1; el comprobador sigue dando esa cifra al lado, para comparar.

Es la regla M9 de `maqueta_salut/ORDENES.md`, la misma que aplica `maqueta_salut/revision_20.py`, con un añadido: el punto 1. Antes, dos lecturas de la misma foto contaban como dos referencias.

## Límites de la versión 1

- 26 de las 92 lecturas del Salut son `escala_modelo`: su valor en metros se congeló al exportar. Si cambia la medida que les sirve de escala, el expediente **no lo detecta** todavía. La clasificación `base` la hice leyendo `revision_20.py` a mano.
- La independencia entre referencias se decide por el nombre de la evidencia: dos fuentes con nombres distintos (por ejemplo dos capturas de satélite) cuentan como independientes aunque vengan del mismo origen.
- Las lecturas guardan el **valor ya calculado** y la evidencia de la que sale. Las fórmulas que convierten píxeles en metros siguen en `maqueta_salut/revision_20.py`; los píxeles en bruto quedan copiados en `evidencias.json` para que se pueda rehacer el cálculo.
- Las órdenes se registran con su forma de control, pero sus comprobaciones automáticas siguen siendo los scripts de `maqueta_salut/` (`auditoria_planos.py`, `coherencia_vistas.py`…). Pasarlas al comprobador genérico es el paso 4 del roadmap.
- Los vínculos zona → medida del Salut los asigné yo (paso 2) a partir de las 40 medidas de la revisión; son un juicio, no un dato medido, y hay que revisarlos con Pablo. Una zona real depende de muchas más medidas que esas 40.
- Fuente y fecha de muchas evidencias del Salut están en `null`: no constan en el código y no se inventan.
