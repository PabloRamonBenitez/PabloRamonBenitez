# Salut desmontable · 1:300 · dos partes encajables

Generado con `salut_desmontable.py` desde el modelo de máximo detalle (`edificio.py`), el 30/11/2026. Escala 1:300: 1 m real = 3,333 mm.

| Archivo | Qué es | Caja (mm) | Volumen |
|---|---|---|---|
| `Salut_desmontable_1-300_A_base.stl` | **Parte A, base:** planta baja, alas, rampa, columna y cuello hasta el corte. Lleva la llave. | 140,3 × 342,2 × 55,7 | 584,7 cm³ |
| `Salut_desmontable_1-300_B_tambor.stl` | **Parte B, tambor:** barril, escalera, tambor, banda, visera y remate. Lleva el alojamiento. | 101,8 × 108,5 × 123,7 | 602,0 cm³ |
| `…_ENVIO.stl` (de cada una) | Versión ligera de la malla, solo para ver y compartir; **no es la de imprimir.** | | |

Montado: 143,5 × 343,8 × **169,4 mm** de alto.

## El encaje
- **Corte:** plano horizontal a z = 13,71 m reales (45,7 mm), dentro del cuello, debajo del fondo del barril.
- **Llave** (en A, hacia arriba): cilindro Ø 30,00 × 10,00 mm, con una **costilla** antigiro de 4,00 mm de ancho que sobresale 3,00 mm del cilindro, en el lado opuesto a la escalera.
- **Alojamiento** (en B): hueco Ø 30,20 × 10,10 mm y canal de 4,20 mm de ancho para la costilla.
- **Holgura:** 0,1 mm por lado en el modelo (resina), decisión de diseño tomada con la regla del 28/11. Comprobado: las dos partes no se solapan (A∩B = 0 m³) y cada una es un único cuerpo cerrado.
- Sin llave desalineada: la costilla solo entra en una posición.

## Límites (sin redondear)
- La holgura de 0,1 mm es una estimación para resina; no está contrastada con un proveedor. Está preguntada a Silicone AB en el chat del proyecto continuo. Con FDM habría que abrirla (0,2–0,3 mm).
- **El detalle fino (lamas, barandillas, ventanas hundidas, 0,1–0,3 mm a esta escala) pide resina (SLA/DLP).** En FDM se pierde.
- No se ha medido todavía el espesor mínimo de paredes de este modelo a 1:300.
- La parte A mide 342 mm de largo: hace falta una impresora de formato grande (o girarla en diagonal).
- Al cortar quedan unas láminas de espesor cero en el plano de corte (4 caras cada una); se eliminan al exportar y no afectan al volumen.
