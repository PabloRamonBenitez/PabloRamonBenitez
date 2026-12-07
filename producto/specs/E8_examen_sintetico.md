# E8 · Examen sintético: el programa solo, con datos buenos

**Para qué.** «Si los datos están bien y el volumen sale mal, el fallo es del programa» (CLAUDE.md, regla 3). Hoy ninguna prueba lo demuestra:

- el Salut depende de lo que trace el lector y de las cuentas de su guion;
- las pruebas del programa fabrican sus marcas con las mismas funciones que ajustan. Por eso no vieron el fallo del punto «cerca» (E2).

Este es el examen del método sin lector: un edificio inventado con su verdad exacta, del que el programa tiene que sacar el volumen él solo.

## El edificio y lo que entrega el lector

- **Una torre redonda**:

  | Cuerpo | Radio (m) | Cotas (m) |
  |---|---|---|
  | Fuste | 4 | 0–11 |
  | Barril | 15 | 11–29 (vuela) |
  | Tambor | 13 | 29–32 |
  | Visera | 12 | 32–34, con el centro corrido (−2,5; −5) m (vuela) |
  | Remate | 5 | 34–41 |

- **Un cuerpo bajo**: 27 × 20 m y 8 m de alto, al oeste.
- **Un satélite**, desde la vertical y con el norte arriba. El método no sabe su escala: la saca de la visera.
- **Tres fotos**:
  - F1, de frente desde el sur, a 150 m;
  - F2, desde el sureste, inclinada hacia arriba;
  - F3, desde el aire, a 70 m de altura, desde el suroeste.
- **Una medida de Google**: el diámetro de la visera, 24 m.
- **Lo que entrega el lector** (`specs/pruebas/escena_e8.py`, función `marcas`), solo píxeles, con medio píxel de pulso:
  - de cada imagen, sus bordes, cada uno diciendo de qué pieza es y qué borde es: «anillo_arriba», «anillo_abajo», «contorno» en el satélite, o «arista_arriba» con su lado (sur, norte, este, oeste);
  - qué pieza es redonda y cuál es un prisma, y cuáles vuelan;
  - qué borde está en el suelo (el pie del fuste);
  - dónde está el origen en el satélite.
- **Ninguna cuenta.** Ni escalas, ni cámaras, ni metros.

## Qué tiene que pasar

1. `proceso/medir.py`, `de_marcas(marcas)` → el documento de tres vistas. Es la etapa «medir» del camino (A1). Desde ahí, solo con proceso/:
   - solape con la verdad de al menos el 90 %;
   - el alto de cada pieza a ±2 %;
   - la puerta en verde.
2. **Con un dato estropeado, la puerta se pone en rojo y dice el motivo correcto:**
   - F2 toma su escala de F1 y no hay F3 → `fotos_independientes`;
   - en F2, el canto de arriba del barril se dice del tambor → `anillos_de_fotos`;
   - F2 está estirada un 5 % en vertical, sin forma conocida → `anillos_de_fotos`.

## Cómo se comprueba (`specs/pruebas/test_E8_examen_sintetico.py`)

| Prueba | Escenario → se espera |
|---|---|
| E8.1 datos buenos | Las marcas del lector → solape ≥ 90 %, altos a ±2 % y puerta en verde |
| E8.2 dato estropeado (3 casos) | Cada uno → puerta en rojo con la comprobación que corresponde |

**Hoy:** fallan las 4. Todavía no existe el paso de las marcas al documento: hoy ese trabajo lo hace a mano el guion de cada edificio.

Es el spec más grande, y el que convierte el método en un método. Con él, el guion del Salut se reduce a las marcas del lector, como las de esta prueba, y el examen del Salut pasa a medir el programa.
