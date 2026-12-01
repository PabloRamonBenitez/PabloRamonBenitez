# Para Fable: punto de entrada único

Este archivo es el encargo vigente. La sesión «Producto» lo actualiza cuando cambia el plan: no hace falta que Pablo repita ningún mensaje. Repositorio PabloRamonBenitez/PabloRamonBenitez, rama `ccr-3578fcb9-cjje54`. Antes de empezar: `git pull`.

## El producto
El usuario escribe el nombre de un edificio histórico (con pocas fotos antiguas) y obtiene un modelo 3D en STL que ve junto a las fotos y los planos de los que salió, que mide, y que corrige señalando la foto que lo contradice. El agente que busca fotos es una pieza más; no es el producto. Referencia de lo que tiene que hacer solo: el Hotel Salut, hecho a mano en `maqueta_salut/` (solo lectura, no se toca).

## Lee, en este orden
1. `producto/DEFINICION_PRODUCTO.md`: producto, cinco piezas, estado real de cada una, ruta y dónde está el modelo entrenado.
2. `producto/MVP_IA.md`: la idea original de Pablo.
3. `producto/INFORME.md`: todos los resultados, también los negativos.
4. `producto/modelos/TARJETA_MODELO.md`: el algoritmo entrenado (SegFormer-B0 de fachadas; también en https://huggingface.co/PabloRamon/segformer-b0-fachadas-cmp).
5. `producto/curador/ENCARGO_FABLE.md`: detalle del buscador y de la identidad de las fotos.
6. `producto/buscador/ESPECIFICACION_AGENTE.md` y `producto/buscador/INVESTIGACION_CONVERSACION.md`: la investigación de Pablo sobre el buscador (el código de «building_curator» que describe no está en el repositorio).

## Tarea 1 (la primera, antes de escribir código): reestructurar y ordenar
La sesión «Producto» ha ido construyendo por partes y el proyecto está disperso: hay cuatro carpetas de buscador y análisis, tres modelos entrenados de los que solo uno vale, un buscador nuevo sin medir y un representador casi inexistente. Pablo quiere que entiendas todo lo que hay y propongas cómo llegar a buen puerto.

Entrega, en `producto/ROADMAP.md`:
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
