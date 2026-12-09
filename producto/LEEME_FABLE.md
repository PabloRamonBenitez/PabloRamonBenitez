# Para Fable: punto de entrada único

Este archivo es el encargo vigente. La sesión «Producto» lo actualiza cuando cambia el plan: no hace falta que Pablo repita ningún mensaje. Repositorio PabloRamonBenitez/PabloRamonBenitez, rama `ccr-3578fcb9-cjje54`. Antes de empezar: `git pull`.

## El producto
El usuario escribe el nombre de un edificio histórico (con pocas fotos antiguas) y obtiene un modelo 3D en STL que ve junto a las fotos y los planos de los que salió, que mide, y que corrige señalando la foto que lo contradice. El agente que busca fotos es una pieza más; no es el producto. Referencia de lo que tiene que hacer solo: el Hotel Salut, hecho a mano en `maqueta_salut/` (solo lectura, no se toca).

## Qué necesitas saber de dónde sale todo
El repositorio tiene tres zonas muy distintas. Antes de proponer nada, entiende cuál es cuál:

| Zona | Qué es | Cómo tratarla |
|---|---|---|
| `maqueta_salut/` (554 archivos) | **La implementación de referencia hecha a mano**: el Hotel Salut (Kyiv, 1984), maqueta 1:339 y 1:300 a partir de fotos antiguas, con unas 40 medidas, unas 80 fotos, decenas de scripts de calibración (`calibrar.py`, `cal_*.py`, `ajuste*.py`…), modelo paramétrico (`edificio.py`), la regla de las dos referencias (`revision_20.py`) y los STL. Es lo que el producto tiene que hacer solo. | **Solo lectura. No se modifica.** Léelo para entender el método. |
| `producto/` (150 archivos) | Lo construido para automatizarlo: segmentación de fachadas entrenada, medidas, volumen, triaje, sintético, buscador viejo, curador nuevo, dosieres, visor. | Es lo que se reestructura. |
| `README.md` raíz | Es el perfil de GitHub de Pablo (sin relación con el proyecto). | Ignorar. |

## Lee, en este orden

**A. Producto y plan**
1. `producto/docs/historico/DEFINICION_PRODUCTO.md`: producto, cinco piezas, estado real de cada una, dónde está el modelo entrenado.
2. `producto/docs/historico/MVP_IA.md`: la idea original de Pablo y el plan de IA.
3. `producto/docs/historico/INFORME.md`: todos los resultados de medición, también los negativos y lo que se descartó.
4. `producto/TABLA_AUTO_VS_MANUAL.md`: qué hace hoy el sistema solo y qué hace una persona.

**B. La referencia hecha a mano (Hotel Salut), en `maqueta_salut/`**
5. `HANDOVER_HOTEL_SALUT.md`: traspaso del proyecto, con las reglas de Pablo («nada inventado sin datos», «cada cambio se compara con todas las fotos»).
6. `ORDENES.md`, `CRITERIOS.md`, `ESTADO_GENERAL.md` (qué está comprobado y con qué foto), `METODO_COMPROBACION.md`, `METODO_VERIFICACION.md`, `REVISION_20.md` y `revision_20.py` (regla de las dos referencias), `COMPARACION_MEDIDAS.md`.
7. Para el STL final: `DESMONTABLE_1-300.md`, `MOLDE.md` y los `*.stl`.

**C. Lo entrenado y lo medido (`producto/`)**
8. `modelos/TARJETA_MODELO.md` y `modelos/segformer_b1_fachadas/`: el algoritmo entrenado (SegFormer-B1 de fachadas, mIoU 0,539). El anterior (B0) está en https://huggingface.co/PabloRamon/segformer-b0-fachadas-cmp. Uso: `python3 producto/medir_fachada.py foto.jpg --planta-m 3.1 --json salida.json`.
9. `medir_fachada.py`, `integracion_revision20.py` y `entrenamiento/`: de la foto a las medidas, y cómo se entrenó y se evaluó. `ckpt_b1/`, `ckpt_v2/` y `ckpt_syn/` son modelos entrenados que NO sustituyen al B0.
10. `volumen/` (huella y altura → STL automático, IoU 0,22-0,26 frente al modelo verificado; contiene `modelo_salut.py`, que genera la malla verificada del Salut que sirve de verdad para comparar) y `herramientas/visor_stl.html` (visor básico).
11. `experimentos/`: lo probado y descartado o superado, conservado con sus resultados. `buscador_anterior/` (buscador por parecido), `triaje/`, `sintetico/` (resultado negativo), `asistente/` (interfaz de dos clics, rechazada por Pablo) y `bandas.py` (contador por bandas, rechazado). No se mantiene.

