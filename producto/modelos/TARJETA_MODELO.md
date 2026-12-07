# Tarjeta del modelo: `segformer_b0_cmp`

- **Vigente:** sí. `modelos/registro.json` lo registra con su huella; se usa siempre a través de `proceso/algoritmo.py` (`leer_fachada`), y su calidad al día está en `evaluaciones/algoritmo.json`.
- **Publicado en:** <https://huggingface.co/PabloRamon/segformer-b0-fachadas-cmp>
- **Arquitectura:** SegFormer-B0 (3,7 M parámetros), 12 clases + fondo. Peso: 14,9 MB (`model.safetensors`, 29/11/2026).
- **Punto de partida:** `nvidia/segformer-b0-finetuned-ade-512-512` (ADE20K); cabeza de clasificación nueva (12 clases).
- **Datos:** CMP Facade Database, base (378) + extended (228) = 606 imágenes. Reparto fijo (semilla 0): 506 entrenamiento, 40 validación, 60 prueba (`entrenamiento/comun.py`).
- **Entrenamiento:** 30 épocas en CPU (≈130 s/época), 384×384, lote 8, AdamW con OneCycle (lr 2e-4 cuerpo, 1e-3 cabeza), recorte/escala/espejo/brillo. Se conserva la época con mejor mIoU de validación (la 15). La prueba no se usó para elegir nada.
- **Resultado en prueba (60 imágenes):** mIoU **0,462**, exactitud de píxel 0,726. Por clase: ventana 0,60 · fachada 0,61 · moldura 0,56 · balcón 0,54 · comisa 0,51 · local 0,48 · puerta 0,46 · antepecho 0,43 · persiana 0,29 · deco 0,24 · pilar 0,14 · fondo 0,69.
- **Límites:** entrada a 384 px (se deforma al cuadrado); fotos rectificadas de fachadas europeas. Las bandas de ventanas continuas se funden en máscaras, por lo que el contador de huecos por fila no es fiable (el paso entre plantas sí, por perfil vertical). En vistas muy oblicuas, aéreas o de la base no aplica. Pilar y deco son clases débiles.
- **Licencia de los datos:** CMP Facade (uso de investigación; ver `https://cmp.felk.cvut.cz/~tylecr1/facade/`).
