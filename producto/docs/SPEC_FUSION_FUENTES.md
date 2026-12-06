# Spec: seleccionar fotos y fusionar lo que dicen (buscaminas sobre muchas fuentes)

04/12/2026. Origen: Pablo, al ver la planta de cubiertas del caso de desarrollo dibujada con **una sola** ortofoto y solo 3 fotos en
la pantalla: «¿por qué coges información de una sola foto en vez de varias informaciones de varias fotos? Ese es el buscaminas» y
«no hacemos el código para representar este edificio, sino para representar cualquier edificio».

## 1. El fallo, dicho con números (caso de desarrollo)

| Paso | Hoy |
|---|---|
| Candidatas que encuentra el buscador | 658 |
| Descargadas | 91 |
| Convertidas en evidencia del expediente | 4 fotos + 2 ortofotos |
| Usadas para dibujar la planta | 1 (ortofoto) |

Entre la descarga y el expediente no hay ningún paso de sistema: las 4 fotos las eligió Claude a mano. Por eso la pantalla enseña 3
y la planta sale de una. El método tiene que ser el mismo para cualquier edificio, no un criterio mío para cada caso.

## 2. Qué cambia

Se añaden tres pasos genéricos entre el buscador y el dibujo de planos:

```
buscador → [A. clasificar] → [B. seleccionar] → [C. leer hechos] → [D. fusionar] → planos → volumen
                ↑                                                       │
                └──────── E. siguiente jugada (buscar lo que falta) ◄───┘
```

### A. Clasificar cada candidata (todas, no una muestra)
Para cada imagen: tipo de vista (`cenital`, `aerea_oblicua`, `suelo`, `interior`, `maqueta`, `dibujo`), qué partes del edificio se
ven (las partes del expediente), desde qué lado (rumbo aproximado), calidad (resolución, nitidez, oclusión), época (fecha o indicios)
y si es la misma toma que otra (duplicados por huella perceptual). Resultado: `clasificacion.json`, una fila por imagen.

### B. Seleccionar
Tabla **partes × lados × tipo de vista**. Se eligen imágenes para que cada parte quede vista por **al menos dos fuentes
independientes** (autores o tomas distintas) y desde el mayor número de lados; entre equivalentes, la de mejor calidad. Las celdas
vacías se convierten en la siguiente jugada (E). No hay número máximo de fotos: entran todas las que añaden una casilla o una segunda
fuente. Resultado: `seleccion.json` con el motivo de cada elección.

### C. Leer hechos, no solo medidas
Cada foto seleccionada se lee entera y devuelve hechos con un formato fijo:

| Tipo | Ejemplo genérico |
|---|---|
| medida | ancho de la parte X = 22,8 m (escala: persona) |
| relación | X ∥ Y · X ⟂ Y · X y Y simétricas respecto a un eje · X = Y (misma forma y tamaño) · X concéntrica con Y · X alineada con Y |
| conteo | la parte X tiene 3 volúmenes escalonados / 5 arcos |
| topología | X está delante de Y · X toca Y · X está dentro de Y |
| orientación | la abertura de X mira hacia el lado S |

Cada hecho lleva su foto, la zona de la imagen donde se ve (para enseñarlo dibujado) y una confianza. El lector puede ser un
algoritmo (inventario de planta, fugas, círculos) o un modelo de visión con este formato de salida; el formato es el mismo para los
dos y para cualquier edificio.

### D. Fusionar (aquí está el buscaminas)
- Un hecho visto en **dos fuentes independientes** queda **cerrado**; en una sola, **abierto**; si dos fuentes se contradicen, es una
  **mina** y se pregunta o se busca otra foto que desempate.
- Los hechos cerrados se aplican a los planos como **restricciones**: igualdad → la parte bien vista da forma a la mal vista;
  simetría → eje común y una sola medida para las dos mitades; paralelismo/perpendicularidad → direcciones fijadas; concentricidad
  → centro común. La planta se ajusta por mínimos cuadrados con esas restricciones, no a ojo.
- Cada elemento de la planta guarda **qué fotos lo sostienen**; la pantalla lo enseña al tocarlo.

### E. Siguiente jugada
Celdas vacías de B y hechos abiertos de D generan búsquedas dirigidas («lado N de la parte X, vista aérea») o una petición al usuario
con un dibujo de lo que falta, nunca con códigos.

## 3. Cómo se da por bueno (sin mirar un edificio concreto)
1. `test_generalidad.py`: ningún nombre de edificio en el código de A–E.
2. En los dos edificios de desarrollo, la planta con fusión mejora la coincidencia con el modelo respecto a la de una sola fuente.
3. En un edificio de prueba (de `casos/PRUEBA.md`), con el código congelado: A–E corren sin tocar nada y la pantalla enseña cuántas
   fotos se usaron, qué hechos están cerrados y qué falta.
4. La pantalla enseña **todas** las fotos seleccionadas, no las que tienen una lectura numérica.

## 4. Orden de trabajo
1. A + B (clasificar y seleccionar las 91 descargadas) → la pantalla enseña la selección y la tabla de cobertura dibujada.
2. C con formato `hechos.json` y lectores existentes adaptados + lector de visión.
3. D sobre la planta de cubiertas (restricciones de igualdad, simetría, paralelismo, concentricidad).
4. E conectado al buscador.

## 5. Primera versión (04/12/2026): `proceso/fuentes.py`

- Hecho: A (lectura doble: curador + lectura visual, con lista de discrepancias), B (selección por casillas parte × uso, hasta 2
  fuentes + 1 de sobra, o porque aporta un hecho nuevo) y la primera mitad de D (cruce de hechos: cerrado / abierto / mina; las
  simetrías e igualdades cerradas hacen intercambiables las partes).
- Regla de arquitecto añadida: maquetas y dibujos son **proyecto**; cuentan, pero no cierran un hecho sin una foto de lo construido.
- Caso de desarrollo 2: 102 imágenes (91 del curador + 9 de socialistmodernism + 2 satélites) → 69 son del edificio, 10 elegidas,
  7 hechos (6 cerrados). El curador falló en 22 de 91: 16 descartadas siendo el edificio y 6 aceptadas sin serlo.
- Caso de desarrollo 3 (Instituto): 11 imágenes → 8 del edificio (3 son otros proyectos del arquitecto), solo 2 fuentes
  independientes: hay que pasar el buscador.
- Pendiente: D aplicado a la planta (restricciones), C con lector automático, E conectado al buscador, pantalla.
