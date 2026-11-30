# Salut desmontable · 1:300 · dos partes encajables

Generado con `salut_desmontable.py` desde el modelo de máximo detalle (`edificio.py`), el 30/11/2026. Escala 1:300: 1 m real = 3,333 mm.

| Archivo | Qué es | Caja (mm) | Volumen |
|---|---|---|---|
| `Salut_desmontable_1-300_A_base.stl` | **Parte A, base:** planta baja, alas, rampa, columna y cuello hasta el corte. Lleva la llave. | 126,4 × 342,2 × 55,3 | 583,5 cm³ |
| `Salut_desmontable_1-300_B_tambor.stl` | **Parte B, tambor:** barril, escalera, tambor, banda, visera y remate. Lleva el alojamiento. | 101,8 × 108,5 × 124,0 | 603,2 cm³ |
| `…_ENVIO.stl` (de cada una) | Versión ligera de la malla, solo para ver y compartir; **no es la de imprimir.** | | |

Montado: 143,5 × 343,8 × **169,4 mm** de alto. Archivo único para presupuesto (las dos partes en la plataforma): `Salut_desmontable_1-300_A+B_para_presupuesto.stl`.

## El encaje (versión sin costilla, 30/11)
- **Corte:** plano horizontal a z = 13,60 m reales (45,3 mm), dentro del cuello, 0,11 m por debajo del fondo de las 19 vigas radiales (14,51 − 0,8 = 13,71). **Corrección 30/11:** el corte estaba antes a 13,71 m, justo en la cara inferior de las vigas, y dejaba en la base láminas de espesor casi cero pegadas al cuello («pelos») que ensanchaban la caja de A (140,3 mm en vez de 126,4). Ahora las vigas quedan enteras en B.
- **Llave** (en A, hacia arriba): cilindro liso Ø 30,00 × 10,00 mm.
- **Alojamiento** (en B): hueco Ø 30,20 × 10,10 mm.
- **Holgura:** 0,1 mm por lado en el modelo (resina). Comprobado en el STL: radio de la llave 15,00 mm y del alojamiento 15,10 mm; las dos partes no se solapan (A∩B = 0 m³) y cada una es un único cuerpo cerrado.
- **El tambor puede girar:** se alinea a ojo con la caja de escalera. La versión con costilla y canal antigiro (el tambor solo entra en una posición) existe como opción: `ANTIGIRO = True` en `salut_desmontable.py`. Se descartó por defecto porque añade una segunda superficie de ajuste, más riesgo de que la impresora la atasque.

## Antes de imprimir las dos grandes: la probeta
`Prueba_encaje_1-300.stl` (`prueba_encaje_1-300.py`): una llave igual que la del modelo y cuatro bloques con holgura de 0,05 · 0,10 · 0,15 · 0,20 mm (muescas en el borde: 1 a 4). Se imprime en pocos minutos con la misma impresora y resina; la holgura que mejor entre (con la mano, sin forzar y sin holgura visible) se pone en `HOLG_MM` y se regeneran las dos partes.

## Límites (sin redondear)
- La holgura de 0,1 mm es una estimación para resina; **no está contrastada con una impresora ni con un proveedor** (se preguntó a Silicone AB; sin respuesta). La geometría del STL es exacta; el ajuste real depende de la impresora (desviaciones de unas décimas de mm). Por eso la probeta. Con FDM habría que abrirla (0,2–0,3 mm).
- **El detalle fino (lamas, barandillas, ventanas hundidas, 0,1–0,3 mm a esta escala) pide resina (SLA/DLP).** En FDM se pierde.
- No se ha medido todavía el espesor mínimo de paredes de este modelo a 1:300.
- La parte A mide 342 mm de largo: hace falta una impresora de formato grande (o girarla en diagonal).
- Comprobado con cortes: en A, el área de la sección es la misma (2.959,6 mm²) desde 0,05 m por debajo del plano hasta 1 m por debajo; en B es 3.675,4 mm² pegada al plano y solo sube cuando empiezan las vigas (+0,11 m).
