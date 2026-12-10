# Edificios de desarrollo y de prueba del proceso (buscaminas)

Fijado el 01/12/2026, **antes** de escribir el código del proceso (ver `docs/historico/PROCESO_BUSCAMINAS.md`, apartado 9). Este archivo no se cambia después de congelar el código, salvo para añadir edificios de prueba nuevos.

## Desarrollo: se puede mirar todo

| Edificio | Tipo |
|---|---|
| Hotel Salut (Kyiv, 1984) | Base en L, torre cilíndrica con visera y remate |
| Crematorio de Kyiv (1975) | Láminas de hormigón regladas (conos y cilindros) sobre un podio circular |
| Instituto Ucraniano de Información Científica y Técnica (Kyiv, 1971) | Torre prismática, bloque bajo y platillo de revolución. **Pasa de prueba a desarrollo el 04/12/2026**, decisión de Pablo («coger 3 edificios y revisar el código en todo»); ya no puntúa como prueba |

## Prueba: no se mira nada hasta el final

Mientras se desarrolla, de estos edificios no se buscan fotos, no se leen sus fuentes y no se miran sus medidas publicadas. Al final, con el código congelado, el proceso los construye desde cero, una sola vez. Las medidas publicadas las reúne aparte, después, un paso que el proceso no ve, y solo sirven para puntuar.

| Edificio | Tipo que pone a prueba | Lo que Claude sabe de memoria (declarado para que conste) |
|---|---|---|
| Torres Blancas (Madrid) | Torre de hormigón de plantas curvas, cilindros adosados | Altura «unos 70 u 80 m» y «algo más de 20 plantas», sin seguridad. Ninguna medida de planta |
| Edificio Narkomfin (Moscú) | Bloque lineal de viviendas sobre pilotes | Que es un bloque alargado sobre pilotes con un edificio comunal al lado. Ninguna medida |
| Casa de las Flores (Madrid) | Manzana de ladrillo con patio y huecos repetidos | Que es una manzana de ladrillo con jardín interior. Ninguna medida |

Pablo puede cambiar, quitar o añadir edificios de prueba **antes** de congelar el código.

## Reglas

1. Ningún código del proceso lleva el nombre de un edificio ni números propios de uno. Lo vigila `expediente/tests/test_generalidad.py`.
2. Los scripts propios de un caso (exportar, importar o comparar el Salut o el crematorio) llevan el nombre del caso en su nombre de archivo y no forman parte del proceso.
3. Se congela el código con un commit fechado y se pasan los edificios de prueba una sola vez. Se informa todo: lo que sale bien y lo que sale mal.
