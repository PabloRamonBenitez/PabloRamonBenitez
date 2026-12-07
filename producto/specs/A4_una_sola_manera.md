# A4 · Una sola manera de hacer cada cosa

**Para qué.** Cuando dos piezas hacen lo mismo de dos maneras, acaban dando cosas distintas sin que nadie se entere. Ya pasa:

- La puerta no aplica el «desplazamiento» de una cámara y la orden suelta sí.
- Esa orden falla con el único archivo de bordes real.
- `abatir.centro_optico` y `camara.centro_optico` se llaman igual y hacen cosas distintas.

Hoy hay:

- **seis maneras de describir una cámara** (`camara.py`, `revolucion.py`, «distancia/ojo» en `tres_vistas.py`, P / parámetros / anillos, el formato de bordes_fotos.json, camaras.json y las cámaras calculadas a mano en el guion del Salut);
- **cinco generadores de volumen y dos de planos;**
- **dos visores;**
- **dos bucles vivos a la vez,** el del tablero y el de las tres vistas;
- **lastre en las pruebas,** porque las del legado gastan la mitad de su tiempo.

## Qué tiene que pasar

1. **Una sola cámara.** `proceso/camara.py` tiene una clase `Camara` que se crea `desde_P`, `desde_parametros`, `desde_anillos` o `desde_distancia` («distancia» y «ojo»). Todo el programa proyecta con ella. Ningún otro módulo de proceso/ define sus propias funciones de cámara.
2. **Unirlas no cambia nada.** Cada cámara fija de los edificios proyecta igual que antes (±0,1 px). Antes de tocar nada se guarda cómo proyecta hoy (`specs/pruebas/datos/camaras_doradas.json`, `hacer_doradas.py`).
3. **Un solo generador de volumen** (`tres_vistas.construir`) y un solo dibujo de láminas. El camino entero no carga nada del legado ni otro generador.
4. **El legado, aparte.**
   - El bucle del tablero y lo congelado van a legado/, con sus pruebas.
   - Lo muerto se archiva: experimentos, entrenamiento antiguo salvo el modelo vigente (A3), representador, volumen y herramientas sueltas.
   - Las pruebas del camino no corren las del legado.

## Cómo se comprueba (`specs/pruebas/test_A4_una_sola_manera.py`)

| Prueba | Escenario → se espera |
|---|---|
| A4.1 una sola cámara | Existe `Camara` con sus cuatro maneras de crearse; ningún otro módulo de proceso/ define `_K`, `_R`, `_proyecta`, `proyectar`, `centro_optico` ni `camara` |
| A4.2 no cambia ningún píxel (3 cámaras) | Salut F70 y F02, Crematorio frontal: igual que hoy, ±0,1 px (pasa hoy; vigila el cambio) |
| A4.3 sin legado | El caso de punta a punta de A1 no carga ningún módulo del legado |
| A4.4 pruebas del legado aparte | Ninguna prueba de lo congelado queda entre las del camino |

**Hoy:** fallan 3 de 6. Las 3 que pasan son las que guardan cómo proyecta cada cámara hoy.
