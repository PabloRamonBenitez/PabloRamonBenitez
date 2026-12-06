# Auditoría del 05/12/2026

Hecha por un revisor independiente (no vio el razonamiento de quien escribió el código), sobre el código, la documentación y los tres
casos. 18 hallazgos. Aquí, cada uno con lo que se ha hecho. «Arreglado» quiere decir: corregido y con su caso mínimo como prueba.

| N.º | Hallazgo | Tipo | Estado |
|---|---|---|---|
| 1 | Situar una pieza con una foto tomada desde detrás daba la posición en espejo, con encaje perfecto | Error | **Arreglado**: hay que declarar desde qué lado está tomada la foto; se mide desde delante y desde detrás, y una prueba enseña que confundirlos da la posición en espejo |
| 2 | Un dato podía cerrarse con dos mecanismos que no eran independientes (uno deducido de dos fuentes distintas; dos lecturas que cuelgan de la misma escala de un plano) | Error | **Arreglado** |
| 3 | Un supuesto estrechaba una medida al cruzarse con ella; dos supuestos ganaban a una medida; en una contradicción ganaba la primera del archivo; coste exponencial | Error | **Arreglado**: lo firme primero, no se elige bando, sin combinatoria |
| 4 | Dos lecturas gruesas que apenas se rozaban daban un dato «cerrado» de centímetros; la tolerancia de una posición dependía de lo lejos que estuviera del origen | Error | **Arreglado** |
| 5 | Dos fuentes de otra época que discrepaban producían una contradicción; la época como número no se reconocía | Error | **Arreglado** |
| 6 | Una proporción incumplida culpa a las medidas; un choque descarta todos los supuestos a la vez | Error | Pendiente |
| 7 | Las peticiones volvían a pedir lo ya leído (identificadores de fuente distintos; datos deducidos; bordes declarados invisibles) | Error | **Arreglado en parte**: identificador único en las lecturas de volúmenes; lo demás, pendiente |
| 8 | Una lectura no fiable metía su alto como medida firme; el «alto visible» se guarda como alto de la pieza | Error | **Arreglado** lo primero; lo segundo, pendiente |
| 9 | El origen a lo ancho es implícito y distinto en cada plano; no se puede decir que un alzado es el trasero | Error | **Arreglado en parte**: un plano declara desde dónde mira (un alzado trasero se lee al revés) y el origen es un convenio declarado, no una medida. Falta: que dos planos compartan origen |
| 10 | No había un comando por proyecto; el orden era manual y circular | Deuda | **Arreglado**: `python -m proceso.proyecto casos/<x> [imágenes] [salida]`. Falta la huella de entradas en cada archivo derivado |
| 11 | «¿Está en el mismo plano?» ignoraba lo que se sabe por un solo lado | Error | **Arreglado** |
| 12 | Convenciones de ejes y de orden de esquinas implícitas y en parte contradictorias | Riesgo | Pendiente |
| 13 | Lógica duplicada que ya diverge (qué enseña cada vista, caras, arista común, cámaras, «dos independientes») | Deuda | Pendiente |
| 14 | Módulos antiguos sin conectar al tablero | Deuda | Pendiente |
| 15 | Cifras desfasadas y afirmaciones del documento que el código no cumplía | Documentación | Las afirmaciones falsas ya son ciertas (2 a 5); las cifras, corregidas en la tabla de edificios |
| 16 | El documento es largo y repite el estado en seis sitios | Deuda | Pendiente |
| 17 | Incoherencias en los datos del tercer edificio | Datos | Pendiente |
| 18 | Los tres casos tienen tres formatos | Datos | **Arreglado en parte**: una sola lista de fuentes por proyecto (las del expediente antiguo entran solas, marcadas «sin revisar») y un comprobador de carpeta (`python -m proceso.proyecto casos/<x> --comprobar`) que dice lo que no cuadra. Falta corregir lo que el comprobador señala en cada caso |

## Lo que cambió en los edificios al arreglar el tablero

- **Primero:** de 19 datos cerrados a 10. Los nueve que caen eran deducidos de otros que no estaban cerrados, o posiciones cuya
  tolerancia se medía por lo lejos que estaban del origen. No estaban confirmados; solo lo parecía.
- **Segundo y tercero:** sin cambios en el recuento.

## Lo siguiente, por orden

1. Declarar desde dónde mira cada fuente y dónde está su origen (9, 12, y lo que queda de 1). Desbloquea el tercer edificio.
2. Convenciones en un solo sitio y tablas duplicadas fuera (12, 13).
3. Un solo formato para los tres casos, con validador de carpeta (18, 17).
4. Partir la documentación: referencia corta y estado generado desde los casos (16).
5. Lo que queda de 6, 7 y 8.
