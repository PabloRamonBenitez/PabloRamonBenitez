# Salut desmontable · 1:300 · dos partes encajables

> **04/12: los dos archivos que cuentan están en `FINAL_1-300/` (ver su `LEEME.txt` y `MEDIDAS_1-300.md`; se montan con `montar_final.py`):** detalle y molde de microcemento, cada uno con las dos partes dentro. La versión de menos detalle del 30/11 (modelos 2 y 4 de la tabla de abajo, muy simplificada) queda sustituida por la de microcemento (`SALUT_MOLDE=2`); sus archivos desmontables están en `HISTORICO/molde_grueso_1-300/`.

Generado con `salut_desmontable.py` desde el modelo de máximo detalle (`edificio.py`), el 30/11/2026. Escala 1:300: 1 m real = 3,333 mm.

| Archivo | Qué es | Caja (mm) | Volumen |
|---|---|---|---|
| `Salut_desmontable_1-300_A_base.stl` | **Parte A, base:** planta baja, alas, rampa, columna y cuello hasta el corte. Lleva la llave. | 126,4 × 342,2 × 55,3 | 583,5 cm³ |
| `Salut_desmontable_1-300_B_tambor.stl` | **Parte B, tambor:** barril, escalera, tambor, banda, visera y remate. Lleva el alojamiento. | 101,8 × 108,5 × 124,0 | 603,2 cm³ |
| `…_ENVIO.stl` (de cada una) | Versión ligera de la malla: misma forma, simplificada con 0,013 mm de tolerancia (mismo volumen). Es la que se comparte (D2) y también vale para imprimir. | | |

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
- Espesores a 1:300 (04/12, `revisar_grosores.py`): en el detalle, barandillas 0,2–0,3 mm, lamas 0,27 mm, poyetes de balcón 0,83 mm con rendija de 0,9 mm detrás, peto del tambor 0,83 mm. Por eso existe la versión de molde.
- La parte A mide 342 mm de largo: hace falta una impresora de formato grande (o girarla en diagonal).
- Comprobado con cortes: en A, el área de la sección es la misma (2.959,6 mm²) desde 0,05 m por debajo del plano hasta 1 m por debajo; en B es 3.675,4 mm² pegada al plano y solo sube cuando empiezan las vigas (+0,11 m).

## Versión de menos detalle (la del molde) y los cuatro modelos finales (30/11)
`SALUT_MOLDE=1 python3 salut_desmontable.py` hace el mismo corte (13,60 m), la misma llave y la misma holgura sobre el edificio de menos detalle del molde; `python3 disponer_placa.py <nombre>` junta A y B en una plataforma (B a la derecha, 10 mm de separación).

| Modelo | Archivo | Escala | Caja (mm) | Volumen |
|---|---|---|---|---|
| 1. Completo, máximo detalle | `Salut_completo.stl` (ligera: `_ENVIO`) | 1:300 | 143,5 × 343,8 × 169,4 | 1186,9 cm³ |
| 2. Completo, menos detalle (molde) | `Hotel_Salut_15cm_MOLDE.stl` (ligera: `_baja`) | 1:300 | 143,6 × 344,1 × 169,5 | 1221,7 cm³ |
| 3. Desmontable, máximo detalle | `Salut_desmontable_1-300_A+B_para_presupuesto.stl` | 1:300 | 238,2 × 342,2 × 124,0 (plataforma) | 1186,7 cm³ |
| 4. Desmontable, menos detalle | `Salut_desmontable_MOLDE_1-300_A+B_para_presupuesto.stl` | 1:300 | 238,3 × 342,2 × 124,0 (plataforma) | 1218,7 cm³ |

- Partes sueltas del 4: `Salut_desmontable_MOLDE_1-300_A_base.stl` (126,4 × 342,2 × 55,3 mm, 585,0 cm³) y `_B_tambor.stl` (101,8 × 108,5 × 124,0 mm, 633,6 cm³).
- Todos estancos, 0 aristas no manifold, 0 abiertas. A y B no se solapan (A∩B = 0). Sin láminas ni «pelos» en el corte (secciones a 0,05–3 mm de él, sin lazos pequeños); renders de la base y del tambor mirados.
- `Salut_completo.stl` estaba a 1:339 (150 mm) hasta hoy: regenerado a 1:300. Los antiguos, en `HISTORICO/1-339/`.
- El molde (modelo 2) mide 169,5 mm de alto y el resto 169,4 mm: 0,1 mm de diferencia porque se reescaló con 339/300 en lugar de 1000/300.
- Microgrietas de 0,27 × 0,05 mm (12, junto a la caja de escalera) que ya existen en el modelo completo; son anteriores al corte y no se ven al imprimir.
