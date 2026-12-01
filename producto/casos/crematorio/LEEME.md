# Crematorio de Kyiv: paso 6, primera pasada (01/12/2026, corregida el mismo día)

> **Correcciones del 01/12:** (1) la altura era 10,5 por escalar con el casquete de la cubierta y con una «puerta» de 2,20 que no lo es. (2) Con dos personas junto al portón como escala (`expediente/escala.py`), el arco exterior de la concha mide **22,8 m de ancho y 17,8 m de alto**; el portón, 6,5 × 7,1 m. Una primera lectura de 32,4 × 18,5 incluía las aletas laterales y medía hasta un suelo más adelantado que la fachada.

Segundo edificio de punta a punta con las mismas piezas que el Salut: expediente → comprobador → representador → STL.

**Cómo se hizo.** La planta se midió en ortofoto (Esri World Imagery, 0,19 m/px; en el Salut la medía Pablo a mano). Las alturas, en dos fotos de Commons del buscador. Los datos de documentos salen del dosier del agente (Prozorro, Wikipedia). Las fotos no se guardan en el repositorio: solo su dirección y su autor (`evidencias.json`). Cómo se leyó cada número: `expediente/exportar_crematorio.py`.

**Recuento (regla de las dos referencias):** 11 cotas. 1 confirmada (Muro de la Memoria, 213; no entra en el volumen). 9 con una sola referencia: los arcos de la fachada, el portón y el marco (una foto con personas), el arco trasero (una foto de perfil), y el casquete, la distancia entre salas y la plaza (ortofoto). 1 supuesta: el podio.

**Volumen (`crematorio_v0.stl`):** cada sala es un tronco de cono elíptico entre el arco de la fachada y un arco trasero al 80 %. Así son los paños de cono de la construcción de Podgorny, en macizo para imprimir. Supuestos declarados: orientación de los portones (≈ 150°, por la forma del casquete en la ortofoto), salas paralelas e iguales, y fondo de la concha igual al casquete. Faltan las aletas, el marco rehundido y el portón.

**Preguntas a Pablo: ninguna pendiente.** Pablo (01/12): la escala se saca de objetos de tamaño conocido de las fotos, la sala norte y el podio los mide Claude, no se piden planos por ahora, y el programa tiene que entender de formas.

**Volumen.** `crematorio_v0.stl` (metros, estanco): plaza y dos salas como cilindros. **Es un volumen de bajo detalle:** las salas son conchas con aletas y el formato del representador solo tiene prismas y cilindros. No hay modelo verificado con el que medir la coincidencia, como sí lo había en el Salut. Comprobación a ojo: superpuesto a la ortofoto, cada círculo cae sobre su cubierta.

**Qué falta para darlo por bueno.** Una segunda referencia para la planta: otra ortofoto, una foto aérea con escala o los planos. Conchas en el representador: una pieza «superficie por secciones», o modelado manual con ayuda de Pablo, como en el Salut.

## Geometría de las conchas (fuente encontrada el 01/12)

[socialistmodernism.com/memory-park-kiev](https://socialistmodernism.com/memory-park-kiev/) publica la construcción geométrica de las salas (atribuida a A. Podgorny): cada concha (N1 a N9) está hecha de paños de **superficies desarrollables**, conos con vértice (o′, o″) y cilindros, tendidos entre dos arcos directrices (el exterior de la concha y el del portón), y en algún caso tangentes a una curva. Se encofran con tablas rectas y tienen curvatura de Gauss 0. Esa web tiene los derechos reservados: sus dibujos se usan para analizar la geometría, se citan y **no se copian en el repositorio**.

El catálogo de formas (`representador/formas.py`) ya tiene arcos de elipse, superficie reglada entre dos curvas, cono de vértice libre y cilindro de dirección libre, y distingue lo desarrollable (K = 0) de las cúpulas (K > 0) y las sillas (K < 0).
