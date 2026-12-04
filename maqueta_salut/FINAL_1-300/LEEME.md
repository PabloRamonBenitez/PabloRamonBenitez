# Los dos modelos finales · Hotel Salut · escala 1:300

Orden del 04/12 (D5 en `../ORDENES.md`): solo cuentan estos dos archivos. Cada uno lleva **las dos partes dentro, separadas 10 mm**: la base (parte A) y el tambor (parte B), apoyadas en z = 0.

| | Archivo | Para qué | Volumen |
|---|---|---|---|
| 1 | `Salut_1-300_DETALLE_2partes.stl` | Todo el detalle del modelo. Para imprimir en resina y ver. | 1186,7 cm³ |
| 2 | `Salut_1-300_MOLDE_2partes.stl` | Para imprimir el máster del **molde de silicona** que se rellena de **microcemento**. | 1215,3 cm³ |

![Los dos modelos](dos_modelos.png)

## Tamaños (iguales en los dos)

1:300 → 1 m real = 3,333 mm. Medido cortando estos mismos archivos (`../comprobar_medidas.py`, tolerancia 0,05 mm):

| Qué | Real (m) | Debe medir (mm) | Detalle (mm) | Molde (mm) | |
|---|---|---|---|---|---|
| Altura total montado | 50.81 | 169.37 | 169.37 | 169.37 | bien |
| Tambor, diámetro | 27.10 | 90.33 | 90.33 | 90.33 | bien |
| Barril (borde de los forjados), diámetro | 28.80 | 96.00 | 95.97 | 95.97 | bien |
| Barril con aletas, diámetro | 30.60 | 102.01 | 102.01 | 102.01 | bien |
| Visera, diámetro | 24.36 | 81.20 | 81.20 | 81.20 | bien |
| Remate, diámetro | 10.20 | 34.00 | 33.99 | 33.99 | bien |
| Cuello, diámetro | 17.20 | 57.33 | 57.33 | 57.33 | bien |
| Columna, diámetro | 6.50 | 21.67 | 21.67 | 21.67 | bien |
| Plano de corte, altura | 13.60 | 45.33 | 45.33 | 45.33 | bien |
| Llave (parte A), diámetro | 9.00 | 30.00 | 30.00 | 30.00 | bien |
| Alojamiento (parte B), diámetro | 9.06 | 30.20 | 30.18 | 30.18 | bien |
| Llave, largo | 3.00 | 10.00 | 10.00 | 10.00 | bien |
| Largo de la base (sin cota única: los dos modelos deben medir lo mismo) | 102.65 | 342.17 | 342.17 | 342.17 | bien |
| Ancho de la base (ídem) | 37.93 | 126.44 | 126.44 | 126.44 | bien |

- Cada archivo ocupa 238,2 × 342,2 × 124,0 mm. Base: 126,4 × 342,2 × 55,3 mm. Tambor: 101,8 × 108,5 × 124,0 mm.
- «Los 9 cm» son el cilindro liso del tambor: Ø 90,33 mm. Los pisos de debajo miden Ø 96,0 mm y Ø 102,0 mm con las aletas.
- El tambor encaja en la base con una llave Ø 30,00 × 10 mm y 0,1 mm de holgura por lado. **La holgura no está probada en una impresora** (probeta: `../Prueba_encaje_1-300.stl`).

## Qué cambia en el de molde (y nada más)

![Diferencias](diferencias_detalle_molde.png)

| | Cambio | Por qué |
|---|---|---|
| 1 | **Barandillas fuera**: las de barrotes y las de chapa (visera, anillo bajo el tambor, escalera, terraza y azotea del bar). | Miden 0,2–0,3 mm: ni se imprimen bien ni se llenan de microcemento. |
| 2 | **Petos y muros exentos de menos de 1,5 mm, engordados a 1,5 mm hacia dentro** (terraza, rampa, porche, escalera). La cara de fuera no se mueve. | Una pared suelta más fina se rompe al desmoldar. |
| 3 | **Poyetes con hueco detrás, macizos** (balcones, banda de la 1.ª planta, logia) y **tambor macizo hasta el borde del peto** (el peto era una pared de 0,83 mm con la cubierta 3,3 mm más baja, debajo de la visera). La ranura bajo el poyete se conserva como surco. | El hueco de detrás atrapa la silicona. |
| 4 | **Lamas sueltas de la escalera (0,27 mm), macizas.** La pantalla de lamas sigue siendo el bloque con surcos. | Igual que 1. |

Las **letras** van pegadas al cilindro del remate en los dos modelos (relieve de 1,2 mm, sin hueco detrás). Todo lo demás es idéntico al detalle: ventanas y marcos, montantes, vigas y aletas, surcos, cubierta de pirámides.

## Lo que no está probado (sin redondear)

- El umbral de 1,5 mm es una regla práctica; **no se ha hecho ninguna colada de prueba**. Lo que queda más fino en el de molde está siempre pegado al cuerpo: aletas y vigas de 1,3 mm de grueso que salen 3 mm, marcos y montantes de 0,1–0,5 mm de relieve. Si en la primera colada algo de eso se desportilla, se engorda en `edificio.py` (nivel `SALUT_MOLDE=2`) y se regenera.
- En el de DETALLE, barandillas (0,2–0,3 mm) y lamas (0,27 mm) pueden no salir o salir muy frágiles incluso en resina.
- La base mide 342 mm de largo: no cabe en una impresora de resina pequeña.
- Estos dos archivos llevan la malla ligera (orden D2): misma forma, simplificada con 0,013 mm de tolerancia y el mismo volumen. Las mallas completas son `../Salut_desmontable_1-300_*` (detalle) y `../Salut_desmontable_MICRO_1-300_*` (molde).

## Cómo se regeneran

```
python3 salut_desmontable.py                 # detalle
SALUT_MOLDE=2 python3 salut_desmontable.py   # molde de microcemento
python3 disponer_placa.py Salut_desmontable_1-300 _ENVIO FINAL_1-300/Salut_1-300_DETALLE_2partes.stl
python3 disponer_placa.py Salut_desmontable_MICRO_1-300 _ENVIO FINAL_1-300/Salut_1-300_MOLDE_2partes.stl
python3 comprobar_medidas.py                 # mide los dos finales → MEDIDAS_1-300.md
SALUT_MOLDE=2 python3 revisar_grosores.py    # paredes finas y rendijas del nivel de molde
```

Los dos STL pasan `stl_limpio.comprobar`: 2 cuerpos, estancos, 0 aristas no manifold, 0 abiertas.
