# Crematorio de Kyiv: paso 6, primera pasada (01/12/2026, corregida el mismo día)

> **Corrección:** la altura de las salas era 10,5 y es **18,5 m** (± 1,8). La primera vez escalé con el casquete de la cubierta (19,8 m, visto desde arriba) en vez del ancho real de la concha (≈ 32 m de frente), y con una «puerta» de 2,20 que no es una puerta corriente. La corrección sale de dos personas junto al portón (`expediente/escala.py`). El recuento de abajo es el nuevo.

Segundo edificio de punta a punta con las mismas piezas que el Salut: expediente → comprobador → representador → STL.

**Cómo se hizo.** La planta se midió en ortofoto (Esri World Imagery, 0,19 m/px; en el Salut la medía Pablo a mano). Las alturas, en dos fotos de Commons del buscador. Los datos de documentos salen del dosier del agente (Prozorro, Wikipedia). Las fotos no se guardan en el repositorio: solo su dirección y su autor (`evidencias.json`). Cómo se leyó cada número: `expediente/exportar_crematorio.py`.

**Recuento (regla de las dos referencias):** 8 cotas. 1 confirmada (Muro de la Memoria, 213, no está en el volumen). 6 con una sola referencia: altura de la sala grande 18,5, ancho de su concha 32,4 y alto del portón 7,5 (las tres de la misma foto con personas), diámetro del casquete de la sala sur 19,8, distancia entre salas 26,9 y plaza 76,1 (las tres de la ortofoto). 1 supuesta: el podio. Supuestos del volumen: sala norte igual que la sur y planta circular de la concha.

**Preguntas a Pablo: ninguna pendiente.** Pablo (01/12): la escala se saca de objetos de tamaño conocido de las fotos, la sala norte y el podio los mide Claude, no se piden planos por ahora, y el programa tiene que entender de formas.

**Volumen.** `crematorio_v0.stl` (metros, estanco): plaza y dos salas como cilindros. **Es un volumen de bajo detalle:** las salas son conchas con aletas y el formato del representador solo tiene prismas y cilindros. No hay modelo verificado con el que medir la coincidencia, como sí lo había en el Salut. Comprobación a ojo: superpuesto a la ortofoto, cada círculo cae sobre su cubierta.

**Qué falta para darlo por bueno.** Una segunda referencia para la planta: otra ortofoto, una foto aérea con escala o los planos. Conchas en el representador: una pieza «superficie por secciones», o modelado manual con ayuda de Pablo, como en el Salut.

## Geometría de las conchas (fuente encontrada el 01/12)

[socialistmodernism.com/memory-park-kiev](https://socialistmodernism.com/memory-park-kiev/) publica la construcción geométrica de las salas (atribuida a A. Podgorny): cada concha (N1 a N9) está hecha de paños de **superficies desarrollables**, conos con vértice (o′, o″) y cilindros, tendidos entre dos arcos directrices (el exterior de la concha y el del portón), y en algún caso tangentes a una curva. Se encofran con tablas rectas y tienen curvatura de Gauss 0. Esa web tiene los derechos reservados: sus dibujos se usan para analizar la geometría, se citan y **no se copian en el repositorio**.

El catálogo de formas (`representador/formas.py`) ya tiene arcos de elipse, superficie reglada entre dos curvas, cono de vértice libre y cilindro de dirección libre, y distingue lo desarrollable (K = 0) de las cúpulas (K > 0) y las sillas (K < 0).
