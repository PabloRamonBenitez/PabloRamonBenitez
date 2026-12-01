# Producto: de un edificio a un STL que se ve, se mide y se corrige

Reescrito el 01/12/2026 por la sesión «Producto» tras una corrección de Pablo: **el producto no es el agente de búsqueda. El producto es la maqueta 3D (STL) del edificio, que el usuario puede ver, medir y reconstruir.** El agente que busca fotos es solo una pieza que alimenta el resto. La versión anterior de este documento estaba escrita desde el agente y era un error de enfoque.

Las cifras salen de `docs/INFORME.md`, `experimentos/buscador_anterior/RESULTADOS.md` y de las ejecuciones guardadas. Lo que no está medido se dice así.

## 1. El producto (palabras de Pablo, 27/11, recogidas en `MVP_IA.md`)

> Decir el nombre de un edificio y que un agente busque fotos y planos, otro lo represente, otro algoritmo haga todas las comprobaciones, otro orqueste; que el usuario **vea el STL**, **compare en la interfaz**, **sugiera cambios señalando fotos fácilmente** y pueda **medir**.

**Qué hace el usuario:**
1. Escribe el nombre de un edificio (casi siempre histórico, con pocas fotos antiguas).
2. Obtiene un **modelo 3D en STL** del edificio.
3. Lo ve junto a las fotos y los planos de los que salió, y compara.
4. **Mide** sobre el modelo (distancias, alturas, plantas).
5. Si algo no cuadra, **señala la foto** que lo contradice y el modelo se corrige.
6. Exporta el STL (por ejemplo para una maqueta impresa).

**Referencia de lo que tiene que hacer solo:** el Hotel Salut (`maqueta_salut/`). Se hizo a mano, con 40 medidas, unas 80 fotos y semanas de trabajo, y dio un STL a 1:300 verificado. El producto es eso mismo, hecho automáticamente.

**Calidad que manda:** cada medida del modelo se confirma con **dos referencias independientes** (regla M9). Una foto de otro edificio entre las fuentes estropea el modelo, así que el agente de búsqueda tiene una tolerancia cero a las fotos ajenas.

**Lo que NO es el producto:** una herramienta donde el usuario sube fotos y rellena datos. Probamos una de «dos clics» y Pablo la rechazó.

## 2. Arquitectura: cinco piezas

```
 nombre del edificio
        │
        ▼
 ┌───────────────┐   fotos (30-50), planos, medidas con fuente, custodios
 │ 1. BUSCADOR   │─────────────────────────────────────────────┐
 └───────────────┘                                              ▼
                                                     ┌─────────────────┐
                                                     │ 2. REPRESENTADOR│  fotos + planos + medidas → modelo 3D (STL)
                                                     └────────┬────────┘
                                                              ▼
                                                     ┌─────────────────┐
                                                     │ 3. VERIFICADOR  │  mide en las fotos y comprueba cada cota
                                                     └────────┬────────┘  con dos referencias independientes
                                                              ▼
                                                     ┌─────────────────┐
                                                     │ 4. INTERFAZ     │  ver el STL, compararlo con las fotos,
                                                     └────────┬────────┘  medir, señalar una foto y pedir un cambio
                                                              ▼
 5. ORQUESTADOR: encadena las cuatro piezas y decide qué repetir  ──→  vuelve al buscador si faltan ángulos o al representador si una cota falla
```

Entorno de trabajo: 4 núcleos, sin tarjeta gráfica, con un proxy que solo deja pasar una lista de sitios.

## 3. Estado real de cada pieza

