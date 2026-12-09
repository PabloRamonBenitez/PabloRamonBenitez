# producto/: mapa de carpetas

> **Desfasado desde el 07/12/2026: no fiarse.** Cómo es el producto hoy, carpeta por carpeta, está en `docs/ARQUITECTURA.md`, que se carga solo en cada sesión.

Producto: escribes el nombre de un edificio y obtienes un STL que se ve, se mide y se corrige. Plan y estado: `ROADMAP.md`. Definición y arquitectura: `docs/historico/DEFINICION_PRODUCTO.md`. Punto de entrada para otra sesión: `LEEME_FABLE.md`.

| Carpeta o archivo | Qué es | Se mantiene |
|---|---|---|
| `ROADMAP.md`, `LEEME_FABLE.md`, `LEEME.md` | Plan, encargo vigente y este mapa | Sí |
| `expediente/` | **El expediente del edificio** (formato en `expediente/FORMATO.md`) y el comprobador de dos referencias, que sirve para cualquier edificio | Sí |
| `casos/` | Expedientes de edificios concretos, sin fotos. `casos/salut/` se genera desde `maqueta_salut/` | Sí |
| `docs/` | Definición del producto, informe de medición, idea original (`MVP_IA`), especificación del buscador, conversación sobre «building_curator», encargo detallado | Sí |
| `pantalla/` | **La pantalla**: zonas, fotos con su estado, modelo 3D, marcas y medidas (`pantalla/LEEME.md`) | Sí |
| `curador/` | **El buscador**: encuentra fotos, planos y medidas de un edificio. Incluye `fuentes.py`, `documentos.py`, `tests/` y `datos/` (candidatas del crematorio, sin imágenes) | Sí |
| `medir_fachada.py`, `modelos/`, `entrenamiento/` | **El medidor entrenado** (SegFormer-B0 de fachadas) y cómo se entrenó | Sí. El modelo vigente lo dice `modelos/registro.json`, y se usa por `proceso/algoritmo.py`. Las copias de `entrenamiento/ckpt*/` se quitaron el 07/12 (quedan en el historial de git) |
| `integracion_revision20.py`, `lecturas_auto.json`, `TABLA_AUTO_VS_MANUAL.md` | Puente con la revisión de dos referencias del Salut | Se sustituye en el paso 1 del roadmap |
| `volumen/` | Huella y altura → STL automático, y la malla verificada del Salut (`modelo_salut.py`) para comparar | Sí |
| `herramientas/` | Visor de STL, render y reglas de lectura de fotos | Sí |
| `dosier/` | Dosieres con medidas y su fuente | Sí |
| `fotos_salut/` | Dónde están las fotos del Salut (no están en el repositorio) | Sí |
| `experimentos/` | Lo probado y descartado o superado, con sus resultados: `buscador_anterior/`, `triaje/`, `sintetico/`, `asistente/`, `bandas.py` | No |

El Hotel Salut hecho a mano está en `../maqueta_salut/` (solo lectura).

## Cómo se ejecuta cada cosa (desde `producto/`)

```
python -m curador "Nombre" "Ciudad" --salida /ruta/fuera/del/repo --epoca 1975-2026
python -m pytest -q curador/tests expediente/tests
python -m expediente.exportar_salut          # rehace casos/salut/ desde maqueta_salut/ (sin escribir en ella)
python -m expediente.verificador casos/salut  # revisión de dos referencias → examen/salut/revision.md
python -m expediente.regresiones_salut        # reintroduce 12 errores históricos y comprueba cuáles detecta → examen/salut/regresiones.md
python -m expediente.importar_matriz_salut    # matriz zonas × fotos del Salut al expediente (necesita el historial de git)
python -m expediente.matriz casos/salut       # matriz con el estado de hoy → examen/salut/matriz.md
python -m pantalla.empaquetar casos/salut DIR_FOTOS DIR_FUERA_DEL_REPO volumen/modelo_salut.npz   # datos de la pantalla (ver pantalla/LEEME.md)
python medir_fachada.py foto.jpg --planta-m 3.1 --json salida.json
python volumen/volumen.py
python volumen/comparar_planta.py volumen/osm_salut_xy.json
python -m curador.documentos "Nombre del edificio" /ruta/fuera/del/repo
```

La malla verificada del Salut (`volumen/modelo_salut.npz`) no está en git: se genera con `python volumen/modelo_salut.py`.