**D. El buscador de fotos y documentación**
12. `docs/historico/ESPECIFICACION_AGENTE.md`: la investigación de Pablo, completa, más la versión 2 con el estado real de cada fase en el §0.
13. `docs/historico/INVESTIGACION_CONVERSACION.md`: conversación de Pablo con otro asistente sobre «building_curator». **El código de building_curator no está en el repositorio.**
14. `curador/`: el buscador (identificación, fuentes, filtrado, verificación de identidad, selección por cobertura, exportación; incluye `fuentes.py` y `documentos.py`, que saca medidas de Wikipedia y de licitaciones). Se ejecuta desde `producto/` con `python -m curador "Nombre" "Ciudad" --salida DIR`. Pruebas en `curador/tests/`; `docs/historico/ENCARGO_FABLE.md` es su detalle y `curador/datos/` las 658 candidatas del crematorio, sin imágenes.
15. `experimentos/buscador_anterior/`: `RESULTADOS.md`, `resultados/` y `analisis/` (etiquetas a ojo `lab.json` y scripts de medición del método anterior; sirven de banco de pruebas).
16. `dosier/`: dosieres con medidas y su fuente (crematorio de Kyiv, Hotel Salut).

## Qué NO está en el repositorio y dónde encontrarlo
- **Las fotos** (del Salut, del crematorio, de las pruebas a ciegas): son de terceros y el repositorio es público.
  - Fotos del Salut: artefacto privado de Pablo, https://claude.ai/artifact/YVsvHEafpYTWgTcu8WPyxF. Se leen con la herramienta `Artifact`, acción `read`, con esa `url` (instrucciones en `producto/fotos_salut/LEEME.md`). Si tu sesión no tiene acceso, díselo a Pablo.
  - Fotos del crematorio: se descargan de las URLs de `curador/datos/crematorio_estado.json`.
  - Catálogos y láminas de las pruebas a ciegas: Drive de Pablo, carpeta privada «buscador_laminas». Si tu sesión no tiene el conector de Drive, díselo a Pablo.
- **El código de «building_curator»**: no existe aquí. Solo su descripción.
- **El historial de conversaciones** de las sesiones anteriores: no lo tienes. Lo importante está en los documentos de arriba; si algo no está escrito, pregúntale a Pablo en lugar de suponerlo.
- **Una GPU:** no hay. VGGT y MASt3R no se pueden ejecutar en este entorno.

## Tarea 1 (la primera, antes de escribir código): entender todo, y proponer arquitectura y roadmap
La sesión «Producto» ha ido construyendo por partes y el proyecto está disperso: hay cuatro carpetas de buscador y análisis, tres modelos entrenados de los que solo uno vale, un buscador nuevo sin medir y un representador casi inexistente. Pablo quiere que entiendas todo lo que hay y propongas cómo llegar a buen puerto.

Entrega, en `producto/ROADMAP.md`:
0. **Arquitectura del sistema** que propones (piezas, qué entra y qué sale de cada una, dónde se verifica, cómo se corrige), partiendo de la de `DEFINICION_PRODUCTO.md` y diciendo si la cambiarías. Incluye cómo se conecta con lo que ya existe en `maqueta_salut/` y en `producto/`.
1. **Inventario honesto** de lo que existe y de si funciona, comprobándolo tú (ejecutar, no fiarte de lo escrito). Marca qué es producto, qué es experimento descartado y qué sobra.
2. **Estructura propuesta del repositorio** (qué se mueve, qué se borra, qué se une), sin hacerlo todavía.
3. **Roadmap ordenado** hasta un producto que haga: nombre → STL medible. Con orden de prioridad, qué bloquea a qué y qué se puede hacer en paralelo. Distingue lo que se puede hacer sin GPU de lo que no.
4. **Qué pieza bloquea más el producto.** La sospecha de Pablo y mía es el representador (de fotos y planos a STL): hoy lo automático es un bloque extruido que cuadra un 22-26 % con el modelo verificado del Salut y no sabe hacer una torre. Compruébalo o refútalo.
5. **Qué tareas concretas darías y a quién** (a ti, a la sesión Producto, a Pablo). Cada una con criterio de «terminado» medible.

No muevas ni borres nada hasta que Pablo apruebe el plan.

## Tarea 2 (después de que Pablo apruebe el roadmap)
La que el roadmap ponga primero. Candidata, si el roadmap lo confirma: una pasada de punta a punta con el Crematorio de Kyiv (nombre → fotos, planos y medidas con fuente → STL → visor donde se pueda medir), tosca pero real, diciendo qué paso no se sostiene.

## Reglas
- Cero fotos de otros edificios entre las fuentes: ante la duda, una foto no se usa.
- Cada medida del modelo necesita dos referencias independientes; con una sola se marca como no confirmada.
- Cifras reales, sin redondear a tu favor. Mide en edificios que no usaste para ajustar. Si algo no funciona, dilo.
- Ninguna foto de terceros en el repositorio (es público). Ninguna clave en archivos, commits ni registros.
- Sin GPU: VGGT y MASt3R no se pueden ejecutar. Si necesitas un sitio web que el proxy no permite, díselo a Pablo; no lo esquives.
- Commits pequeños; `git pull --rebase` antes de subir, porque otra sesión sube a la misma rama. Sin PR salvo que Pablo lo pida. No desactives pruebas para que pasen.
- Responde a Pablo en español, directo.
