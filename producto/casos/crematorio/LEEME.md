# Crematorio de Kyiv: paso 6, primera pasada (01/12/2026)

Segundo edificio de punta a punta con las mismas piezas que el Salut: expediente → comprobador → representador → STL.

**Cómo se hizo.** La planta se midió en ortofoto (Esri World Imagery, 0,19 m/px; en el Salut la medía Pablo a mano). Las alturas, en dos fotos de Commons del buscador. Los datos de documentos salen del dosier del agente (Prozorro, Wikipedia). Las fotos no se guardan en el repositorio: solo su dirección y su autor (`evidencias.json`). Cómo se leyó cada número: `expediente/exportar_crematorio.py`.

**Recuento (regla de las dos referencias):**

| Estado | Cotas |
|---|---|
| Confirmadas (2 referencias) | 2: altura de las salas (10,5 ± 1,0) y largo del Muro de la Memoria (213, no entra en el volumen) |
| Con una referencia | 3: diámetro de la sala sur (19,8), distancia entre salas (26,9), diámetro de la plaza (76,1). Todas de la misma ortofoto |
| Supuestas | 1: altura del podio (1,0). En el volumen hay además dos supuestos: la sala norte igual que la sur, y la puerta de 2,20 m que da una de las dos alturas |

**Preguntas a Pablo: 5** (en `ordenes.json`, grupo «Preguntas a Pablo»): forma de las conchas, una medida de altura, planos, sala norte, podio.

**Volumen.** `crematorio_v0.stl` (metros, estanco, 76 × 76 × 11,5 m): plaza y dos salas como cilindros. **Es un volumen de bajo detalle:** las salas son conchas con aletas y el formato del representador solo tiene prismas y cilindros. No hay modelo verificado con el que medir la coincidencia, como sí lo había en el Salut. Comprobación a ojo: superpuesto a la ortofoto, cada círculo cae sobre su cubierta.

**Qué falta para darlo por bueno.** Una segunda referencia para la planta: otra ortofoto, una foto aérea con escala o los planos. Conchas en el representador: una pieza «superficie por secciones», o modelado manual con ayuda de Pablo, como en el Salut.