### 1. Buscador (`producto/curador/`, `producto/curador/documentos.py`)
- **Hecho:** identificar el edificio, recoger candidatas de Commons, PastVu, Flickr, artículos, búsqueda web, documentación técnica (Wikipedia en varios idiomas y licitaciones de Prozorro), selección por cobertura de ángulos, contactos de custodios. 7 pruebas pasan.
- **Sin medir:** que las fotos sean del edificio. La verificación geométrica es nueva y no sé aún cuántas fotos buenas pierde ni si deja pasar alguna ajena. El método anterior dejaba pasar ajenas en las 40 primeras fotos: ≈ 11 en Torres Blancas, 6 en Narkomfin, 7 en Hotel Panorama, 14 en Copan.
- **Por diseño no hace:** descargar de Instagram, Facebook, Google Images ni vídeos. Deja enlaces y una bandeja (`manual_inbox/`) para fotos que consiga Pablo.

### 2. Representador (de fotos y planos a STL): **la pieza más débil**
- **Hecho:** el modelo paramétrico del Salut, construido a mano (`maqueta_salut/edificio.py` y los STL). Y un volumen automático «huella × altura» (`volumen/`).
- **Medido:** ese volumen automático da un IoU 3D de 0,22 a 0,26 frente al modelo verificado. Incluso con la huella perfecta no pasa de 0,36, porque falta la torre, que es la mitad del volumen y no sale en ningún mapa. En el Salut la huella de OpenStreetMap mide 72 m y el ala real, 97 m.
- **No hay:** nada que convierta fotos y planos en un modelo con torres, cúpulas, cuerpos singulares ni fachadas. Las poses 3D desde fotos (VGGT/MASt3R) no se pueden ejecutar sin tarjeta gráfica.

### 3. Verificador (mide en las fotos y comprueba con dos referencias)
- **Hecho:** la regla de las dos referencias aplicada al Salut (`maqueta_salut/revision_20.py`, `integracion_revision20.py`), con las lecturas en las fotos escritas a mano. El modelo de segmentación de fachadas está entrenado (SegFormer-B0, mIoU 0,462 en CMP) y mide tamaño y paso de las ventanas.
- **No funciona:** contar plantas. Acertaba 6 de 6 en las fotos de desarrollo y un 27 % en fotos nuevas. El método por bandas se rechazó. B1, el reentrenamiento v2 y los datos sintéticos no mejoraron las medidas.
- **Pendiente:** que las lecturas salgan solas foto a foto y alimenten la regla sin intervención humana.

**El algoritmo entrenado (SegFormer-B0 sobre CMP Facade):**
- **Pesos:** `producto/modelos/segformer_b0_cmp/` (15 MB, ya en el repositorio) y publicados en <https://huggingface.co/PabloRamon/segformer-b0-fachadas-cmp> (público, comprobado hoy). Es idéntico a `entrenamiento/ckpt/mejor/`. Tarjeta: `modelos/TARJETA_MODELO.md`.
- **Uso:** `python3 producto/medir_fachada.py foto.jpg [--planta-m 3.1] [--json salida.json] [--mascara m.png]`. De una foto de fachada saca máscaras de ventana, balcón, puerta, comisa, etc. y medidas de proporción (plantas, paso, ritmo de huecos); con una referencia conocida salen metros.
- **Cómo se entrenó y cómo se mide:** `producto/entrenamiento/` (`entrenar.py`, `evaluar*.py`, curvas y registros). Reparto de datos fijo: 506 entrenamiento, 40 validación, 60 prueba.
- **Otros modelos entrenados, que NO sustituyen al anterior:** B1 (`entrenamiento/ckpt_b1/`), v2 (`ckpt_v2/`) y el sintético (`ckpt_syn/`). Segmentan algo mejor CMP pero miden peor el Salut.
- **Límites:** entrada a 384 px; entrenado con fotos rectificadas de fachadas europeas; las bandas continuas de ventanas se funden y contar plantas no generaliza.

### 4. Interfaz
- **Existe:** un visor de STL básico (`producto/herramientas/visor_stl.html`, 13 KB; menciona «Medir» pero no he comprobado qué mide ni cómo).
- **No hay:** comparar el modelo con las fotos, señalar una foto para pedir un cambio, ni medir con la escala validada. La interfaz de «dos clics» se descartó.

