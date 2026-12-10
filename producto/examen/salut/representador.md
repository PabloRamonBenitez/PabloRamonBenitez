# Representador: el Salut desde su expediente (paso 5)

Generado por `producto/representador/comparar_salut.py`. No se edita a mano.

El volumen sale de `casos/salut/representacion.json`: piezas genéricas (prisma, cilindro) cuyas medidas son referencias al expediente (cotas, cuentas con cotas y lecturas en bruto de fotos, o supuestos declarados). Ningún número del modelo hecho a mano (`maqueta_salut/`) entra en la torre. La base es la misma que la de la línea base (planta del modelo verificado a 1 m): este paso mide la torre.

**Resultado: IoU 3D 0.775 frente al modelo verificado** (línea base del bloque extruido: 0.355). Volumen 32.066 m³ frente a 31.370 m³.

Solo la torre (vóxeles por encima de 9,20 m): IoU 0.697.

| Variante | IoU 3D | Volumen (m³) |
|---|---|---|
| solo base | 0.352 | 11.375 |
| base + torre (expediente) | 0.775 | 32.066 |
| base + torre con 5 plantas en el barril | 0.747 | 29.798 |
| base + torre con 7 plantas en el barril | 0.740 | 34.334 |

Medidas de las piezas: 11 salen directamente de cotas, 8 derivadas, 9 dependen de un supuesto.

| Pieza | z0 → z1 (m) | Radio (m) |
|---|---|---|
| base | 0.00 → 7.20 | prisma, 109 vértices |
| columna | 0.00 → 9.20 | 3.25 |
| cuello | 9.20 → 14.51 | 8.60 |
| barril | 14.51 → 33.11 | 15.49 |
| tambor | 33.11 → 38.75 | 13.55 |
| banda | 38.75 → 41.31 | 9.70 |
| visera | 41.31 → 43.20 | 12.23 |
| remate | 43.20 → 50.83 | 5.10 |

| Parámetro | Procedencia | De dónde |
|---|---|---|
| T | derivado | centro del círculo de Ø 6,50 (cota 12, la columna) en la planta cortada a 8 m |
| R_B | derivado | radio del barril = (ancho del barril ÷ ancho del tambor) en F09, F01 y F02 × radio del tambor (cota 1) |
| N_P | supuesto | 6 forjados contados en F09 (y en F01); se supone que cada forjado visto es una planta del barril |
| Z_B1 | supuesto | cubierta del barril = arranque (cota 31) + plantas × altura de planta (cota 8) |
| Z_T1 | supuesto | tambor: altura vista sobre la cubierta del barril (cota 9) |
| Z_G1 | supuesto | banda acristalada: altura vista (cota 11) |
| Z_V1 | supuesto | canto de la visera (cota 10) |
| Z_R1 | supuesto | altura del remate (cota 40) |

Lo que no está representado (sigue sin entrar en el volumen): desplazamientos de banda y visera respecto al eje (cotas 5, 6, 7: necesitan la dirección del chaflán en planta); caja de escalera; rampa; alturas distintas de la base (bloque alto 11,5, peto del ala larga 8,5); aletas, huecos y balcones.
