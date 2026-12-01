# Prueba de regresiones: Hotel Salut

Generado por `producto/expediente/regresiones_salut.py`. No se edita a mano.

Cada fila reintroduce en una **copia** del modelo un error que ya se había corregido, exporta el expediente y comprueba si el sistema lo detecta: alguna medida pasa a NO ENCAJA o alguna decisión cerrada deja de cumplirse.

**Detectados: 10 de 12.**

| Id | Error reintroducido | Cómo | De dónde sale | Detectado | Lo detecta |
|---|---|---|---|---|---|
| R01 | Distancia X del ala corta antigua (22,74 m en vez de 17,76) | `L_C = 23.85` | git 4432b23 (28/11): L_C 23,85 → 18,87 | sí | C14 Ala corta (X): fin del bloque alto → columna (vista frontal); C20 Largo del ala larga; C21 A–D: medianera → esquina del testero (con saliente); D-E3c |
| R02 | Ala larga de 94,8 m (Google) en vez de 97,4 | `L_L = 94.8` | git 7771326 (28/11) | sí | C20 Largo del ala larga; C21 A–D: medianera → esquina del testero (con saliente); D-E3c; D-E3d |
| R03 | Visera de radio 12,9 en vez de 12,23 | `R_V = 12.9` | git aa89f43 (28/11) | sí | C03 Radio de la visera; C04 Radio de la banda acristalada (escala: visera); C06 Desplazamiento de la visera en la vista de Alamy; C23 Proporción visera / remate (diámetros); D-E8 |
| R04 | Banda acristalada de radio 9,45 en vez de 9,7 | `R_G = 9.45` | git 7be880c (28/11) | **NO** | — |
| R05 | Cuello de radio 9,0 en vez de 8,6 | `R_CU = 9.0` | git 7be880c (28/11) | sí | C17 Radio del cuello |
| R06 | Garaje de 2,6 m en vez de 3,5 | `GAR_W = 2.6` | git edd371c (28/11) | sí | C35 Hueco del garaje bajo la logia |
| R07 | Saliente del testero quitado (0 en vez de 0,60) | `ESQ_D = 0.0` | git 8b13d1b (28/11) | sí | C20 Largo del ala larga; C36 Saliente del muro pasado el testero; D-E3c |
| R08 | Remate descentrado (+0,6 m en vez de centrado) | `OR_X = 0.6` | conversación 26/11, hipótesis H3: «el modelo tiene +0,6» | sí | C22 Remate centrado en el tambor (desplazamiento según U) |
| R09 | Banda desplazada −0,5 (nunca medida) en vez de −1,7 | `OB_X = -0.5` | conversación 26/11, hipótesis H2: «el modelo tiene −0,5» | sí | C07 Desplazamiento de la banda según el chaflán (U) |
| R10 | Fila baja del ala larga con 10 ventanas en vez de 7 | `N_VEN_B = 10` | METODO_VERIFICACION.md: «el plano tiene 10 + puerta» | sí | C32 Ventanas de la fila baja (número) |
| R11 | Letrero recto, sin arco | `SIG_AW = 0.0` | conversación 22/11: «las letras están rectas» (reintroducido como arco nulo) | sí | D-E7b |
| R12 | Pirámide de la visera fuera del espacio de la banda (Y −13,06 en vez de −6,6) | `LUC_Y = -13.06` | git edd371c (28/11) | **NO** | — |

Errores históricos que no se pueden reintroducir así (cambiaban la geometría, no un valor de `cotas.py`, o son anteriores al 26/11, cuando `cotas.py` aún no estaba en git): el ángulo de 90° de la parte de atrás, el tacón y el zapato del testero, la «T» del cuello, los planos antiguos reenviados. Sus decisiones sí están en el expediente y se comprueban.