### 5. Orquestador
- **Hecho solo para el buscador:** `curador/pipeline.py` encadena las fases de búsqueda con puntos de control.
- **No hay:** el bucle completo que conecte buscador, representador, verificador e interfaz.

### Crematorio de Kyiv: el caso de prueba
- Buscador: con el método anterior se seleccionaron 47 fotos y cubrían 10 de 16 sectores, sin identidad comprobada. La repetición con la verificación geométrica está en marcha y todavía no tiene resultado.
- Representador y verificador: no se ha intentado el modelo.
- Datos: dosier con medidas en `dosier/crematorio_kyiv.md` y `crematorio_kyiv_AUTO.md`.

## 4. Ruta hasta el producto

El camino crítico es el **representador y la interfaz**, no el buscador. El buscador solo tiene que ser lo bastante bueno (cero fotos ajenas, ángulos variados) para alimentar el modelo.

| Paso | Qué | Estado |
|---|---|---|
| 1 | Una pasada de punta a punta en un edificio: nombre → fotos y planos → STL → medir. Aunque sea tosca, con cada paso honesto sobre lo que no sabe | **No hecho.** Es lo que falta para tener producto |
| 2 | Representador: más allá del bloque extruido (torres, cuerpos singulares, fachadas a partir de lo medido) | Abierto |
| 3 | Interfaz: ver el STL junto a las fotos, medir, señalar una foto | Abierto |
| 4 | Verificador automático: lecturas que salen solas, y contar plantas con un método que generalice | Parcial |
| 5 | Buscador: fotos verificadas, más ángulos | En curso |
| 6 | Poses 3D con tarjeta gráfica externa | Fuera de este entorno |

## 5. Dónde puede ayudar Fable

Fable puede leer y ejecutar todo el repositorio.

1. **Pasada de punta a punta (paso 1).** Es lo más valioso: obliga a conectar las piezas y a descubrir cuál bloquea de verdad. Con el crematorio de Kyiv: huella y alturas con fuente, STL, y un visor donde se mida.
2. **Representador.** Diseñar cómo pasar de «huella + alturas + piezas medidas en fotos» a un STL con cuerpos singulares, y cómo se corrige cuando una cota falla.
3. **Interfaz.** Ver el STL junto a las fotos, medir y señalar una foto, partiendo de `herramientas/visor_stl.html`.
4. **Identidad de las fotos.** Mejorar `curador/verificacion.py` (más fotos verdaderas aceptadas sin dejar pasar ninguna ajena, solo con CPU). El encargo detallado está en `curador/ENCARGO_FABLE.md`.
5. **Contar plantas** con un método que generalice y esté medido en fotos nuevas.

## 6. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Idea original del producto y plan de IA | `producto/docs/MVP_IA.md` |
| Informe con todos los resultados, también los negativos | `producto/docs/INFORME.md` |
| Implementación de referencia hecha a mano (Hotel Salut) | `maqueta_salut/` (solo lectura) |
| Segmentación y medidas | `producto/medir_fachada.py`, `producto/entrenamiento/`, `producto/modelos/` |
| Volumen automático y huella | `producto/volumen/` |
| Visor de STL | `producto/herramientas/visor_stl.html` |
| Buscador | `producto/curador/`, `producto/curador/documentos.py` |
| Especificación del buscador (investigación de Pablo y versión 2) | `producto/docs/ESPECIFICACION_AGENTE.md` |
| Conversación sobre «building_curator» (el código no está aquí) | `producto/docs/INVESTIGACION_CONVERSACION.md` |
| Encargo detallado sobre la identidad de las fotos | `producto/docs/ENCARGO_FABLE.md` |
| Datos del crematorio, sin imágenes | `producto/curador/datos/`, `producto/dosier/` |
| Catálogos y láminas de las pruebas a ciegas | Drive de Pablo, carpeta privada «buscador_laminas» |
